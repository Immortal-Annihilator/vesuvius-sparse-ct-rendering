# Single offline check / plan / reproduce entry point (private candidate)

This is orchestration for the **unchanged** previously verified v10 generic exact-plane sampler, strict inventory contract, guarded compiled `vc_reader` adapter and historical-native ABI. It performs no downloads, source discovery, authorization, remote requests, geometry selection, training or scientific reading. It is not a network benchmark, ink result, new scroll surface, prize submission or public release. The two fixed real technical controls were previously exposed and yielded no new reading. Existing user/organizer access constraints and source roles remain controlling.

## Setup and ABI

Extract the private candidate into a trusted local directory. Run the new script with `--components` pointing at its `contributions/` directory. Python >=3.11, little-endian, NumPy and Pillow. Use normal Python, not `-O`; no packages installed by this script. The default `both` engines additionally require a separately installed genuine compiled `vc_reader` 0.1.0, with its native libraries on the platform's normal dynamic library search path. The historical comparison used upstream commit `78180bea4f664f1013445639daded9939ec523f7`, Python3.12.16, NumPy2.3.5, Pillow13.0.0, with the exact extension, adjacent native library and `ZarrReader` Python binding recorded in the software's result. These are provenance, not a fully locked dependency graph or a verified clean installation on a second computer. Only the exact version and required ABI signatures may attempt compiled reproduction; other same-version builds are reported as different fingerprints and must independently match every expected measured-output digest. Compiled mode uses actual stored float64 ZYX trilinear interpolation, explicit final float32 cast, literal `uint8` eight-corner reads and true all-eight-positive mask. Native default float32 is **not** substituted. The wrapper never silently falls back to another engine.

```bash
CLI=/path/to/reproduce_source_reader_offline.py
COMPONENTS=/path/to/extracted-candidate/contributions
python "$CLI" --components "$COMPONENTS" check --engine both
# If native runtime is not installed, explicit NumPy-only environment check and reproduction remain supported:
python "$CLI" --components "$COMPONENTS" check --engine numpy
```

A successful `check` checks the seven actual pinned v10 component byte identities, fixed published source-plan metadata, Python/native version and ABI; it has not checked external source inventory or native numerical output. It does not authenticate a caller's native package or system dependency closure. A genuine reproduction requires actual inputs below. Run on a trusted local filesystem without concurrent writers. Input leaf symlinks are refused for source/receipt/coordinate metadata; mounted parent directories are fine. Atomically named output is not crash-durable archival proof and does not defend against a hostile concurrent process or substituted dependency. No private temporary sparse full-shaped carrier is returned or permitted as arbitrary input to another reader. The known source access/provenance checks are external; do not generate or edit a receipt to make an unavailable input appear genuine.

## External inputs and exact fixed source inventory

`EXTERNAL-FIXTURE-IDENTITIES.json` enumerates exact expected metadata, native source body and **original actual transport receipt** SHA256 values and original carrier leaf filenames. The author geometry/axis/descriptor and all original scanner bytes and receipts are **external inputs**, not included in this contribution. Independently lawfully retained actual source/receipt custody is required. The exact source identity manifests are not permission or instructions to fetch. The historical P0211 coframe provenance records the real verified original author mesh listing, no authored mask and fixed invalid-knot convention; its exact byte identity is required, not inferred from a missing file. Exact native descriptors, geometry arrays and receipts may be relocated without modifying their bytes/required carrier leaf filename. Original source acquisition happened previously; this package does not reproduce that network transaction. If an exact external source is not available, reproduction must stop. This fixed fixture is deliberately stricter than the reusable API, which can accept other independently authenticated actual inventories with its own immutable plans. It does not accept a replacement/reissued receipt as the original historical event.

### Known P0191 radial full65 exact L2 local full cache

The fixed public metadata axis SHA and native L2 descriptor SHA are required. The original source consists of **ten actual complete 2,097,152-byte H206 bodies**, with the original ten actual receipts. The exact fixed whole65 coordinates use the previously verified radial camera and stored block-center conversion `(native ZYX - 1.5) / 4`; no new physical same-sheet claim. The immutable public source plan lists 11 required intervals/707 Z planes and their exact addresses.

```bash
python "$CLI" --components "$COMPONENTS" plan --case p0191 \
  --axis /external/exact-axis.json --descriptor /external/exact-native-L2-zarray.json \
  --out /existing/parent/p0191-plan
```

### Known P0211 single historical L0 tile actual H206 range

Provide exact original native L0 descriptor, exact x/y/z TIFF geometry from the named original author chart, exact author meta JSON and previously verified coframe/absent-mask provenance. The historical crop YXHW `[768,3008,64,64]`, depth28, flip=true, native9.362µm, and historical half-center/nearest-knot/float32 effective stored coordinates are fixed and SHA-checked. The one exact original actual retained H206 is key `[65,31,24]`, inclusive bytes `688128–1867775`, exactly 1,179,648B. Original partial/receipt SHA must match the previously verified original event; no local full-cache slice can be relabeled as its H206.

```bash
python "$CLI" --components "$COMPONENTS" plan --case p0211 \
  --descriptor /external/exact-native-L0-zarray.json \
  --x /external/exact-x.tif --y /external/exact-y.tif --z /external/exact-z.tif \
  --meta /external/exact-meta.json --provenance /external/exact-coframe-absent-mask.json \
  --out /existing/parent/p0211-plan
```

`plan` needs no native extension and no original CT body. It emits `FIXED-CASE.json`, `request.json`, `coframe.json`, `plan.json`, and for P0211 both historical request and plan. Local metadata path bytes are bound into the new plans; a new local machine or relocated external geometry should regenerate plans with the same exact geometry bytes rather than edit them. A plan's SHA may differ with paths, while expected stored coordinate/interval and rendered payload identities remain fixed. `--out` must be a new directory with an existing parent.

### Caller-created inventory index (references only; **not** a substitute for an actual receipt)

Prepare an `inventory.json` from your independently verified actual original retained files with this shape. This example is illustrative P0211; replace the placeholder values from actual authentic exact retained source/receipt and this invocation's printed plan SHA:

```json
{
  "schema": "generic-plane-original-inventory-v1",
  "plan_sha256": "EXACT_SHA256_OF_NEW_PLAN_JSON",
  "source_kind": "actual_exact_h206_ranges",
  "rows": [
    {
      "key": [65, 31, 24],
      "range_inclusive": [688128, 1867775],
      "body": {"path": "originals/actual-body.bin", "sha256": "EXACT_ORIGINAL_BODY_SHA256"},
      "receipt": {"path": "receipts/actual-body.bin.receipt.json", "sha256": "EXACT_ORIGINAL_RECEIPT_SHA256"}
    }
  ]
}
```

For P0191, `source_kind`=`verified_actual_full_original_cache`, exact ten rows (all `[0,2097151]`, one full original per key), actual body/receipt leaf names and hashes from the fixture identities. For P0211, exact single range and actual original receipt. Paths relative to inventory file or absolute local paths. The index may be made/relocated; the genuine original transport receipts and body bytes must remain immutable. The unchanged strict generic wrapper verifies actual receipt fields, literal URL/key/filename, inclusive range, exact HTTP206/Content-Range or genuine full-cache HTTP200 semantics (this fixed old P0191 event is H206), strong ETag, complete full-body MD5, body and receipt SHA, UTC and no missing/extra/duplicate/overlap. The fixed entry point additionally pins all eleven historical actual receipt identities. Receipt consistency is not external receipt authenticity. The existing actual source and original receipt SHA are rechecked after output. Unknown/missing/extra source refuses; no fallback, fill or source lookup.

```bash
python "$CLI" --components "$COMPONENTS" reproduce --engine both \
  --plan-directory /existing/parent/p0191-plan \
  --inventory /external/p0191-exact-inventory.json --out /existing/parent/p0191-reproduced
python "$CLI" --components "$COMPONENTS" reproduce --engine both \
  --plan-directory /existing/parent/p0211-plan \
  --inventory /external/p0211-exact-inventory.json --out /existing/parent/p0211-reproduced
```

`--engine numpy` or `--engine compiled` selects one actual generic engine explicitly; `both` tests both. P0211 additionally invokes the unchanged strict historical uint8 render from the same exact original actual H206 receipt on all modes. Output `REPRODUCTION-COMPLETE.json` is written only after fixed exact expected payload digests, all8 masks, source/geometry/plan hashes and runtime fingerprints check. Child complete directories contain fixed raw and positivity arrays or historical uint8, not original bodies or the temporarily staged sparse full-shaped carriers. `historical-inventory.json` in P0211 is a local reference index, not a transport receipt. Deliberate missing actual body ref exits2 before output; failed private staging is not a valid dataset. The complete result is prior-exposed technical verification only, never geometric or ink truth. Retain the full original receipts and files independently.

## Actual two-case end-to-end reproduction, Dec26

Both executed against exact source bodies and receipts independently retained before this run, using exact v10 ZIP-extracted module bytes and the original actual native runtime. No network request or speed measurement was made by this entry point. The new combined technical result agrees with the prior independent engineering controls:

| Fixed existing source | Verified actual local original carrier bytes | Logical planned interval bytes | Exact measured output | Result |
|---|---:|---:|---:|---|
| P0191 whole65, ten complete retained H206 | 20,971,520 | 11,583,488 | 2,827,825 float32 and all8 flags | NumPy and guarded native exact prior SHA |
| P0211 exact single true prior H206 | 1,179,648 | 1,179,648 | 114,688 float32 and all8 flags; separate true historical uint8 | all three exact prior hashes |

P0191 44.765625% reduction is logical requested plane size vs complete same-key objects; here full-cache mode still verifies all20,971,520 original bytes and derives exact local intervals. It is not a measured network saving. P0211 43.75% smaller actual **previously performed** H206 payload relative to expected full same original 2MiB, confirmed old actual exact receipt/independent complete original slice; this run reuses that actual retained partial, not new wire. No claim measured network latency/throughput or new reading. Separate prior local timing in other evidence must not be generalized to remote transport. `ACTUAL-PORTABLE-TWO-CASE-REPRODUCTION-TERMINAL.json` lists actual current measured payload/receipt hashes, runtime and software-only missing-source rejection. External second-computer clean install/reproduction, independent adoption, and license/notice review before any release remain outstanding. This is not a replacement for the individual general API usage files.
