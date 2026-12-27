# Strict historical-native local wrapper: private engineering candidate

`strict_cli.py` is a separate wrapper around the immutable, actual-tested `historical_native.py` SHA-256 `9880953071e2266a246449ecf1f72ba484eed0859e5850410901f850f2fa2bba`. It contains no network, transport, model or target selection and cannot authorize accessing any source. It checks consistency of caller-supplied actual receipts, **not their external authenticity or role/access permissions**. Supply only independently verified, lawfully retained source and the actual historical author coordinate/normal convention. Do not mix historical annotation transform revisions or apply to unknown masks. The wrapper additionally completed one real known PHerc0211 H206 transport-to-local-render integration; see ACTUAL-P0211-H206-STRICT-CLI-ADDENDUM.md. The other software-contract tests remain artificial. This is not a new text or source result. No publication or submission authorized.

## Run (Python ≥3.11, NumPy; Pillow only for TIFF geometry/mask)

Place wrapper beside the exact immutable core (or provide `--core /path/to/historical_native.py`). Both commands refuse preexisting output. Inputs are exact JSON bytes; file references use a path relative to the containing JSON or an absolute local path, with lowercase SHA-256 of exact bytes. Final carrier symlinks are refused; parent folders may be mounted. No mutable concurrent writer: the wrapper verifies original source file stat and SHA before/after, independently recomputes author geometry plan after render, but does not claim attack-proof containment against privileged external file modification.

```bash
python strict_cli.py plan --request request.json --out plan.json
# The caller independently authorizes, acquires and verifies exactly the plan's originals.
# No new operation is initiated by strict_cli.py. A missing/unknown/denied source is a hard stop.
python strict_cli.py render --request request.json --plan plan.json \
    --inventory actual-receipts.json --out completed-render
```

### `request.json` (shape; placeholder SHA/path/URI values must be replaced with actual verified metadata)

```json
{
  "schema": "historical-native-request-v1",
  "native": {
    "descriptor": {"path": "native-.zarray.json", "sha256": "<64 lowercase hex>"},
    "uri_prefix": "https://example.invalid/native/0/",
    "scan_id": "<exact native acquisition/reconstruction ID>",
    "voxel_um": 9.362
  },
  "geometry": {
    "format": "tifxyz",
    "xyz": {
      "x": {"path": "x.tif", "sha256": "<64 lowercase hex>"},
      "y": {"path": "y.tif", "sha256": "<64 lowercase hex>"},
      "z": {"path": "z.tif", "sha256": "<64 lowercase hex>"}
    },
    "meta": {"path": "meta.json", "sha256": "<64 lowercase hex>"},
    "provenance": {"path": "geometry-provenance.json", "sha256": "<64 lowercase hex>"},
    "mask": {"kind": "absent_verified"},
    "invalid_knots": "negative_or_nonfinite"
  },
  "crop": {"yxhw": [768, 3008, 128, 128], "depth": 28, "flip": true, "tile": 64},
  "limits": {"max_output_bytes": 10000000, "max_partial_bytes": 100000000, "max_parts": 100}
}
```

The example numbers do not authorize any actual crop or acquisition. `native.descriptor` must be a complete native raw uncompressed Zarr v2 `.zarray`: shape literal integer ZYX, `chunks:[128,128,128]`, `dtype:"|u1"`, `order:"C"`, `compressor:null`, `filters:null` (or `[]`), `dimension_separator:"/"`, `fill_value:0` (or null). No compressed, sharded, other types or layouts. The wrapper never interprets missing data as descriptor fill. All coordinates reported by author must be native XYZ in the verified matching scan and voxel pitch, and meta format tifxyz with equal positive float32 scales.

`geometry.format:"xyz_npy"` is supported only with an exact previously verified float32 `(Y_grid,X_grid,3)` XYZ coordinate array reference instead of the TIFF source triple, retaining original author geometry coframe/source provenance. For `tifxyz` each coordinate TIFF must be a single float32 image; shapes match. Authored knot masks may be absent only when verified or explicitly binary-grid valid-true:

```json
{"kind":"binary_knot_valid_true","file":{"path":"mask.npy","sha256":"<64 lowercase hex>"},"encoding":"npy","valid_value":1}
```

For a verified authored binary TIFF use `encoding:"tiff"`, valid_value 1 or 255 according to actual author semantics. The exact author knot lattice and values must match (0 and the declared nonzero valid value); output-pixel, unknown or ambiguous mask is not supported. Knots outside the native logical shape, unknown, nonfinite or negative are invalidated conservatively; optionally choose `negative_nonfinite_or_zero_xyz` only when authoritative original semantics define all-zero XYZ as invalid. Used invalid knots abort; no imputation. This explicit provenance is required, not inferred from a missing file or model score.

`geometry-provenance.json` is a caller-prepared exact metadata statement based on the verified original author artifacts/scan; it is not generated from pixels and does not magically prove registration. For example:

```json
{
  "native_scan_id": "<exact matching acquisition/reconstruction ID>",
  "voxel_um": 9.362,
  "xyz_order": "XYZ",
  "source_declaration": "<specific immutable author geometry/scan transform and authored mask/invalid-knot authority>",
  "author_mask_kind": "absent_verified",
  "invalid_knots": "negative_or_nonfinite"
}
```

The plan is canonical exact JSON binding all request bytes, core SHA, geometry bytes/normalized camera lattice, author meta/provenance/mask, exact matching native descriptor/URI, fixed crop/depth/order/tile, output shape, all eight trilinear donor plane ranges (including zero-weight corners), planned bytes and hypothetical full same-key bytes. No network. `render` recomputes the plan and verifies the exact byte identity; no altered crop or geometry.

### `actual-receipts.json`

```json
{
  "schema": "historical-native-receipts-v1",
  "plan_sha256": "<SHA256 of exact plan.json>",
  "source_kind": "actual_h206_exact_partial",
  "records": [
    {"body": {"path":"body-000.bin", "sha256":"<64 lowercase hex>"},
     "receipt": {"path":"body-000.bin.receipt.json", "sha256":"<64 lowercase hex>"}}
  ]
}
```

One exact regular original carrier and immutable verified transport receipt for **every** planned serialized interval; no extra/reused/overlapping ranges. Supported receipt fields match the existing research source broker's exact H206 range contract (`bytes`, `content_range`, `etag`, `exact_authenticated_uncoded_partial`, `filename`, `http`, `key`, `ordinal`, `range_inclusive`, `sha256`, `url`, `utc`, optional `whole_measured_original_identity`). `key` is exact URL path without leading slash, `url` exact original prefix + canonical `z/y/x` tuple, HTTP206 literal integer, Content-Range exact `bytes lo-hi/2097152`, inclusive endpoints plane-aligned and total exactly serialized128³ bytes. `filename` matches local carrier, literal body SHA/exact bytes match both receipt and inventory, ETag must be nonweak quoted ASCII and exactly identical across parts of one object, UTC timestamp timezone-aware with UTC offset, ordinal unique. The source broker must independently establish actual uncoded transport, role, access and source identity; this wrapper only checks those declarations, no way to prove a fabricated receipt genuine. No implicit full-body reuse or prior unknown replay. An actual full range that is part of the computed plan may use `whole_measured_original_identity:true` per broker; otherwise the partial flag must be true. Never fake H206 for derivative copies or reused local full bodies. A separate local full-body replay adapter is documented in REUSE-VERIFIED-FULL-USAGE.md; no lossy reinterpretation.

The wrapper emits a new completed directory containing `render.npy` with exact uint8 ZYX order and `COMPLETE.json` with source/request plan binding, each checked receipt/body identity, actual local carrier bytes, logical full-key byte count, all measured tiles, exact used all-eight donor-plane set checked independently against plan, literal zeros counted as observed, and final output SHA. It verifies source stat/hash again before completion. Work is bounded per tile plus source mappings and plan metadata; output disk, tile-work, exact source byte/range and FD caps are checked. On failure it creates no final output; if render had started, a distinct `.incomplete-*` directory/marker remains for inspection, not a valid dataset. No overwrites. For active team operation an additional shared disk/carrier/network election floor remains external to this generic tool. Out-of-bounds padded storage is not sampled.

Artificial contract tests only:

```bash
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_strict_cli
```

Explicit `--software-contract-fixture` only permits `source_kind:"artificial_software_fixture"` and every receipt `fixture_only:true`; its terminal is labeled artificial only and cannot be accepted in actual mode. It is not a workaround for missing genuine receipts. The 10 test groups cover nonconstant hand-computed interpolation across8 native keys, tile and encoding parity, odd/even/signed order, zero-weight donor requirement, actual zero values, separated same-object ETag conflicts, strict integer/crop/geometry/descriptor/receipt checks, plan/body mutation/incomplete result, symlink/immutable-core rejection. No new CT, protected data, model, text or scientific samples used.
