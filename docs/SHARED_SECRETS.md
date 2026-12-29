# PQCR-002 — SHARED SECRETS

[Run the study](../README.md#run-the-shared-secret-study) · [Public evidence](../evidence/PQCR-002/report.json) · [Runner](../kem/study.py) · [Worker](../kem/worker.py) · [Tests](../tests/test_kem.py)

**QSOL-IMC · 29 December 2026 · Executed.** Can either provider encapsulate to the other provider's ML-KEM-768 public key and obtain the same 32-byte value as the key owner? We predicted agreement for both cross-provider exchanges and both local controls. A difference on any original would contradict the prediction. Missing providers and execution errors leave a comparison unresolved.

## Observations

Each direction lists the key owner first. The owner generates the key pair and decapsulates. The other role encapsulates to the supplied public key. Every case starts in a new process with fresh keys.

| Direction | Key owner | Encapsulator | Original | Changed ciphertext | Wrong key |
| --- | --- | --- | --- | --- | --- |
| AA | OpenSSL | OpenSSL | Agreed | Disagreed | Disagreed |
| BB | PQClean | PQClean | Agreed | Disagreed | Disagreed |
| AB | OpenSSL | PQClean | Agreed | Disagreed | Disagreed |
| BA | PQClean | OpenSSL | Agreed | Disagreed | Disagreed |

**Observed.** All twelve comparisons returned values of the required length. The twelve additional transport checks stopped at the expected guard. The [report](../evidence/PQCR-002/report.json) records 24 planned, 24 matched, zero mismatched, zero execution errors, zero unsupported and zero unexecuted. The two injected probes matched separately. The run and report check both exited 0.

**Interpretation.** A changed ciphertext or an unrelated private key produced a different shared value in these runs. An API returning bytes alone tells us nothing about agreement. A disagreement on these negative controls is the expected observation. The experiment measures interoperability on the tested inputs. It does not establish authentication, validate a protocol for deployment or provide formal certification.

## What the cases test

| Case per direction | Operation | Expected observation |
| --- | --- | --- |
| `original` | Deliver the generated raw public key and ciphertext unchanged. | `AGREED` |
| `changed-ciphertext` | Change one bit of the first ciphertext byte, preserving length. | `DISAGREED` |
| `wrong-key` | Decapsulate with a second key pair from the owner. Require distinct public keys. | `DISAGREED` |
| `short-key` | Omit the last public key byte before encapsulation. | `KEY_LENGTH` |
| `short-ciphertext` | Omit the last ciphertext byte before decapsulation. | `CIPHERTEXT_LENGTH` |
| `wrong-format` | Label a raw public key as PEM. | `FORMAT` |

The final three checks exercise PQCR's transport rules. The worker validates native output sizes before applying a deliberate change. Malformed provider output cannot satisfy an expected guard. Provider exceptions, errors launching a worker, nonzero worker exits, malformed responses and timeouts count as execution errors. A missing or unsupported adapter counts as unsupported. The runner continues with the remaining cases.

We also injected an unavailable module and a harness exception at setup. They produced `UNSUPPORTED` and `HARNESS_ERROR`. In a separate clean environment with neither package installed, all 24 study rows were unsupported, both probes matched and the command exited 1. The [regression suite](../tests/test_kem.py) also checks forged counts, duplicate cases, omitted probes, leaked diagnostics, a synthetic secret sentinel and retained failed comparisons.

## Public record and trust

The [worker](../kem/worker.py) runs serially with isolated Python, disabled core dumps and discarded diagnostic streams. The parent supplies only the direction and case. The worker compares equal-length values with `hmac.compare_digest`. For a completed comparison it returns a verdict and SHA-256 fingerprints of the public encapsulation key, the ciphertext delivered to decapsulation and the recipient's public key. Only the wrong-key case has different key fingerprints. No private key, shared value or digest of either is part of that interface. The installed libraries expose immutable bytes or native key objects. Short-lived processes limit retention, but Python cannot guarantee secure erasure.

The only allowed file is `report.json` in a new run directory. The retained file has SHA-256 `5db7c6292a4c72ff971f4b0e495c14441bae6c4a2071fd1af3fdd99e7c06871d`. Obtain this digest from a trusted revision separately from any transferred report. The verifier checks the inventory, exact canonical bytes, provider requirements, ordered roles, fingerprint relationships, outcome categories, probe results and totals. It cannot recompute the historical secrets or authenticate the operator.

For a new run, keep the printed report digest separately. To check a clean copy immediately after the [README example](../README.md#run-the-shared-secret-study), use the same shell. Here the source directory is still trusted.

```sh
digest=$(sha256sum "$work/new/report.json" | cut -d ' ' -f 1)
cp -R "$work/new" "$work/clean"
uv run --offline --no-project python -I -B kem/study.py verify "$work/clean" --sha256 "$digest"
```

Exit 0 requires all 24 matches and both probe outcomes. Exit 1 signals a failed study, invalid evidence or local I/O failure. Exit 2 indicates incorrect arguments. Preserve unsuccessful runs and choose a new directory for each retry. Compare the verdicts across fresh runs. The public input fingerprints change.

## Reproduction record

The [tested implementation](https://github.com/QSOLKCB/PQCR/commit/d82670ea5aeb6902456606fbdc367f1c826aee03) builds on [merged PQCR-001B](https://github.com/QSOLKCB/PQCR/commit/f013f8db75bb330bd15593a3a2752acb77cd8489). The run used Linux x86-64, AMD EPYC 9V45, CPython 3.12.16 and uv 0.13.15. We ran the README commands from the repository root with cached [locked wheels](../uv.lock) prepared by `uv sync --offline --locked --no-build --extra archive --python 3.12`. Upstream build flags were unavailable. A clean export repeated all 24 outcomes and both probes. Its temporary report digest was `90b762a12e91ef1115ecfae935d0c643a5040c8cb1994bafbfe908bdb0b22b02`. The [CI workflow](../.github/workflows/archive.yml) disables networking after package preparation for the study and report checks.

| Provider | Interface and implementation | Local native module SHA-256 |
| --- | --- | --- |
| A | cryptography 50.0.0, OpenSSL 4.0.1 | `613ec570594be2691ce18fe8aa51aa4716584c0e586ec97dd790c4b9757b5a83` |
| B | pqcrypto 0.3.4, PQCLEAN_MLKEM768_CLEAN | `ec7d74591ec4c08b45c9e0149d7e638d5921bc31a915ebd94c2d80145a927abc` |

These wheels expose different native implementations. A returns the shared value first and B returns the ciphertext first. The adapters normalise that order. Only the raw 1,184-byte public key and 1,088-byte ciphertext pass between implementations. No private key conversion is required. Shared dependencies and other platforms remain unexamined.

The reference is [FIPS 203](https://doi.org/10.6028/NIST.FIPS.203), published 13 August 2024, including the parameter sizes and decapsulation interface. The [publication page](https://csrc.nist.gov/pubs/fips/203/final) checked on 29 December 2026 flags potential updates dated 17 November 2025. The spreadsheet contents could not be retrieved for this run. This study uses generated disposable inputs and makes no claim of exhaustive errata coverage or official vector validation.
