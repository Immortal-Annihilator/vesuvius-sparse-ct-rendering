"""Private fixed-coordinate offline exact compressed-shard render.
Caller authenticates actual source receipts/coframe. Original index tails and
selected compressed bytes only. Sparse holes are NOT data; temp never returned.
No network, no arbitrary reader, no model. Output f64 and actual all8 flags.
"""
from pathlib import Path
import hashlib,json,itertools,tempfile,os,time
import numpy as np
from vc_reader.reader import open_zarr
from verified_vcd3d_resume.index_layout import parse_actual_tail

CORNERS=tuple(itertools.product((0,1),repeat=3))
H=lambda b:hashlib.sha256(b).hexdigest()

def _int3(x,minval=0):
    if not isinstance(x,(tuple,list)) or len(x)!=3 or any(type(i)is not int or i<minval or i>2**31-1 for i in x):raise ValueError('literal three integer extents/indices required')
    return tuple(x)

def _bytes(v,h):
    if type(v)is not bytes or H(v)!=h:raise ValueError('authenticated exact original range bytes mismatch')
    return v

def _strict_layout(descriptor_bytes,descriptor_sha,layout):
    _bytes(descriptor_bytes,descriptor_sha);d=json.loads(descriptor_bytes)
    required={'exact_descriptor_sha256','array_shape','outer_grid_shape','inner_cube_shape','index_grid_shape','index_bytes'}
    if set(layout)!=required or layout['exact_descriptor_sha256']!=descriptor_sha:raise ValueError('layout identity mismatch')
    shape=_int3(layout['array_shape'],2);outer=_int3(layout['outer_grid_shape'],64);inner=_int3(layout['inner_cube_shape'],64);g=_int3(layout['index_grid_shape'],1)
    idx=layout['index_bytes'];
    if inner!=(64,)*3 or any(n>1024 or n%64 for n in outer) or g!=tuple(n//64 for n in outer) or type(idx)is not int or idx!=int(np.prod(g))*16+4:raise ValueError('sharding geometry mismatch')
    bytes_codec={'configuration':{'endian':'little'},'name':'bytes'};inner_codecs=[bytes_codec,{'configuration':{'predictor':'fast','quant':1},'name':'vc-delta3d'}]
    if d.get('zarr_format')!=3 or d.get('node_type')!='array' or d.get('data_type')!='uint8' or type(d.get('fill_value'))is not int or d['fill_value']!=0 or tuple(d.get('shape',[]))!=shape or d.get('storage_transformers',[])!=[] or d.get('chunk_grid')!={'name':'regular','configuration':{'chunk_shape':list(outer)}} or d.get('chunk_key_encoding')!={'name':'default','configuration':{'separator':'/'}}:raise ValueError('unsupported exact primary descriptor')
    codecs=d.get('codecs');expected=[{'name':'sharding_indexed','configuration':{'chunk_shape':[64]*3,'index_location':'end','index_codecs':[bytes_codec,{'name':'crc32c'}],'codecs':inner_codecs}}]
    if codecs!=expected:raise ValueError('unsupported exact VCD3D codecs')
    return shape,outer,g,idx

def _coords(batches,expected_batches,shape):
    if len(batches)!=len(expected_batches) or not batches or len(batches)>10000:raise ValueError('exact batch inventory required')
    queries=[];inner=set();n=0;sh=np.array(shape)
    for a,e in zip(batches,expected_batches):
        a=np.asarray(a)
        if a.dtype.kind not in 'iuf' or a.dtype.itemsize>8 or a.dtype.kind=='f' and a.dtype.itemsize not in (4,8) or a.ndim<2 or a.shape[-1]!=3 or a.size==0:raise ValueError('finite numeric stored ZYX point batch required')
        if set(e)!={'shape','sha','n'} or list(a.shape)!=list(e['shape']) or type(e['n'])is not int or e['n']!=a.size//3:raise ValueError('fixed point batch inventory mismatch')
        q=np.array(a,dtype='<f8',order='C',copy=True);q.flags.writeable=False
        if H(q.tobytes())!=e['sha'] or not np.isfinite(q).all() or np.any(q<0) or np.any(q>=sh-1):raise ValueError('fixed logical all-eight point geometry mismatch')
        f=np.floor(q).astype(np.int64)
        for d in CORNERS: inner.update(map(tuple,np.unique(((f+np.array(d))//64).reshape(-1,3),axis=0).tolist()))
        queries.append(q);n+=q.size//3
        if n>1000000:raise ValueError('small private fixed-output guard cap exceeded')
    return queries,inner,n

def render_vcd3d_guarded(*,descriptor_bytes,descriptor_sha,layout,batches,expected_batches,authenticated_shards,tmp_parent):
    # Snapshot all actual verified immutable source record fields. Caller external receipt verification mandatory.
    layout=json.loads(json.dumps(layout));layout={k:tuple(v) if isinstance(v,list) else v for k,v in layout.items()};shape,outer,g,idx=_strict_layout(descriptor_bytes,descriptor_sha,layout)
    queries,required,count=_coords(tuple(batches),tuple(expected_batches),shape)
    shards=[];supplied=set();seen_outer=set();payload=0
    for s in authenticated_shards:
        k=_int3(s['outer_zyx']);size=s['logical_shard_bytes'];tail=_bytes(s['index_tail_bytes'],s['index_tail_sha256'])
        if type(size)is not int or not idx<size<=1<<31 or len(tail)!=idx or k in seen_outer:raise ValueError('invalid exact shard identity')
        seen_outer.add(k);want=[]
        for glob in sorted(required):
            if tuple(v//r for v,r in zip(glob,g))==k:want.append({'global_inner_zyx':list(glob),'index_zyx':[v%r for v,r in zip(glob,g)]})
        if not want: raise ValueError('extra shard outside exact fixed donor set')
        entries,groups,crc=parse_actual_tail(tail,size,layout,want)
        if s['index_crc32c']!=crc:raise ValueError('index CRC actual contradiction')
        group_map={tuple(r['range_inclusive']):r for r in s['groups']}
        if len(group_map)!=len(s['groups']) or set(group_map)!={tuple(r['range'])for r in groups}:raise ValueError('missing or extra authenticated group range')
        intervals=[]
        for gr in groups:
            a,b=gr['range'];r=group_map[(a,b)];raw=_bytes(r['body_bytes'],r['body_sha256'])
            if len(raw)!=b-a+1 or not 0<=a<=b<size-idx:raise ValueError('actual compressed group length or offset contradiction')
            for e in gr['parts']:
                c0,c1=e['range'];data=raw[c0-a:c1-a+1];key=tuple(e['global_inner_zyx'])
                if key in supplied or data[:4]!=b'NCF1' or len(data)!=e['bytes']:raise ValueError('actual selected inner payload contradiction')
                if H(data)!=s['expected_inner_compressed_sha256'][key]:raise ValueError('exact historical selected inner compressed identity changed')
                supplied.add(key)
            intervals.append((a,raw,H(raw)))
        if set(s['expected_inner_compressed_sha256'])!={tuple(v['global_inner_zyx'])for v in want}:raise ValueError('extra or missing selected inner SHA')
        intervals.append((size-idx,tail,H(tail)));payload+=sum(len(v)for _,v,_ in intervals);shards.append((k,size,tuple(intervals)))
    if supplied!=required or payload>64*1024**2:raise ValueError('compressed literal source union mismatch/cap')
    total_logical=sum(s for _,s,_ in shards);disk_alloc=0;raws=[];positives=[];donor_values=[];used=set();begin=time.perf_counter()
    with tempfile.TemporaryDirectory(prefix='fixed-vcd3d-private-not-original-shards-',dir=tmp_parent) as tmp:
        root=Path(tmp);dp=root/'zarr.json';dp.write_bytes(descriptor_bytes);os.chmod(dp,0o400)
        def path(k):return root.joinpath('c',*map(str,k))
        for k,size,intervals in shards:
            p=path(k);p.parent.mkdir(parents=True,exist_ok=True);fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            try:
                os.ftruncate(fd,size)
                for off,raw,h in intervals:
                    if H(raw)!=h or os.pwrite(fd,raw,off)!=len(raw):raise ValueError('short or changed actual compressed range write')
                os.fsync(fd)
            finally:os.close(fd)
            os.chmod(p,0o400);disk_alloc+=p.stat().st_blocks*512
        def check_bytes():
            if H(dp.read_bytes())!=descriptor_sha:raise ValueError('temporary descriptor changed')
            for k,size,intervals in shards:
                p=path(k)
                if p.stat().st_size!=size:raise ValueError('temporary logical shard size changed')
                fd=os.open(p,os.O_RDONLY)
                try:
                    for off,v,h in intervals:
                        got=os.pread(fd,len(v),off)
                        if len(got)!=len(v) or H(got)!=h:raise ValueError('temporary literal selected compressed/index bytes changed')
                finally:os.close(fd)
        check_bytes();setup=time.perf_counter()-begin;begin=time.perf_counter();reader=open_zarr(str(root),threads=1)
        try:
            if tuple(reader.shape)!=shape or np.dtype(reader.dtype)!=np.uint8:raise ValueError('compiled local VCD3D shape/dtype mismatch')
            for q,e in zip(queries,expected_batches):
                if H(q.tobytes())!=e['sha']:raise ValueError('fixed q mutated')
                f=np.floor(q).astype(np.int64);d=f[...,None,:]+np.asarray(CORNERS,np.int64);keys=set(map(tuple,np.unique((d//64).reshape(-1,3),axis=0).tolist()))
                if not keys<=required:raise ValueError('attempted unaddressed VCD3D inner donor')
                used.update(keys);dh=H(d.tobytes());values=reader.read_points(d)
                if H(d.tobytes())!=dh or values.shape!=q.shape[:-1]+(8,) or values.dtype!=np.uint8:raise ValueError('native donor read shape/dtype/coordinate mutation')
                ncopy=q.copy();v=reader.sample(ncopy,order=1,dtype=np.float64)
                if not np.array_equal(ncopy,q) or v.shape!=q.shape[:-1] or v.dtype!=np.float64 or not np.isfinite(v).all() or np.any(v<0) or np.any(v>255):raise ValueError('native f64 sample invalid or coord mutated')
                raws.append(np.array(v,dtype='<f8',copy=True));positives.append(np.all(values>0,axis=-1));donor_values.append(np.array(values,dtype=np.uint8,copy=True))
            if used!=required or sum(v.size for v in raws)!=count:raise ValueError('incomplete fixed native query')
            elapsed=time.perf_counter()-begin
        finally:reader.close()
        check_bytes()
    return raws,positives,donor_values,{'actual_selected_inner_count':len(required),'actual_outer_shard_count':len(shards),'actual_payload_bytes_written':payload,'logical_full_shard_sizes_NOT_ORIGINALS':total_logical,'actual_sparse_fs_allocated_bytes':disk_alloc,'actual_samples':count,'actual_setup_seconds':setup,'actual_native_complete_raw_and_all8_mask_seconds':elapsed,'exact_all8_inner_union_verified':True,'current_exact_index_and_selected_bytes_pre_post_equal':True,'temporary_nonaddressed_holes_NOT_GENUINE_SOURCE':True,'private_temp_removed':True,'no_external_source_or_store_escaped':True}
