"""Local-only sparse exact-plane plan and trilinear sampling for raw Zarr v2 u8.
Coordinates are caller-certified stored ZYX, not native or world by inference.
No network, no fill, no access authorization or transport receipt claims.
"""
from pathlib import Path
from itertools import product
import hashlib, re
import numpy as np
CORNERS=np.array(list(product((0,1),repeat=3)),dtype=np.int64)
CHUNK=128; PLANE=128*128; FULL=128**3

def descriptor_shape(d):
    if (d.get('zarr_format')!=2 or d.get('chunks')!=[128]*3 or d.get('dtype')!='|u1' or d.get('order')!='C' or d.get('compressor') is not None or d.get('filters') not in (None,[]) or d.get('dimension_separator')!='/' or d.get('fill_value') not in (0,None)):
        raise ValueError('unsupported descriptor; requires uncompressed C-order Zarr v2 uint8 128 cubed')
    s=d.get('shape')
    if type(s) is not list or len(s)!=3 or any(type(x) is not int or x<=0 for x in s): raise ValueError('shape must be three positive integers')
    return np.array(s,dtype=np.int64)

def geometry(q,shape):
    q=np.asarray(q,dtype=np.float64)
    if q.ndim<1 or q.shape[-1]!=3 or q.size==0 or not np.isfinite(q).all():raise ValueError('finite nonempty stored coordinates required')
    if np.any(q<0) or np.any(q>=shape-1):raise ValueError('all eight donors must lie inside logical shape')
    f=np.floor(q).astype(np.int64)
    return f,q-f

def encode(a,grid):return (a[...,0]*grid[1]+a[...,1])*grid[2]+a[...,2]
def decode(c,grid):return (int(c//(grid[1]*grid[2])),int(c//grid[2]%grid[1]),int(c%grid[2]))

def exact_planes(q,shape):
    f,_=geometry(q,shape);grid=(shape+127)//128;codes=[]
    for e in CORNERS:
        a=f+e;codes.append(np.unique(encode(a//128,grid)*128+a[...,0]%128))
    out={}
    for c in np.unique(np.concatenate(codes)):
        out.setdefault(decode(c//128,grid),set()).add(int(c%128))
    return out

def merge(bank,part):
    for k,v in part.items():bank.setdefault(k,set()).update(v)

def intervals(bank):
    out=[]
    for k,zs in sorted(bank.items()):
        x=sorted(set(zs))
        if not x or x[0]<0 or x[-1]>=128:raise ValueError('invalid serialized plane')
        a=b=x[0]
        for p in x[1:]+[129]:
            if p==b+1:b=p;continue
            out.append((k,a,b+1));a=b=p
    return out

class LocalPlanes:
    """Records represent caller authenticated raw bytes or explicit local derivation.
    Caller independently validates origin/immutable locator, access and exact hashes.
    Record: key tuple, nonoverlapping local z half-open, path, sha256.
    """
    def __init__(self,records,shape):
        self.shape=np.array(shape,dtype=np.int64);self.grid=(self.shape+127)//128;self.parts={}
        for k,a,b,p,sha in records:
            k=tuple(k);p=Path(p)
            if len(k)!=3 or any(type(i) is not int or i<0 or i>=g for i,g in zip(k,self.grid)) or type(a)is not int or type(b)is not int or not(0<=a<b<=128) or not re.fullmatch('[0-9a-f]{64}',sha):raise ValueError('bad key, plane interval or payload hash')
            if p.is_symlink() or not p.is_file() or p.stat().st_size!=(b-a)*PLANE:raise ValueError('invalid literal carrier')
            with p.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
            if actual!=sha:raise ValueError('carrier SHA mismatch')
            if any(max(a,l)<min(b,r) for l,r,_ in self.parts.get(k,[])):raise ValueError('overlapping literal carriers')
            self.parts.setdefault(k,[]).append((a,b,np.memmap(p,mode='r',dtype=np.uint8,shape=(b-a,128,128))))
    def take(self,a):
        a=np.asarray(a,dtype=np.int64)
        if a.shape[-1]!=3 or np.any(a<0) or np.any(a>=self.shape):raise ValueError('logical donor out of bounds')
        sh=a.shape[:-1];f=a.reshape(-1,3);keys=encode(f//128,self.grid);loc=f%128;out=np.empty(len(f),np.uint8);seen=np.zeros(len(f),bool)
        for c in np.unique(keys):
            k=decode(c,self.grid);idx=np.flatnonzero(keys==c);l=loc[idx]
            for i,j,body in self.parts.get(k,[]):
                ok=(l[:,0]>=i)&(l[:,0]<j);ii=idx[ok];ll=l[ok];out[ii]=body[ll[:,0]-i,ll[:,1],ll[:,2]];seen[ii]=True
        if not seen.all():raise ValueError('missing actual donor; no fill or result')
        return out.reshape(sh)

def sample(q,source):
    f,t=geometry(q,source.shape);out=np.zeros(f.shape[:-1],dtype=np.float64);positive=np.ones(out.shape,bool)
    for e in CORNERS:
        v=source.take(f+e);positive&=v>0;out+=np.prod(np.where(e,t,1-t),axis=-1)*v
    if not np.isfinite(out).all() or np.any(out<0) or np.any(out>255.000001):raise ValueError('invalid interpolation')
    return out.astype(np.float32),positive
