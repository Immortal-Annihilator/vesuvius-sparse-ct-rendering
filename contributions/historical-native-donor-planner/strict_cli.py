#!/usr/bin/env python3
"""Local-only verified contract wrapper for the immutable historical-native core.

No network/transport, training, model, source election, labels, or implicit fill.
Receipts are checked for consistency; authenticity/authorization must be supplied by
an independent trusted source acquisition process. Artificial test mode is explicit.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import json
import math
import os
import re
import shutil
import stat
import types
import uuid
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np

CORE_SHA = "9880953071e2266a246449ecf1f72ba484eed0859e5850410901f850f2fa2bba"
SCHEMA_REQUEST = "historical-native-request-v1"
SCHEMA_PLAN = "historical-native-plan-v1"
SCHEMA_INVENTORY = "historical-native-receipts-v1"
BODY_BYTES = 128 ** 3
PLANE_BYTES = 128 ** 2
MAX_JSON = 8 * 1024 ** 2
MAX_GEOMETRY = 128 * 1024 ** 2
MAX_NATIVE_SHAPE = 2 ** 31 - 1
MAX_OUTPUT = 512 * 1024 ** 2
MAX_SOURCE = 1024 ** 2 * 1024
MAX_PARTS = 4096
MAX_TILES = 32768
MAX_TILE_SAMPLES = 1024 ** 2
HEX = re.compile(r"[0-9a-f]{64}\Z")
STRONG_ETAG = re.compile(r'"[\x21\x23-\x7e]+"\Z')
KEY = re.compile(r"(0|[1-9][0-9]*)/(0|[1-9][0-9]*)/(0|[1-9][0-9]*)\Z")


class ContractError(ValueError):
    pass


def require(c, msg):
    if not c:
        raise ContractError(msg)


def exact_keys(obj, names, name):
    require(isinstance(obj, dict) and set(obj) == set(names), f"{name}: exact fields required")
    return obj


def integer(v, name, minimum=0, maximum=None):
    require(type(v) is int and v >= minimum and (maximum is None or v <= maximum), f"{name}: exact integer outside contract")
    return v


def vector(v, n, name, minimum=0, maximum=None):
    require(type(v) is list and len(v) == n, f"{name}: literal integer list required")
    return [integer(q, name, minimum, maximum) for q in v]


def boolean(v, name):
    require(type(v) is bool, f"{name}: exact boolean required")
    return v


def number(v, name, positive=False):
    require(type(v) in (float, int) and math.isfinite(v) and (not positive or v > 0), f"{name}: invalid numeric value")
    return float(v)


def label(v, name):
    require(type(v) is str and bool(v.strip()) and not any(ord(c) < 32 or ord(c) == 127 for c in v), f"{name}: empty/invalid text")
    return v


def digest_text(v, name):
    require(type(v) is str and HEX.fullmatch(v) is not None, f"{name}: exact lowercase SHA256 required")
    return v


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def json_strict(b, name):
    def pairs(xs):
        d = {}
        for k, v in xs:
            require(k not in d, f"{name}: duplicate JSON key {k}")
            d[k] = v
        return d
    try:
        return json.loads(b, object_pairs_hook=pairs, parse_constant=lambda _: (_ for _ in ()).throw(ContractError(f"{name}: nonfinite JSON")))
    except (UnicodeError, json.JSONDecodeError) as e:
        raise ContractError(f"{name}: invalid JSON") from e


def signature(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def local_path(p, base):
    require(type(p) is str and bool(p), "local path required")
    path = Path(p)
    if not path.is_absolute():
        path = base / path
    # Do not silently follow a symlink carrier. Parent folders may be mounted.
    require(not path.is_symlink(), f"symlink carrier: {path.name}")
    return path


def read_stable(path, cap):
    require(not path.is_symlink(), f"symlink carrier: {path.name}")
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and 0 < before.st_size <= cap, f"invalid/oversize regular input: {path.name}")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(path, flags)
    try:
        with os.fdopen(fd, "rb", closefd=False) as f:
            require(signature(os.fstat(fd)) == signature(before), f"input replaced before open: {path.name}")
            b = f.read(cap + 1)
            after = os.fstat(fd)
        require(len(b) == before.st_size and signature(after) == signature(before) == signature(path.lstat()), f"input changed during read: {path.name}")
    finally:
        os.close(fd)
    return b, signature(before)


def verified(ref, base, cap, name):
    exact_keys(ref, {"path", "sha256"}, name)
    expect = digest_text(ref["sha256"], name)
    path = local_path(ref["path"], base)
    b, sig = read_stable(path, cap)
    require(sha_bytes(b) == expect, f"{name}: SHA256 mismatch")
    return path, b, sig


def read_json(path, name):
    b, sig = read_stable(path, MAX_JSON)
    return json_strict(b, name), sha_bytes(b), sig


def load_core(path):
    path = Path(path)
    b, _ = read_stable(path, 64 * 1024)
    require(sha_bytes(b) == CORE_SHA, "historical_native core byte SHA mismatch")
    # Execute only frozen wanted bytes, not an arbitrary module path/loader.
    m = types.ModuleType("immutable_historical_native")
    m.__file__ = str(path)
    exec(compile(b, str(path), "exec"), m.__dict__)
    return m


def uri_prefix(x):
    label(x, "native URI prefix")
    p = urlsplit(x)
    require(p.scheme == "https" and bool(p.hostname) and p.username is None and p.password is None and not p.query and not p.fragment and p.path.endswith("/0/") and "//" not in p.path and not any(k in (".", "..") for k in p.path.split("/")), "exact canonical native L0 https prefix required")
    return x


def decode_xyz(g, base):
    hashes = {}
    if g["format"] == "xyz_npy":
        _, b, _ = verified(g["xyz"], base, MAX_GEOMETRY, "XYZ NPY")
        a = np.load(io.BytesIO(b), allow_pickle=False)
        require(isinstance(a, np.ndarray) and a.dtype.kind == "f" and a.dtype.itemsize == 4, "exact float32 XYZ NPY required")
        hashes["xyz_npy_sha256"] = sha_bytes(b)
    elif g["format"] == "tifxyz":
        from PIL import Image
        exact_keys(g["xyz"], {"x", "y", "z"}, "TIFXYZ source triple")
        axes = []
        for k in "xyz":
            _, b, _ = verified(g["xyz"][k], base, MAX_GEOMETRY, f"{k} coordinate TIFF")
            with Image.open(io.BytesIO(b)) as im:
                require(im.format == "TIFF" and im.mode == "F" and im.n_frames == 1, "single float32 coordinate TIFF required")
                require(im.width * im.height * 12 <= MAX_GEOMETRY, "coordinate TIFF logical geometry cap")
                a0 = np.asarray(im)
                require(a0.ndim == 2 and a0.dtype.kind == "f" and a0.dtype.itemsize == 4, "coordinate TIFF type mismatch")
                axes.append(a0.copy())
            hashes[k + "_tiff_sha256"] = sha_bytes(b)
        require(axes[0].shape == axes[1].shape == axes[2].shape, "coordinate axis shape mismatch")
        a = np.stack(axes, axis=-1)
    else:
        raise ContractError("unsupported geometry encoding")
    require(a.ndim == 3 and a.shape[-1] == 3 and min(a.shape[:2]) >= 5 and a.nbytes <= MAX_GEOMETRY, "invalid XYZ shape")
    return np.array(a, dtype=np.float32, order="C", copy=True), hashes


def decode_mask(m, base, shape):
    kind = m.get("kind") if isinstance(m, dict) else None
    if kind == "absent_verified":
        exact_keys(m, {"kind"}, "absent author-mask declaration")
        return None, None
    exact_keys(m, {"kind", "file", "encoding", "valid_value"}, "author knot mask")
    require(kind == "binary_knot_valid_true", "unknown/output-pixel mask unsupported")
    _, b, _ = verified(m["file"], base, MAX_GEOMETRY, "author knot mask")
    value = integer(m["valid_value"], "mask valid value", 1, 255)
    require(value in (1, 255), "unknown binary mask value")
    if m["encoding"] == "npy":
        a = np.load(io.BytesIO(b), allow_pickle=False)
        require(isinstance(a, np.ndarray) and a.dtype.kind in ("b", "u") and a.dtype.itemsize == 1, "binary NPY mask required")
    elif m["encoding"] == "tiff":
        from PIL import Image
        with Image.open(io.BytesIO(b)) as im:
            require(im.format == "TIFF" and im.mode in ("1", "L") and im.n_frames == 1, "single binary/uint8 knot TIFF required")
            require(im.size == (shape[1], shape[0]), "author knot TIFF shape mismatch")
            a = np.asarray(im).copy()
    else:
        raise ContractError("unknown mask encoding")
    require(a.shape == shape and np.all((a == 0) | (a == value)), "mask lattice/values mismatch")
    return a == value, sha_bytes(b)


def validate_camera(p, n, h, w):
    require(p.shape == n.shape == (h, w, 3) and p.dtype == n.dtype == np.dtype("float32"), "historical camera shape/type mismatch")
    require(np.isfinite(p).all() and np.isfinite(n).all(), "nonfinite camera")
    require(np.allclose(np.linalg.norm(n.astype(np.float64), axis=-1), 1.0, rtol=0, atol=2e-6), "nonunit native normal")


def prepare(request_path, core):
    req, req_sha, req_sig = read_json(request_path, "request")
    base = request_path.parent
    exact_keys(req, {"schema", "native", "geometry", "crop", "limits"}, "request")
    require(req["schema"] == SCHEMA_REQUEST, "unknown request schema")
    na = exact_keys(req["native"], {"descriptor", "uri_prefix", "scan_id", "voxel_um"}, "native")
    pr = uri_prefix(na["uri_prefix"])
    scan = label(na["scan_id"], "native scan identity")
    pitch = number(na["voxel_um"], "native voxel um", True)
    _, db, _ = verified(na["descriptor"], base, MAX_JSON, "native Zarr descriptor")
    d = json_strict(db, "native Zarr descriptor")
    require(isinstance(d, dict) and all(k in d for k in ("zarr_format", "shape", "chunks", "dtype", "order", "compressor", "filters", "dimension_separator", "fill_value")), "incomplete native .zarray descriptor")
    require(integer(d["zarr_format"], "zarr format", 2, 2) == 2 and vector(d["chunks"], 3, "chunk shape", 128, 128) == [128] * 3 and d["dtype"] == "|u1" and d["order"] == "C" and d["compressor"] is None and d["filters"] in (None, []) and d["dimension_separator"] == "/", "unsupported native serialized layout")
    require(d["fill_value"] is None or (type(d["fill_value"]) is int and d["fill_value"] == 0), "unsupported native fill declaration")
    shape = vector(d["shape"], 3, "native ZYX shape", 2, MAX_NATIVE_SHAPE)
    chunk_count = math.prod((v + 127) // 128 for v in shape)
    require(chunk_count * 128 <= np.iinfo(np.int64).max, "native key encoding overflow")
    g = exact_keys(req["geometry"], {"format", "xyz", "meta", "provenance", "mask", "invalid_knots"}, "geometry")
    _, mb, _ = verified(g["meta"], base, MAX_JSON, "author meta")
    meta = json_strict(mb, "author meta")
    require(isinstance(meta, dict) and meta.get("format") == "tifxyz" and type(meta.get("scale")) is list and len(meta["scale"]) == 2, "author tifxyz meta/scale missing")
    sc = [number(v, "author scale", True) for v in meta["scale"]]
    scale = np.float32(sc[0])
    require(np.isfinite(scale) and scale > 0 and scale == np.float32(sc[1]), "non-square/invalid historical author scale")
    _, pb, _ = verified(g["provenance"], base, MAX_JSON, "author source/native coframe provenance")
    prov = exact_keys(json_strict(pb, "geometry provenance"), {"native_scan_id", "voxel_um", "xyz_order", "source_declaration", "author_mask_kind", "invalid_knots"}, "geometry provenance")
    require(label(prov["native_scan_id"], "authored native scan") == scan and number(prov["voxel_um"], "authored native pitch", True) == pitch and prov["xyz_order"] == "XYZ", "author geometry/native coframe mismatch")
    label(prov["source_declaration"], "author source/mask semantic provenance")
    require(isinstance(g["mask"], dict) and prov["author_mask_kind"] == g["mask"].get("kind") and prov["invalid_knots"] == g["invalid_knots"] and g["invalid_knots"] in ("negative_or_nonfinite", "negative_nonfinite_or_zero_xyz"), "invalid-knot or author mask semantics unresolved")
    xyz, xyz_hashes = decode_xyz(g, base)
    mask, mask_sha = decode_mask(g["mask"], base, xyz.shape[:2])
    finite_nonnegative = np.isfinite(xyz).all(-1) & (xyz >= 0).all(-1)
    valid = finite_nonnegative.copy()
    if g["invalid_knots"] == "negative_nonfinite_or_zero_xyz":
        valid &= (xyz != 0).any(-1)
    if mask is not None:
        valid &= mask
    # Preserve invalidity rather than sampling normals from outside the logical native volume.
    outside = valid & ~(xyz < np.asarray(shape[::-1], dtype=np.float64)).all(-1)
    valid &= ~outside
    require(valid.any(), "no usable original author knots")
    xyz[~valid] = -1
    c = exact_keys(req["crop"], {"yxhw", "depth", "flip", "tile"}, "crop")
    crop = vector(c["yxhw"], 4, "crop YXHW", 0, MAX_NATIVE_SHAPE)
    y, x, h, w = crop
    require(h >= 1 and w >= 1 and y + h <= MAX_NATIVE_SHAPE and x + w <= MAX_NATIVE_SHAPE, "empty/invalid crop")
    depth = integer(c["depth"], "depth", 1, 128)
    flip = boolean(c["flip"], "flip")
    tile = integer(c["tile"], "tile", 1, 128)
    lim = exact_keys(req["limits"], {"max_output_bytes", "max_partial_bytes", "max_parts"}, "resource limits")
    require(depth * h * w <= integer(lim["max_output_bytes"], "output cap", 1, MAX_OUTPUT), "output resource cap exceeded")
    max_source = integer(lim["max_partial_bytes"], "source cap", PLANE_BYTES, MAX_SOURCE)
    max_parts = integer(lim["max_parts"], "part count cap", 1, MAX_PARTS)
    require(((h + tile - 1) // tile) * ((w + tile - 1) // tile) <= MAX_TILES and depth * min(tile, h) * min(tile, w) <= MAX_TILE_SAMPLES, "tile-work resource cap exceeded")
    # Tilewise strict preflight; exact immutable camera/required_planes/range_plan.
    bank = {}
    for dy in range(0, h, tile):
        for dx in range(0, w, tile):
            th, tw = min(tile, h - dy), min(tile, w - dx)
            p, n = core.historical_camera(xyz, scale, y + dy, x + dx, th, tw)
            validate_camera(p, n, th, tw)
            q = core.required_planes(p, n, shape, depth, flip)
            for k, v in q.items():
                bank.setdefault(k, set()).update(v)
            require(len(bank) <= max_parts and sum(len(v) for v in bank.values()) * PLANE_BYTES <= max_source, "exact source resource cap exceeded during planning")
    source_ranges = core.range_plan(bank)
    actual_bytes = sum(r["bytes"] for r in source_ranges)
    require(bool(bank) and 0 < len(source_ranges) <= max_parts and 0 < actual_bytes <= max_source, "empty or excessive exact source plan")
    plan = {"schema": SCHEMA_PLAN, "core_sha256": CORE_SHA, "request_sha256": req_sha,
            "native": {"scan_id": scan, "voxel_um": pitch, "shape_zyx": shape, "uri_prefix": pr, "descriptor_sha256": sha_bytes(db), "layout": "zarr_v2_raw_u8_C_128cube_slash"},
            "geometry": {"source_hashes": xyz_hashes, "meta_sha256": sha_bytes(mb), "provenance_sha256": sha_bytes(pb), "mask_kind": g["mask"]["kind"], "mask_sha256": mask_sha, "invalid_knots": g["invalid_knots"], "scale_float32": float(scale), "logical_valid_knots": int(valid.sum()), "source_outside_logical_knots_excluded": int(outside.sum()), "camera_xyz_masked_sha256": sha_bytes(xyz.tobytes(order="C"))},
            "crop_yxhw": crop, "depth": depth, "flip": flip, "tile": tile, "output_dtype": "|u1", "output_shape_zyx": [depth, h, w], "output_payload_bytes": depth * h * w,
            "exact_all_eight_l0_key_count": len(bank), "exact_partial_range_count": len(source_ranges), "exact_partial_bytes": actual_bytes, "logical_full_same_keys_bytes": len(bank) * BODY_BYTES, "ranges": source_ranges,
            "scope": "offline exact address plan only; not source authority or a scientific reading"}
    return plan, xyz, scale, req_sig


def plan_only(request_path, output, core_path):
    core = load_core(core_path)
    plan, _, _, _ = prepare(request_path, core)
    out = canonical(plan)
    with output.open("xb") as f:
        f.write(out)
    return plan, sha_bytes(out)


def parse_inventory(inv_path, plan, plan_sha, fixture):
    obj, invsha, invsig = read_json(inv_path, "receipt inventory")
    exact_keys(obj, {"schema", "plan_sha256", "source_kind", "records"}, "receipt inventory")
    expectkind = "artificial_software_fixture" if fixture else "actual_h206_exact_partial"
    require(obj["schema"] == SCHEMA_INVENTORY and obj["plan_sha256"] == plan_sha and obj["source_kind"] == expectkind, "wrong plan/source mode; fixture cannot masquerade as actual")
    rows = obj["records"]
    require(type(rows) is list and len(rows) == plan["exact_partial_range_count"], "missing/extra source record")
    planned = {(tuple(q["key"]), tuple(q["range_inclusive"])): q for q in plan["ranges"]}
    records, checks, public_rows = [], [], []
    used, ordinals, etags = set(), set(), {}
    prefix = plan["native"]["uri_prefix"]
    for row in rows:
        exact_keys(row, {"body", "receipt"}, "source inventory record")
        rpath, rb, rsig = verified(row["receipt"], inv_path.parent, MAX_JSON, "transport receipt")
        r = json_strict(rb, "transport receipt")
        require(isinstance(r, dict), "receipt object required")
        require((r.get("fixture_only") is True) if fixture else ("fixture_only" not in r), "artificial receipt mode mismatch")
        url = label(r.get("url"), "receipt URL")
        require(url.startswith(prefix) and KEY.fullmatch(url[len(prefix):]) is not None, "receipt URI not exact native key")
        k = tuple(int(s) for s in url[len(prefix):].split("/"))
        bounds = tuple(vector(r.get("range_inclusive"), 2, "receipt inclusive byte range", 0, BODY_BYTES - 1))
        lo, hi = bounds
        require(lo <= hi and lo % PLANE_BYTES == 0 and (hi + 1) % PLANE_BYTES == 0, "not exact serialized plane interval")
        key = (k, bounds)
        require(key in planned and key not in used, "unplanned/duplicate original source interval")
        require(r.get("key") == urlsplit(url).path.lstrip("/"), "receipt source object key mismatch")
        require(integer(r.get("http"), "receipt HTTP status", 206, 206) == 206 and r.get("content_range") == f"bytes {lo}-{hi}/{BODY_BYTES}", "actual exact H206 Content-Range required")
        require(integer(r.get("bytes"), "receipt body bytes", 1, BODY_BYTES) == hi - lo + 1 == planned[key]["bytes"], "range length mismatch")
        require(r.get("exact_authenticated_uncoded_partial") is True or (bounds == (0, BODY_BYTES - 1) and r.get("whole_measured_original_identity") is True), "no uncoded authenticated partial receipt")
        etag = r.get("etag")
        require(type(etag) is str and STRONG_ETAG.fullmatch(etag) is not None, "strong quoted ETag required")
        require(etags.get(url, etag) == etag, "mixed immutable ETag for same source object")
        etags[url] = etag
        ordinal = integer(r.get("ordinal"), "source ordinal", 0)
        require(ordinal not in ordinals, "duplicate source receipt ordinal")
        ordinals.add(ordinal)
        try:
            utc = dt.datetime.fromisoformat(label(r.get("utc"), "transport UTC").replace("Z", "+00:00"))
        except (ValueError, OverflowError) as e:
            raise ContractError("invalid transport UTC") from e
        require(utc.tzinfo is not None and utc.utcoffset() == dt.timedelta(0), "receipt UTC must be timezone aware UTC")
        bpath, b, bsig = verified(row["body"], inv_path.parent, BODY_BYTES, "literal original body")
        digest = digest_text(r.get("sha256"), "receipt original SHA")
        require(len(b) == hi - lo + 1 and sha_bytes(b) == digest and r.get("filename") == bpath.name, "body/receipt identity mismatch")
        records.append({"key": list(k), "range_inclusive": list(bounds), "path": str(bpath), "sha256": digest, "url": url, "etag": etag})
        public_rows.append({"key": list(k), "range_inclusive": list(bounds), "url": url, "etag": etag, "body_sha256": digest, "transport_receipt_sha256": sha_bytes(rb), "bytes": len(b), "ordinal": ordinal})
        checks.extend([(bpath, digest, bsig, BODY_BYTES), (rpath, sha_bytes(rb), rsig, MAX_JSON)])
        used.add(key)
    require(used == set(planned), "missing exact source interval")
    require(sum(r["bytes"] for r in public_rows) == plan["exact_partial_bytes"], "exact planned byte parity failure")
    return records, public_rows, checks, invsha, invsig


def reverify(checks):
    for p, sha, sig, cap in checks:
        b, second = read_stable(p, cap)
        require(sig == second and sha_bytes(b) == sha, f"immutable input changed: {p.name}")


class AuditedLocalSource:
    """Independent integer address ledger around immutable core's literal reader."""

    def __init__(self, source, shape, ranges):
        self.source = source
        self.shape = np.asarray(shape, dtype=np.int64)
        self.grid = (self.shape + 127) // 128
        self.expected = set()
        for r in ranges:
            z, y, x = r["key"]
            c = ((z * int(self.grid[1]) + y) * int(self.grid[2]) + x) * 128
            low, high = r["local_Z_inclusive"]
            self.expected.update(range(c + low, c + high + 1))
        self.used = set()

    def take(self, addresses):
        a = np.asarray(addresses)
        require(a.dtype.kind in "iu" and a.shape[-1:] == (3,) and np.all(a >= 0) and np.all(a < self.shape), "literal addressed integer ZYX required")
        zz, yy, xx = (a[..., i].astype(np.int64) for i in range(3))
        codes = (((zz // 128) * self.grid[1] + yy // 128) * self.grid[2] + xx // 128) * 128 + zz % 128
        actual = set(map(int, np.unique(codes)))
        require(actual <= self.expected, "address outside immutable exact plane plan")
        result = self.source.take(a)
        self.used.update(actual)
        return result


def render_only(request_path, plan_path, inventory_path, out, core_path, fixture=False):
    require(not out.exists() and not out.is_symlink(), "output already exists")
    require(out.parent.is_dir(), "output parent directory absent")
    core = load_core(core_path)
    plan, xyz, scale, request_sig = prepare(request_path, core)
    expected = canonical(plan)
    b, psig = read_stable(plan_path, MAX_JSON)
    require(b == expected, "frozen plan differs from independently recomputed exact plan")
    plan_sha = sha_bytes(b)
    records, rows, checks, invsha, invsig = parse_inventory(inventory_path, plan, plan_sha, fixture)
    require(shutil.disk_usage(out.parent).free >= plan["output_payload_bytes"] + 1024 ** 2, "insufficient output disk reserve")
    try:
        import resource
        soft, _ = resource.getrlimit(resource.RLIMIT_NOFILE)
        require(soft == resource.RLIM_INFINITY or 2 * len(records) + 64 <= soft, "source mapping file-descriptor reserve insufficient")
    except ImportError:
        require(len(records) <= 256, "source mapping file-descriptor fallback cap")
    # The core validates original body SHA/ranges again before mapping. No network.
    literal = core.ExactLocalOriginalPlanes(records, tuple(plan["native"]["shape_zyx"]), plan["native"]["uri_prefix"])
    src = AuditedLocalSource(literal, plan["native"]["shape_zyx"], plan["ranges"])
    stage = out.parent / (f".{out.name}.incomplete-{uuid.uuid4().hex}")
    stage.mkdir(mode=0o700)
    tile_count = 0
    try:
        npy = stage / "render.npy"
        dest = np.lib.format.open_memmap(npy, mode="w+", dtype="u1", shape=tuple(plan["output_shape_zyx"]))
        y, x, h, w = plan["crop_yxhw"]
        tile, depth, flip = plan["tile"], plan["depth"], plan["flip"]
        actual_zeros = 0
        for dy in range(0, h, tile):
            for dx in range(0, w, tile):
                th, tw = min(tile, h - dy), min(tile, w - dx)
                p, n = core.historical_camera(xyz, scale, y + dy, x + dx, th, tw)
                validate_camera(p, n, th, tw)
                a = core.render_exact_local(p, n, src, depth, flip)
                require(a.shape == (depth, th, tw) and a.dtype == np.dtype("uint8"), "invalid rendered tile")
                dest[:, dy:dy + th, dx:dx + tw] = a
                actual_zeros += int(np.count_nonzero(a == 0))
                tile_count += 1
        dest.flush()
        del dest
        require(src.used == src.expected, "literal all8 addressed plane set differs from immutable plan")
        # All original inputs remain exactly verified across execution. Recompute plan again
        # to rehash author geometry/meta/mask/native descriptor; detect ordinary local mutation.
        plan2, _, _, reqsig2 = prepare(request_path, core)
        require(canonical(plan2) == expected and reqsig2 == request_sig, "request/geometry/descriptor changed during render")
        reverify(checks + [(plan_path, plan_sha, psig, MAX_JSON), (inventory_path, invsha, invsig, MAX_JSON)])
        require(sha_bytes(read_stable(Path(core_path), 64 * 1024)[0]) == CORE_SHA, "immutable core file changed")
        with npy.open("rb") as f:
            final_sha = hashlib.file_digest(f, "sha256").hexdigest()
        result = {"schema": "historical-native-render-terminal-v1", "source_kind": "artificial_software_contract_only_no_scientific_evidence" if fixture else "caller_supplied_consistent_exact_h206_receipts_no_network_by_wrapper", "utc": dt.datetime.now(dt.timezone.utc).isoformat(), "core_sha256": CORE_SHA, "plan_sha256": plan_sha, "receipt_inventory_sha256": invsha, "exact_original_receipts": rows, "actual_literal_source_carrier_bytes_verified": plan["exact_partial_bytes"], "logical_full_same_keys_bytes": plan["logical_full_same_keys_bytes"], "complete_tiles": tile_count, "actual_all_output_samples_addressed": True, "actual_exact_address_plane_set_matches_plan": True, "actual_exact_donor_planes": len(src.used), "actual_literal_uint8_zero_samples": actual_zeros, "output_shape_zyx": plan["output_shape_zyx"], "output_dtype": "|u1", "output_file": npy.name, "output_sha256": final_sha, "output_file_bytes": npy.stat().st_size, "receipt_authenticity_and_source_authority_external": True, "no_ink_or_geometry_accuracy_or_reading_claim": True}
        with (stage / "COMPLETE.json").open("xb") as f:
            f.write(canonical(result))
        require(not out.exists() and not out.is_symlink(), "output created concurrently")
        stage.rename(out)
        return result
    except BaseException as e:
        # Never present a completed output after any failure. Preserve diagnostic stage.
        # If commit rename failed, preserve the internal proof without a complete marker.
        try:
            if (stage / "COMPLETE.json").is_file():
                (stage / "COMPLETE.json").rename(stage / "UNCOMMITTED-CHECKS.json")
            with (stage / "INCOMPLETE.json").open("xb") as f:
                f.write(canonical({"complete_tiles_before_stop": tile_count, "error_type": type(e).__name__, "error": str(e), "not_a_valid_output": True}))
        except OSError:
            pass
        raise


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    for name in ("plan", "render"):
        sp = sub.add_parser(name)
        sp.add_argument("--core", type=Path, default=Path(__file__).with_name("historical_native.py"))
        sp.add_argument("--request", type=Path, required=True)
        sp.add_argument("--out", type=Path, required=True)
        if name == "render":
            sp.add_argument("--plan", type=Path, required=True)
            sp.add_argument("--inventory", type=Path, required=True)
            sp.add_argument("--software-contract-fixture", action="store_true", help="explicit artificial test only; never research evidence")
    a = ap.parse_args()
    if a.command == "plan":
        p, h = plan_only(a.request, a.out, a.core)
        print(json.dumps({"plan_sha256": h, "planned_parts": p["exact_partial_range_count"], "planned_bytes": p["exact_partial_bytes"], "no_network": True}, sort_keys=True))
    else:
        r = render_only(a.request, a.plan, a.inventory, a.out, a.core, a.software_contract_fixture)
        print(json.dumps({"output_sha256": r["output_sha256"], "complete_tiles": r["complete_tiles"], "source_kind": r["source_kind"], "no_network": True}, sort_keys=True))


if __name__ == "__main__":
    main()
