"""Export measured, guarded native fixed camera to ordered TIFF using strict exporter.
The output is a fixed coordinate render; positivity is not an ink or geometry mask.
Use monotonically ordered physical depth batches from a known caller camera only.
"""
from pathlib import Path
import hashlib, json, os, tempfile, argparse
import numpy as np
from export_verified_depth_tiffs import export, H

def export_guarded(render_dir, out, expected_receipt_sha, write_uint8=False):
    r=Path(render_dir);o=Path(out);c=r/'COMPLETE.json'
    if c.is_symlink() or H(c)!=expected_receipt_sha or o.exists() or o.is_symlink() or not o.parent.is_dir():raise ValueError('guarded receipt identity or output path mismatch')
    j=json.loads(c.read_bytes());p=r/'raw_f32.npy';m=r/'all8_positive_bool.npy'
    if not (j['all8_exact_plane_union_and_batch_hashes_verified'] is True and j['output_is_fixed_coordinates_only'] is True and j['upstream_float64_then_float32'] is True):raise ValueError('not verified compiled fixed rendering')
    if p.is_symlink() or m.is_symlink() or H(p)!=j['raw_npy_sha256'] or H(m)!=j['mask_npy_sha256']:raise ValueError('guarded local output changed')
    rows=[];offset=0
    for i,b in enumerate(j['batches']):
        sh=b['stored_coordinate_shape'];n=int(np.prod(sh[:-1]));h=b['coordinate_f64_sha256']
        if len(sh)!=3 or sh[-1]!=3 or b['raw_shape']!=sh[:-1] or b['flat_start']!=offset or b['flat_stop']!=offset+n or len(h)!=64:raise ValueError('invalid fixed camera batch')
        rows.append({'ordinal':i,'coordinate_shape':sh,'samples':n,'flattened_output_offset':offset,'canonical_f64_le_sha256':h});offset+=n
    if offset!=j['samples']:raise ValueError('fixed camera coverage mismatch')
    with tempfile.TemporaryDirectory(prefix='.verified-compiled-export-bridge-',dir=o.parent) as tmp:
        d=Path(tmp);os.link(p,d/'raw_float32_flat.npy');os.link(m,d/'all8_positive_flat.npy')
        bridge={'schema':'generic-plane-render-complete-v1','raw_file':'raw_float32_flat.npy','all8_positive_file':'all8_positive_flat.npy','raw_npy_sha256':j['raw_npy_sha256'],'positive_npy_sha256':j['mask_npy_sha256'],'actual_samples':offset,'actual_batches':len(rows),'batch_shapes_offsets':rows,'raw_float32_le_payload_sha256':j['raw_f32_sha256'],'positive_payload_sha256':j['all8_positive_bool_sha256'],'origin_backend':'guarded compiled upstream float64 then float32','guarded_origin_complete_receipt_sha256':expected_receipt_sha}
        q=d/'COMPLETE.json';q.write_text(json.dumps(bridge,indent=2)+'\n');bh=H(q)
        staged_tiffs=d/'export-verified'
        result=export(d,staged_tiffs,bh,write_uint8=write_uint8)
        if H(c)!=expected_receipt_sha or H(p)!=j['raw_npy_sha256'] or H(m)!=j['mask_npy_sha256']:raise ValueError('guarded render source changed during TIFF export')
        # Save explicit original identity as additional receipt; no data duplication.
        z={'guarded_source_complete_sha256':expected_receipt_sha,'transient_bridge_complete_sha256':bh,'ordered_TIFF_complete_sha256':H(staged_tiffs/'COMPLETE.json'),'compiled_backend_float64_then_float32':True,'ordered_depth_caller_contract':True,'no_new_geometry_or_ink_claim':True}
        (staged_tiffs/'GUARDED-ORIGIN.json').write_text(json.dumps(z,indent=2)+'\n')
        if o.exists() or o.is_symlink():raise ValueError('fixed output appeared concurrently')
        staged_tiffs.rename(o)
        return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--render-dir',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--expected-complete-sha',required=True);p.add_argument('--uint8-truncate',action='store_true');a=p.parse_args();print(export_guarded(a.render_dir,a.out,a.expected_complete_sha,a.uint8_truncate)['float32_payload_sha256'])
