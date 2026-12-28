"""Small offline extension of the existing verified Physics VCD3D index reader.
Variable official descriptor shard shape, exact selected entries, all index overlaps checked.
No HTTP, source planner, decode implementation, invented fill samples or auto-fetch.
"""
from pathlib import Path
import math, json, hashlib, struct
from importlib.metadata import version
import numpy as np
if not __debug__: raise RuntimeError('Verified VCD3D index integrity requires Python assertions enabled (no -O or -OO)')
H=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
SCHEMA_BYTES={'configuration':{'endian':'little'},'name':'bytes'}
SCHEMA_INNER=[SCHEMA_BYTES,{'configuration':{'predictor':'fast','quant':1},'name':'vc-delta3d'}]
# The inner bytes codec serializes uint8, so endian is inapplicable.
# Keep the separate uint64 index bytes codec explicitly little-endian.
SCHEMA_INNER_UINT8=(SCHEMA_INNER,[{'name':'bytes'},SCHEMA_INNER[1]],[{'configuration':{},'name':'bytes'},SCHEMA_INNER[1]],[{'configuration':{'endian':'big'},'name':'bytes'},SCHEMA_INNER[1]])
MAX=(1<<64)-1
def layout(actual_descriptor,expect_sha256):
 p=Path(actual_descriptor);assert p.is_file() and not p.is_symlink();raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==expect_sha256
 a=json.loads(raw);assert a['zarr_format']==3 and a['node_type']=='array' and a['data_type']=='uint8' and a['fill_value']==0 and a['chunk_key_encoding']=={'name':'default','configuration':{'separator':'/'}} and a['chunk_grid']['name']=='regular' and len(a['codecs'])==1 and a['codecs'][0]['name']=='sharding_indexed'
 c=a['codecs'][0]['configuration'];assert c['chunk_shape']==[64]*3 and c['index_location']=='end' and c['index_codecs']==[SCHEMA_BYTES,{'name':'crc32c'}] and c['codecs'] in SCHEMA_INNER_UINT8
 sh=tuple(a['shape']);outer=tuple(a['chunk_grid']['configuration']['chunk_shape']);assert len(sh)==len(outer)==3 and all(type(n)is int and n>0 for n in sh) and all(type(n)is int and 64<=n<=1024 and n%64==0 for n in outer)
 g=tuple(n//64 for n in outer)
 return {'exact_descriptor_sha256':expect_sha256,'array_shape':sh,'outer_grid_shape':outer,'inner_cube_shape':(64,)*3,'index_grid_shape':g,'index_bytes':math.prod(g)*16+4}
def crc32c(raw):
 # Exact same Castagnoli reflected polynomial as actual proven Physics tail parser.
 table=[]
 for i in range(256):
  c=i
  for _ in range(8):c=(c>>1)^0x82f63b78 if c&1 else c>>1
  table.append(c)
 c=0xffffffff
 for v in raw:c=(c>>8)^table[(c^v)&255]
 return c^0xffffffff
def parse_actual_tail(raw,stock_size,descriptor_layout,expected_inner):
 """Caller verifies exact immutable stock/ETag, actual HTTP206 range and tail SHA before calling.
    Returns only requested real present entries and merged contiguous byte ranges. Selected omissions fail.
    CRC and all (even unselected) offsets checked; no source lookup/decoder.
 """
 l=descriptor_layout;G=l['index_grid_shape'];n=l['index_bytes'];assert type(raw)is bytes and len(raw)==n and type(stock_size)is int and stock_size>n
 crc=crc32c(raw[:-4]);assert crc==struct.unpack('<I',raw[-4:])[0]
 a=np.frombuffer(raw[:-4],dtype='<u8').reshape((*G,2));entries={}
 for q in np.ndindex(G):
  off,num=map(int,a[q]);assert (off==MAX)==(num==MAX),'bad paired absent marker'
  if off==MAX:continue
  assert 0<num<=2*64**3 and 0<=off<stock_size-n and off+num<=stock_size-n
  entries[q]=(off,off+num-1)
 s=sorted(entries.values());assert all(x[1]<y[0]for x,y in zip(s,s[1:])),'overlapping index payload ranges'
 wanted=[tuple(v['index_zyx'])for v in expected_inner];assert len(wanted)==len(set(wanted)) and len(wanted)>0
 assert all(len(q)==3 and all(type(t)is int and 0<=t<g for t,g in zip(q,G)) and q in entries for q in wanted),'mandatory selected inner omitted or out of actual descriptor'
 out=sorted([v|{'range':list(entries[tuple(v['index_zyx'])]),'bytes':entries[tuple(v['index_zyx'])][1]-entries[tuple(v['index_zyx'])][0]+1}for v in expected_inner],key=lambda v:v['range'])
 groups=[]
 for r in out:
  if groups and groups[-1]['range'][1]+1==r['range'][0]:
   groups[-1]['range'][1]=r['range'][1];groups[-1]['parts'].append(r)
  else:groups.append({'range':list(r['range']),'parts':[r]})
 return out,groups,f'{crc:08x}'
def existing_official_decode_exact_64(compressed, expected_compressed_sha256):
 """Use the caller's explicitly installed official decoder, no automatic install or source."""
 assert type(compressed) is bytes and hashlib.sha256(compressed).hexdigest() == expected_compressed_sha256 and compressed[:4] == b'NCF1'
 assert version('vc-delta3d') == '0.3.2'
 import vc_delta3d
 x=vc_delta3d.decompress(compressed, 64**3); assert type(x) is bytes and len(x) == 64**3; return x
