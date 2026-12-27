"""Reproducible, offline real P0191 fixed camera example. No download or ink claim.
Use separately authenticated public axis and native Zarr descriptor matching fixed hashes.
"""
from pathlib import Path
import argparse, hashlib,json
import numpy as np
import strict_generic_plane as sg
HERE=Path(__file__).resolve().parent;CORE=HERE/'sparse_plane_sampler.py';H=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
AXIS_SHA='1fa00e25eedf3bd20d86b077afe91ec3edf184457cbf204700f5d06e1c832c25';DESC_SHA='5f445799c25b369ed0d7bbd5e8b7342e888a8d9e7c748973e92714b3032e3a44';SCAN='PHerc0191/20250821151635';PREFIX='https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0191/volumes/20250821151635-9.362um-1.2m-113keV-masked.zarr/2/'
def factory(axis):
 if H(axis)!=AXIS_SHA:raise ValueError('exact original axis identity mismatch')
 a=np.array([[p[k]for k in 'xyz']for p in json.loads(axis.read_bytes())['control_points']],dtype=np.float64)
 if not np.all(np.diff(a[:,2])>0):raise ValueError('invalid axis order')
 n=np.arange(-128,129,4);z=np.arange(9760,10209,4);u=np.arange(-768,769,4);th=np.deg2rad(285)+u/1792;cx=np.interp(z,a[:,2],a[:,0]);cy=np.interp(z,a[:,2],a[:,1])
 def batches():
  for dep in n:
   xx=cx[:,None]+(1792+dep)*np.cos(th)[None,:];yy=cy[:,None]+(1792+dep)*np.sin(th)[None,:];zz=np.broadcast_to(z[:,None],xx.shape);yield (np.stack([zz,yy,xx],axis=-1)-1.5)/4
 return batches

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--axis',type=Path,required=True);p.add_argument('--descriptor',type=Path,required=True);p.add_argument('--plan-directory',type=Path,required=True);p.add_argument('--inventory',type=Path);p.add_argument('--render-output',type=Path);a=p.parse_args();d=a.plan_directory.resolve();axis=a.axis.resolve();desc=a.descriptor.resolve();batches=factory(axis)
 if H(desc)!=DESC_SHA:raise ValueError('exact native stored level descriptor mismatch')
 req=d/'request.json';prov=d/'coframe.json';planp=d/'plan.json'
 if a.inventory is None:
  d.mkdir(exist_ok=False,parents=False);prov.write_text(json.dumps({'scan_id':SCAN,'level':2,'stored_voxel_um':37.448,'coordinate_order':'ZYX','coordinate_units':'stored_voxel_center_index','geometry_declaration':f'Existing fixed actual P0191 radial engineering example: native axis SHA {AXIS_SHA}, angles 285deg + tangent/1792 native; radius1792 + signed normal -128..128 native step4; Z9760..10208 step4 and tangent -768..768 step4; actual stored-center conversion (native ZYX -1.5)/4. Fixed raw field not a verified writing face or new text.'},indent=2)+'\n');req.write_text(json.dumps({'schema':sg.SCHEMA_REQUEST,'native':{'descriptor':{'path':str(desc),'sha256':DESC_SHA},'uri_prefix':PREFIX,'scan_id':SCAN,'level':2,'stored_voxel_um':37.448},'coordinate_provenance':{'path':prov.name,'sha256':H(prov)},'limits':{'max_batch_points':100000,'max_total_samples':3000000,'max_source_bytes':12000000,'max_parts':16}},indent=2)+'\n');plan,sha=sg.write_plan(req,batches,planp,CORE)
  expected=json.loads((HERE/'DEMO-EXPECTED-P0191-PUBLIC-SOURCE-PLAN.json').read_bytes())
  expected_ranges=sorted((tuple(v['key']),v['local_z_halfopen'][0]*16384,v['local_z_halfopen'][1]*16384-1) for v in expected['exact_local_derived_plan_parts'])
  actual_ranges=sorted((tuple(v['key']),*v['range_inclusive']) for v in plan['ranges'])
  if actual_ranges!=expected_ranges or plan['exact_partial_bytes']!=11583488 or plan['logical_full_same_keys_bytes']!=20971520 or len(plan['ranges'])!=11 or plan['total_samples']!=2827825:raise ValueError('fixed plan disagrees with actual verified demonstration')
  print('Plan SHA',sha,'samples',plan['total_samples'],'exact logical plane bytes',plan['exact_partial_bytes'],'full-key bytes',plan['logical_full_same_keys_bytes']);return
 if a.render_output is None:raise ValueError('inventory requires explicit new render-output path')
 result=sg.render(req,batches,planp,a.inventory.resolve(),a.render_output.resolve(),CORE)
 if result['raw_float32_le_payload_sha256']!='6adae4e2e43af7103e384cd8002dd2508f71cbc151c551cbf302c40dcbb87032':raise ValueError('fixed engineering reproduction differs; inspect output before using')
 print('verified actual output SHA',result['raw_float32_le_payload_sha256'])
if __name__=='__main__':main()
