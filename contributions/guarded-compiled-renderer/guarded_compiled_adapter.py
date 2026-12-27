"""One fixed-coordinate offline exact sparse-plane render using compiled vc_reader.
Temporary sparse full-shaped carriers are NOT genuine full objects; bytes outside
verified plane intervals are never addressed by the fixed audited all-eight plan.
The private temp store is never returned, and must never be given to a model or
ordinary arbitrary reader. Upstream float64 trilinear, explicit float32 output.
Caller must independently authenticate original transport/coframe.
"""
from pathlib import Path
import tempfile,hashlib,os,json
from contextlib import nullcontext
import numpy as np
from vc_reader.reader import open_zarr
from sparse_plane_sampler import LocalPlanes, PLANE, FULL, CORNERS, exact_planes, descriptor_shape

def digest(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def render_guarded(records,descriptor,batch_factory,expected_batches,expected_planes,tmp_parent,out_dir=None):
    descriptor=json.loads(json.dumps(descriptor));expected_batches=tuple({'shape':tuple(b['shape']),'sha':str(b['sha']),'n':int(b['n'])} for b in expected_batches);expected_planes={tuple(k):frozenset(v) for k,v in expected_planes.items()};records=tuple((tuple(k),i,j,Path(p),str(h)) for k,i,j,p,h in records)
    shape=descriptor_shape(descriptor);base=LocalPlanes(records,shape)
    literal=np.array([[a,b,c]for a in (0,1)for b in (0,1)for c in (0,1)],dtype=np.int64)
    if not np.array_equal(CORNERS,literal):raise ValueError('invalid corner offsets')
    authenticated={(tuple(k),i,j):h for k,i,j,p,h in records}
    if len(authenticated)!=len(records):raise ValueError('duplicate carrier record')
    supplied={}
    for k,i,j,p,h in records:supplied.setdefault(tuple(k),set()).update(range(i,j))
    if supplied!=expected_planes:raise ValueError('literal carriers not exactly fixed all-eight plane union')
    # Coordinates and all logical donors are verified before any sparse carrier is built.
    allp={};total=0
    from sparse_plane_sampler import merge
    for i,raw in enumerate(batch_factory()):
        raw=np.asarray(raw)
        if raw.dtype.kind!='f' or raw.dtype.itemsize not in (4,8):raise ValueError('expected actual caller float32/64 coordinates')
        q=np.array(raw,dtype='<f8',order='C',copy=True);q.flags.writeable=False
        if i>=len(expected_batches) or tuple(q.shape)!=tuple(expected_batches[i]['shape']) or hashlib.sha256(q.tobytes()).hexdigest()!=expected_batches[i]['sha']:raise ValueError('fixed coordinate batch changed')
        merge(allp,exact_planes(q,shape));total+=q.size//3
    if allp!=expected_planes or total!=sum(x['n']for x in expected_batches):raise ValueError('fixed coordinate union discrepancy')
    payload_bytes=0;allocated=0;logical=0;rawh=hashlib.sha256();maskh=hashlib.sha256();raw_count=0;mask_count=0;used={};import time
    out_dir=Path(out_dir) if out_dir is not None else None
    if out_dir is not None and (out_dir.exists() or out_dir.is_symlink() or not out_dir.parent.is_dir()):raise ValueError('output destination must be new with existing parent')
    stage_context=tempfile.TemporaryDirectory(prefix='.fixed-output-incomplete-',dir=out_dir.parent) if out_dir is not None else nullcontext(None)
    with stage_context as stage, tempfile.TemporaryDirectory(prefix='fixed-render-private-not-fullsource-',dir=tmp_parent) as tmp:
        if stage is not None:
            stage=Path(stage);raw_output=np.lib.format.open_memmap(stage/'raw_f32.npy',mode='w+',dtype='<f4',shape=(total,));mask_output=np.lib.format.open_memmap(stage/'all8_positive_bool.npy',mode='w+',dtype=bool,shape=(total,))
        d=Path(tmp);(d/'.zarray').write_text(json.dumps(descriptor))
        begin=time.perf_counter()
        for k,parts in base.parts.items():
            f=d.joinpath(*map(str,k));f.parent.mkdir(parents=True,exist_ok=True)
            fd=os.open(f,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            try:
                os.ftruncate(fd,FULL)
                for i,j,body in parts:
                    b=body.tobytes()
                    if len(b)!=(j-i)*PLANE:raise ValueError('literal selected plane length mismatch')
                    if hashlib.sha256(b).hexdigest()!=authenticated[(k,i,j)]:raise ValueError('literal selected plane payload changed')
                    if os.pwrite(fd,b,i*PLANE)!=len(b):raise IOError('short actual plane write')
                    payload_bytes+=len(b)
                os.fsync(fd)
            finally:os.close(fd)
            f.chmod(0o400)
            allocated+=f.stat().st_blocks*512;logical+=f.stat().st_size
        setup=time.perf_counter()-begin
        if payload_bytes!=sum(len(v)*PLANE for v in expected_planes.values()):raise ValueError('complete actual plane payload count mismatch')
        def check_temporary_selected_bytes():
            for k,parts in base.parts.items():
                f=d.joinpath(*map(str,k));fd=os.open(f,os.O_RDONLY)
                try:
                    for i,j,_ in parts:
                        b=os.pread(fd,(j-i)*PLANE,i*PLANE)
                        if len(b)!=(j-i)*PLANE or hashlib.sha256(b).hexdigest()!=authenticated[(k,i,j)]:raise ValueError('temporary selected bytes changed')
                finally:os.close(fd)
        check_temporary_selected_bytes()
        begin=time.perf_counter();reader=open_zarr(str(d),threads=1)
        try:
            if tuple(reader.shape)!=tuple(shape):raise ValueError('upstream local shape mismatch')
            for i,raw in enumerate(batch_factory()):
                raw=np.asarray(raw)
                if raw.dtype.kind!='f' or raw.dtype.itemsize not in (4,8):raise ValueError('expected actual caller float32/64 coordinates')
                q=np.array(raw,dtype='<f8',order='C',copy=True);q.flags.writeable=False;e=expected_batches[i]
                if tuple(q.shape)!=tuple(e['shape']) or hashlib.sha256(q.tobytes()).hexdigest()!=e['sha']:raise ValueError('fixed coordinate batch changed at render')
                p=exact_planes(q,shape)
                if any(k not in expected_planes or not v<=expected_planes[k]for k,v in p.items()):raise ValueError('missing actual donor in fixed coordinates')
                merge(used,p)
                # All eight integer donor positions actually exist in verified literal plane union.
                f=np.floor(q).astype(np.int64)
                values=reader.read_points(f[...,None,:]+CORNERS)
                if values.shape!=q.shape[:-1]+(8,) or values.dtype!=np.uint8:raise ValueError('invalid native donor read')
                mask=np.all(values>0,axis=-1)
                # Native binding requires writable input; never expose immutable audited q.
                native_q=q.copy()
                native=reader.sample(native_q,order=1,dtype=np.float64)
                if not np.array_equal(native_q,q):raise ValueError('native coordinate input mutated')
                if native.shape!=q.shape[:-1] or native.dtype!=np.dtype('float64'):raise ValueError('native result shape and float64 dtype mismatch')
                v=native.astype('<f4')
                if not np.isfinite(v).all() or np.any(v<0) or np.any(v>255):raise ValueError('invalid native interpolation')
                if stage is not None:
                    raw_output[raw_count:raw_count+v.size]=v.ravel();mask_output[raw_count:raw_count+v.size]=mask.ravel()
                rawh.update(v.tobytes());maskh.update(mask.tobytes());raw_count+=v.size;mask_count+=int(mask.sum())
            if used!=expected_planes or raw_count!=total:raise ValueError('incomplete fixed actual donor set')
            elapsed=time.perf_counter()-begin
        finally:reader.close()
        check_temporary_selected_bytes()
        if not all(digest(p)==h for _,_,_,p,h in records):raise ValueError('source carrier mutated')
        if stage is not None:
            raw_output.flush();mask_output.flush();del raw_output,mask_output
            for name in ('raw_f32.npy','all8_positive_bool.npy'):
                with (stage/name).open('rb') as f:os.fsync(f.fileno())
            rv=np.load(stage/'raw_f32.npy',mmap_mode='r');mv=np.load(stage/'all8_positive_bool.npy',mmap_mode='r')
            def arr_digest(a):
                h=hashlib.sha256()
                for i in range(0,len(a),65536):h.update(a[i:i+65536].tobytes())
                return h.hexdigest()
            if rv.dtype!=np.dtype('<f4') or mv.dtype!=np.dtype(bool) or rv.shape!=(total,) or mv.shape!=(total,) or arr_digest(rv)!=rawh.hexdigest() or arr_digest(mv)!=maskh.hexdigest():raise ValueError('verified output readback mismatch')
            del rv,mv
            offsets=[];offset=0
            for e in expected_batches:
                offsets.append({'flat_start':offset,'flat_stop':offset+e['n'],'stored_coordinate_shape':list(e['shape']),'raw_shape':list(e['shape'][:-1]),'coordinate_f64_sha256':e['sha']});offset+=e['n']
            completion={'samples':total,'batches':offsets,'raw_f32_sha256':rawh.hexdigest(),'all8_positive_bool_sha256':maskh.hexdigest(),'raw_npy_sha256':digest(stage/'raw_f32.npy'),'mask_npy_sha256':digest(stage/'all8_positive_bool.npy'),'all8_exact_plane_union_and_batch_hashes_verified':True,'output_is_fixed_coordinates_only':True,'upstream_float64_then_float32':True}
            with (stage/'COMPLETE.json').open('x') as f:json.dump(completion,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
            if out_dir.exists() or out_dir.is_symlink():raise ValueError('output destination appeared while rendering')
            # Rename only after exact source, sample, and output verification.
            os.rename(stage,out_dir)
    return {'samples':raw_count,'actual_positive_count':mask_count,'raw_f32_sha256':rawh.hexdigest(),'all8_positive_bool_sha256':maskh.hexdigest(),'actual_payload_bytes_written':payload_bytes,'temporary_sparse_logical_full_shape_bytes_NOT_ACTUAL_ORIGINAL':logical,'temporary_sparse_allocated_bytes':allocated,'temporary_setup_seconds':setup,'native_complete_fixed_sampling_and_actual_mask_seconds':elapsed,'all8_exact_plane_union_and_batch_hashes_verified':True,'temporary_nonaddressed_holes_not_genuine_source':True,'temporary_store_removed':True,'upstream_float64_then_float32':True}
