# Strict generic native-level exact-plane planner / renderer (private candidate)
This is a reusable **offline** contract for arbitrary, caller-certified stored-grid ZYX coordinates. It does not choose surfaces, authorize sources, fetch bytes, infer a native transform, or authenticate remote transport. Use only actual independently verified source identities/roles and geometry coframe, with the exact native **stored level**. It wraps immutable `sparse_plane_sampler.py` SHA-256 `f23dc13f4c15b869e06b396e8e0326f0a73df1822dbe78bba383702c1e7e655f` without changing that tested core. `strict_generic_plane.py` SHA-256 `ebecd64e04d3a03a461da4d0c2d8a7313b111fe21380f236ba038549a914d76f`. Separate from the prior historical tifxyz ABI, which constructs coordinates using documented old half-center/nearest-knot normals and uint8 truncation. Here output is float32 trilinear (not historical author-compatible uint8 by itself).

## Usage (programmatic API, deterministic batch factory)
```python
from pathlib import Path
import numpy as np
import strict_generic_plane as sg

# Caller-certified, hash-bound, already registered native stored-level ZYX positions.
# q_*.npy are your own authorized numerical coordinates, not opaque source or labels.
# A factory must yield EXACTLY the same ordered arrays on each invocation.
coordinate_files = [Path('q_000.npy'), Path('q_001.npy')]
def batches():
    for p in coordinate_files:
        yield np.load(p, allow_pickle=False)

plan, plan_sha = sg.write_plan(Path('request.json'), batches,
                               Path('plan.json'), Path('sparse_plane_sampler.py'))
# Independently acquire/verify ONLY the exact planned source intervals, if authorized.
# This library performs NO network or authorization. Or provide exact verified full originals.
result = sg.render(Path('request.json'), batches, Path('plan.json'),
                   Path('inventory.json'), Path('completed-output'),
                   Path('sparse_plane_sampler.py'))
```

### `request.json`
```json
{
  "schema": "generic-stored-zyx-plane-request-v1",
  "native": {
    "descriptor": {"path": "exact-level-zarray.json", "sha256": "EXACT_LOWERCASE_64_HEX_SHA256"},
    "uri_prefix": "https://your-authorized-host.example/actual/scan/2/",
    "scan_id": "exact native specimen and acquisition identity",
    "level": 2,
    "stored_voxel_um": 37.448
  },
  "coordinate_provenance": {"path": "coframe.json", "sha256": "EXACT_LOWERCASE_64_HEX_SHA256"},
  "limits": {
    "max_batch_points": 100000,
    "max_total_samples": 3000000,
    "max_source_bytes": 12000000,
    "max_parts": 16
  }
}
```
All placeholders above are illustrative, not receipts or authorization. The native descriptor must be actual Zarr v2, uncompressed C-order uint8, 128³ chunks, slash separators, integer shape >=2, optional zero/null fill declaration. This library never actually fills absent voxels, including datasets whose declaration is zero. `coframe.json` exact fields `scan_id`, `level`, `stored_voxel_um`, `coordinate_order`=`ZYX`, `coordinate_units`=`stored_voxel_center_index`, `geometry_declaration` (describe real verified origin, transforms, hashes, role, mask convention and derivation). `stored_voxel_um` is metadata, no rescaling. E.g. for centered L2 from native XYZ if verified block-center convention, convert to stored ZYX using `(Q_native[..., ::-1] - 1.5) / 4`; other levels or transforms require the exact actual metadata, never infer from these numbers. The coframe declaration is caller-certified; equality of strings cannot establish physical alignment. Ref paths relative to request folder or absolute. Reject symlink leaf, nonregular, oversized or mutable file. Limits apply to batch/total samples and exact planned partial bytes; full-cache mode additionally reads exactly one complete 2MiB carrier per required key, never extras, hard global 1GiB source cap.

Each coordinate batch must have nonempty shape `(..., 3)`, float32 or float64, finite stored ZYX, and floor+all8 donors within logical shape. All batches have canonical float64 little-endian bytes hashed in ordinal order, with original dtype, shape, output offset and sample count bound in plan. No mask fill or arbitrary snapping; if your intended coordinate set has unknown/invalid points, fail closed instead of silently turning these into numerical zeros. Callers must preselect explicit real known coordinates with independent validity/provenance (not inferred reading). Geometry selector not included. Array factory invocation repeats planning and rendering; it must reproduce exact same values and metadata. Output flattened float32 little-endian `raw_float32_flat.npy`, bool `all8_positive_flat.npy` (all eight original donors >0, not an ink label; measured zeros still valid), and exact complete receipt. Recover the shape of each batch from `batch_shapes_offsets` and reshape without changing order. No interpolation across missing original storage. Output names committed atomically only after complete expected plane set, exact input rechecks and all batches; a failed stage is labelled `INCOMPLETE.json`, not a result. Atomic naming is not a storage durability guarantee; preserve actual version-pinned archival hashes externally.

### `inventory.json`
Exact keys: `schema`=`generic-plane-original-inventory-v1`, `plan_sha256` exact generated plan SHA, `source_kind` exactly one of:
- `actual_exact_h206_ranges`: **one actual source receipt and exact regular carrier per immutable planned inclusive interval**, no missing/extra/overlap/duplicate, exact HTTP206/Content-Range total2MiB, canonical key/URL, length, strong ETag and original SHA. Original full 2MiB planned intervals additionally need actual one-part MD5 ETag hash. No fabricated receipt, no retry/alternate or lazy loading.
- `verified_actual_full_original_cache`: **one independently authenticated actual full original receipt and exact complete 2MiB carrier per planned key**, explicit HTTP200 (Content-Range null) or actual full-range HTTP206, full one-part MD5 ETag and SHA. Temporary exact local slices derived from these complete originals and labelled `not_network_receipt`. They are never represented as actual partial transport, no network byte savings claim from this mode. Full cache exact source bytes are larger than logical plane bytes and separately reported.

`rows` array entries have exact fields `key` integer `[z,y,x]`, `range_inclusive` integer `[low,high]` (full cache `[0,2097151]`), `body` and `receipt` each `{"path":"...","sha256":"..."}`. Actual independently verified transport JSON required: `url`, `key` canonical URI path without initial slash, `filename`, `range_inclusive`, `bytes`, `sha256`, `http`, `content_range`, `etag`, unique `ordinal`, UTC timezone-aware `utc`. Supported optional factual fields only `actual_response_headers`, `level_zyx`, `md5` (hash of actual body), `path` historical location, `exact_authenticated_uncoded_partial`, `whole_measured_original_identity`, `known_control_actual_partial_equals_verified_full_slice`; inconsistent known fields/headers and unexpected fields fail rather than guess. If existing authorized receipt schema differs, supply an independently verified explicit adapter with source authority; never relabel fabricated or locally derived data as network response. Restore exact bytes without altering receipt provenance. This wrapper cannot prove an outside receipt is genuine. No current science/source reactivation from old data.

## Actual engineering reproduction, same retained prior-exposed source only
PHerc0191 fixed actual whole65 (canonical native volume, L2, exact original ten full H206 bodies, 20,971,520 bytes). Immutable exact original axis and 65×113×385 coordinate factory. This wrapper independently planned 11 serialized ranges /707 exact Z planes from the arbitrary camera, 11,583,488 logical original payload bytes, 44.765625% smaller than full same-key payload. Real full-cache mode verified all actual full receipts and private exact archive, derived these intervals locally and rendered 2,827,825 samples and positivity flags bit-exact to prior actual original full native read. Actual raw float32 payload SHA-256 `6adae4e2e43af7103e384cd8002dd2508f71cbc151c551cbf302c40dcbb87032`. Actual complete receipt SHA-256 `c6d3d62ff138c9de5cb76f7a7b64614d0171bae81858b7714535936023b4eb27` and independent integration terminal `9689c7b19227159b5ca5a73b395396df68b22b04d48fcb9d1908d29862c44534`. Separate prior root generic and independent full/local comparison already match. No new transport; no observed wall-clock/network performance improvement, independent ink truth, sheet-geometry verification, new source or new reading. Existing physical and reading abstentions preserved. Not a public release or prize submission.

A second actual engineering path exercised `actual_exact_h206_ranges` using the already authenticated and retained historical PHerc0211 L0 single tile response, without new network. The same historical-author float32 stored coordinates were produced by the immutable historical camera with its existing verified absent mask/author coframe/provenance; generic planner exactly reproduced the one existing 72-plane range688128–1867775 inclusive (actual retained 1,179,648B H206, full same object 2,097,152B). Actual receipt, old full source exact byte slice and pinned private archival provenance all verified. Generic float32 payload SHA-256 `8057d4d3cc5a76036f0d7da6e560b27d14c4caf33c5e0bae81ad17fe17688cf8`; separate historical truncation to uint8 reproduced every 114,688 prior literal output values (raw SHA-256 `14a964d460abc6706ce2a565272e2e687976685cd3e1c1ab583ee1b80cad4f72`). Actual terminal SHA-256 `43cf1596adbbcf7459637ee5e7212662a3b2ca087b74cedede9ee1ecbb068a15`. Actual previously observed same-object H206 payload is 43.75% smaller than full object; this wrapper integration is no additional wire or speed measurement, no ink/sheet/text outcome.

Targeted software-only validation: all 16 required rejection scenarios rejected (weak ETag, wrong exact URI, noninteger donor/shape/range, header contradiction, unknown receipt aliases, duplicate case-insensitive header, nonfinite/out-of-shape coordinates, missing/extra source rows, wrong plan hash/unknown source mode), plus actual existing complete source receipt parser consistency checked. Mutated test copies are software-only negative cases, no fake scientific receipt or image rendered. Exact rejection receipt SHA-256 `21b8d3348348ab6597fe705b9b68629b5e5e8889c3bb002b5ee7d9a98d6b80da`. Both real engineering paths are same prior-exposed technical controls, no new pixels scientifically interpreted.
