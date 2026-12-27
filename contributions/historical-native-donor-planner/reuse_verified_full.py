"""Offline verified full-original cache reuse for the historical native planner.

This separate CLI never claims HTTP206 or new transport. Use only a verified
historical source ledger and complete raw original H200 carriers. Caller must
establish source receipt authenticity, acquisition semantics, and permission.
"""
from pathlib import Path
import argparse, datetime as dt, hashlib, json, os, re, shutil, types, uuid
import numpy as np

SCHEMA = "historical-native-full-cache-reuse-v1"
FULL = 128 ** 3
STRICT_SHA = "c9ca66edac648e1051a2a415b4dc2c168cc0fbf3b8f9491852e6ef24befcdd7c"
MD5_ETAG = re.compile(r'"[0-9a-f]{32}"')
LEGACY_FIELDS = {"key", "url", "bytes", "sha256", "etag", "version"}
OPTIONAL_FIELDS = {"http", "content_range"}
# Load only reviewed exact beside-file wrapper, never ambient PYTHONPATH.
_WRAPPER = Path(__file__).with_name("strict_cli.py")
if _WRAPPER.is_symlink() or not _WRAPPER.is_file():
    raise ValueError("reviewed beside-file strict wrapper missing")
_wrapper_bytes = _WRAPPER.read_bytes()
if len(_wrapper_bytes) > 64*1024 or hashlib.sha256(_wrapper_bytes).hexdigest() != STRICT_SHA:
    raise ValueError("reviewed beside-file strict wrapper changed")
st = types.ModuleType("strict_cli_reviewed_full_cache")
st.__file__ = str(_WRAPPER)
exec(compile(_wrapper_bytes, str(_WRAPPER), "exec"), st.__dict__)
if hashlib.sha256(_WRAPPER.read_bytes()).hexdigest() != STRICT_SHA:
    raise ValueError("reviewed wrapper changed while loading")

def parse_full_inventory(path, plan, plan_sha):
    obj, invsha, invsig = st.read_json(path, "historical full original inventory")
    st.exact_keys(obj, {"schema", "plan_sha256", "source_kind", "source_ledger", "historical_acquisition_contract", "records"}, "historical full original inventory")
    st.require(obj["schema"] == SCHEMA and obj["plan_sha256"] == plan_sha and obj["source_kind"] == "caller_verified_historical_full_original_http200_contract", "wrong original full cache mode")
    base = path.parent
    ledger_path, ledger_bytes, ledger_sig = st.verified(obj["source_ledger"], base, st.MAX_JSON, "historical whole-object receipt ledger")
    ledger = st.json_strict(ledger_bytes, "historical receipt ledger")
    st.require(type(ledger) is list and 0 < len(ledger) <= st.MAX_PARTS * 16, "historical ledger must be bounded record list")
    contract = st.exact_keys(obj["historical_acquisition_contract"], {"declaration", "evidence"}, "source status contract")
    st.label(contract["declaration"], "explicit caller status evidence interpretation")
    st.require(type(contract["evidence"]) is list and 0 < len(contract["evidence"]) <= 16, "historical status evidence refs required")
    checks = [(ledger_path, st.sha_bytes(ledger_bytes), ledger_sig, st.MAX_JSON)]
    refs = []
    for ref in contract["evidence"]:
        p, b, sig = st.verified(ref, base, st.MAX_JSON, "caller historic status/acquisition evidence")
        refs.append({"sha256": st.sha_bytes(b), "filename": p.name})
        checks.append((p, st.sha_bytes(b), sig, st.MAX_JSON))
    expected = {tuple(r["key"]) for r in plan["ranges"]}
    rows = obj["records"]
    st.require(type(rows) is list and len(rows) == len(expected), "missing or extra full original keys")
    # Require exactly one literal existing source receipt per planned key in the
    # original ledger. Reject conflicting/duplicate entries, including a failed
    # or partial historical receipt with the same literal key.
    prefix = plan["native"]["uri_prefix"]
    planned_strings={"/".join(map(str,k)) for k in expected}
    planned_urls={prefix+k:k for k in planned_strings}
    selected_counts={k:0 for k in planned_strings}
    for item in ledger:
        if not isinstance(item,dict):
            continue
        key,url=item.get("key"),item.get("url")
        matched=set()
        if type(key) is str and key in selected_counts: matched.add(key)
        if type(url) is str and url in planned_urls: matched.add(planned_urls[url])
        for k in matched:selected_counts[k]+=1
    st.require(all(v==1 for v in selected_counts.values()),"missing/duplicate/ambiguous planned-key or URL historical receipt")
    seen, seen_ordinals, records, result = set(), set(), [], []
    for row in rows:
        st.exact_keys(row, {"key", "body", "ledger_ordinal"}, "full original inventory row")
        key = tuple(st.vector(row["key"], 3, "full original key", 0))
        st.require(key in expected and key not in seen, "unplanned/duplicate full original key")
        ordinal = st.integer(row["ledger_ordinal"], "historical ledger ordinal", 0, len(ledger)-1)
        st.require(ordinal not in seen_ordinals, "duplicate historical ledger ordinal")
        r = ledger[ordinal]
        st.require(isinstance(r,dict) and LEGACY_FIELDS <= set(r) <= LEGACY_FIELDS|OPTIONAL_FIELDS,"unsupported/ambiguous historical full receipt schema; never strip contradictory fields")
        keystr = "/".join(map(str, key))
        st.require(r.get("key") == keystr and r.get("url") == prefix + keystr, "historical original source key/URL mismatch")
        st.require(st.integer(r.get("bytes"), "historical original bytes", FULL, FULL) == FULL, "not whole original")
        # If status was recorded, reject anything except full 200; an absent status
        # remains absent. Evidence declaration does not magically prove HTTP.
        if "http" in r:
            st.require(st.integer(r["http"], "recorded original HTTP", 200, 200) == 200, "not original H200")
        st.require(r.get("content_range") is None, "partial receipt cannot be represented as full")
        digest = st.digest_text(r.get("sha256"), "historical original SHA")
        tag = r.get("etag")
        st.require(type(tag) is str and MD5_ETAG.fullmatch(tag) is not None, "strong single-part original MD5 ETag required")
        version = st.label(r.get("version"), "historical original version")
        p, b, sig = st.verified(row["body"], base, FULL, "retained original body")
        st.require(len(b) == FULL and st.sha_bytes(b) == digest and '"' + hashlib.md5(b).hexdigest() + '"' == tag, "full original body disagrees with historical receipt")
        records.append({"key": list(key), "range_inclusive": [0,FULL-1], "path": str(p), "sha256": digest, "url": r["url"], "etag": tag})
        result.append({"key": list(key),"url": r["url"],"historical_ledger_ordinal": ordinal,"original_body_sha256": digest,"original_bytes": FULL,"etag": tag,"original_version": version,"recorded_http": r.get("http"),"locally_reused_full_carrier": True})
        checks.append((p, digest, sig, FULL))
        seen.add(key);seen_ordinals.add(ordinal)
    st.require(seen == expected, "missing full source key")
    provenance = {"historical_ledger_sha256": st.sha_bytes(ledger_bytes),"caller_acquisition_contract_declaration": contract["declaration"],"caller_verified_evidence_refs": refs}
    return records, result, checks, invsha, invsig, provenance

def render_full(request_path, plan_path, inventory_path, out, core_path):
    st.require(not out.exists() and not out.is_symlink() and out.parent.is_dir(), "invalid/existing output")
    wrapper_path=Path(st.__file__).resolve()
    wrapper_bytes,wrapper_sig=st.read_stable(wrapper_path,64*1024)
    st.require(st.sha_bytes(wrapper_bytes)==STRICT_SHA,"reviewed strict wrapper differs")
    core = st.load_core(core_path)
    plan, xyz, scale, request_sig = st.prepare(request_path, core)
    b, psig = st.read_stable(plan_path, st.MAX_JSON)
    st.require(b == st.canonical(plan), "frozen plan mismatch")
    plan_sha = st.sha_bytes(b)
    records, rows, checks, invsha, invsig, provenance = parse_full_inventory(inventory_path, plan, plan_sha)
    st.require(shutil.disk_usage(out.parent).free >= plan["output_payload_bytes"] + 1024**2, "insufficient output reserve")
    # Avoid unbounded full-source file descriptors; same strict plan limits apply.
    try:
        import resource
        soft,_=resource.getrlimit(resource.RLIMIT_NOFILE)
        st.require(soft==resource.RLIM_INFINITY or 2*len(records)+64<=soft,"source fd reserve insufficient")
    except ImportError:
        st.require(len(records)<=256,"source fd fallback cap")
    literal = core.ExactLocalOriginalPlanes(records, tuple(plan["native"]["shape_zyx"]), plan["native"]["uri_prefix"])
    src = st.AuditedLocalSource(literal, plan["native"]["shape_zyx"], plan["ranges"])
    stage=out.parent/(f".{out.name}.incomplete-{uuid.uuid4().hex}")
    stage.mkdir(mode=0o700)
    try:
        npy=stage/"render.npy"; dest=np.lib.format.open_memmap(npy,mode="w+",dtype="u1",shape=tuple(plan["output_shape_zyx"]))
        y,x,h,w=plan["crop_yxhw"]; tile,depth,flip=plan["tile"],plan["depth"],plan["flip"];tiles=0
        for dy in range(0,h,tile):
            for dx in range(0,w,tile):
                th,tw=min(tile,h-dy),min(tile,w-dx)
                p,n=core.historical_camera(xyz,scale,y+dy,x+dx,th,tw);st.validate_camera(p,n,th,tw)
                a=core.render_exact_local(p,n,src,depth,flip);st.require(a.shape==(depth,th,tw) and a.dtype==np.dtype("uint8"),"invalid output tile")
                dest[:,dy:dy+th,dx:dx+tw]=a;tiles+=1
        dest.flush();del dest
        st.require(src.used==src.expected,"all8 donor plane audit mismatch")
        plan2,_,_,sig2=st.prepare(request_path,core)
        st.require(st.canonical(plan2)==b and sig2==request_sig,"source request/geometry changed")
        st.reverify(checks+[(plan_path,plan_sha,psig,st.MAX_JSON),(inventory_path,invsha,invsig,st.MAX_JSON),(wrapper_path,STRICT_SHA,wrapper_sig,64*1024)])
        st.require(st.sha_bytes(st.read_stable(core_path,64*1024)[0])==st.CORE_SHA,"immutable core changed")
        with npy.open("rb")as f: output_sha=hashlib.file_digest(f,"sha256").hexdigest()
        result={"schema":"historical-native-full-cache-render-terminal-v1","source_kind":"caller_verified_historical_whole_original_local_reuse_no_new_transport","utc":dt.datetime.now(dt.timezone.utc).isoformat(),"core_sha256":st.CORE_SHA,"strict_wrapper_sha256":STRICT_SHA,"plan_sha256":plan_sha,"inventory_sha256":invsha,"provenance":provenance,"exact_retained_full_receipts":rows,"actual_full_carrier_bytes_verified":len(records)*FULL,"exact_logical_planned_plane_bytes":plan["exact_partial_bytes"],"new_network_bytes":0,"actual_all8_donor_planes_match":True,"actual_donor_planes":len(src.used),"actual_tiles":tiles,"output_shape_zyx":plan["output_shape_zyx"],"output_file":npy.name,"output_sha256":output_sha,"no_h206_or_transport_or_ink_accuracy_claim":True}
        with (stage/"COMPLETE.json").open("xb")as f:f.write(st.canonical(result))
        st.require(not out.exists() and not out.is_symlink(),"output concurrently created")
        stage.rename(out);return result
    except BaseException as e:
        try:
            if (stage/"COMPLETE.json").is_file():(stage/"COMPLETE.json").rename(stage/"UNCOMMITTED-CHECKS.json")
            with (stage/"INCOMPLETE.json").open("xb")as f:f.write(st.canonical({"error_type":type(e).__name__,"error":str(e),"not_a_valid_output":True}))
        except OSError:pass
        raise

def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("request","plan","inventory","out"):a.add_argument("--"+k,type=Path,required=True)
    a.add_argument("--core",type=Path,default=Path(__file__).with_name("historical_native.py"))
    q=a.parse_args();print(json.dumps(render_full(q.request,q.plan,q.inventory,q.out,q.core),sort_keys=True))
if __name__=="__main__":main()
