"""Offline strict historical scale-1 TIFXYZ sampling and exact original L0 partial-Z planning.

Historical equations independently demonstrated on known PHerc0211 in
ACTUAL-P0211-EXACT-HISTORICAL-RENDER-ABI-PUBLISHED-REAL-LITERAL-PARITY-TERMINAL-NO_MODEL.json.
Only for same verified native coordinate/pitch, historical author convention, scale=1 display.
No network, no missing->zero, no automatic source election, no model/read claim.
"""
from pathlib import Path
from itertools import product
import hashlib
import numpy as np

CORNERS=np.array(list(product((0,1),repeat=3)),dtype=np.int32)
CHUNK=128; PLANE_BYTES=CHUNK**2; FULL_BYTES=CHUNK**3

def historical_camera(xyz, scale, y, x, height, width):
    """Author XYZ float32 grid, square scale, output YX true native raw center + unit normal ZYX."""
    xyz=np.asarray(xyz,dtype=np.float32);scale=np.float32(scale)
    if xyz.ndim!=3 or xyz.shape[-1]!=3 or min(xyz.shape[:2])<5 or not np.isfinite(scale)or scale<=0:raise ValueError('invalid author geometry')
    if min(y,x)<0 or min(height,width)<1:raise ValueError('invalid display crop')
    yy,xx=np.indices((height,width),dtype='f4');row=(yy+y+np.float32(.5))/np.float32(1.0/scale);col=(xx+x+np.float32(.5))/np.float32(1.0/scale)
    i,j=row.astype(int),col.astype(int);a,b=np.rint(row).astype(int),np.rint(col).astype(int)
    if i.min()<0 or j.min()<0 or i.max()+1>=xyz.shape[0]or j.max()+1>=xyz.shape[1]or a.min()<1 or b.min()<1 or a.max()+1>=xyz.shape[0]or b.max()+1>=xyz.shape[1]:raise ValueError('display/normal knot bounds')
    u,v=(row-i).astype('f4')[...,None],(col-j).astype('f4')[...,None]
    p,q,r,s=xyz[i,j],xyz[i,j+1],xyz[i+1,j],xyz[i+1,j+1];l,rr,up,down=xyz[a,b-1],xyz[a,b+1],xyz[a-1,b],xyz[a+1,b]
    if any((z<0).any()or not np.isfinite(z).all()for z in(p,q,r,s,l,rr,up,down)):raise ValueError('invalid author grid knot/mask; no fill')
    pts=((1-v)*p+v*q)*(1-u)+((1-v)*r+v*s)*u;norm=np.cross(rr-l,down-up);mag=np.linalg.norm(norm,axis=-1,keepdims=True)
    if not (mag>1e-6).all():raise ValueError('degenerate normals')
    return pts[...,::-1],(norm/mag)[...,::-1]

def true_depth_coordinates(p,n,depth=28,flip=True):
    p=np.asarray(p,dtype='f4');n=np.asarray(n,dtype='f4')
    if p.shape!=n.shape or p.ndim!=3 or p.shape[-1]!=3 or not (np.isfinite(p).all()and np.isfinite(n).all())or not 1<=depth<=128:raise ValueError('invalid camera/depth')
    offset=(np.arange(depth,dtype='f4')-np.float32((depth-1)/2))*np.float32(-1 if flip else 1)
    return p[None]+offset[:,None,None,None]*n[None]

def _shape(shape):
    shape=np.asarray(shape,dtype=np.int64)
    if shape.shape!=(3,)or np.any(shape<=0):raise ValueError('invalid native shape ZYX')
    return shape,(shape+127)//128

def _encode(key,grid):return (key[...,0]*grid[1]+key[...,1])*grid[2]+key[...,2]
def _decode(k,grid):return (int(k//(grid[1]*grid[2])),int(k//grid[2]%grid[1]),int(k%grid[2]))

def required_planes(p,n,shape,depth=28,flip=True):
    """Exact all-eight trilinear donor-plane keys; conservative includes zero-weight corners."""
    shape,grid=_shape(shape); q=true_depth_coordinates(p,n,depth,flip);f=np.floor(q).astype(np.int32)
    if np.any(f<0)or np.any(f+1>=shape):raise ValueError('native donor outside logical shape')
    codes=[]
    for e in CORNERS:
        a=f+e;k=a//CHUNK;g=_encode(k.astype(np.int64),grid)*CHUNK+a[...,0]%CHUNK;codes.append(np.unique(g))
    out={}
    for c in np.unique(np.concatenate(codes)):
        k=_decode(c//CHUNK,grid);out.setdefault(k,set()).add(int(c%CHUNK))
    return out

def merge_required(banks):
    out={}
    for bank in banks:
        for k,z in bank.items():out.setdefault(tuple(k),set()).update(z)
    return out

def range_plan(bank):
    out=[]
    for k,z in sorted(bank.items()):
        a=sorted(set(z));start=last=a[0]
        if a[0]<0 or a[-1]>=CHUNK:raise ValueError('invalid plane')
        for v in a[1:]+[CHUNK+1]:
            if v!=last+1:
                lo=start*PLANE_BYTES;hi=(last+1)*PLANE_BYTES-1;out.append({'key':list(k),'local_Z_inclusive':[start,last],'range_inclusive':[lo,hi],'bytes':hi-lo+1});start=v
            last=v
    return out

def plan_whole(xyz,scale,y,x,height,width,shape,depth=28,flip=True,tile=64):
    if not 1<=tile<=128:raise ValueError('invalid tile size')
    bank={}
    for dy in range(0,height,tile):
        for dx in range(0,width,tile):
            p,n=historical_camera(xyz,scale,y+dy,x+dx,min(tile,height-dy),min(tile,width-dx));q=required_planes(p,n,shape,depth,flip)
            for k,v in q.items():bank.setdefault(k,set()).update(v)
    r=range_plan(bank);return {'crop_yxhw':[y,x,height,width],'depth':depth,'flip':flip,'exact_all_eight_l0_key_count':len(bank),'exact_partial_range_count':len(r),'exact_partial_bytes':sum(x['bytes']for x in r),'ranges':r}

class ExactLocalOriginalPlanes:
    """Local-only full or contiguous Z-plane original bodies. Every byte file SHA checked.
    Caller must independently authorize exact scope, roles and receipts. No wire path.
    Each record: key=[z,y,x], range_inclusive=[byte0,byte1], path, sha256,
    url exactly canonical native L0 prefix + key, etag. No implicit reuse.
    """
    def __init__(self,records,shape,uri_prefix):
        self.shape,self.grid=_shape(shape);self.parts={};self.uri_prefix=uri_prefix
        if not uri_prefix.endswith('/0/'):raise ValueError('must bind exact canonical L0 URI prefix')
        for r in records:
            k=tuple(map(int,r['key']));lo,hi=map(int,r['range_inclusive']);s='/'.join(map(str,k));p=Path(r['path'])
            if len(k)!=3 or any(v<0 or v>=lim for v,lim in zip(k,self.grid))or r.get('url')!=uri_prefix+s or not r.get('etag'):raise ValueError('source identity mismatch')
            if lo<0 or hi<lo or hi>=FULL_BYTES or lo%PLANE_BYTES or (hi+1)%PLANE_BYTES:raise ValueError('not full serialized Z planes')
            if p.stat().st_size!=hi-lo+1:raise ValueError('source carrier byte length mismatch')
            with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
            if h!=r['sha256']:raise ValueError('source literal SHA mismatch')
            a,b=lo//PLANE_BYTES,(hi+1)//PLANE_BYTES
            if any(max(a,x)<min(b,y)for x,y,_ in self.parts.get(k,[])):raise ValueError('duplicate/overlapping source intervals not accepted')
            m=np.memmap(p,mode='r',dtype='u1',shape=(b-a,CHUNK,CHUNK));self.parts.setdefault(k,[]).append((a,b,m))
    def take(self,a):
        a=np.asarray(a,dtype=np.int64)
        if a.ndim<1 or a.shape[-1]!=3 or np.any(a<0)or np.any(a>=self.shape):raise ValueError('out-of-bounds native donor')
        shape=a.shape[:-1];f=a.reshape(-1,3);keys=_encode(f//CHUNK,self.grid);local=f%CHUNK;v=np.empty(len(f),dtype='u1');seen=np.zeros(len(f),bool)
        for c in np.unique(keys):
            k=_decode(c,self.grid);idx=np.flatnonzero(keys==c);l=local[idx]
            for za,zb,body in self.parts.get(k,[]):
                ok=(l[:,0]>=za)&(l[:,0]<zb);ii=idx[ok];ll=l[ok];v[ii]=body[ll[:,0]-za,ll[:,1],ll[:,2]];seen[ii]=True
        if not seen.all():raise ValueError(f'{np.count_nonzero(~seen)} unknown original donor addresses; no output')
        return v.reshape(shape)

def render_exact_local(p,n,source,depth=28,flip=True):
    """True float32 coordinates; independent all8 raw trilinear float64 accumulator -> f32 -> truncate uint8."""
    q=true_depth_coordinates(p,n,depth,flip);f=np.floor(q).astype(np.int32);frac=q.astype('f8')-f;v=np.zeros(q.shape[:-1],dtype='f8')
    for e in CORNERS:
        w=np.prod(np.where(e,frac,1-frac),axis=-1);v+=w*source.take(f+e)
    if not np.isfinite(v).all()or np.any(v<0)or np.any(v>255.000001):raise ValueError('invalid physical interpolation')
    return v.astype('f4').astype('u1')
