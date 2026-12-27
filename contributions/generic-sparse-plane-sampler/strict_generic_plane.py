"""Strict offline contract around immutable generic Zarr-v2 exact-plane sampler.
No network, source acquisition or scientific claim. Caller supplies a deterministic
factory yielding coordinate arrays in stored native-level ZYX. External source /
geometry authenticity, authorization and roles are NOT established by this API.
"""
from pathlib import Path
from urllib.parse import urlsplit
import datetime as dt
import hashlib, json, math, os, re, shutil, stat, tempfile, types, uuid
import numpy as np

CORE_SHA='f23dc13f4c15b869e06b396e8e0326f0a73df1822dbe78bba383702c1e7e655f'
SCHEMA_REQUEST='generic-stored-zyx-plane-request-v1'
SCHEMA_PLAN='generic-stored-zyx-plane-plan-v1'
SCHEMA_INVENTORY='generic-plane-original-inventory-v1'
MAX_JSON=8*1024**2; MAX_BATCH_POINTS=1024**2; MAX_BATCHES=32768; MAX_PARTS=4096
MAX_SHAPE=2**31-1; MAX_OUTPUT=512*1024**2; MAX_SOURCE=1024**2*1024; FULL=128**3; PLANE=128**2
HEX=re.compile(r'[0-9a-f]{64}\Z'); STRONG=re.compile(r'"[\x21\x23-\x7e]+"\Z'); MD5=re.compile(r'"[0-9a-f]{32}"\Z')

class ContractError(ValueError): pass

def need(ok,msg):
    if not ok: raise ContractError(msg)

def fields(x,want,name):
    need(type(x)is dict and set(x)==set(want),f'{name}: exact fields required');return x

def integer(x,name,lo=0,hi=None):
    need(type(x)is int and x>=lo and (hi is None or x<=hi),f'{name}: exact integer outside contract');return x

def vec(x,n,name,lo=0,hi=None):
    need(type(x)is list and len(x)==n,f'{name}: exact integer list');return [integer(q,name,lo,hi) for q in x]

def digest(x,name):
    need(type(x)is str and HEX.fullmatch(x) is not None,f'{name}: exact lowercase SHA256');return x

def text(x,name):
    need(type(x)is str and bool(x.strip()) and all(ord(c)>=32 and ord(c)!=127 for c in x),f'{name}: invalid text');return x

def positive(x,name):
    need(type(x) in (float,int) and math.isfinite(x) and x>0,f'{name}: positive finite number');return float(x)

def HB(b):return hashlib.sha256(b).hexdigest()
def canon(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)+'\n').encode()

def strict_json(b,name):
    def pairs(xs):
        d={}
        for k,v in xs:need(k not in d,f'{name}: duplicate JSON key');d[k]=v
        return d
    try:return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ContractError(f'{name}: nonfinite JSON')))
    except (UnicodeError,json.JSONDecodeError) as e:raise ContractError(f'{name}: malformed JSON') from e

def sig(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)

def read_stable(path,cap):
    p=Path(path);need(not p.is_symlink(),f'symlink input: {p.name}');s=p.lstat();need(stat.S_ISREG(s.st_mode) and 0<s.st_size<=cap,f'nonregular or oversized input: {p.name}')
    fd=os.open(p,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    try:
        need(sig(os.fstat(fd))==sig(s),f'input replaced before open: {p.name}')
        with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(cap+1);after=os.fstat(fd)
        need(len(b)==s.st_size and sig(after)==sig(s)==sig(p.lstat()),f'input changed during read: {p.name}')
    finally:os.close(fd)
    return b,sig(s)

def local_path(p,base):
    p=Path(text(p,'path'));p=p if p.is_absolute()else base/p;need(not p.is_symlink(),'symlink source/record path');return p

def verify(ref,base,cap,name):
    fields(ref,('path','sha256'),name);p=local_path(ref['path'],base);b,s=read_stable(p,cap);h=digest(ref['sha256'],name);need(HB(b)==h,f'{name}: SHA mismatch');return p,b,s,h

def check_again(items):
    for p,s,h,cap in items:
        b,ss=read_stable(p,cap);need(ss==s and HB(b)==h,f'input changed: {Path(p).name}')

def load_core(path):
    b,_=read_stable(Path(path),64*1024);need(HB(b)==CORE_SHA,'immutable generic core SHA mismatch');m=types.ModuleType('immutable_generic_plane_sampler');m.__file__=str(path);exec(compile(b,str(path),'exec'),m.__dict__);return m

def exact_prefix(s,level):
    s=text(s,'native level URI prefix');p=urlsplit(s)
    need(p.scheme=='https' and bool(p.hostname) and p.username is None and p.password is None and not p.query and not p.fragment and p.path.endswith(f'/{level}/') and '//'not in p.path and not any(k in ('.','..') for k in p.path.split('/')) and not any(c in p.path for c in ('%','\\')), 'exact canonical HTTPS stored-level prefix required')
    return s

def prepare_request(request_path):
    p=Path(request_path);b,s=read_stable(p,MAX_JSON);r=fields(strict_json(b,'request'),('schema','native','coordinate_provenance','limits'),'request');need(r['schema']==SCHEMA_REQUEST,'request schema');n=fields(r['native'],('descriptor','uri_prefix','scan_id','level','stored_voxel_um'),'native');level=integer(n['level'],'stored level',0,30);pitch=positive(n['stored_voxel_um'],'stored pitch');scan=text(n['scan_id'],'native scan');uri=exact_prefix(n['uri_prefix'],level)
    dp,db,ds,dh=verify(n['descriptor'],p.parent,MAX_JSON,'native descriptor');d=strict_json(db,'descriptor');need(type(d)is dict and all(k in d for k in ('zarr_format','shape','chunks','dtype','order','compressor','filters','dimension_separator','fill_value')),'descriptor incomplete');need(integer(d['zarr_format'],'zarr format',2,2)==2 and vec(d['chunks'],3,'chunk shape',128,128)==[128]*3 and d['dtype']=='|u1' and d['order']=='C' and d['compressor'] is None and d['filters'] in (None,[]) and d['dimension_separator']=='/' and (d['fill_value'] is None or (type(d['fill_value'])is int and d['fill_value']==0)),'unsupported serialized descriptor');shape=vec(d['shape'],3,'stored ZYX shape',2,MAX_SHAPE);need(math.prod((q+127)//128 for q in shape)*128<=np.iinfo(np.int64).max,'encoded plane integer overflow')
    pp,pb,ps,ph=verify(r['coordinate_provenance'],p.parent,MAX_JSON,'coordinate provenance');prov=fields(strict_json(pb,'coordinate provenance'),('scan_id','level','stored_voxel_um','coordinate_order','coordinate_units','geometry_declaration'),'coordinate provenance');need(text(prov['scan_id'],'coordinate scan')==scan and integer(prov['level'],'coordinate level',0,30)==level and positive(prov['stored_voxel_um'],'coordinate pitch')==pitch and prov['coordinate_order']=='ZYX' and prov['coordinate_units']=='stored_voxel_center_index','coordinate/native coframe mismatch');text(prov['geometry_declaration'],'geometry declaration')
    lim=fields(r['limits'],('max_batch_points','max_total_samples','max_source_bytes','max_parts'),'limits');mp=integer(lim['max_batch_points'],'batch limit',1,MAX_BATCH_POINTS);mt=integer(lim['max_total_samples'],'total sample limit',1,MAX_OUTPUT//5);ms=integer(lim['max_source_bytes'],'source limit',PLANE,MAX_SOURCE);mi=integer(lim['max_parts'],'part limit',1,MAX_PARTS)
    info={'scan_id':scan,'level':level,'shape_zyx':shape,'uri_prefix':uri,'stored_voxel_um':pitch,'descriptor_sha256':dh,'coordinate_provenance_sha256':ph,'geometry_declaration':prov['geometry_declaration'],'limits':{'max_batch_points':mp,'max_total_samples':mt,'max_source_bytes':ms,'max_parts':mi}}
    return info,HB(b),[(p,s,HB(b),MAX_JSON),(dp,ds,dh,MAX_JSON),(pp,ps,ph,MAX_JSON)]

def validated_batch(arr,shape,maxpoints):
    a=np.asarray(arr);need(a.dtype.kind=='f' and a.dtype.itemsize in (4,8) and a.ndim>=2 and a.shape[-1]==3 and all(i>0 for i in a.shape[:-1]),'coordinate batch exact float32/64 (...,3) nonempty');need(a.size//3<=maxpoints,'coordinate batch limit')
    # Stable canonical little-endian float64 copy; artifact hash records exact canonical coordinates and input dtype.
    orig=a.dtype.str;q=np.array(a,dtype='<f8',order='C',copy=True);need(np.isfinite(q).all() and np.all(q>=0) and np.all(q<np.asarray(shape)-1),'coordinate all8 logical shape support');return q,orig

def plan_from_batches(request_path,batch_factory,core):
    info,rh,checks=prepare_request(request_path);shape=info['shape_zyx'];lim=info['limits'];bank={};rows=[];total=0
    for a in batch_factory():
        need(len(rows)<MAX_BATCHES,'too many coordinate batches');q,orig=validated_batch(a,shape,lim['max_batch_points']);count=q.size//3;need(total+count<=lim['max_total_samples'],'total sample limit');rows.append({'ordinal':len(rows),'coordinate_shape':list(q.shape),'original_dtype':orig,'canonical_f64_le_sha256':HB(q.tobytes()),'flattened_output_offset':total,'samples':count});total+=count;core.merge(bank,core.exact_planes(q,np.array(shape,dtype=np.int64)))
    need(total>0,'empty batch factory');ranges=[]
    for k,i,j in core.intervals(bank):
        need(len(k)==3 and all(type(q)is int for q in k) and type(i)is int and type(j)is int and 0<=i<j<=128,'core interval integer contract');ranges.append({'key':list(k),'local_Z_inclusive':[i,j-1],'range_inclusive':[i*PLANE,j*PLANE-1]})
    nbytes=sum(r['range_inclusive'][1]-r['range_inclusive'][0]+1 for r in ranges);need(0<len(ranges)<=lim['max_parts'] and nbytes<=lim['max_source_bytes'],'exact source plan exceeds limit');keys={tuple(r['key'])for r in ranges};need(len(keys)*FULL<=MAX_SOURCE,'logical whole same-key source cap');plan={'schema':SCHEMA_PLAN,'immutable_core_sha256':CORE_SHA,'request_sha256':rh,'native':info,'coordinate_batches':rows,'total_samples':total,'flattened_output_float32_le_bytes':4*total,'all8_positive_bool_bytes':total,'exact_partial_bytes':nbytes,'logical_full_same_keys_bytes':len(keys)*FULL,'ranges':ranges,'exact_all8_including_zero_weight':True,'source_authority_and_coframe_authenticity_external':True};return plan,checks

def write_plan(request_path,batch_factory,output,core_path):
    out=Path(output);need(not out.exists() and not out.is_symlink(),'plan exists');core=load_core(core_path);plan,checks=plan_from_batches(request_path,batch_factory,core);check_again(checks);b=canon(plan)
    with out.open('xb')as f:f.write(b)
    return plan,HB(b)

def validate_receipt(r,k,bounds,uri,body_path,body,dig,full_mode):
    required={'url','key','filename','range_inclusive','bytes','sha256','http','content_range','etag','ordinal','utc'}
    optional={'actual_response_headers','level_zyx','md5','path','exact_authenticated_uncoded_partial','whole_measured_original_identity','known_control_actual_partial_equals_verified_full_slice'}
    need(type(r)is dict and required<=set(r)<=required|optional,'receipt exact known fields required; unknown/contradictory schema refused')
    key='/'.join(str(x)for x in k);url=uri+key;path=urlsplit(url).path.lstrip('/');lo,hi=bounds
    need(r.get('url')==url and r.get('key')==path and r.get('filename')==body_path.name,'receipt exact original key, URL, filename')
    need(vec(r.get('range_inclusive'),2,'receipt exact range',0,FULL-1)==[lo,hi] and integer(r.get('bytes'),'receipt bytes',1,FULL)==len(body)==hi-lo+1 and digest(r.get('sha256'),'receipt SHA')==dig==HB(body),'receipt body/range/hash contract')
    http=integer(r.get('http'),'receipt HTTP',200,206);cr=r.get('content_range');etag=r.get('etag');need(type(etag)is str and STRONG.fullmatch(etag)is not None,'strong ETag required');ordinal=integer(r.get('ordinal'),'receipt ordinal',0)
    if full_mode:
        need(bounds==[0,FULL-1] and http in (200,206),'complete original only');need((http==200 and cr is None)or(http==206 and cr==f'bytes 0-{FULL-1}/{FULL}'),'full original HTTP/range contradiction');need(MD5.fullmatch(etag)is not None and hashlib.md5(body).hexdigest()==etag[1:-1],'full original exact one-part ETag MD5 mismatch')
    else:
        need(http==206 and cr==f'bytes {lo}-{hi}/{FULL}','actual direct partial HTTP/Content-Range exact required')
        if [lo,hi]==[0,FULL-1]:need(MD5.fullmatch(etag)is not None and hashlib.md5(body).hexdigest()==etag[1:-1],'planned full body MD5')
    if 'level_zyx'in r:need(vec(r['level_zyx'],4,'receipt exact level/key',0)==[int(uri.rstrip('/').split('/')[-1]),*k],'receipt level/key contradiction')
    if 'md5'in r:need(type(r['md5'])is str and r['md5']==hashlib.md5(body).hexdigest(),'receipt body MD5 contradiction')
    if 'path'in r:text(r['path'],'historical receipt path') # restored exact body may now have a different local parent
    for kflag in ('exact_authenticated_uncoded_partial','known_control_actual_partial_equals_verified_full_slice'):
        if kflag in r:need(r[kflag] is True,'receipt actual identity flag contradiction')
    if 'whole_measured_original_identity'in r:need(r['whole_measured_original_identity'] is True and bounds==[0,FULL-1],'whole identity flag on partial data')
    if 'actual_response_headers'in r:
        h=r['actual_response_headers'];need(type(h)is dict and all(type(k)is str and type(v)is str for k,v in h.items()),'actual response header types');h2={k.lower():v for k,v in h.items()};need(len(h2)==len(h),'duplicate case-insensitive response header');need(h2.get('content-length',str(len(body)))==str(len(body)) and h2.get('etag',etag)==etag and h2.get('content-encoding','identity').lower()in ('','identity'),'actual response header identity contradiction')
        need(h2.get('content-range',cr)==cr,'actual response Content-Range contradiction')
    # Only independently genuine actual source receipts permitted by caller. This verifies consistency, never external authenticity.
    try:u=dt.datetime.fromisoformat(text(r.get('utc'),'receipt UTC').replace('Z','+00:00'))
    except (ValueError,OverflowError)as e:raise ContractError('invalid receipt UTC')from e
    need(u.tzinfo is not None and u.utcoffset()==dt.timedelta(0),'UTC timezone required');return url,etag,ordinal,http

def parse_inventory(inv_path,plan,plan_sha,stage):
    p=Path(inv_path);ib,isig=read_stable(p,MAX_JSON);inv=fields(strict_json(ib,'inventory'),('schema','plan_sha256','source_kind','rows'),'inventory');need(inv['schema']==SCHEMA_INVENTORY and digest(inv['plan_sha256'],'inventory plan')==plan_sha,'inventory plan mismatch');kind=inv['source_kind'];need(kind in ('actual_exact_h206_ranges','verified_actual_full_original_cache'),'unknown source kind');full_mode=kind=='verified_actual_full_original_cache';uri=plan['native']['uri_prefix'];pr={(tuple(r['key']),tuple(r['range_inclusive'])) for r in plan['ranges']};keys={k for k,_ in pr};expect={(k,(0,FULL-1))for k in keys} if full_mode else pr
    need(type(inv['rows'])is list and len(inv['rows'])==len(expect),'missing/extra source rows');need(len(expect)<=MAX_PARTS,'source row cap');used=set();paths=set();ordinals=set();tags={};checks=[(p,isig,HB(ib),MAX_JSON)];records=[];public=[];derivatives=[]
    for row in inv['rows']:
        fields(row,('key','range_inclusive','body','receipt'),'inventory row');k=tuple(vec(row['key'],3,'source key',0));bounds=vec(row['range_inclusive'],2,'body range',0,FULL-1);item=(k,tuple(bounds));need(item in expect and item not in used,'unexpected/duplicate exact source range');lo,hi=bounds;need(lo<=hi and lo%PLANE==0 and (hi+1)%PLANE==0,'source plane range alignment');bp,bb,bs,bh=verify(row['body'],p.parent,FULL,'original body');rp,rb,rs,rh=verify(row['receipt'],p.parent,MAX_JSON,'actual receipt');need(bp.resolve() not in paths and rp.resolve() not in paths and bp.resolve()!=rp.resolve(),'ambiguous reused source/receipt carrier');paths.update((bp.resolve(),rp.resolve()));r=strict_json(rb,'actual receipt');url,etag,ordinal,http=validate_receipt(r,list(k),bounds,uri,bp,bb,bh,full_mode);need(ordinal not in ordinals and (k not in tags or tags[k]==etag),'duplicate source ordinal or conflicting ETag');ordinals.add(ordinal);tags[k]=etag;checks.extend(((bp,bs,bh,FULL),(rp,rs,rh,MAX_JSON)));used.add(item);public.append({'key':list(k),'range_inclusive':bounds,'url':url,'etag':etag,'http':http,'actual_body_bytes':len(bb),'actual_body_sha256':bh,'actual_receipt_sha256':rh,'ordinal':ordinal})
        if not full_mode:records.append((k,lo//PLANE,(hi+1)//PLANE,bp,bh));continue
        # Explicit local-only derived plane slices from independently authenticated complete original body.
        for kk,bounds2 in sorted(pr):
            if kk!=k:continue
            l,h=bounds2;data=bb[l:h+1];sha=HB(data);f=stage/('derived-'+'_'.join(map(str,k))+f'-{l}-{h}.bin');
            with f.open('xb')as ff:ff.write(data)
            records.append((k,l//PLANE,(h+1)//PLANE,f,sha));derivatives.append({'key':list(k),'range_inclusive':list(bounds2),'locally_derived_sha256':sha,'bytes':len(data),'retained_complete_original_sha256':bh,'not_network_receipt':True})
    need(used==expect,'missing planned source range');derived_total=sum((b-a)*PLANE for _,a,b,_,_ in records);need(derived_total==plan['exact_partial_bytes'],'exact planned plane bytes mismatch');return records,public,derivatives,checks,HB(ib),kind

class AuditedSource:
    def __init__(self,literal,shape,ranges):
        self.literal=literal;self.shape=np.array(shape,dtype=np.int64);self.grid=(self.shape+127)//128;self.expected=set();self.used=set()
        for r in ranges:
            z,y,x=r['key'];c=((z*int(self.grid[1])+y)*int(self.grid[2])+x)*128;l,h=r['local_Z_inclusive'];self.expected.update(range(c+l,c+h+1))
    def take(self,a):
        a=np.asarray(a);need(a.dtype.kind in 'iu' and a.shape[-1:]==(3,) and np.all(a>=0) and np.all(a<self.shape),'integer addressed donor required');zz,yy,xx=(a[...,i].astype(np.int64)for i in range(3));code=(((zz//128)*self.grid[1]+yy//128)*self.grid[2]+xx//128)*128+zz%128;got=set(map(int,np.unique(code)));need(got<=self.expected,'outside immutable plan donor');v=self.literal.take(a);self.used.update(got);return v

def render(request_path,batch_factory,plan_path,inventory_path,out_dir,core_path):
    out=Path(out_dir);need(not out.exists() and not out.is_symlink() and out.parent.is_dir(),'output existing or parent missing');core=load_core(core_path);plan,reqchecks=plan_from_batches(request_path,batch_factory,core);expected=canon(plan);pb,ps=read_stable(Path(plan_path),MAX_JSON);need(pb==expected,'recomputed immutable plan differs');plan_sha=HB(pb);total=plan['total_samples'];need(shutil.disk_usage(out.parent).free>=5*total+plan['exact_partial_bytes']+2*1024**2,'insufficient output/derived-disk reserve')
    try:
        import resource
        s,_=resource.getrlimit(resource.RLIMIT_NOFILE);need(s==resource.RLIM_INFINITY or 2*len(plan['ranges'])+64<=s,'insufficient fd reserve')
    except ImportError:need(len(plan['ranges'])<=256,'bounded fallback fd reserve')
    stage=out.parent/(f'.{out.name}.incomplete-'+uuid.uuid4().hex);stage.mkdir(mode=0o700);completed=0
    try:
        with tempfile.TemporaryDirectory(dir=stage,prefix='local-plane-slices-')as tmp:
            records,rows,derivatives,checks,ih,kind=parse_inventory(inventory_path,plan,plan_sha,Path(tmp));literal=core.LocalPlanes(records,np.array(plan['native']['shape_zyx'],dtype=np.int64));src=AuditedSource(literal,plan['native']['shape_zyx'],plan['ranges']);rawp=stage/'raw_float32_flat.npy';posp=stage/'all8_positive_flat.npy';raw=np.lib.format.open_memmap(rawp,mode='w+',dtype='<f4',shape=(total,));pos=np.lib.format.open_memmap(posp,mode='w+',dtype='?',shape=(total,));rawh=hashlib.sha256();posh=hashlib.sha256();zeros=0;positive_count=0;seen_samples=0
            for i,a in enumerate(batch_factory()):
                need(i<len(plan['coordinate_batches']),'extra coordinate batch');q,orig=validated_batch(a,plan['native']['shape_zyx'],plan['native']['limits']['max_batch_points']);r=plan['coordinate_batches'][i];need(list(q.shape)==r['coordinate_shape'] and orig==r['original_dtype'] and HB(q.tobytes())==r['canonical_f64_le_sha256'] and r['flattened_output_offset']==seen_samples,'coordinate batch changed');v,p=core.sample(q,src);need(v.shape==p.shape==q.shape[:-1] and v.dtype==np.dtype('float32') and p.dtype==np.bool_ and np.isfinite(v).all(),'invalid sampled batch');n=r['samples'];raw[seen_samples:seen_samples+n]=v.ravel();pos[seen_samples:seen_samples+n]=p.ravel();rawh.update(np.asarray(v,dtype='<f4').tobytes());posh.update(p.tobytes());positive_count+=int(p.sum());zeros+=int(np.count_nonzero(v==0));seen_samples+=n;completed+=1
            need(seen_samples==total and completed==len(plan['coordinate_batches']) and src.used==src.expected,'complete batch/donor set mismatch');audited_planes=len(src.used);raw.flush();pos.flush();del raw,pos;need(all(HB(read_stable(p,FULL)[0])==h for _,_,_,p,h in records),'local carrier changed');del src,literal
            # Recompute every coordinate hash and exact plane union; original supplied provenance remains external.
            plan2,req2=plan_from_batches(request_path,batch_factory,core);need(canon(plan2)==expected and req2==reqchecks,'request/geometry/descriptor mutated');check_again(reqchecks+checks+[(Path(plan_path),ps,plan_sha,MAX_JSON)]);need(HB(read_stable(core_path,64*1024)[0])==CORE_SHA,'immutable core changed')
            def filehash(p):
                with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
            result={'schema':'generic-plane-render-complete-v1','source_kind':kind,'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'immutable_core_sha256':CORE_SHA,'plan_sha256':plan_sha,'source_inventory_sha256':ih,'actual_original_receipts_consistency_rows':rows,'locally_derived_parts_not_network_receipts':derivatives,'exact_planned_plane_bytes':plan['exact_partial_bytes'],'whole_same_keys_logical_bytes':plan['logical_full_same_keys_bytes'],'actual_source_carrier_bytes_verified':sum(r['actual_body_bytes']for r in rows),'actual_samples':total,'actual_batches':completed,'actual_exact_all8_addressed_plane_set':audited_planes,'actual_all8_positive_points':positive_count,'actual_float32_zero_points':zeros,'raw_file':rawp.name,'raw_npy_sha256':filehash(rawp),'raw_float32_le_payload_sha256':rawh.hexdigest(),'all8_positive_file':posp.name,'positive_npy_sha256':filehash(posp),'positive_payload_sha256':posh.hexdigest(),'batch_shapes_offsets':plan['coordinate_batches'],'no_network_or_external_receipt_authenticity_claim':True,'source_authority_external':True,'no_ink_geometry_or_reading_claim':True}
        with (stage/'COMPLETE.json').open('xb')as f:f.write(canon(result))
        need(not out.exists() and not out.is_symlink(),'output created concurrently');stage.rename(out);return result
    except BaseException as e:
        try:
            if (stage/'COMPLETE.json').is_file():(stage/'COMPLETE.json').rename(stage/'UNCOMMITTED.json')
            with (stage/'INCOMPLETE.json').open('xb')as f:f.write(canon({'complete_batches_before_stop':completed,'type':type(e).__name__,'error':str(e),'not_valid_output':True}))
        except OSError:pass
        raise
