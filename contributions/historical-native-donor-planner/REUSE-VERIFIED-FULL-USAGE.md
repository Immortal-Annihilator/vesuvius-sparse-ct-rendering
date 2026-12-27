# Optional verified full-original local reuse
Private engineering candidate. `reuse_verified_full.py` is separate from the strict direct-partial H206 CLI. It consumes an existing strict plan and exact whole original raw uint8 carriers, never requests a source, never describes a local slice as HTTP206, and never authorizes use of data. It requires externally verified provenance, original acquisition scope, and matching immutable scan/author geometry. An MD5 ETag is only accepted for exact single-part full originals, alongside SHA-256, full length, exact URL/key/version, and original ledger evidence.

Put the file beside `strict_cli.py` and immutable `historical_native.py`. Example (placeholder references, not source authority):
```bash
python reuse_verified_full.py --request request.json --plan plan.json \
  --inventory retained-full-inventory.json --out offline_render
```

Required inventory JSON:
```json
{
  "schema": "historical-native-full-cache-reuse-v1",
  "plan_sha256": "<exact plan JSON SHA-256>",
  "source_kind": "caller_verified_historical_full_original_http200_contract",
  "source_ledger": {"path": "old_receipts.json", "sha256": "<exact original ledger SHA-256>"},
  "historical_acquisition_contract": {
    "declaration": "<accurate caller statement of actual acquisition evidence, including absent HTTP status transcript if applicable>",
    "evidence": [{"path": "historical_acquisition.py", "sha256": "<exact evidence SHA-256>"}]
  },
  "records": [
    {"key": [65, 30, 20], "body": {"path": "65_30_20.u8", "sha256": "<exact full original SHA-256>"}, "ledger_ordinal": 0}
  ]
}
```
The list has exactly one entry per distinct planned original key, no extras. The historical ledger is an unmodified list of existing whole-original receipts with `key` as Z/Y/X string, canonical literal URL, bytes=2,097,152, exact SHA, quoted 32-hex MD5 ETag, original version, and optional recorded `http:200`. If status is absent, it stays absent in the output. The code only verifies referenced evidence bytes and consistency, not what a remote server really returned historically. It rejects partial Content-Range, wrong identities, duplicates and unknown/missing carriers; do not generate fake historical records.

Output is a separate atomic directory, `render.npy` and `COMPLETE.json`, with explicit local full-cache provenance and zero new network bytes. Only exact planned donor planes may be used. Actual source bytes verified and logical planned planes are separate metrics; no reduction in new network bytes or execution time is measured.

Actual known PHerc0211 real-geometry integration: all eleven fixed 28×64×64 tiles (1,261,568 values) reproduced the prior original-full vs derived-slice render SHA exactly from nine authentic retained original bodies. All eight donor planes were checked for each tile; no visual reading/ink inference, no new text.

Final exact CLI SHA-256 cf68a55d362895d0b6a860ceb81a0ac91367f301634baec62090c998016f1ad3. Actual all eleven previously frozen native full-cache renders matched exact prior raw payload SHA (terminal5f68938ed611b80dca3f9a2845260611d57f21f762c401dcbb278b1c5129eb16). Independent adversarial review ran 15 artificial parser scenarios: 13 required rejections all rejected; two schema-only accepts. No remote authenticity claim, no actual H206 or new text. Independent final receipt SHA-256 b29103cd7e3af9008f5e1e0629b173f57767cb61418237d51ad9b7be5fcde4c6. Exact historical wrapper pinned/executed bytes; no ambiguous duplicate key or URL.
