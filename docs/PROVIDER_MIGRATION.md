# PQCR-004 — PROVIDER MIGRATION

[Offline commands](../README.md#replay-provider-migration) · [Corpus v1](../migration/corpus.json) · [Comparison report](../evidence/PQCR-004/report.json) · [Regression tests](../tests/test_migration.py)

**QSOL-IMC · 29 December 2026 UTC · Executed and replayed.** Can a replacement reader verify both historical ML-DSA-65 bundles and reproduce their rejection stages? Can the original setup still recover the same report afterwards? We expected the same decisions and first failures throughout. One different decision, a rejection at the wrong stage or a different original report digest would contradict the corresponding prediction.

## Observations

Each pass used the same ten public cases. The first letter of a case ID names the signer that the archive must trust. The verifier is recorded separately for each pass.

| Phase | Verifier | Tested implementation | Matched | Signature checks | Public controls |
| --- | --- | --- | ---: | ---: | ---: |
| Baseline | A | cryptography 50.0.0 with OpenSSL 4.0.1 | 10 | 6 | 2 |
| Baseline | B | pqcrypto 0.3.4 with PQClean | 10 | 6 | 2 |
| Replacement | C | System libcrypto with OpenSSL 3.5.10 | 10 | 6 | 2 |
| Rollback | A | Original cryptography wheel | 10 | 6 | 2 |
| Rollback | B | Original pqcrypto wheel | 10 | 6 | 2 |

**Observed.** All 50 decisions and first failures matched. The 30 archive signature checks and ten public controls are separate counts. Twenty cases stopped at key trust or required input. For each signer the original passed, the changed payload failed its digest, the changed manifest failed its signature, the unexpected signer failed key trust and the missing signature failed the required input check.

The original [001A reader](../src/pqcr/archive.py) then performed an additional replay. It reproduced the [20-row report](../evidence/PQCR-001A/archive/report.json) byte for byte, SHA-256 `373ab35bded145d9c913b038bf2003887d2350e6d27e6d74492a848a26d9b153`. The runner returned 0 with rollback `RESTORED`. A clean checkout export regenerated an identical migration report.

**Interpretation.** The replacement used an older OpenSSL release than the one bundled with A. Switching back exercised the reverse transition. A and C share the OpenSSL codebase. The comparison covers these revisions, the recorded public inputs and this protocol. It says nothing about deploying an older release, changing a system installation, restoring deleted wheels or independent reproduction by another operator.

## Frozen inputs and provider switch

The [historical registry](../migration/corpus.json) references the [original public study](SIGNED_ARCHIVE.md) at [its merged revision](https://github.com/QSOLKCB/PQCR/commit/ea339b733a2cb925090d6ff7f928b704b4c22bda). Each item names the format, expected signer fingerprint, decision and first failure. The format specifies pure ML-DSA-65, an empty context, a 1,952-byte raw public key, a 3,309-byte detached signature and a 77-byte manifest. The reference remains [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final), published 13 August 2024. The publication page checked on 29 December 2026 lists potential updates dated 31 July 2026. The scope remains the original interface and [two public NIST controls](SIGNED_ARCHIVE.md#public-controls).

The [loader](../migration/history.py) checks the registry digest, separate trust pins, historical report, environment record, source hashes, lockfile, replacement binding and vector extract. It regenerates the five cases per signer in memory. Both original verifier rows must agree on the digests of every presented file. This collapses 20 historical rows into ten distinct inputs. No signing, private keys, changed trust pins or replacement fixtures are needed.

The [reader](../migration/reader.py) runs in a fresh process for each pass. A and B use the locked 001A workers and must match their recorded native binary hashes. C uses the [003 EVP binding](../cost/evp.py) with the system default provider. The registry admits OpenSSL 3.5.x and records the exact patch version and mapped library digest in the report. A different supported build can change the report digest. A successful verdict requires agreement on the positive and negative controls as well as the archive decisions.

## Reading the report

The [runner](../migration/study.py) combines the signature observations with the frozen archive inputs. It recomputes the first failed check using the same ordered archive rules for all providers.

| Outcome | Meaning |
| --- | --- |
| `SUPPORTED_AND_MATCHED` | The controls, decision and first failure agree. |
| `SUPPORTED_BUT_DIFFERENT` | A control, decision or first stage differs. Inspect the recorded reason. |
| `EXPLICITLY_UNSUPPORTED` | A required capability, version or format is unavailable. |
| `EXECUTION_FAILED` | Execution, identity, timeout or response validation failed. |

Rollback requires both original providers to match at baseline and on return, plus an exact original replay. A failed replacement can coexist with a successful rollback. The overall command still exits 1. A missing or altered corpus fails before provider dispatch. Invalid evidence and I/O failures also exit 1. Incorrect arguments exit 2.

In a separate local run without either wheel, C still matched ten cases. The other 40 were explicitly unsupported, rollback was `UNCONFIRMED` and the command exited 1. That run's report digest was `f5d064bcf3e8723121f00b59d144f0211d4c17d3df695150f860d96971d488dc`. The tests also inject a failed replacement, a changed verdict, a wrong first failure, unsupported format and timeouts. Keep unsuccessful runs in separate directories.

The sole output file is `report.json`. Obtain its digest separately from a trusted run. For the retained record the SHA-256 is `d5f98360a0cd8392824a2af6fea5ceb53c1c2bda993cce0d9e70ae511812327c`. To verify a copy of the retained record from the repository root, run the following commands.

```sh
work=$(mktemp -d)
cp -R evidence/PQCR-004 "$work/copy"
python3 -I -B migration/study.py verify "$work/copy" \
  --sha256 d5f98360a0cd8392824a2af6fea5ceb53c1c2bda993cce0d9e70ae511812327c
```

The audit checks the inventory, digest, observations, classifications, totals and canonical bytes. It cannot authenticate the operator or establish what is installed now. Use `run` to perform live verification.

## Reproduction record

The [tested implementation](https://github.com/QSOLKCB/PQCR/commit/72ced90e4be28528d39b74a51f5a07ebe080a238) builds on [merged PQCR-003](https://github.com/QSOLKCB/PQCR/commit/2b053ad59ff5dfb354cd22ad33ff88a64a755cd5). The local run used Debian 13 x86-64, AMD EPYC 9V45, CPython 3.12.16, uv 0.13.15 and the [locked wheels](../uv.lock) prepared from cache. Provider build flags were not independently recovered. The first sync needs package access on a machine with an empty cache. The [workflow](../.github/workflows/migration.yml) disables networking after preparation for the retained audit, live switch and clean-copy audit. No installation or package updates occur during the switch.
