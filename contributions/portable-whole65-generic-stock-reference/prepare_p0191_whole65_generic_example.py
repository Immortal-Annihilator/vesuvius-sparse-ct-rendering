"""Generate exact previously verified P0191 whole65 NPY batches and actual full-cache inventory.
Only caller-authorized retained originals. No download, no source selection, no ink inference.
"""
from pathlib import Path
import argparse,hashlib,json,sys,datetime
import numpy as np
HERE=Path(__file__).resolve().parent
def sha(x):return hashlib.sha256(x).hexdigest()
def H(p):return sha(p.read_bytes())
def need(ok,msg):
    if not ok:raise ValueError(msg)
def write(p,x):
    with p.open('x') as f:json.dump(x,f,indent=2);f.write('\n')
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--components',type=Path,required=True);a.add_argument('--work',type=Path,required=True)
    s=a.add_subparsers(dest='operation',required=True)
    g=s.add_parser('geometry');g.add_argument('--axis',type=Path,required=True);g.add_argument('--descriptor',type=Path,required=True)
    i=s.add_parser('inventory');i.add_argument('--originals',type=Path,required=True);i.add_argument('--plan',type=Path,required=True)
    x=a.parse_args();d=x.work.resolve();c=x.components.resolve()/'generic-sparse-plane-sampler'
    ids=json.loads((HERE/'P0191-EXPECTED-FIXTURE-IDENTITIES.json').read_bytes())
    # No remote source identity is used for fetching; all URLs are receipt identifiers only.
    axis_sha=ids['metadata']['axis']['sha256'];desc_sha=ids['metadata']['descriptor']['sha256'];desc_url=ids['metadata']['descriptor']['original_public_uri'];prefix=desc_url.removesuffix('.zarray')
    if x.operation=='geometry':
        axis=x.axis.resolve(strict=True);desc=x.descriptor.resolve(strict=True)
        need(H(axis)==axis_sha and H(desc)==desc_sha,'exact retained original axis/descriptor')
        d.mkdir(mode=0o700,exist_ok=False)
        (d/'native-2_.zarray.json').write_bytes(desc.read_bytes())
        a=np.array([[p[k]for k in 'xyz']for p in json.loads(axis.read_bytes())['control_points']],dtype=np.float64)
        need(np.all(np.diff(a[:,2])>0),'exact prior axis order')
        n=np.arange(-128,129,4);z=np.arange(9760,10209,4);u=np.arange(-768,769,4);th=np.deg2rad(285)+u/1792;cx=np.interp(z,a[:,2],a[:,0]);cy=np.interp(z,a[:,2],a[:,1])
        refs=[]
        for k,dep in enumerate(n):
            xx=cx[:,None]+(1792+dep)*np.cos(th)[None,:];yy=cy[:,None]+(1792+dep)*np.sin(th)[None,:];zz=np.broadcast_to(z[:,None],xx.shape)
            q=(np.stack([zz,yy,xx],axis=-1)-1.5)/4
            p=d/f'depth-{k:02d}.npy';np.save(p,q,allow_pickle=False);refs.append({'path':p.name,'sha256':H(p)})
        need(len(refs)==65,'whole fixed65')
        write(d/'batches.json',{'schema':'stored-zyx-npy-batches-v1','arrays':refs})
        prov={'scan_id':'PHerc0191/20250821151635','level':2,'stored_voxel_um':37.448,'coordinate_order':'ZYX','coordinate_units':'stored_voxel_center_index','geometry_declaration':f'Existing fixed actual P0191 radial engineering example: native axis SHA {axis_sha}, angles 285deg + tangent/1792 native; radius1792 + signed normal -128..128 native step4; Z9760..10208 step4 and tangent -768..768 step4; actual stored-center conversion (native ZYX -1.5)/4. Fixed raw field not a verified writing face or new text.'}
        write(d/'coframe.json',prov)
        write(d/'request.json',{'schema':'generic-stored-zyx-plane-request-v1','native':{'descriptor':{'path':'native-2_.zarray.json','sha256':desc_sha},'uri_prefix':prefix,'scan_id':prov['scan_id'],'level':2,'stored_voxel_um':37.448},'coordinate_provenance':{'path':'coframe.json','sha256':H(d/'coframe.json')},'limits':{'max_batch_points':100000,'max_total_samples':3000000,'max_source_bytes':12000000,'max_parts':16}})
        print('whole65 exact NPY manifest',H(d/'batches.json'),'request',H(d/'request.json'))
        return
    plan=x.plan.resolve(strict=True);planj=json.loads(plan.read_bytes());need(planj['total_samples']==2827825 and planj['exact_partial_bytes']==11583488 and planj['logical_full_same_keys_bytes']==20971520 and len(planj['ranges'])==11,'prior known full65 plan closure')
    true_keys={tuple(v['key']) for v in ids['exact_external_original_source_and_receipts']};need({tuple(r['key'])for r in planj['ranges']}==true_keys,'exact known full10 keys')
    originals=x.originals.resolve(strict=True);rows=[];local=[]
    for r in ids['exact_external_original_source_and_receipts']:
        b=originals/r['original_body_filename'];p=originals/r['original_receipt_filename']
        need(b.resolve()==b and p.resolve()==p and b.is_file() and p.is_file(),'exact original body and receipt paths')
        bb=b.read_bytes();rb=p.read_bytes();rr=json.loads(rb)
        need(len(bb)==2097152 and sha(bb)==r['original_body_sha256'] and sha(rb)==r['original_receipt_sha256'],'fresh local exact retained original bytes')
        need('"'+hashlib.md5(bb).hexdigest()+'"'==r['original_etag']==rr['etag'] and rr['http']==206 and rr['content_range']==r['actual_original_content_range'] and rr['url']==r['original_url'],'genuine old transport receipt preserved')
        rows.append({'key':r['key'],'range_inclusive':r['inclusive_range'],'body':{'path':str(b),'sha256':sha(bb)},'receipt':{'path':str(p),'sha256':sha(rb)}})
        local.append({'key':r['key'],'retained_original_body_sha256':sha(bb),'original_historical_receipt_sha256':sha(rb),'original_http':rr['http'],'original_content_range':rr['content_range'],'original_utc':rr['utc'],'fresh_local_SHA_and_MD5_verified':True,'fresh_local_verification_not_a_new_network_receipt':True,'bytes':len(bb)})
    write(d/'inventory.json',{'schema':'generic-plane-original-inventory-v1','plan_sha256':H(plan),'source_kind':'verified_actual_full_original_cache','rows':rows})
    write(d/'FRESH-LOCAL-ORIGINAL-CUSTODY-NO_NEW_HTTP.json',{'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'exact_plan_sha256':H(plan),'all10':local,'retained_complete_source_bytes':sum(r['bytes'] for r in local),'no_new_transport':True})
    print('full inventory',H(d/'inventory.json'),'fresh local verification',H(d/'FRESH-LOCAL-ORIGINAL-CUSTODY-NO_NEW_HTTP.json'))
if __name__=='__main__':main()
