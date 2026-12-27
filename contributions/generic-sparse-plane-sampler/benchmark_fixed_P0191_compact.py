"""Portable offline known-field benchmark: exact local full vs compact sparse bytes and rendering.
No network. Inventory maps public full source keys to independently authenticated local files."""
from pathlib import Path
import argparse,hashlib,json,statistics,tempfile,time,os
import numpy as np
from demo_fixed_P0191_plan import factory, DESC_SHA, H
from sparse_plane_sampler import descriptor_shape, LocalPlanes, PLANE, FULL, sample
from compact_planes import CompactPlanes
HERE=Path(__file__).resolve().parent
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--axis',type=Path,required=True);ap.add_argument('--descriptor',type=Path,required=True);ap.add_argument('--full-inventory',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
 if H(args.descriptor)!=DESC_SHA:raise ValueError('exact descriptor required')
 shape=descriptor_shape(json.loads(args.descriptor.read_bytes()));batches=factory(args.axis)
 expected=json.loads((HERE/'DEMO-EXPECTED-P0191-PUBLIC-SOURCE-PLAN.json').read_bytes());inventory=json.loads(args.full_inventory.read_bytes())
 if type(inventory)is not dict or set(inventory)!={s['key'] for s in expected['source_originals']}:raise ValueError('exact full source key mapping required')
 source={};partial_sha={}
 for s in expected['source_originals']:
  key=tuple(map(int,s['key'].split('/')[-3:]));p=Path(inventory[s['key']])
  if p.is_symlink() or not p.is_file() or p.stat().st_size!=FULL or H(p)!=s['sha256']:raise ValueError('actual original identity mismatch')
  source[key]=(p,s['sha256'])
 ranges=[]
 for r in expected['exact_local_derived_plan_parts']:
  k=tuple(r['key']);i,j=r['local_z_halfopen'];ranges.append((k,i,j))
  # The part has been derived from a complete, validated original, not independently fetched.
  with source[k][0].open('rb') as f:f.seek(i*PLANE);part=f.read((j-i)*PLANE)
  if len(part)!=(j-i)*PLANE:raise ValueError('short source')
  partial_sha[(k,i,j)]=sha(part)
 full=[(k,0,128)for k in sorted(source)];assert len(full)==10 and len(ranges)==11
 result=[]
 for rep,order in enumerate((('full','compact'),('compact','full'),('full','compact'))):
  for mode in order:
   with tempfile.TemporaryDirectory(prefix='actual-P0191-known-local-benchmark-')as tmp:
    dp=Path(tmp);rr=[];bytes_read=0;begin=time.perf_counter()
    for k,i,j in full if mode=='full' else ranges:
     fd=os.open(source[k][0],os.O_RDONLY)
     try:data=os.pread(fd,(j-i)*PLANE,i*PLANE)
     finally:os.close(fd)
     digest=sha(data);target=source[k][1] if mode=='full' else partial_sha[(k,i,j)]
     if len(data)!=(j-i)*PLANE or digest!=target:raise ValueError('payload identity mismatch')
     bytes_read+=len(data);p=dp/('_'.join(map(str,k))+f'_{i}_{j}.bin');p.write_bytes(data);rr.append((k,i,j,p,digest))
    transfer=time.perf_counter()-begin;begin=time.perf_counter();reader=LocalPlanes(rr,shape)
    if mode=='compact':reader=CompactPlanes(reader)
    init=time.perf_counter()-begin;begin=time.perf_counter();h=hashlib.sha256();mh=hashlib.sha256();n=0;positive=0
    for q in batches():
     value,mask=sample(q,reader);h.update(value.astype('<f4',copy=False).tobytes());mh.update(mask.tobytes());n+=value.size;positive+=mask.sum()
    render=time.perf_counter()-begin
    if n!=2827825 or h.hexdigest()!='6adae4e2e43af7103e384cd8002dd2508f71cbc151c551cbf302c40dcbb87032' or mh.hexdigest()!='32a3ce9b80a4e502cca3514ea9d21f2b00e05806493deb10e117a791f64dc485':raise ValueError('actual benchmark render differs')
    result.append(dict(rep=rep,mode=mode,bytes_read=bytes_read,local_reads=len(rr),copy_hash_seconds=transfer,verified_init_seconds=init,render_seconds=render,raw_sha256=h.hexdigest(),mask_sha256=mh.hexdigest(),n=n,all8_positive=int(positive)))
    del reader
 metrics=('bytes_read','local_reads','copy_hash_seconds','verified_init_seconds','render_seconds');medians={mode:{k:statistics.median(r[k]for r in result if r['mode']==mode)for k in metrics}for mode in ('full','compact')}
 report={'actual_local_file_transport_only_not_external_network_or_cold_disk':True,'results':result,'medians':medians,'unchanged_raw_and_measured_positive_mask':True}
 with args.out.open('x')as f:json.dump(report,f,indent=2);f.write('\n')
 print(medians)
if __name__=='__main__':main()
