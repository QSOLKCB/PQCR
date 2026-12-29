# PQCR-000B — THE LEDGER

[Run the example](../README.md#replay-a-synthetic-receipt) · [Invariants](INVARIANTS.md) · [Research method](METHOD.md) · [Roadmap](../ROADMAP.md)

The ledger preserves a **synthetic declaration** and derives its classifications. Verification answers whether the receipt is the exact record PQCR would produce from those inputs under the v1 contract. A valid receipt can contain twenty failures. No signature verification, provider execution, independent reproduction or authorship check takes place here.

## Try a correction

Run the [README example](../README.md#replay-a-synthetic-receipt) first. Keep the same shell so that `store` and `identity` still name the original. This example corrects a transcription of the first failing stage. It leaves the original rejection in place.

```sh
uv run --offline --no-project python -I -B - "$identity" > "$store/correction.json" <<'PY'
import json
from pathlib import Path
import sys

attempt = json.loads(Path("tests/fixtures/ledger/attempt.json").read_bytes())
attempt["correction"] = {"parent": sys.argv[1], "reason": "STAGE"}
attempt["observations"][1]["first_failure"] = "PAYLOAD_DIGEST"
print(json.dumps(attempt))
PY
revised=$(uv run --offline --no-project python -I -B scripts/pqcr.py ledger add "$store" "$store/correction.json")
uv run --offline --no-project python -I -B scripts/pqcr.py ledger verify "$store" "$revised"
uv run --offline --no-project python -I -B scripts/pqcr.py ledger verify "$store" "$identity"
```

The correction should show a chain length of 2 and 16 matches. The original still shows 15 matches. The timeout, unsupported capability and interrupted case remain visible in both records.

## Attempt contract

The [input fixture](../tests/fixtures/ledger/attempt.json) is an example of `pqcr.synthetic-attempt.v1`. Use only public synthetic case data. The four top-level fields are all required.

| Field | Rule |
| --- | --- |
| `schema` | Exactly `pqcr.synthetic-attempt.v1` |
| `run_id` | Public ASCII identifier of 1–64 characters, starting with a letter or digit. Remaining characters may also include dot, underscore and hyphen. Use a fresh ID for each new attempt. |
| `correction` | Null for a new attempt. Otherwise an object with a lowercase 64-hex `parent` receipt identity and a declared `reason` of `TRANSCRIPTION`, `STATUS` or `STAGE`. |
| `observations` | Exactly 20 objects in the order printed by `matrix`. Use an explicit unexecuted row for every case that did not run. |

Every observation requires an exact case `id` and `status`. Only the additional fields shown below are allowed. No arbitrary exception text, keys, output streams or environment variables belong in this format.

| Status | Other required fields | Classification |
| --- | --- | --- |
| `DECIDED` | `decision` and `first_failure` | `matched` only if both equal the expectation, otherwise `mismatched` |
| `EXECUTION_ERROR` | `reason` is `TIMEOUT`, `PROVIDER_ERROR`, `HARNESS_ERROR` or `MALFORMED_OUTPUT` | `execution_error` |
| `UNSUPPORTED` | `reason` is `CAPABILITY_MISSING` | `unsupported` |
| `UNEXECUTED` | `reason` is `NOT_RUN` or `INTERRUPTED` | `unexecuted` |

`ACCEPT` requires a null first failure. `REJECT` requires one of `REQUIRED_INPUT`, `FILENAME_POLICY`, `KEY_TRUST`, `SIGNATURE`, `MANIFEST_FORMAT` or `PAYLOAD_DIGEST`. For example, the fixture's AA changed payload is rejected at SIGNATURE. It counts as a mismatch because the expected stage is PAYLOAD_DIGEST. The ledger compares the declared values. The [000C simulator](GLASS_BOX.md) exercises decision order.

## Canonical bytes and identity

The [reference implementation](../src/pqcr/receipt.py) uses a restricted [RFC 8785](https://www.rfc-editor.org/rfc/rfc8785.html) domain. Every allowed field name is ASCII, so lexical sorting agrees with UTF-16 ordering. Objects are sorted recursively. Arrays retain order. Encode UTF-8 directly, preserve Unicode scalar values without normalisation, use compact JSON separators and omit the BOM, whitespace between tokens and trailing newline. Escape control characters, quotes and backslashes using JSON rules.

Inputs are bounded to 65,536 bytes and 12 nested containers. Reject duplicate or unexpected fields, invalid UTF-8, lone surrogates, booleans, floats, non-finite numbers, negative numbers including negative zero and integers above 9,007,199,254,740,991. Attempts allow insignificant formatting differences. Stored receipts require exact canonical bytes.

The `pqcr.receipt.v1` body binds the study ID, synthetic scope, fixed limitations, entire attempt, SHA-256 of the canonical plan, public artefact names, sizes and SHA-256 digests, expected rows with derived classifications, summary and literal `self_hash_exclusion` value. The CLI validates both public files against the fixed [sample recipe](PQCR-001.md#recreate-the-sample) before ledger operations.

1. Omit only the top-level `receipt_identity`. Keep `self_hash_exclusion` equal to the literal string `receipt_identity`.
2. Hash the ASCII string `PQCR/receipt/v1`, one zero byte and the canonical body bytes, in that order, using SHA-256.
3. Insert the lowercase hex digest as `receipt_identity` and serialise the complete object canonically.

The [golden receipt](../tests/fixtures/ledger/golden.json) is 6,702 bytes and contains a literal Unicode arrow. Its identity is `23138026c1046c891a50683733489c746aacdbf428e76a9f049b56ea181b25e9`. The SHA-256 of the complete file is `bf70768ce5ab13ba0c96c8e869e92f10360ec2cd261e8cb65dc19fb311a71a4d`. These hashes cover different bytes. Freeze the v1 plan, sample and encoding when introducing a new contract.

## Storage and verification

Use an existing, trusted local directory outside `studies/` on a filesystem supporting hard links. The [writer](../src/pqcr/ledger.py) writes a temporary file, flushes it and publishes it as `<identity>.json` using a hard link. Existing paths are never overwritten. Repeating an identical submission returns an error. Keep the earlier file and use its identity for verification.

Verification reconstructs the receipt from the embedded attempt and local contract. It compares all bytes and the requested identity, then follows each parent in the same directory. Each correction must retain the same run ID and change at least one observation. Up to 64 records including the original are supported. An absent, altered or mismatched parent fails verification. The reason is declared by the author. Multiple correction branches are possible.

Exit 0 means the requested ledger operation succeeded, even when a recorded observation failed. Exit 1 indicates invalid evidence or an I/O error. Exit 2 indicates incorrect arguments. Retain the requested identity separately and preserve all parent files when transferring a record.

This local store cannot prevent deletion, authenticate a producer, select an authoritative correction branch or certify crash durability. The verifier shares the writer's v1 rules. [PQCR-001B](INDEPENDENT_WITNESS.md) independently reconstructs the frozen fixture. General correction chains remain outside that comparison.
