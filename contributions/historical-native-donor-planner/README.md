# Strict historical native donor planner

A local, bounded-memory planner and reader for the historical author-grid rendering convention, using only exact authenticated native L0 donor planes. It calculates all eight trilinear donor addresses (including zero-weight corners), converts the exact union to contiguous byte-range requests, and refuses absent, overlapping, out-of-bounds, or hash-mismatched carriers rather than filling missing CT with zeros. The planner works offline on supplied coordinates.

**Prior work:** the historical rendering mismatch is already reported in [ScrollPrize/villa issue 3093](https://github.com/ScrollPrize/villa/issues/3093) and independently documented by [andreaenea0](https://github.com/andreaenea0/scroll-layers/blob/dae89608440c0918f905f2c23fa2031224b46909/recto/winding/render-compat.md). The historical camera and depth convention in `historical_native.py` are partly adapted from andreaenea0’s MIT-licensed `render_compat.py` at commit `dae89608440c0918f905f2c23fa2031224b46909`; the exact upstream license is retained in `UPSTREAM_LICENSE.txt` (Copyright (c) 2026 andreaenea0). Upstream also already implements bounded tile traversal, full-chunk local/public caching, strict missing/outside failure, and source SHA reporting. The implementation adds exact all-eight-donor Z-plane selection, verified local partial-body reading and measured source-byte reduction. In particular, [villa PR #1905](https://github.com/ScrollPrize/villa/pull/1905) had already demonstrated exact full-chunk band prefetch instead of bounding-box overfetch, with substantial real transfer and memory improvements and identical output. Our measured comparator is narrower: exact partial Z-plane bytes versus complete versions of the same already-required raw uncompressed keys, not a comparison with that PR or its measured bandwidth/speed.

## Real-data results on a known published region

Same PHerc0211 native scan 20250821151803, exact historical author chart and existing published 28-layer CT, eleven frozen 64×64 tiles. The historical variant matches 1,257,710 of 1,261,568 literal published values (99.69419%, mean absolute error 0.003058 DN, maximum 1); a representative continuous-normal/truncation variant matches 25.79639% (mean absolute error 2.85717 DN, maximum 114). The comparison is not a replay of every prior renderer. A separate literal eight-donor multiplication implementation reproduced pooled counts and errors. The two implementations share the actual CT and published target, not independent data.

The exact same donor values require 852 original Z-planes across nine native keys: 13,959,168 bytes versus 18,874,368 bytes fetching all nine complete keys (26.04% fewer native bytes). This is one logical source-byte measurement, **not an observed network speedup**. Full-XY planes deliberately preserve the physical data used, and actual throughput depends on request overhead and source access. The caller must independently verify every actual range response, strong immutable ETag, complete literal bytes, scope, and SHA; this local code does not perform those transport checks.

On two overlapping, fully positive known native 128×128 contexts, two central 17-layer phases and both signed directions of exact published Seed42 weights (eight correlated cases): historical vs published-input inference median probability MAE 0.000297 and Spearman 0.999964; representative continuous vs published-input inference median MAE 0.022374 and Spearman 0.91536 (range 0.343–0.983). This is an effect on inference scores, **not ink accuracy, independent human labels, new text, or transfer to another scroll**. PHerc0211 is not one of the model card’s four named training scrolls (the checkpoint config lists five dataset entries), but the control remains a known published region with no independent human reading metric in these windows.

Software unit tests check the input and output contracts. Separate actual real-geometry wrapper integration and full-original local render parity are documented in [actual planning](ACTUAL-REAL-GEOMETRY-PLAN-ONLY.md) and [actual local full-original parity](ACTUAL-P0211-LOCAL-FULL-PARITY-ADDENDUM.md). Direct H206 end-to-end integration is now established on one frozen known PHerc0211 tile: 1,179,648 actual source bytes versus 2,097,152 full same-key bytes (43.75% fewer payload bytes), exact authenticated partial bytes and all 114,688 rendered values equal to the prior verified full-original render, independently reproduced from the genuine H206 receipt. See [actual H206 integration](ACTUAL-P0211-H206-STRICT-CLI-ADDENDUM.md). This is a one-tile payload result, not a latency or throughput benchmark. The repository's portable reproduction guide describes the supported local workflow.

## Preconditions

Only use with the matching historical native author convention. Bind exact TIFXYZ XYZ order, native scan, pitch, scale and depth sign. If an author knot-grid mask exists, verify and apply its exact semantics to a coordinate copy; unknown/output-pixel masks fail closed. Verify original/published coordinate-frame and exact label ingest revision where applicable. Preserve the original source receipts and follow applicable data terms and evaluation rules.

```python
from historical_native import historical_camera, plan_whole, ExactLocalOriginalPlanes, render_exact_local
# Caller has exact verified immutable author geometry and locally verified original parts.
plan = plan_whole(xyz, scale, y, x, height, width, native_shape_zyx, depth=28, flip=True)
p, n = historical_camera(xyz, scale, y, x, height, width)
source = ExactLocalOriginalPlanes(records, native_shape_zyx, canonical_l0_uri_prefix)
stack = render_exact_local(p, n, source, depth=28, flip=True)
```

Records bind exact key, inclusive byte range, local file, byte SHA256, canonical source URL and independently verified strong ETag. Unknown donors are a hard error. For large fields use bounded tiles rather than materializing an entire volume.

## Optional verified local-cache reuse
For previously verified whole original bodies, [separate local-full cache reuse CLI](REUSE-VERIFIED-FULL-USAGE.md) avoids synthesizing H206 receipts. Eleven actual prior tiles match exactly; adversarial parser review passed. It consumes only already retained full bodies and the strict exact plan.
