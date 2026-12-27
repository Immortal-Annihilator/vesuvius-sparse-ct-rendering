"""Strict stored-coordinate/all-eight contract around local verified VCD3D helper.
No external source/authentication/coframe authority. Actual decoded sources must
already be independently authenticated by caller. Unknown never becomes zero.
"""
from pathlib import Path
import hashlib, math
import numpy as np
import vcd3d_coordinate_index_plan as core
CORNERS=core.CORNERS

def _int3(x,minimum=1):
    if not isinstance(x,(tuple,list)) or len(x)!=3 or any(type(t)is not int or t<minimum or t>2**31-1 for t in x):raise ValueError('exact integer extent required')
    return tuple(x)

def check_layout(l):
    if type(l)is not dict or set(l)!={'exact_descriptor_sha256','array_shape','outer_grid_shape','inner_cube_shape','index_grid_shape','index_bytes'}:raise ValueError('exact parsed layout required')
    h=l['exact_descriptor_sha256']
    if type(h)is not str or len(h)!=64 or any(c not in '0123456789abcdef'for c in h):raise ValueError('descriptor identity')
    shape=_int3(l['array_shape'],2);outer=_int3(l['outer_grid_shape'],64);inner=_int3(l['inner_cube_shape'],64);g=_int3(l['index_grid_shape'])
    if inner!=(64,)*3 or any(n>1024 or n%64 for n in outer) or g!=tuple(n//64 for n in outer) or type(l['index_bytes'])is not int or l['index_bytes']!=math.prod(g)*16+4:raise ValueError('actual sharding layout contradiction')
    return np.array(shape,dtype=np.int64)

def validated_stored(q,shape):
    a=np.asarray(q)
    if a.ndim<2 or a.shape[-1]!=3 or a.size==0 or a.dtype.kind not in 'iuf' or a.dtype.itemsize>8 or a.dtype.kind=='f' and a.dtype.itemsize not in (4,8):raise ValueError('numeric finite stored-coordinate batches, nonboolean')
    a=np.array(a,dtype=np.float64,copy=True)
    if not np.isfinite(a).all() or np.any(a<0) or np.any(a>=shape-1):raise ValueError('all eight donors inside actual logical shape required')
    return a

def strict_inner_plan(batches,actual_layout):
    sh=check_layout(actual_layout)
    return core.coordinate_inner_keys((validated_stored(a,sh)for a in batches),actual_layout)

def strict_sample_all8(volume,q):
    """Returns sampled float64 and true all-eight-positive flag; raises on any missing donor."""
    sh=np.array(_int3(volume.shape,2),dtype=np.int64);a=validated_stored(q,sh);f=np.floor(a).astype(np.int64);positive=np.ones(a.shape[:-1],dtype=bool)
    for d in CORNERS:
        v,known=volume.measured_integer(f+d)
        if not known.all() or not np.isfinite(v).all():raise ValueError('missing actual donor (including zero-weight); no fill')
        positive&=v>0
    v,known=volume.measured_trilinear_stored(a)
    if not known.all() or not np.isfinite(v).all():raise ValueError('unverified trilinear sample')
    return v,positive
