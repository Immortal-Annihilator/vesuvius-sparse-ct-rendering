"""Pure local coordinates-to-VCD3D shard index entries, no network/codec/authorization.
Caller supplies exact verified layout (see Zarr v3 sharding-indexed specification).
All eight trilinear donor inner chunks required even where weight is zero.
No coordinate coframe inference. Omitted entries remain unknown, not zero fill.
"""
from itertools import product
import numpy as np
CORNERS=np.array(list(product((0,1),repeat=3)),dtype=np.int64)
def coordinate_inner_keys(batches,layout):
    shape=np.array(layout['array_shape'],dtype=np.int64);outer=np.array(layout['outer_grid_shape'],dtype=np.int64);inner=np.array(layout['inner_cube_shape'],dtype=np.int64)
    if shape.shape!=(3,) or np.any(shape<2) or outer.shape!=(3,) or not np.array_equal(inner,[64]*3) or np.any(outer%inner) or np.any(outer<inner):raise ValueError('unsupported actual layout')
    grid=outer//inner;required=set();points=0
    for a in batches:
        q=np.array(a,dtype=np.float64)
        if q.ndim<2 or q.shape[-1]!=3 or q.size==0 or not np.isfinite(q).all() or np.any(q<0) or np.any(q>=shape-1):raise ValueError('complete all-eight stored coordinate bounds required')
        f=np.floor(q).astype(np.int64);points+=q.size//3
        for d in CORNERS:required.update(tuple(map(int,k)) for k in np.unique((f+d).reshape(-1,3)//inner,axis=0))
    if not required:raise ValueError('empty exact coordinate plan')
    result={}
    for key in sorted(required):
        k=np.array(key,dtype=np.int64);shard=tuple(map(int,k//grid));index=tuple(map(int,k%grid));result.setdefault(shard,[]).append({'global_inner_zyx':list(key),'index_zyx':list(index)})
    return {'stored_points':points,'actual_all8_corner_visits':8*points,'global_inner_count':len(required),'outer_shard_count':len(result),'shards':[{'outer_zyx':list(k),'inner':v} for k,v in sorted(result.items())]}
