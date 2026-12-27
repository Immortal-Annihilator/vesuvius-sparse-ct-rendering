"""Export a complete strict regular-depth render into ordered lossless float32 TIFF frames.
Optional uint8 truncation is explicit. No fake geometry mask, no inferred plane/ink.
"""
from pathlib import Path
import argparse,hashlib,json,uuid
import numpy as np
from PIL import Image
H=lambda p: hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def export(render_dir,out,expected_receipt_sha,write_uint8=False):
 r=Path(render_dir);o=Path(out);c=r/'COMPLETE.json'
 if H(c)!=expected_receipt_sha or o.exists() or o.is_symlink() or not o.parent.is_dir():raise ValueError('complete receipt identity or output path mismatch')
 j=json.loads(c.read_bytes());need=j['schema']=='generic-plane-render-complete-v1' and j['raw_file']=='raw_float32_flat.npy' and j['all8_positive_file']=='all8_positive_flat.npy'
 if not need:raise ValueError('not an expected complete strict render')
 p=r/j['raw_file'];q=r/j['all8_positive_file']
 if p.is_symlink() or q.is_symlink() or H(p)!=j['raw_npy_sha256'] or H(q)!=j['positive_npy_sha256']:raise ValueError('input exact payload checksum mismatch')
 a=np.load(p,mmap_mode='r',allow_pickle=False);b=np.load(q,mmap_mode='r',allow_pickle=False)
 n=j['actual_samples'];rows=j['batch_shapes_offsets']
 if a.shape!=(n,) or b.shape!=(n,) or a.dtype!=np.dtype('<f4') or b.dtype!=np.bool_ or len(rows)!=j['actual_batches']:raise ValueError('input type/shape mismatch')
 # Require complete consistent H × W camera per depth row; not arbitrary flattened tile batches.
 shape=rows[0]['coordinate_shape'][:-1];off=0
 if len(shape)!=2 or not all(type(x)is int and x>0 for x in shape):raise ValueError('expected image-shaped coordinate batches')
 k=int(np.prod(shape))
 for i,x in enumerate(rows):
  if x['ordinal']!=i or x['coordinate_shape']!=shape+[3] or x['samples']!=k or x['flattened_output_offset']!=off:raise ValueError('irregular or noncontiguous depth batches')
  off+=k
 if off!=n:raise ValueError('incomplete depth sequence')
 stage=o.parent/('.'+o.name+'.incomplete-'+uuid.uuid4().hex);stage.mkdir()
 rawdir=stage/'surface_volume_float32';rawdir.mkdir();maskdir=stage/'all8_positive_by_depth';maskdir.mkdir()
 udir=stage/'surface_volume_uint8_truncated'
 if write_uint8:udir.mkdir()
 rawh=hashlib.sha256();maskh=hashlib.sha256();outrows=[]
 for i,x in enumerate(rows):
  s=slice(i*k,(i+1)*k);v=np.array(a[s].reshape(shape),dtype='<f4');m=np.array(b[s].reshape(shape),dtype=bool)
  if not np.isfinite(v).all() or np.any(v<0) or np.any(v>255):raise ValueError('invalid true measured raw values')
  rawh.update(v.tobytes());maskh.update(m.tobytes());f=rawdir/f'{i:03d}.tif';g=maskdir/f'{i:03d}.tif';Image.fromarray(v).save(f,compression='tiff_adobe_deflate');Image.fromarray(m.astype(np.uint8)*255).save(g,compression='tiff_adobe_deflate')
  with Image.open(f)as im:assert np.array_equal(np.array(im),v)
  with Image.open(g)as im:assert np.array_equal(np.array(im),m.astype(np.uint8)*255)
  o1={'ordinal':i,'coordinate_batch_sha':x['canonical_f64_le_sha256'],'float32_tiff_sha':H(f),'positive_tiff_sha':H(g)}
  if write_uint8:
   z=v.astype(np.uint8);f8=udir/f'{i:03d}.tif';Image.fromarray(z).save(f8,compression='tiff_adobe_deflate')
   with Image.open(f8)as im:assert np.array_equal(np.array(im),z)
   o1['explicit_truncated_uint8_tiff_sha']=H(f8)
  outrows.append(o1)
 if rawh.hexdigest()!=j['raw_float32_le_payload_sha256'] or maskh.hexdigest()!=j['positive_payload_sha256'] or H(c)!=expected_receipt_sha or H(p)!=j['raw_npy_sha256'] or H(q)!=j['positive_npy_sha256']:raise ValueError('actual ordered payload parity fails')
 out={'schema':'strict-regular-depth-tiff-export-v1','source_complete_receipt_sha':expected_receipt_sha,'ordered_batches':outrows,'shape_hw':shape,'depth_count':len(rows),'float32_payload_sha256':rawh.hexdigest(),'all8_positive_bool_payload_sha256':maskh.hexdigest(),'all_samples_genuinely_observed_by_input_contract':True,'uint8_truncation_explicitly_requested':write_uint8,'mask_is_measured_positivity_not_geometry_ink_or_recto':True,'no_new_geometry_calibration_or_readability_claim':True}
 (stage/'COMPLETE.json').write_text(json.dumps(out,indent=2)+'\n')
 if o.exists():raise ValueError('output appeared concurrently')
 stage.rename(o);return out
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--render-dir',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--expected-complete-sha',required=True);p.add_argument('--uint8-truncate',action='store_true');a=p.parse_args();print(export(a.render_dir,a.out,a.expected_complete_sha,a.uint8_truncate)['float32_payload_sha256'])
