# Portable whole65 real generic-input and local stock comparison

This addition to the prior exact sparse-rendering software gives a runnable **real fixed-coordinate example** for the generic NPY CLI, with the original authenticated external source identities. It does not choose a writing surface, fetch source, or infer ink. The known PHerc0191 radial field was previously reviewed and rejected as a unique writing face; that scientific result is unchanged.

## Inputs and reproduction

Requires independently authorized and verified local copies of the exact native L2 descriptor, original public axis, ten full original chunk bodies and their unchanged historic transport receipts. See `P0191-EXPECTED-FIXTURE-IDENTITIES.json` for hashes, canonical identifiers, filenames, original HTTP206 and Content-Range facts. No data or transport receipt bodies are shipped. Do not construct fake historical HTTP receipts from locally created files. All original source bytes are separate challenge data subject to applicable terms; use only authorized retained originals or genuine independently acquired sources when permitted. This software performs no acquisition.

The example generates all 65 unchanged physical-coordinate NPY batches from the exact retained original axis. Each is 113×385×3 ZYX, stored index centers (native - 1.5)/4, fixed depth, azimuth and tangent geometry. Original source acquisition was historical; the example revalidates every source byte and unchanged original receipt, retaining a **fresh local verification document distinct from any transport receipt**. The immutable plan keeps all eight donors, including zero-weight corners. It never uses missing fill and does not infer a coframe from image similarity.

In the parent source-reader package, set:
- `ROOT`: package directory containing `contributions/`.
- `EXAMPLE`: this contribution directory.
- `PY`: trusted compatible local Python.
- `AXIS`, `DESC`: already authenticated exact geometry and native descriptor files.
- `ORIGINALS`: local directory containing the ten exact original body files and unchanged receipt files from the identity manifest.
- `WORK`: a fresh directory for private example inputs and outputs.
- `NATIVE` / local library search path: a compatible independently verified compiled vc_reader installation (the recorded Linux environment was 0.1.0, Python 3.12.16 and NumPy 2.5.4; stock Villa commit 78180bea4f664f1013445639daded9939ec523f7, native reader extension SHA-256 `3f57f0e91a8ce250f379f8538f47510ec0b26032350a183d44f604bb7571f5b6`). Set its local import and library paths according to the build. No clean external install, Mac runtime or current upstream ABI generalization demonstrated.

Run from a disposable shell; stop on any failed check.

```sh
set -eu
COMPONENTS="$ROOT/contributions"
CLI="$COMPONENTS/generic-npy-offline-entrypoint/generic_plane_cli.py"
export PYTHONPATH="$NATIVE"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
# Set the native runtime's required local library-search paths for your build separately.
"$PY" -B "$EXAMPLE/prepare_p0191_whole65_generic_example.py" \
  --components "$COMPONENTS" --work "$WORK" geometry --axis "$AXIS" --descriptor "$DESC"
"$PY" -B "$CLI" --components "$COMPONENTS" --request "$WORK/request.json" \
  --batches "$WORK/batches.json" plan --plan "$WORK/plan.json"
"$PY" -B "$EXAMPLE/prepare_p0191_whole65_generic_example.py" \
  --components "$COMPONENTS" --work "$WORK" inventory --originals "$ORIGINALS" --plan "$WORK/plan.json"
"$PY" -B "$CLI" --components "$COMPONENTS" --request "$WORK/request.json" \
  --batches "$WORK/batches.json" render --plan "$WORK/plan.json" \
  --inventory "$WORK/inventory.json" --out "$WORK/sparse-result" --engine compiled
"$PY" -B "$EXAMPLE/full_cache_stock_reference.py" \
  --components "$COMPONENTS" --request "$WORK/request.json" --batches "$WORK/batches.json" \
  --plan "$WORK/plan.json" --inventory "$WORK/inventory.json" --out "$WORK/full-reference"
```

The exact current plan SHA-256 is `234c23e91f1f2f4b15b2d8fea04a912c512112902555e3086a2b48a762799e68`, 11 prior literal ranges and 707 planes; exact NPY manifest SHA `1e998c5100ff1ea03159ad743ca9f37ac3f6beebb473dd924f74727a88fa9a1d` on the tested implementation. The actual original inventory binds specific caller-local paths; its serialization hash varies by path. Independently validate the immutable input frame and source authority; the tool checks hashes and receipt consistency rather than authorizing data. Baseline requires hardlinks on the same filesystem; it fails closed if not possible, rather than silently switching to a copy. Both operations require substantial temporary working space. The selected sparse carrier is temporary, never a genuine full original. Use only its fixed audited output, not unaddressed holes for arbitrary queries.

## Actual fair full-cache comparison

All 2,827,825 sampled values and Boolean all-eight positivity flags matched bitwise between the new generic compiled whole-camera run and the optimistic local full-cache stock reference, and the same prior raw payload SHA-256 `6adae4e2e43af7103e384cd8002dd2508f71cbc151c551cbf302c40dcbb87032`. Float64 native trilinear followed by explicit float32 conversion. Eight literal donor values verified for the mask; true stored values are not automatically tissue or ink. Both actions read/verified all ten *already retained* full 2 MiB originals. The full baseline hardlinked the verified files into the exact canonical-key local store before reading, so paid no full-object payload-copy cost. It validated every batch, exact final coordinate re-plan, original body and receipt hashes, output payloads, and source identity after temporary-link cleanup.

| Actual quantity | Generic guarded compiled | Optimized complete local cache |
|---|---:|---:|
| Authenticated full original bytes verified | 20,971,520 | 20,971,520 |
| Exact selected logical plane payload | 11,583,488 | not required (all full source available) |
| Measured whole local render CLI wall, one order | 5.331 s | 4.048 s |
| Actual extra full payload staging write | selected local slices and temporary sparse storage | 0 (hardlinked existing originals) |
| Exact same raw float32 and all8 Boolean outputs | 2,827,825 / 2,827,825 | 2,827,825 / 2,827,825 |

The 44.77% reduction is **logical exact plane selection**, not measured network transfer, new download, or memory reduction. In this fixed fully cached single-order experiment the guarded generic path was **slower**. The full-cache baseline ran second, so order may favor its cache; these are not throughput averages. Generating coordinate inputs and the initial immutable plan precedes the timed render commands. Both render commands perform validation/plan checks, actual source rechecks, sampling+mask and verified output. Full-cache stock detailed local timings: plan/geometry 0.985 s, source verification 0.089 s, link stage 0.057 s, exact native sample+mask compute 0.844 s, full batch workload 1.820 s, output/final verification 0.911 s, total after source cleanup/readback 3.908 s (whole CLI 4.048 s). Generic render wall includes its own repeated plan/rechecks, selected local slices, guarded sparse stage, native sampling+mask and verified output; its phase timings were not separately measured. Neither a stock speedup nor any online performance is claimed.

This distinct direct generic whole-field use complements the existing earlier **actual historic** sparse transfer cases without combining incomparable denominators: P0211 actual H206 tile 1,179,648 / 2,097,152 B (43.75% smaller versus same full key); P1203 actual existing compressed index/range payload 290,165 B against 14,592,461 B advertised same complete shard lengths (98.01% smaller logical source payload, no downloaded full-shard baseline). The current P0191 local selection is not evidence of reduced remote transfer. No new letters, physical surface, source acquisition or real production speed benchmark follows.

No data arrays, private backup IDs or original receipt bodies are included. The exact upstream Villa MIT notice is preserved in the existing source-reader package. This contribution is AI-agent research and independent automated review, not a human-origin upstream PR. New-code license/credit, source data terms and owner authorization before public release or prize entry are separate. The stock-native dependency is external and pinned; no claims of external user adoption or portability to arbitrary implementations.
