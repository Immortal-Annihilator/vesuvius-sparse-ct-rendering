"""Artificial software contract tests only: no scroll data, network, reading or science."""
from __future__ import annotations

import copy
import hashlib
import itertools
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import strict_cli as m

CORE = Path(__file__).with_name("historical_native.py")
if not CORE.is_file():
    # Private review location, before root stages alongside immutable core.
    ROOT = Path(__file__).resolve().parents[2]
    CORE = ROOT / "vesuvius_prize_stage/next/contributions/historical-native-donor-planner/historical_native.py"


def pattern(z, y, x):
    return ((3 * z + 5 * y + 7 * x) % 251).astype("uint8")


def ref(p):
    return {"path": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}


def put(p, obj):
    p.write_bytes(m.canonical(obj))
    return ref(p)


class Fixture:
    def __init__(self, base, tile=2, depth=4, flip=True, mode="regular", encoding="xyz_npy", with_mask=False):
        self.base = base
        base.mkdir()
        yy, xx = np.indices((8, 8), dtype=np.float32)
        xyz = np.stack((119.25 + 4 * xx, 119.5 + 4 * yy, np.full_like(xx, 127.25)), axis=-1).astype("float32")
        crop = [1, 1, 4, 4]
        if mode == "zero_corner":
            xyz = np.stack((121 + 4 * xx, 121 + 4 * yy, np.full_like(xx, 127)), axis=-1).astype("float32")
            crop, depth = [1, 1, 1, 1], 1
        elif mode == "split_planes":
            xyz = np.stack((10 + 3 * xx, 20 + 3 * yy, 1 + 20 * xx), axis=-1).astype("float32")
            crop, depth = [1, 1, 1, 2], 1
            # Unused far-right out-of-logical knots would be excluded, used middle valid.
        self.xyz = xyz
        self.shape = (256, 256, 256)
        self.prefix = "https://example.invalid/artificial/native/0/"
        self.request_path = base / "request.json"
        self.plan_path = base / "plan.json"
        self.inventory_path = base / "inventory.json"
        self.out = base / "complete"
        self.desc = {"zarr_format": 2, "shape": list(self.shape), "chunks": [128] * 3, "dtype": "|u1", "compressor": None, "filters": None, "order": "C", "dimension_separator": "/", "fill_value": 0}
        desc_ref = put(base / "native.zarray.json", self.desc)
        meta_ref = put(base / "meta.json", {"format": "tifxyz", "scale": [1.0, 1.0]})
        if encoding == "xyz_npy":
            np.save(base / "xyz.npy", xyz, allow_pickle=False)
            xyz_ref = ref(base / "xyz.npy")
        else:
            from PIL import Image
            xyz_ref = {}
            for i, k in enumerate("xyz"):
                p = base / f"{k}.tif"
                Image.fromarray(xyz[..., i]).save(p)
                xyz_ref[k] = ref(p)
        mask = {"kind": "absent_verified"}
        if with_mask:
            p = base / "mask.npy"
            np.save(p, np.ones(xyz.shape[:2], dtype=np.uint8), allow_pickle=False)
            mask = {"kind": "binary_knot_valid_true", "file": ref(p), "encoding": "npy", "valid_value": 1}
        provenance = {"native_scan_id": "artificial-fixture-01", "voxel_um": 9.362, "xyz_order": "XYZ", "source_declaration": "ARTIFICIAL CONTRACT FIXTURE, NO SCIENTIFIC SOURCE", "author_mask_kind": mask["kind"], "invalid_knots": "negative_or_nonfinite"}
        prov_ref = put(base / "provenance.json", provenance)
        self.request = {"schema": m.SCHEMA_REQUEST, "native": {"descriptor": desc_ref, "uri_prefix": self.prefix, "scan_id": "artificial-fixture-01", "voxel_um": 9.362}, "geometry": {"format": encoding, "xyz": xyz_ref, "meta": meta_ref, "provenance": prov_ref, "mask": mask, "invalid_knots": "negative_or_nonfinite"}, "crop": {"yxhw": crop, "depth": depth, "flip": flip, "tile": tile}, "limits": {"max_output_bytes": 1024 * 1024, "max_partial_bytes": 8 * 1024 * 1024, "max_parts": 32}}
        self.write_request()

    def write_request(self):
        put(self.request_path, self.request)

    def plan(self):
        self.p, self.psha = m.plan_only(self.request_path, self.plan_path, CORE)
        return self.p

    def sources(self):
        rows = []
        for i, q in enumerate(self.p["ranges"]):
            z, y, x = q["key"]
            l, u = q["local_Z_inclusive"]
            a = pattern(np.arange(z * 128 + l, z * 128 + u + 1, dtype=np.int64)[:, None, None], np.arange(y * 128, (y + 1) * 128, dtype=np.int64)[None, :, None], np.arange(x * 128, (x + 1) * 128, dtype=np.int64)[None, None, :])
            body = self.base / f"body-{i}.u8"
            body.write_bytes(a.tobytes(order="C"))
            lo, hi = q["range_inclusive"]
            url = self.prefix + "/".join(map(str, q["key"]))
            r = {"fixture_only": True, "bytes": q["bytes"], "content_range": f"bytes {lo}-{hi}/{m.BODY_BYTES}", "etag": f'"software-fixture-{z}-{y}-{x}"', "exact_authenticated_uncoded_partial": True, "filename": body.name, "http": 206, "key": url.removeprefix("https://example.invalid/"), "ordinal": i, "range_inclusive": [lo, hi], "sha256": ref(body)["sha256"], "url": url, "utc": "2026-01-01T00:00:00+00:00", "whole_measured_original_identity": False}
            receipt = self.base / f"receipt-{i}.json"
            rows.append({"body": ref(body), "receipt": put(receipt, r)})
        self.inventory = {"schema": m.SCHEMA_INVENTORY, "plan_sha256": self.psha, "source_kind": "artificial_software_fixture", "records": rows}
        self.write_inventory()
        return self.inventory

    def write_inventory(self):
        put(self.inventory_path, self.inventory)

    def edit_receipt(self, i, **changes):
        rr = self.inventory["records"][i]
        p = self.base / rr["receipt"]["path"]
        r = json.loads(p.read_bytes())
        r.update(changes)
        rr["receipt"] = put(p, r)
        self.write_inventory()

    def render(self, fixture=True):
        return m.render_only(self.request_path, self.plan_path, self.inventory_path, self.out, CORE, fixture)


class StrictContracts(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.base = Path(self.t.name)
        self.n = 0

    def tearDown(self):
        self.t.cleanup()

    def fixture(self, **kw):
        self.n += 1
        return Fixture(self.base / str(self.n), **kw)

    def test_exact_immutable_core_and_tiled_asymmetric_hand_reference(self):
        a, b = self.fixture(tile=2, with_mask=True), self.fixture(tile=4, encoding="tifxyz")
        pa, pb = a.plan(), b.plan()
        self.assertEqual(pa["ranges"], pb["ranges"])
        self.assertEqual(pa["exact_all_eight_l0_key_count"], 8)
        core = m.load_core(CORE)
        self.assertEqual(pa["ranges"], core.plan_whole(a.xyz, 1, 1, 1, 4, 4, a.shape, 4, True, 2)["ranges"])
        for f in (a, b):
            f.sources()
            r = f.render()
            self.assertTrue(r["actual_exact_address_plane_set_matches_plan"])
            self.assertEqual(r["source_kind"], "artificial_software_contract_only_no_scientific_evidence")
            self.assertTrue((f.out / "COMPLETE.json").is_file())
        out = np.load(a.out / "render.npy", allow_pickle=False)
        np.testing.assert_array_equal(out, np.load(b.out / "render.npy", allow_pickle=False))
        # Independent mathematical expected flat chart: no core.camera or core.take.
        expected = np.empty((4, 4, 4), dtype="uint8")
        for d, j, i in itertools.product(range(4), range(4), range(4)):
            pt = np.array([127.25 + (1.5 - d), 119.5 + 4 * (j + 1.5), 119.25 + 4 * (i + 1.5)], dtype=np.float64)
            fl = np.floor(pt).astype(int)
            frac = pt - fl
            val = 0.
            for e in itertools.product([0, 1], repeat=3):
                k = fl + np.array(e)
                val += np.prod(np.where(e, frac, 1. - frac)) * int((3*k[0]+5*k[1]+7*k[2]) % 251)
            expected[d, j, i] = np.uint8(np.float32(val))
        np.testing.assert_array_equal(out, expected)

    def test_odd_depth_and_opposite_signed_order(self):
        a, b = self.fixture(depth=5, flip=True), self.fixture(depth=5, flip=False)
        for f in (a, b):
            f.plan(); f.sources(); f.render()
        aa, bb = [np.load(f.out / "render.npy", allow_pickle=False) for f in (a, b)]
        np.testing.assert_array_equal(aa, bb[::-1])
        self.assertFalse(np.array_equal(aa, bb))

    def test_zero_weight_donor_is_still_required(self):
        f = self.fixture(mode="zero_corner")
        p = f.plan()
        self.assertEqual(p["exact_all_eight_l0_key_count"], 8)
        f.sources()
        # Floor is exactly (127,127,127); far positive corner has zero weight.
        i = next(i for i, q in enumerate(p["ranges"]) if q["key"] == [1, 1, 1])
        f.inventory["records"].pop(i); f.write_inventory()
        with self.assertRaisesRegex(m.ContractError, "missing/extra"):
            f.render()
        self.assertFalse(f.out.exists())

    def test_mixed_version_same_object_partial_intervals(self):
        f = self.fixture(mode="split_planes")
        p = f.plan(); f.sources()
        self.assertEqual(p["exact_all_eight_l0_key_count"], 1)
        self.assertEqual(p["exact_partial_range_count"], 2)
        f.edit_receipt(1, etag='"different-version"')
        with self.assertRaisesRegex(m.ContractError, "mixed immutable ETag"):
            f.render()
        self.assertFalse(f.out.exists())

    def test_invalid_integer_crop_shape_layout_and_resource(self):
        variants = [
            lambda f: f.request["crop"].update(yxhw=[1, 1, -1, 2]),
            lambda f: f.request["crop"].update(yxhw=[1, 1, 0, 2]),
            lambda f: f.request["crop"].update(yxhw=[1, 1, 1.5, 2]),
            lambda f: f.request["crop"].update(depth=2.5),
            lambda f: f.request["crop"].update(depth=True),
            lambda f: f.request["crop"].update(flip=1),
            lambda f: f.request["crop"].update(tile=0),
            lambda f: f.request["limits"].update(max_output_bytes=1),
            lambda f: f.request["native"].update(uri_prefix="https://example.invalid/native/1/"),
        ]
        for change in variants:
            f = self.fixture(); change(f); f.write_request()
            with self.assertRaises(ValueError):
                f.plan()
            self.assertFalse(f.plan_path.exists())
        for field, val in [("shape", [256.5, 256, 256]), ("chunks", [128, 128, 64]), ("compressor", {"id": "gzip"}), ("filters", [{"id": "delta"}]), ("order", "F"), ("dtype", "<u2"), ("dimension_separator", ".")]:
            f = self.fixture(); f.desc[field] = val; f.request["native"]["descriptor"] = put(f.base / "native.zarray.json", f.desc); f.write_request()
            with self.assertRaises(ValueError):
                f.plan()
        with self.assertRaisesRegex(m.ContractError, "nonunit"):
            m.validate_camera(np.zeros((1, 1, 3), dtype="f4"), np.array([[[0., 0., 2.]]], dtype="f4"), 1, 1)

    def test_geometry_coframe_unknown_mask_and_actual_invalid_knot(self):
        f = self.fixture(); p = f.base / "provenance.json"; q = json.loads(p.read_bytes()); q["native_scan_id"] = "different-scan"; f.request["geometry"]["provenance"] = put(p, q); f.write_request()
        with self.assertRaisesRegex(m.ContractError, "coframe mismatch"):
            f.plan()
        f = self.fixture(); f.request["geometry"]["mask"] = {"kind": "unknown"}; f.write_request()
        with self.assertRaises(ValueError):
            f.plan()
        f = self.fixture(with_mask=True); p = f.base / "mask.npy"; np.save(p, np.ones((4, 4), dtype="u1"), allow_pickle=False); f.request["geometry"]["mask"]["file"] = ref(p); f.write_request()
        with self.assertRaisesRegex(m.ContractError, "mask lattice"):
            f.plan()
        f = self.fixture(with_mask=True); p = f.base / "mask.npy"; a = np.ones((8, 8), dtype="u1"); a[2, 2] = 0; np.save(p, a, allow_pickle=False); f.request["geometry"]["mask"]["file"] = ref(p); f.write_request()
        with self.assertRaisesRegex(ValueError, "invalid author grid knot"):
            f.plan()

    def test_receipt_malformed_uri_etag_range_hash_and_fixture(self):
        variants = [
            ({"etag": 'W/"weak"'}, "strong quoted"),
            ({"http": 200}, "exact integer"),
            ({"content_range": "bytes 0-5/2097152"}, "Content-Range"),
            ({"sha256": "0" * 64}, "body/receipt"),
            ({"url": "https://example.invalid/artificial/native/1/0/0/0"}, "exact native key"),
            ({"range_inclusive": [1, 16384]}, "serialized plane"),
            ({"range_inclusive": [0.0, 16383]}, "exact integer"),
            ({"exact_authenticated_uncoded_partial": False}, "uncoded authenticated"),
            ({"key": "wrong"}, "object key"),
            ({"utc": "2026-01-01T01:00:00+01:00"}, "receipt UTC"),
        ]
        for update, error in variants:
            f = self.fixture(mode="zero_corner"); f.plan(); f.sources(); f.edit_receipt(0, **update)
            with self.assertRaisesRegex(ValueError, error):
                f.render()
            self.assertFalse(f.out.exists())
        f = self.fixture(mode="zero_corner"); f.plan(); f.sources()
        with self.assertRaisesRegex(m.ContractError, "fixture cannot masquerade"):
            f.render(fixture=False)
        self.assertFalse(f.out.exists())
        f = self.fixture(mode="zero_corner"); f.plan(); f.sources(); f.inventory["records"].append(f.inventory["records"][0]); f.write_inventory()
        with self.assertRaisesRegex(m.ContractError, "missing/extra"):
            f.render()
        self.assertFalse(f.out.exists())

    def test_plan_mismatch_mutated_body_and_incomplete_output(self):
        f = self.fixture(mode="zero_corner"); f.plan(); f.sources(); f.plan_path.write_bytes(f.plan_path.read_bytes() + b" ")
        with self.assertRaisesRegex(m.ContractError, "frozen plan differs"):
            f.render()
        self.assertFalse(f.out.exists())
        f = self.fixture(mode="zero_corner"); f.plan(); f.sources()
        p = f.base / f.inventory["records"][0]["body"]["path"]
        raw = p.read_bytes(); p.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
        with self.assertRaisesRegex(m.ContractError, "original body: SHA256 mismatch"):
            f.render()
        self.assertFalse(f.out.exists())
        f = self.fixture(mode="zero_corner"); f.plan(); f.sources()
        p = f.base / f.inventory["records"][0]["body"]["path"]
        original = m.reverify
        def changed(checks):
            raw = p.read_bytes(); p.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
            return original(checks)
        with patch.object(m, "reverify", side_effect=changed), self.assertRaisesRegex(m.ContractError, "immutable input changed"):
            f.render()
        self.assertFalse(f.out.exists())
        stage = next(f.base.glob(".complete.incomplete-*"))
        self.assertTrue((stage / "INCOMPLETE.json").is_file())
        self.assertFalse((stage / "COMPLETE.json").exists())

    def test_symlink_carrier_and_wrong_core_fail_closed(self):
        f = self.fixture(mode="zero_corner"); f.plan(); f.sources()
        p = f.base / f.inventory["records"][0]["body"]["path"]
        target = f.base / "relocated-body.u8"; p.rename(target); p.symlink_to(target)
        with self.assertRaisesRegex(m.ContractError, "symlink carrier"):
            f.render()
        self.assertFalse(f.out.exists())
        bad = f.base / "wrong_core.py"; bad.write_bytes(b"not the immutable historical native core")
        with self.assertRaisesRegex(m.ContractError, "core byte SHA mismatch"):
            m.load_core(bad)

    def test_explicit_literal_zero_record_not_missing(self):
        f = self.fixture(mode="zero_corner"); f.plan(); f.sources()
        # Deliberately artificial observed-zero exact byte bodies, not absence/fill.
        for i, row in enumerate(f.inventory["records"]):
            p = f.base / row["body"]["path"]
            p.write_bytes(bytes(p.stat().st_size))
            row["body"] = ref(p)
            f.edit_receipt(i, sha256=row["body"]["sha256"])
        r = f.render()
        self.assertEqual(r["actual_literal_uint8_zero_samples"], 1)
        self.assertTrue(r["actual_all_output_samples_addressed"])
        self.assertEqual(int(np.load(f.out / "render.npy", allow_pickle=False)[0, 0, 0]), 0)


if __name__ == "__main__":
    unittest.main()
