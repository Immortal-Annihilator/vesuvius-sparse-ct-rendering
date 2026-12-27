"""Small caller-supplied trusted receipt adapter around existing exact VCD3D index extension.
No network, no implicit source authorization, no generic trust in caller-provided hashes as provider authenticity.
All supplied SHA pins come from independently frozen actual source terminal/registry by the caller.
"""
from pathlib import Path
import hashlib,json,re
from .index_layout import parse_actual_tail,existing_official_decode_exact_64
sha=lambda b:hashlib.sha256(b).hexdigest()
def exact_bytes(path,pin):
 assert isinstance(pin,str) and re.fullmatch(r'[0-9a-f]{64}',pin)
 p=Path(path);assert p.is_file() and not p.is_symlink();b=p.read_bytes();assert sha(b)==pin;return b
def check_actual_partial(*,path,body_sha256,receipt_path,receipt_sha256,stock_size,stock_etag,exact_shard_url,exact_range):
 """Rehash exact actual wire receipt and body against external pins, exact normal canonical shard URL, stock ETag/size, exact byte range."""
 assert isinstance(stock_size,int) and stock_size>0 and re.fullmatch(r'"[0-9a-f]{32}(?:-[1-9][0-9]*)?"',stock_etag)
 assert exact_shard_url.startswith('https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/') and '.vcd3d.zarr/' in exact_shard_url
 a,b=exact_range;assert type(a)is int and type(b)is int and 0<=a<=b<stock_size
 raw=exact_bytes(path,body_sha256);r=json.loads(exact_bytes(receipt_path,receipt_sha256))
 assert r['http']==206 and r['url']==exact_shard_url and r['etag']==stock_etag and r['content_range']==f'bytes {a}-{b}/{stock_size}' and r.get('range',r.get('range_inclusive'))==[a,b] and r['bytes']==len(raw)==b-a+1 and r['sha256']==body_sha256 and r.get('retry_after') is None
 if 'filename'in r:assert Path(path).name==r['filename']
 return raw
def verified_selected_payloads(*,descriptor_layout,exact_expected_inner,stock_size,stock_etag,exact_shard_url,index_record,body_records,decode=False):
 """Each index/body record: path, body_sha256, receipt_path, receipt_sha256; each body additionally exact_range [a,b].
    Exact groups are derived from authentic verified index, never caller supplied alone. decode=False verifies selected actual compressed payload SHA only.
    decode=True returns exact existing official decoded bytes plus normalized per-inner metadata, no file writes.
 """
 n=descriptor_layout['index_bytes'];tail=check_actual_partial(**index_record,stock_size=stock_size,stock_etag=stock_etag,exact_shard_url=exact_shard_url,exact_range=[stock_size-n,stock_size-1])
 entries,groups,crc=parse_actual_tail(tail,stock_size,descriptor_layout,exact_expected_inner)
 by={tuple(x['exact_range']):x for x in body_records};assert len(by)==len(body_records)==len(groups) and set(by)=={tuple(x['range'])for x in groups}
 out=[]
 for g in groups:
  rec=by[tuple(g['range'])];raw=check_actual_partial(**rec,stock_size=stock_size,stock_etag=stock_etag,exact_shard_url=exact_shard_url)
  for e in g['parts']:
   lo=e['range'][0]-g['range'][0];hi=e['range'][1]-g['range'][0]+1;chunk=raw[lo:hi];assert len(chunk)==e['bytes'] and chunk[:4]==b'NCF1'
   r=e|{'exact_shard_url':exact_shard_url,'actual_shard_ETag':stock_etag,'actual_shard_bytes':stock_size,'actual_index_tail_sha256':index_record['body_sha256'],'actual_index_receipt_sha256':index_record['receipt_sha256'],'actual_index_crc32c':crc,'actual_group_range':g['range'],'actual_group_body_sha256':rec['body_sha256'],'actual_group_receipt_sha256':rec['receipt_sha256'],'actual_inner_compressed_sha256':sha(chunk),'actual_inner_compressed_bytes':len(chunk),'decoded':False}
   if decode:
    actual=existing_official_decode_exact_64(chunk,r['actual_inner_compressed_sha256']);r.update({'decoded':True,'actual_decoded_shape_zyx':[64]*3,'actual_decoded_bytes':len(actual),'actual_decoded_sha256':sha(actual)});out.append((r,actual))
   else:out.append((r,None))
 assert len(out)==len(entries)==len(exact_expected_inner)
 return out
