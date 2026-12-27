"""Strict opt-in adapter for the existing verified local exact-plane sampler.
Explicit measured NaN/known/positive output; no network, filling or source authority."""
from math import prod
import numpy as np
from sparse_plane_sampler import LocalPlanes, geometry, encode, decode, CORNERS, sample

_INTEGER = (int, np.integer)
def strict_shape(v):
    if not isinstance(v, (list, tuple, np.ndarray)):
        raise ValueError('explicit three-element integer shape required')
    if isinstance(v, np.ndarray) and (v.shape != (3,) or v.dtype.kind not in 'iu'):
        raise ValueError('literal integer shape ndarray required')
    if len(v) != 3 or any(isinstance(x, (bool, np.bool_)) or not isinstance(x, _INTEGER) for x in v):
        raise ValueError('literal integer dimensions required')
    s=tuple(int(x) for x in v)
    if any(x<2 for x in s) or prod(s)>np.iinfo(np.int64).max:
        raise ValueError('unsupported logical donor namespace')
    if prod((x+127)//128 for x in s)*128 > np.iinfo(np.int64).max:
        raise ValueError('unsupported serialized plane namespace')
    return s

class StrictMeasuredPlanes(LocalPlanes):
    def __init__(self,records,shape):
        s=strict_shape(shape)
        super().__init__(records,s)
    def take(self,a):
        if not isinstance(a,np.ndarray) or a.ndim<1 or a.shape[-1]!=3 or a.dtype.kind not in 'iu':
            raise ValueError('literal integer donor coordinates required')
        if a.size==0 or np.any(a<0) or np.any(a>=self.shape):
            raise ValueError('logical donor out of bounds')
        return super().take(a)

def sample_measured_chart(q, source):
    if type(source) is not StrictMeasuredPlanes:
        raise ValueError('strict validated source required')
    if not isinstance(q,np.ndarray) or q.ndim<1 or q.shape[-1]!=3 or q.dtype.kind not in 'iuf' or q.size==0:
        raise ValueError('explicit real numeric coordinate ndarray required')
    # Float conversion is only applied to already real numeric ndarray.
    if not np.isfinite(q).all() or np.any(q<0) or np.any(q>=source.shape-1):
        raise ValueError('all donors must lie inside finite logical shape')
    lo,_=geometry(q,source.shape);f=lo.reshape(-1,3)
    known=np.ones(len(f),bool)
    for e in CORNERS:
        a=f+e;codes=encode(a//128,source.grid);plane=a[:,0]%128;hit=np.zeros(len(f),bool)
        for c in np.unique(codes):
            k=decode(c,source.grid);idx=np.flatnonzero(codes==c)
            for x,y,_ in source.parts.get(k,[]):
                hit[idx] |= (plane[idx]>=x)&(plane[idx]<y)
        known &= hit
    sh=lo.shape[:-1];result=np.full(len(f),np.nan,np.float32);positive=np.zeros(len(f),bool)
    if known.any():
        qflat=np.asarray(q,np.float64).reshape(-1,3);v,p=sample(qflat[known],source)
        result[known]=v;positive[known]=p
    if not np.isfinite(result[known]).all() or not np.isnan(result[~known]).all():
        raise ValueError('inconsistent measured chart')
    return result.reshape(sh),known.reshape(sh),positive.reshape(sh)
