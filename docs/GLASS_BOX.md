# PQCR-000C — THE GLASS BOX

[Run the qualification](../README.md#run-the-glass-box) · [Expected cases](PQCR-001.md) · [Ledger format](LEDGER.md) · [Research invariants](INVARIANTS.md)

**Question.** Does the harness preserve the right decision, first failure and execution status when diagnostics are enabled, a provider fails or a run stops early?

The [simulator](../src/pqcr/glass.py) uses two labels for a single in-memory implementation. It compares public placeholder bytes with fixed values. No real keys, signatures, network requests or external providers are involved. The frozen v1 receipt's limitation applies to cryptographic providers. Its sample inventory identifies the pristine inputs. The schedule and source determine the in-memory mutations.

## Inspect a decision

```sh
uv run --offline --no-project python -I -B scripts/pqcr.py glass trace control
uv run --offline --no-project python -I -B scripts/pqcr.py glass trace faults
uv run --offline --no-project python -I -B scripts/pqcr.py glass trace interrupted
```

Each command prints a synthetic attempt and a separate trace of stage names. Find `PQCR-001.AB.changed-manifest`. The control reaches SIGNATURE and rejects the changed manifest. The fault run reaches the same stage but reports a timeout without a verdict. The interrupted run never reaches this eighth case and has an empty trace for it.

| Stage | Contract |
| --- | --- |
| REQUIRED_INPUT | Require sample.txt, manifest.txt, public.key and manifest.sig. |
| FILENAME_POLICY | Allow exactly those four byte values. Require 1–4,096 payload bytes, 1–256 manifest bytes and 1,952 and 3,309 bytes for the two placeholder tokens. |
| KEY_TRUST | Compare the supplied token with the pin for the expected signer. An unexpected signer supplies a consistent alternative bundle. |
| SIGNATURE | A simulated Boolean response decides whether to continue. Unsupported capability, timeout, malformed response and provider error remain distinct from rejection. |
| MANIFEST_FORMAT | Require exactly 64 lowercase hexadecimal digits, two spaces, the literal sample.txt and a single LF. Never open a name from the manifest. |
| PAYLOAD_DIGEST | Compare SHA-256 of the exact payload bytes with the digest in the checked manifest. |

The [tests](../tests/test_glass.py) use a separate always-positive stub to reach the parser with malformed manifests. They also cover multiple simultaneous failures, extra filenames, invalid lengths, non-Boolean outputs and redaction. These are harness checks. Real provider behaviour is an open question.

## Fixed schedule and acceptance rules

The [runner](../src/pqcr/qualification.py) numbers cycles 1 through 1,000. Every cycle ends with a fresh control over all 20 planned IDs. Two extra probes run before the control, in this order when both apply.

1. **Every tenth cycle**, force a false rejection of the AA original. On the four changed manifests, simulate AA unsupported, AB timeout, BA malformed output and BB provider error. Require the exact injected statuses and reasons. The other 15 rows must match.
2. **Every hundredth cycle**, finish seven rows and record the other 13 as unexecuted with reason INTERRUPTED. Persist and read back the partial receipt. Retry from the beginning as the cycle's control under a new ID and compare its first seven rows with the retained prefix.

Every attempt runs twice with identical input, first without diagnostics and then with stage tracing. The runner saves one ledger receipt, checks its bytes against the diagnostic run, verifies ID coverage and totals and requires trace coverage exactly where execution occurred. The six-stage trace itself stays outside the receipt. Controls must match all 20 planned decisions and first failures. A discrepancy stops qualification and preserves already written files. A fresh run needs a new directory.

The interruption is cooperative and simulated. It exercises partial accounting, retention and a full retry. Process termination, power loss and resumption of an arbitrary incomplete directory remain untested.

## Local qualification record

The baseline was merged commit `9ce109391d8415278424b4b461501ffd45e10e9d`. The [measured source inventory and windows](evidence/000C/qualified.jsonl) pin the tested Python files by SHA-256. The host was Linux x86-64 with CPython 3.12.16. Use the README commands from the repository root. Both qualification and fresh-process replay returned 0.

| Attempt type | Receipts | Rows | Matched | Mismatched | Execution errors | Unsupported | Unexecuted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Control | 1,000 | 20,000 | 20,000 | 0 | 0 | 0 | 0 |
| Fault injection | 100 | 2,000 | 1,500 | 100 | 300 | 100 | 0 |
| Interrupted | 10 | 200 | 70 | 0 | 0 | 0 | 130 |

All 1,110 diagnostic pairs agreed. All ten retries reproduced the interrupted prefix. The intentional mismatches and errors are retained in the [frozen summary](../tests/fixtures/glass/summary.json). The 20,000 control rows repeat a 20-case workload. They do not increase the number of distinct protocol cases.

**Earlier failure.** The [initial run](evidence/000C/initial.jsonl) wrote all 1,110 receipts and then exited 1. Its summary contained Python Counter objects, which the closed v1 serialiser rejected. The runner now exports plain dictionaries and encodes the summary before opening its file. A fresh run produced the same receipt ID set. Only the corrected run is counted as qualified.

## Evidence and resource readings

- `receipts/` contains one canonical ledger file per attempt. `glass replay` regenerates each attempt, reads the stored bytes, checks the exact inventory and compares the recomputed summary byte-for-byte. It uses the same implementation in a fresh process.
- `summary.json` is deterministic. The ordered digest covers each lowercase receipt identity followed by LF in schedule order. Expected digest is `601be4e278ad0dc0ba7954c55f972bbe8c4105fe37e5aaee94808a3a17e21d87`. CI compares the whole summary with the frozen fixture. Keep a trusted checkout for that comparison.
- `measurements.jsonl` records the environment and source hashes followed by ten 100-cycle windows. It is descriptive host data outside deterministic replay. Keep the whole output directory for review. The repository retains the compact summary and window records. The CLI regenerates the individual receipts.

The first 100 cycles provide the comparison baseline. Every window includes ten fault probes and one interruption. Elapsed and process CPU times use nanosecond clocks. Linux peak RSS is the process lifetime high-water mark in KiB. The descriptor count samples /proc/self/fd, including the sampling operation. Unsupported platforms report nulls for those readings.

The first and last windows took 244.28 and 289.08 ms respectively. Across ten windows, wall time totalled 2.556 s and process CPU time totalled 2.552 s. Peak RSS stayed at 14,080 KiB and the descriptor sample stayed at five. These readings cover the scheduled work, including ledger I/O, up to the last sample. They exclude the later fresh-process replay. There is no host-speed threshold or claim about cryptographic performance.
