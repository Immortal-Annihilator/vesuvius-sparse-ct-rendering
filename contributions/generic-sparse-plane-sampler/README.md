# Exact sparse Z-plane sampler (local only)

This utility helps reduce the number of original serialized bytes needed for a known fixed trilinear sample geometry. It does not choose surfaces, perform network I/O, authenticate HTTP receipts, locate ink, fill holes, or authorize source access. Coordinates must already be in the actual **stored** level's ZYX voxel-index frame, including the correct pyramid scale and translation. Only raw, uncompressed C-order Zarr v2 `|u1` with 128³ stored chunks is supported. Preserve the authoritative original source identity, actual strong ETag and byte SHA; a locally cut piece is not a network receipt. Do not mix measured and unknown donors.

```python
import numpy as np
from sparse_plane_sampler import descriptor_shape, exact_planes, merge, intervals, LocalPlanes, sample

shape = descriptor_shape(actual_descriptor)  # actual original descriptor JSON
bank = {}
for q in fixed_coordinate_batches:  # each (..., 3) float64 stored ZYX
    merge(bank, exact_planes(q, shape))
for key, z0, z1 in intervals(bank):
    start, end = z0 * 16384, z1 * 16384 - 1  # inclusive byte range
    # separately authorize and authenticate original range; no network here

# caller-authenticated local regular files, each key and [z0,z1) exact
source = LocalPlanes(records, shape)  # records: [(key, z0, z1, path, sha256), ...]
for q in fixed_coordinate_batches:
    values_f32, all_eight_positive = sample(q, source)
```

The planner includes every one of the eight integer donor addresses, even if its interpolation weight is zero. Its local interval map checks declared SHA and complete literal serialized planes, rejects overlapping or missing records, and samples only within the actual logical shape. `all_eight_positive` refers to genuine acquired intensity values, not ink or surface identity. Caller retains immutable originals and verifies their authenticity independently; this simple local utility does not defend against a concurrent writer changing source files after validation. The original source scan, exact level descriptor, coordinate transform, receipt verification, bounded memory/storage, and the role of all acquired regions remain the caller's responsibility. The previously verified stricter historical renderer remains distinct for legacy author coordinate/normal conventions and uint8 output.

Actual known broad PHerc0191 lower CT camera (12.948 × 4.194 mm, native L2 37.448 µm, 65 depths) engineering validation: ten already-authenticated whole original H206 objects (20,971,520 bytes). Exact local whole versus derived sparse source (11,583,488 bytes) reproduced every 2,827,825 sampled float32 value exactly, all 22,622,600 corner donor-value visits and positive mask; zero difference from earlier independent original CT reconstruction. Logical within-chunk payload reduction 44.765625%. No new HTTP206 partial transfer was made for this test; network time, ink accuracy, same-sheet identity and new text were not demonstrated. This is separate from the historical P0211 actual direct partial-H206 control, where 43.75% fewer actual source bytes rendered exactly. PHerc0191 anatomical review abstained; the engineering check does not alter it.

Prior art: exact chunk prefetch already exists in ScrollPrize/villa PR #1905; the scope here is a strict arbitrary-coordinate local exact within-chunk Z-plane union, not the invention of chunk-aware rendering. Historical legacy coordinate compatibility was independently documented by andreaenea0 (MIT, commit dae89608440c0918f905f2c23fa2031224b46909) and ScrollPrize/villa issue #3093. This general sampler builds on the prior historical native planner design but does not implement its coordinate/normal convention. It is not a published contribution or prize entry.

## Portable real demonstration and separate strict wrapper

Use Python ≥3.11 (tested Python 3.12.16 / NumPy 2.3.5, Linux x86_64). Exact plan hash binds the request and its paths, so the complete plan file SHA may differ on another machine; canonical coordinate-batch hashes and exact ranges must agree. For standard raw Zarr v2 descriptors and explicit stored coordinates, use `strict_generic_plane.py` as documented in [strict usage](STRICT-GENERIC-PLANE-USAGE.md). The independently verified wrapper distinguishes one actual H206 range per immutable planned interval from independently authenticated full-original cache and local exact slices. It rehashes inputs and enforces exact source coverage; its coordinate factory must reproduce the same ordered batch hashes. It emits float32 flattened values and measured positivity, with batch shapes in the completed receipt. No new transport authority is conferred.

A fixed real reading-width field can be reproduced without human-selected pixels from the public axis and Zarr metadata in [expected source plan](DEMO-EXPECTED-P0191-PUBLIC-SOURCE-PLAN.json). Use lawful, independently verified source files only. The demo makes no network requests:

```bash
python demo_fixed_P0191_plan.py --axis PHerc0191_umbilicus.json \
    --descriptor native-2.zarray.json --plan-directory p0191-plan
# Independently acquire and verify exact planned originals only if authorized.
# Write inventory.json against the plan SHA per strict usage, with actual original receipts.
python demo_fixed_P0191_plan.py --axis PHerc0191_umbilicus.json \
    --descriptor native-2.zarray.json --plan-directory p0191-plan \
    --inventory inventory.json --render-output p0191-output
```

This portable example was actually run against the same ten verified full H206 native originals and reproduced the exact planned 11 intervals and output raw SHA `6adae4e2e43af7103e384cd8002dd2508f71cbc151c551cbf302c40dcbb87032`. It identifies no writing surface. [Portable integration proof](ACTUAL-PORTABLE-DEMO-REPRODUCTION-TERMINAL.json).

A separate independent reviewer also exercised the **same generic strict wrapper** with the genuinely received exact H206 native L0 partial body on a known historical PHerc0211 tile (the historical camera forms the supplied stored coordinates). 72 exact planes, range `688128–1867775`, 1,179,648 actual source bytes versus 2,097,152 for the same full chunk; generic float32 raw SHA `8057d4d3cc5a76036f0d7da6e560b27d14c4caf33c5e0bae81ad17fe17688cf8`, historical uint8 truncation then exactly matches all 114,688 prior independently verified values. No duplicate wire request, no change to the historical-coordinate convention, no actual new text. The 16 targeted artificial software-contract rejection checks also passed; these are correctness checks, not scientific outcomes.

Independent review confirmed the portable plan-only invocation reproduces every exact ordered coordinate-batch hash and all 11 ranges, matching both independently verified original receipt sets. The demo now additionally checks that all exact ranges equal the bundled expected range list before returning a plan. The mechanically revised plan-only invocation reproduced the earlier actual plan SHA; the original truthful full-cache rendering result and immutable sampler/strict wrapper are unchanged. See [mechanical plan check](ACTUAL-PORTABLE-DEMO-PLAN-REVIEW-DOC-MECHANICAL-V2.json). Do not count repeated donor-value visits as distinct physical voxels.

## Optional compact lookup and measured local comparison

`CompactPlanes(LocalPlanes(records, shape), max_data_bytes=128*1024**2)` copies only validated actual selected planes into one sorted lookup indexed by exact chunk/plane. It fails on missing donors instead of filling. The byte limit covers the raw compact plane array; small index and temporary coordinate arrays are additional. Use the ordinary memory-mapped sampler when the compact budget is too small. The interpolation order, input effective coordinate array, output float32 and genuine all-eight measured positivity contract are unchanged.

The actual fixed PHerc0191 whole65 camera was run for three matched full versus sparse render pairs. With the original generic sampler, full versus sparse copied 20,971,520 versus 11,583,488 original bytes (44.77% reduction); median warm local render was 2.333 versus 2.423 s, so no compute speedup from sparse transfer alone. With the optional compact sparse lookup, matched full baseline 2.240 versus 1.790 s, all 2,827,825 sampled values and masks bitwise identical on every run. A separate execution of the portable script reproduced the same hashes with medians 2.501 versus 1.633 s. These are local file, warm-cache, CPU measurements, not cold-disk or actual network speed, and not a comparison with optimized upstream C++.

Reproduce with the public fixed axis and descriptor documented above, and a JSON dictionary mapping every exact `source_originals[].key` in the supplied expected plan file to its local full byte-authenticated file:

```bash
python benchmark_fixed_P0191_compact.py --axis axis.json --descriptor .zarray   --full-inventory full-inventory.json --out result.json
```

All ten actual full source digests and the pinned final raw and measured-positivity digests are checked. Partial bytes in this benchmark are **locally derived** from verified full originals, not fresh HTTP bodies.

**Interoperability caveat:** the existing primary VC reader C++ packs coordinates into float32 relative to an integer origin. An independent actual fixed P0191 coordinate-only calculation found 35 of 2.83M points change a donor floor, though the exact all-eight union remains 707 planes/11 ranges (no additions/drops). Freeze *effective stored coordinates* for the caller's ABI first. The generic float64 interpolation with float32 output does not claim byte parity with upstream's local-f32 weight arithmetic, and rejects absent donors including zero-weight corners rather than filling them. No upstream C++ runtime benchmark or general coordinate-union equality is claimed.

### Reviewed compact V2 and ordered TIFF handoff

The compact API additionally requires a strictly positive integer raw-byte limit and literal integer donor coordinates (rejects fractional donors, NaN, bool and undersized budgets). The actual portable V2 benchmark again reproduced every value and mask over all three matched runs, median 2.287→1.687 s computation on local warm files (26.2% less). This is separate from network transfer and not an upstream speed comparison. The raw-plane cap excludes the small plane ID index and working arrays.

To deliver a regular image-shaped depth sequence from the complete strict render into a conventional TIFF-reading workflow, use:

```bash
python export_verified_depth_tiffs.py --render-dir completed-render   --expected-complete-sha <verified-receipt-sha> --out ordered-depth-tiffs
```

This checks complete source-render receipt and NPY identities, consistent equal camera shape/order, then writes lossless float32 TIFF frames and separate per-depth genuine all-eight positivity bitmaps. If an explicitly compatible downstream reader requires uint8, add `--uint8-truncate` to write a separate floor/truncation stack; do not silently substitute it for another model's normalization or historical ABI. The export does **not** create a tifxyz geometry, choose the correct recto, treat measured-zero as missing or create an ink mask. Verify reader-specific depth/physical spacing separately.

Actual P0191 whole65: 65 × 113 × 385 raw frames and corresponding masks reopened losslessly; hashes of all2,827,825 ordered float32 values and Boolean mask identical to the actual strict completed render. Optional 65 uint8 TIFFs independently round-trip the explicit truncation. No new network data, detector or writing-surface claim.
