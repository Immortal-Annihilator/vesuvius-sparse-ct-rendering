"""Local-only sparse actual VCD3D inner64 sampler. No source requests or default fill.

Caller supplies independently authenticated actual group/level descriptor SHA and
actual per-inner decoded SHA (from authenticated compressed source receipt+index
adapter). Missing, omitted, out-of-array and unverified donors are invalid, not
physical air. Exact measured zero is a valid sample. The module does not claim
old/new reconstruction physical coframe, source authorization, or ink truth.
All coordinates are ZYX; OME transforms are world micrometres.
"""
from pathlib import Path
import hashlib, json, re
import numpy as np
if not __debug__: raise RuntimeError('No optimized Python')
HEX = re.compile(r'[a-f0-9]{64}\Z')
def _pinned(path, sha):
    if not isinstance(sha, str) or not HEX.fullmatch(sha): raise ValueError('Trusted SHA256 required')
    p = Path(path)
    if not p.is_file() or p.is_symlink(): raise ValueError('Exact regular file required')
    raw = p.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha: raise ValueError('Exact file digest mismatch')
    return raw

def _triple(v, positive=False):
    a = np.asarray(v, dtype=np.float64)
    if a.shape != (3,) or not np.isfinite(a).all() or (positive and np.any(a <= 0)): raise ValueError('Invalid transform vector')
    return a

class SparseActualVolume:
    def __init__(self, *, group_path, group_sha256, descriptor_path, descriptor_sha256, dataset_level, canonical):
        if type(dataset_level) is not int or dataset_level < 0 or not isinstance(canonical, str) or not canonical: raise ValueError('Exact canonical and level required')
        group = json.loads(_pinned(group_path, group_sha256)); desc = json.loads(_pinned(descriptor_path, descriptor_sha256))
        if group.get('zarr_format') != 3 or group.get('node_type') != 'group' or desc.get('zarr_format') != 3 or desc.get('node_type') != 'array' or desc.get('data_type') != 'uint8' or desc.get('fill_value') != 0: raise ValueError('Only exact VCD3D Zarr3 uint8 expected')
        if desc.get('chunk_key_encoding') != {'name':'default','configuration':{'separator':'/'}} or desc['chunk_grid']['name'] != 'regular': raise ValueError('Unsupported layout')
        self.shape = tuple(desc['shape']); outer = tuple(desc['chunk_grid']['configuration']['chunk_shape']); codecs = desc['codecs']
        if len(self.shape) != 3 or any(type(v) is not int or v <= 0 for v in self.shape) or len(outer) != 3 or any(type(v) is not int or v < 64 or v > 1024 or v % 64 for v in outer): raise ValueError('Unsupported extent')
        inner = {'chunk_shape':[64]*3,'codecs':[{'configuration':{'endian':'little'},'name':'bytes'},{'configuration':{'predictor':'fast','quant':1},'name':'vc-delta3d'}],'index_codecs':[{'configuration':{'endian':'little'},'name':'bytes'},{'name':'crc32c'}],'index_location':'end'}
        if codecs != [{'name':'sharding_indexed','configuration':inner}]: raise ValueError('Unsupported codec/index layout')
        ms = group['attributes']['ome']['multiscales']
        if len(ms) != 1 or 'coordinateTransformations' in ms[0] or ms[0]['axes'] != [{'name':x,'type':'space','unit':'micrometer'} for x in ('z','y','x')]: raise ValueError('Unrecognized OME ZYX transform or axes')
        def tf(level):
            ds = [x for x in ms[0]['datasets'] if x['path'] == str(level)]
            if len(ds) != 1: raise ValueError('Missing unique exact level')
            ts = ds[0]['coordinateTransformations']
            if len(ts) != 2 or ts[0]['type'] != 'scale' or ts[1]['type'] != 'translation': raise ValueError('Unsupported transform order')
            return _triple(ts[0]['scale'], True), _triple(ts[1]['translation'])
        self.l0_scale, self.l0_translation = tf(0); self.scale, self.translation = tf(dataset_level)
        self.canonical = canonical; self.dataset_level = dataset_level; self.group_sha256 = group_sha256; self.descriptor_sha256 = descriptor_sha256
        self._cube = {}; self._sha = {}
    def add_verified_decoded_inner(self, *, canonical, dataset_level, inner_global_zyx, decoded_bytes, expected_decoded_sha256):
        """A decoded SHA from a separately authenticated source custody adapter is REQUIRED.
        This method rehashes exact bytes, not creates source provenance; caller owns external trusted binding.
        """
        k = tuple(inner_global_zyx)
        if canonical != self.canonical or dataset_level != self.dataset_level: raise ValueError('Different canonical or level')
        if len(k) != 3 or any(type(v) is not int or v < 0 or v*64 >= s for v,s in zip(k,self.shape)): raise ValueError('Invalid inner key')
        if k in self._cube: raise ValueError('Duplicate inner key')
        if type(decoded_bytes) is not bytes or len(decoded_bytes) != 64**3 or not isinstance(expected_decoded_sha256,str) or not HEX.fullmatch(expected_decoded_sha256) or hashlib.sha256(decoded_bytes).hexdigest() != expected_decoded_sha256: raise ValueError('Decoded exact custody mismatch')
        cube = np.frombuffer(decoded_bytes, dtype=np.uint8).reshape((64,)*3); cube.flags.writeable = False
        self._cube[k] = cube; self._sha[k] = expected_decoded_sha256
    def native_zyx_to_stored(self, native_zyx):
        q = np.asarray(native_zyx,dtype=np.float64)
        if q.ndim == 0 or q.shape[-1] != 3: raise ValueError('ZYX points required')
        # Mathematically exact integer centres can acquire floating roundoff when dividing OME scales.
        x = (q*self.l0_scale+self.l0_translation-self.translation)/self.scale
        return self._snap_machine_noise(x)
    def world_um_zyx_to_stored(self, world_um_zyx):
        q = np.asarray(world_um_zyx,dtype=np.float64)
        if q.ndim == 0 or q.shape[-1] != 3: raise ValueError('ZYX points required')
        return self._snap_machine_noise((q-self.translation)/self.scale)
    @staticmethod
    def _snap_machine_noise(x):
        # Only for physical affine evaluation, not caller-supplied stored coordinates.
        r = np.rint(x); tol = 8*np.finfo(np.float64).eps*np.maximum(1.,np.abs(x))
        return np.where(np.isfinite(x)&(np.abs(x-r)<=tol),r,x)
    def measured_integer(self, stored_zyx):
        q = np.asarray(stored_zyx)
        if q.ndim == 0 or q.shape[-1] != 3 or q.dtype.kind not in 'iu': raise ValueError('Integer stored ZYX required')
        shape = q.shape[:-1]; v = q.reshape(-1,3); valid = ((v>=0)&(v<np.asarray(self.shape))).all(axis=1)
        out = np.full(len(v), np.nan, np.float64); seen = np.zeros(len(v),bool); ids = np.flatnonzero(valid)
        if len(ids):
            keys = v[ids]//64; unique, inv = np.unique(keys,axis=0,return_inverse=True)
            for i,k in enumerate(unique):
                k = tuple(map(int,k)); cube = self._cube.get(k)
                if cube is None: continue
                jj = ids[inv==i]; z,y,x = (v[jj]%64).T; out[jj] = cube[z,y,x]; seen[jj] = True
        return out.reshape(shape), seen.reshape(shape)
    def measured_trilinear_stored(self, stored_zyx):
        q = np.asarray(stored_zyx,dtype=np.float64)
        if q.ndim == 0 or q.shape[-1] != 3: raise ValueError('Stored ZYX required')
        shape = q.shape[:-1]; q = q.reshape(-1,3); finite = np.isfinite(q).all(axis=1); valid = finite & ((q>=0)&(q<=np.asarray(self.shape)-1)).all(axis=1)
        out = np.full(len(q), np.nan,float); m = np.flatnonzero(valid)
        if len(m):
            a = q[m]; b = np.floor(a).astype(np.int64); f = a-b; accum = np.zeros(len(a),float); complete = np.ones(len(a),bool)
            for oz in (0,1):
                for oy in (0,1):
                    for ox in (0,1):
                        o = np.array([oz,oy,ox],int); w = np.prod(np.where(o>0,f,1-f),axis=1); ii = np.flatnonzero(w>0)
                        if not len(ii): continue
                        v, p = self.measured_integer(b[ii]+o); complete[ii] &= p; good = ii[p]; accum[good] += v[p]*w[good]
            out[m[complete]] = accum[complete]; valid[m[~complete]] = False
        return out.reshape(shape), valid.reshape(shape)
    def measured_trilinear_native(self, native_zyx):
        return self.measured_trilinear_stored(self.native_zyx_to_stored(native_zyx))
    def measured_trilinear_world_um(self, world_um_zyx):
        return self.measured_trilinear_stored(self.world_um_zyx_to_stored(world_um_zyx))
