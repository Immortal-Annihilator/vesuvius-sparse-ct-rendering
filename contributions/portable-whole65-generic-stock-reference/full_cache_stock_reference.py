"""Optimistic fully cached stock vc_reader reference; exact same coordinate/receipt/output workload.
Only complete authenticated originals, local hardlinks, no partial sparse staging or network.
"""
from pathlib import Path
import argparse,hashlib,io,json,os,resource,sys,tempfile,time,types
import numpy as np
def need(ok,msg):
    if not ok:raise ValueError(msg)
def H(b):return hashlib.sha256(b).hexdigest()
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ('components','request','batches','plan','inventory','out'):a.add_argument('--'+k,type=Path,required=True)
    arg=a.parse_args();begin=time.perf_counter();parts={};pinned={'sparse_plane_sampler.py':'f23dc13f4c15b869e06b396e8e0326f0a73df1822dbe78bba383702c1e7e655f','strict_generic_plane.py':'ebecd64e04d3a03a461da4d0c2d8a7313b111fe21380f236ba038549a914d76f'}
    root=arg.components.resolve()/'generic-sparse-plane-sampler'
    for name,h in pinned.items():
        p=root/name;b=p.read_bytes();need(H(b)==h,'exact component SHA');mod=types.ModuleType(p.stem);mod.__file__=str(p);need(p.stem not in sys.modules,'fresh exact modules');sys.modules[p.stem]=mod;exec(compile(b,str(p),'exec'),mod.__dict__);parts[p.stem]=mod
    sg=parts['strict_generic_plane'];core=parts['sparse_plane_sampler']
    cap=sg.MAX_BATCH_POINTS*3*8+65536
    mbytes,msig=sg.read_stable(arg.batches,sg.MAX_JSON);manifest=sg.strict_json(mbytes,'batch manifest');need(manifest['schema']=='stored-zyx-npy-batches-v1','literal batch schema')
    refs=[(sg.local_path(r['path'],arg.batches.parent),r['sha256']) for r in manifest['arrays']]
    def factory():
        need(sg.read_stable(arg.batches,sg.MAX_JSON)==(mbytes,msig),'unchanged batch manifest')
        for path,h in refs:
            b,_=sg.read_stable(path,cap);need(H(b)==h,'exact coordinate NPY SHA')
            f=io.BytesIO(b);q=np.load(f,allow_pickle=False);need(f.tell()==len(b),'literal sole NPY payload')
            yield q
    plan,reqchecks=sg.plan_from_batches(arg.request,factory,core);pb,ps=sg.read_stable(arg.plan,sg.MAX_JSON);need(pb==sg.canon(plan),'same exact predeclared coordinate plan')
    tplan=time.perf_counter()
    ib,isig=sg.read_stable(arg.inventory,sg.MAX_JSON);inv=sg.strict_json(ib,'same source inventory')
    need(inv['schema']==sg.SCHEMA_INVENTORY and inv['source_kind']=='verified_actual_full_original_cache' and inv['plan_sha256']==H(pb),'exact complete full-source inventory for plan')
    expected={tuple(r['key']) for r in plan['ranges']};need(len(expected)==len(inv['rows']),'exact required original body count')
    used={};paths=set();ordinals=set();checks=[];before_links={}
    for r in inv['rows']:
        k=tuple(r['key']);need(k in expected and k not in used and r['range_inclusive']==[0,sg.FULL-1],'exact full known key only')
        b,bb,bs,bh=sg.verify(r['body'],arg.inventory.parent,sg.FULL,'actual complete original')
        p,rb,rs,rh=sg.verify(r['receipt'],arg.inventory.parent,sg.MAX_JSON,'original transport receipt')
        need(b.resolve() not in paths and p.resolve() not in paths and b.resolve()!=p.resolve(),'distinct verified body/receipt paths');paths.update((b.resolve(),p.resolve()))
        rr=sg.strict_json(rb,'actual original receipt')
        url,etag,ordinal,http=sg.validate_receipt(rr,list(k),[0,sg.FULL-1],plan['native']['uri_prefix'],b,bb,bh,True)
        need(ordinal not in ordinals,'distinct receipt ordinal');ordinals.add(ordinal)
        used[k]=b;checks.extend(((b,bs,bh,sg.FULL),(p,rs,rh,sg.MAX_JSON)));before_links[b]=(bs,bh,b.stat().st_nlink)
    need(set(used)==expected,'no absent donor key in full baseline');tsource=time.perf_counter()
    from vc_reader.reader import open_zarr
    import vc_reader,vc_reader._reader as ext
    need(vc_reader.__version__=='0.1.0','exact supported stock version')
    out=arg.out.resolve();need(not out.exists() and out.parent.is_dir(),'fresh local output')
    dbytes=sg.read_stable(reqchecks[1][0],sg.MAX_JSON)[0];desc=json.loads(dbytes)
    n=plan['total_samples'];total=0;positive=0
    payload_bytes=0;logical=0;stage_alloc=0
    sample_s=0.;output_s=0.
    with tempfile.TemporaryDirectory(prefix='.full-cache-stock-reference-',dir=out.parent) as tmp:
        tmp=Path(tmp);stage=tmp/'full-store';stage.mkdir(mode=0o700);(stage/'.zarray').write_bytes(dbytes)
        for k,b in sorted(used.items()):
            dst=stage.joinpath(*map(str,k));dst.parent.mkdir(parents=True,exist_ok=True)
            # Optimistic actual full cache already present. Link verified bytes, never copy or pad.
            oldstamp,bh,nlink=before_links[b]
            os.link(b,dst)
            need(os.path.samefile(b,dst) and dst.stat().st_size==sg.FULL and b.stat().st_nlink==nlink+1,'exact full-cache link')
            bb,after=sg.read_stable(b,sg.FULL)
            need(after[:-1]==oldstamp[:-1] and H(bb)==bh,'only expected ctime changed under exact hardlink; full bytes stable')
            checks=[(p,after,h,cap) if p==b else (p,stamp,h,cap) for p,stamp,h,cap in checks]
            logical+=dst.stat().st_size;stage_alloc+=dst.stat().st_blocks*512
        need(payload_bytes==0 and logical==len(expected)*sg.FULL,'actual zero body-copy staging')
        td=time.perf_counter();raw=np.lib.format.open_memmap(tmp/'raw_f32.npy',mode='w+',dtype='<f4',shape=(n,));mask=np.lib.format.open_memmap(tmp/'all8_positive_bool.npy',mode='w+',dtype=bool,shape=(n,))
        reader=open_zarr(str(stage),threads=1)
        need(tuple(reader.shape)==tuple(plan['native']['shape_zyx']),'actual stock native shape')
        try:
            for i,a in enumerate(factory()):
                q,orig=sg.validated_batch(a,plan['native']['shape_zyx'],plan['native']['limits']['max_batch_points'])
                r=plan['coordinate_batches'][i]
                need(r['ordinal']==i and list(q.shape)==r['coordinate_shape'] and H(q.tobytes())==r['canonical_f64_le_sha256'] and orig==r['original_dtype'] and total==r['flattened_output_offset'],'exact same coordinate order')
                # Initial exact all-eight plan proved every used key exists. Recheck each batch subset.
                need(set(core.exact_planes(q,np.asarray(plan['native']['shape_zyx'],dtype=np.int64)))<=expected,'all-eight verified complete donor-key coverage')
                tic=time.perf_counter()
                f=np.floor(q).astype(np.int64)
                values=reader.read_points(f[...,None,:]+core.CORNERS)
                need(values.dtype==np.uint8 and values.shape==q.shape[:-1]+(8,),'actual literal all-eight donor values')
                pm=np.all(values>0,axis=-1)
                native=reader.sample(q.copy(),order=1,dtype=np.float64)
                need(native.dtype==np.float64 and native.shape==q.shape[:-1] and np.isfinite(native).all(),'actual stock float64 sample')
                val=native.astype('<f4');sample_s+=time.perf_counter()-tic
                tic=time.perf_counter();raw[total:total+val.size]=val.ravel();mask[total:total+val.size]=pm.ravel();total+=val.size;positive+=int(pm.sum());output_s+=time.perf_counter()-tic
            need(total==n,'whole fixed workload')
        finally:reader.close()
        te=time.perf_counter();raw.flush();mask.flush();rawsha=H(raw.tobytes());masksha=H(mask.tobytes());del raw,mask
        for path in (tmp/'raw_f32.npy',tmp/'all8_positive_bool.npy'):
            with path.open('rb') as f:os.fsync(f.fileno())
        # Revalidate complete source/receipt and input plan before completed output.
        final_plan,final_reqchecks=sg.plan_from_batches(arg.request,factory,core)
        need(sg.canon(final_plan)==pb and final_reqchecks==reqchecks,'same exact final coordinate re-plan and metadata')
        sg.check_again(reqchecks+checks+[(arg.plan,ps,H(pb),sg.MAX_JSON),(arg.inventory,isig,H(ib),sg.MAX_JSON),(arg.batches,msig,H(mbytes),sg.MAX_JSON)])
        need(H(core.__file__ and Path(core.__file__).read_bytes())==pinned['sparse_plane_sampler.py'],'exact component')
        raw2=np.load(tmp/'raw_f32.npy',mmap_mode='r');mask2=np.load(tmp/'all8_positive_bool.npy',mmap_mode='r')
        need(raw2.dtype==np.float32 and mask2.dtype==bool and raw2.shape==mask2.shape==(n,) and H(raw2.tobytes())==rawsha and H(mask2.tobytes())==masksha,'actual output readback')
        del raw2,mask2
        tfin=time.perf_counter()
        out.mkdir(mode=0o700)
        for name in ('raw_f32.npy','all8_positive_bool.npy'):os.rename(tmp/name,out/name)
        result={'schema':'full-cache-stock-local-authentic-reference-v1','plan_sha256':H(pb),'same_source_inventory_sha256':H(ib),'same_batch_manifest_sha256':H(mbytes),'samples':n,'actual_positive_count':positive,'raw_f32_sha256':rawsha,'all8_positive_bool_sha256':masksha,'same_full_source_bytes_verified':logical,'actual_extra_full_body_payload_bytes_written':payload_bytes,'existing_full_cache_blocks_bytes_referenced_not_new_allocation':stage_alloc,'timings_s':{'plan_and_geometry':tplan-begin,'source_verification':tsource-tplan,'full_local_link_stage':td-tsource,'native_mask_and_sample_compute':sample_s,'per_batch_output_copy':output_s,'all_batch_workload_wall':te-td,'output_flush_and_final_verification':tfin-te,'whole_wall_to_verified_output':tfin-begin},'maxrss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'native_extension_sha256':H(Path(ext.__file__).read_bytes()),'actual_native_version':vc_reader.__version__,'no_new_transport':True,'actual_linked_full_cache_not_speed_or_transfer_generalization':True}
        
    for b,(oldstamp,bh,nlink) in before_links.items():
        bb,after=sg.read_stable(b,sg.FULL);need(after[:-1]==oldstamp[:-1] and H(bb)==bh and b.stat().st_nlink==nlink,'temporary link removed and original bytes/identity preserved')
    result['timings_s']['whole_wall_after_link_cleanup_and_full_readback']=time.perf_counter()-begin
    result['controlled_link_ctime_refresh_and_postcleanup_original_hashes_verified']=True
    with (out/'COMPLETE.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
