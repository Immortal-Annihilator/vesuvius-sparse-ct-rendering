# Local coordinate → VCD3D inner chunks → authenticated shard byte ranges

This small pure local preplanner extends exact source selection to actual Zarr v3 VCD3D volumes. It is not a new codec or physical coframe, nor a workaround for route or access restrictions. The existing verified VCD3D descriptor/CRC/index/receipt helpers and shared sparse sampler supply the rest of the workflow. The new helper maps arbitrary caller-certified **stored ZYX** coordinates to every needed 64³ inner chunk, outer shard key and row-major inner index, including zero-weight trilinear donors. No default fill, no source authority or network operation.

```python
from vcd3d_coordinate_index_plan import coordinate_inner_keys
from verified_vcd3d_resume.index_layout import layout, parse_actual_tail

actual_layout = layout(actual_level_descriptor, exact_descriptor_sha256)
geometry_plan = coordinate_inner_keys(fixed_stored_coordinate_batches, actual_layout)
# For each planned outer shard, obtain/verify exact authorized stock size,
# strong ETag and actual original tail bytes/CRC with the existing receipt adapter.
# Parse only the already verified index and exact planned inner entries:
entries, groups, crc = parse_actual_tail(actual_verified_tail, actual_shard_size,
                                         actual_layout, geometry_plan['shards'][0]['inner'])
# Caller authenticates exact planned compressed byte ranges if permitted.
# Existing verified_selected_payloads + official decoder verifies per-inner output;
# SparseActualVolume samples verified decoded inner64 with explicit measured validity.
```

Supported only exact actual Zarr v3 uint8, `sharding_indexed`, 64³ inner, outer dimensions integer multiples of 64, index-end little-endian pairs + CRC32C, `vc-delta3d` official supported configuration. The inner `bytes` codec may omit its configuration/endian for `uint8` (which is one byte), or explicitly specify little or big endian. The multi-byte shard index must still explicitly specify little endian and CRC32C. These are exact accepted descriptor forms, not normalization of the original descriptor. The verified index and receipt APIs reject optimized Python (`-O` and `-OO`) because integrity checks require assertions enabled. Authoritative Zarr shard key is `c/z/y/x`; exact OME stored/native/world transform must be validated independently. This helper assumes stored-level coordinates, not native L0 or world units. The preplanner requires a complete all-eight logical coordinate bound; local sparse sampler can report missing/unsupported samples as NaN+false, not zeros. Provider-approved actual source receipt validation and official decoder are separate. Do not mix reconstructions or infer same physical sheet from known coordinate addresses.

## Actual prior source integration, not new transport

PHerc1203 alternative reconstruction `20261223201356`, level2, two genuine prior outer512³ shards, three actual selected compressed inner64 cubes. Exact three prior zero-shift 13³ control lattice centers, 6,591 already recorded samples. The generic coordinate preplan reproduced the earlier authorized exact three inner entries and two outer keys. Actual earlier H206 index tails 16,392 bytes and selected compressed bodies 273,773 bytes (290,165 aggregate original payload), compared with the same two advertised full shard lengths 14,592,461 bytes: 98.01% smaller logical source payload in this sparse control. No actual full-shard download baseline or latency result; no new H206 request in this integration. Reverified exact earlier actual H206 receipt/body hashes and CRC32C, official prior decoder output SHA for all three inner64, every 52,728 donor-value visit present, all 6,591 earlier zero-shift float64 values exact. Prior local canonical↔alternate physical coframe result remains OFF, no writing-surface/ink/new text or prize claim. This is a practical exact retained-data source-plan adapter, not general compression speed or scan equivalence.

Primary references: [Zarr v3 sharding-indexed specification](https://zarr-specs.readthedocs.io/en/latest/v3/codecs/sharding-indexed/index.html), [CRC32C specification](https://zarr-specs.readthedocs.io/en/latest/v3/codecs/crc32c/), [official vc-delta3d](https://github.com/ScrollPrize/vc-delta3d), existing team-authored validated VCD3D index and sparse local sampler. Open [VC3D #3150](https://github.com/ScrollPrize/villa/pull/3150) fixes catalog opening for VCD3D-only alternate volumes; this coordinate planner is distinct and does not resolve format discovery or physical registration. No publication or submission authorized.

For strict all-eight semantics use `strict_vcd3d_coordinate_contract.strict_inner_plan(batches, actual_layout)` and `strict_sample_all8(volume, stored_coords)` instead of calling the permissive sparse sampler directly. The strict wrapper validates authenticated parsed layout fields, numeric/nonboolean coordinate types and actual logical extent, demands every one of the eight verified decoded donor addresses even where interpolation weight is zero, and returns sampled values with actual all-eight-positive flag. Missing donor raises without output; real measured zero remains a valid sample. The strict wrapper was actually run on the same retained P1203 three inner cubes: all 6,591 old values exact, 6,579 all-eight-positive points (12 have genuine zero donor), a deliberately omitted true inner cube rejects. Independent original compressed/index reviewer validated every exact range, CRC and decoded SHA using native parser, six receipts and direct byte lookup. No new transport or physical inference.

Portable plan reproduction with independently authenticated public standard descriptor (no source requests):

```bash
python demo_fixed_P1203_vcd3d_plan.py --descriptor exact-level-zarr.json --output plan.json
```

This produces exactly the old fixed 6,591 stored coordinates' 3 inner entries in 2 outer shards and matches the [actual expected plan](ACTUAL-EXPECTED-P1203-THREE-INNER-COORDINATE-PLAN.json) byte-for-byte; the exact public original partial ranges and prior hashes are documented in [actual expected receipt plan](DEMO-EXPECTED-P1203-PUBLIC-SOURCE-RECEIPT-PLAN.json). The exact descriptor SHA and canonical volume are required; no silent substitute. Existing `verified_vcd3d_resume/` helpers are separate caller-verified receipt and index adapters, not a network downloader. `strict_vcd3d_coordinate_contract.py` verifies typed coordinate/layout semantics and measured support, not all external receipt authenticity or no-extra-cube inventory on its own. The user must pin and authenticate the exact source identities, coordinate frame, official decoder and source permissions, then use an exact trusted index/receipt adapter before populating the local sampler. An independently verified exact earlier decoder implementation supplied the actual reference output; no compiled binary is distributed here.

Local descriptor-schema and CRC regression (generated metadata only; no source access or CT values):

```bash
python contributions/vcd3d-coordinate-index-planner/tests/test_uint8_index_layout.py
```
