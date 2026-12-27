"""Optional compact exact plane lookup on a byte budget; no network or missing-data fill.
Wraps previously SHA-validated LocalPlanes; only actual stored u8 values.
"""
import numpy as np
from sparse_plane_sampler import PLANE, encode

class CompactPlanes:
    def __init__(self, source, max_data_bytes=128*1024**2):
        if type(max_data_bytes) is not int or max_data_bytes<=0:raise ValueError('positive exact integer compact raw byte budget required')
        self.shape=source.shape.copy();self.grid=source.grid.copy()
        descriptors=[]
        for key,parts in source.parts.items():
            c=int(encode(np.asarray(key),self.grid))
            for lo,hi,p in parts:
                descriptors.append((c*128+lo,c*128+hi,p))
        descriptors.sort(key=lambda x:x[0])
        n=sum(hi-lo for lo,hi,_ in descriptors)
        if n<=0 or n*PLANE>max_data_bytes:
            raise ValueError('compact actual plane payload exceeds specified RAM budget')
        self.ids=np.empty(n,np.int64);self.planes=np.empty((n,PLANE),np.uint8)
        start=0
        for lo,hi,p in descriptors:
            count=hi-lo
            self.ids[start:start+count]=np.arange(lo,hi,dtype=np.int64)
            self.planes[start:start+count]=np.asarray(p).reshape(count,PLANE)
            start+=count
        if not np.all(np.diff(self.ids)>0):raise ValueError('duplicate/non-monotone actual plane codes')
        self.ids.flags.writeable=False;self.planes.flags.writeable=False
    def take(self,a):
        a=np.asarray(a)
        if a.dtype.kind not in 'iu' or a.ndim<1 or a.shape[-1]!=3 or np.any(a<0) or np.any(a>=self.shape):raise ValueError('logical donor out of bounds')
        sh=a.shape[:-1];f=a.astype(np.int64,copy=False).reshape(-1,3)
        ids=encode(f//128,self.grid)*128+f[:,0]%128
        k=np.searchsorted(self.ids,ids)
        if np.any(k>=len(self.ids)) or not np.array_equal(self.ids[k],ids):raise ValueError('missing actual donor; no fill or result')
        values=self.planes[k,(f[:,1]%128)*128+f[:,2]%128]
        return values.reshape(sh)
