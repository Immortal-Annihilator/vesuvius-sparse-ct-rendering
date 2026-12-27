"""Bind guarded compiled fixed renderer to the same strict portable receipt/plan API.
Only authenticated source inventories supplied by a trusted caller. No I/O on network.
"""
from pathlib import Path
import hashlib, json, shutil, tempfile, os
import strict_generic_plane as sg
from guarded_compiled_adapter import render_guarded

H=lambda p: hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()

def render(request_path,batch_factory,plan_path,inventory_path,out_dir,core_path):
    out=Path(out_dir)
    sg.need(not out.exists() and not out.is_symlink() and out.parent.is_dir(),'output existing or parent missing')
    core=sg.load_core(core_path);plan,reqchecks=sg.plan_from_batches(request_path,batch_factory,core);canonical=sg.canon(plan)
    pb,ps=sg.read_stable(Path(plan_path),sg.MAX_JSON);sg.need(pb==canonical,'recomputed immutable plan differs');ph=sg.HB(pb)
    n=plan['total_samples'];peak_bytes=5*n+2*plan['exact_partial_bytes']+2*1024**2
    sg.need(shutil.disk_usage(out.parent).free>=peak_bytes,'insufficient compiled carrier/output reserve')
    with tempfile.TemporaryDirectory(prefix='.strict-compiled-incomplete-',dir=out.parent) as tmp:
        d=Path(tmp);part=d/'local-slices';part.mkdir()
        records,rows,derivatives,checks,ih,kind=sg.parse_inventory(inventory_path,plan,ph,part)
        dp=reqchecks[1][0];descriptor=json.loads(dp.read_bytes())
        expected=[{'shape':x['coordinate_shape'],'sha':x['canonical_f64_le_sha256'],'n':x['samples']} for x in plan['coordinate_batches']]
        bank={}
        for v in plan['ranges']:
            a,b=v['local_Z_inclusive'];bank.setdefault(tuple(v['key']),set()).update(range(a,b+1))
        staged=d/'result';r=render_guarded(records,descriptor,batch_factory,expected,bank,d,out_dir=staged)
        fresh,freshcheck=sg.plan_from_batches(request_path,batch_factory,core)
        sg.need(sg.canon(fresh)==canonical and freshcheck==reqchecks,'request/coordinates/descriptor changed')
        sg.check_again(reqchecks+checks+[(Path(plan_path),ps,ph,sg.MAX_JSON)])
        sg.need(H(core_path)==sg.CORE_SHA,'immutable generic core changed')
        c=staged/'COMPLETE.json';j=json.loads(c.read_bytes());sg.need(j['samples']==n and j['raw_f32_sha256']==r['raw_f32_sha256'] and j['all8_positive_bool_sha256']==r['all8_positive_bool_sha256'],'fixed output receipt mismatch')
        j.update({'schema':'strict-guarded-compiled-plane-complete-v1','plan_sha256':ph,'source_inventory_sha256':ih,'source_kind':kind,'actual_original_receipts_consistency_rows':rows,'locally_derived_parts_not_network_receipts':derivatives,'exact_planned_plane_bytes':plan['exact_partial_bytes'],'logical_full_same_keys_bytes':plan['logical_full_same_keys_bytes'],'actual_source_carrier_bytes_verified':sum(x['actual_body_bytes'] for x in rows),'immutable_generic_core_sha256':sg.CORE_SHA,'source_authority_and_coframe_authenticity_external':True,'no_new_ink_or_geometry_claim':True})
        with c.open('w')as f:json.dump(j,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
        sg.need(not out.exists() and not out.is_symlink(),'output appeared concurrently');staged.rename(out)
        return j
