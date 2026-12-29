# PQCR-200A — THE TIME CAPSULE

[Overview](../README.md) · [Active roadmap](../ROADMAP.md) · [Original v2 proposal](archive/PQCR_V2_ROADMAP.md) · [Local result](../evidence/PQCR-200A/result.json)

## Question and preservation rule

Can we recover the exact public v1.0.0 research record after changing the working code? The prediction is that all 129 files, 110 test results, four replay records and the original report survive. A missing file, a changed first failure, a lost unsupported attempt or a changed byte in any matching report contradicts it.

The [v1.0.0 tag](https://github.com/QSOLKCB/PQCR/releases/tag/v1.0.0) identifies commit [928b342dd92f85ae0bf5ec8bb87eba655268e72a](https://github.com/QSOLKCB/PQCR/commit/928b342dd92f85ae0bf5ec8bb87eba655268e72a), tree `040e80c39f5bd5650cee7adf6cdd15359b74b4ee`. [Figshare](https://doi.org/10.6084/m9.figshare.35508883.v1) and [QSOL-IMC accession PQCR-100](https://qsol-imc.com/research/accessions/pqcr-100/) identify that release. The capsule contains the [source ZIP](../evidence/PQCR-200A/PQCR-v1.0.0-Source.zip) prepared for the four-file deposit. Its members were compared with all 129 Git blobs at that tree. The ZIP includes the v1 kit, source licence and third-party notices.

Future profiles must refer to this record by identity. Keep its original reader, observations and failed attempts. Publish corrections as new records. The archived [v2 proposal](archive/PQCR_V2_ROADMAP.md) has SHA-256 `e7f58e73735a903cab0392b10ea580c3ec0bee28058212dee9fa5ded221dff15`. Its proposed IDs are mapped in the active roadmap.

## Offline reproduction

Start from a trusted development checkout on Linux with Python 3.11+ and a writable temporary directory. The program executes the frozen test code. Review the [verifier](../capsule/verify.py) and obtain trusted pins independently before executing a copy from another source. No Git repository, provider installation or network service is required. For a detached copy retain the paths `capsule/verify.py`, `evidence/PQCR-200A/SHA256SUMS` and `evidence/PQCR-200A/PQCR-v1.0.0-Source.zip`.

```sh
(
  set -eu
  result=$(mktemp)
  python3 -I -B -S capsule/verify.py > "$result"
  cmp evidence/PQCR-200A/result.json "$result"
  cat "$result"
)
```

The comparison uses the optional fourth file, the retained result. To check an independently obtained copy, supply the exact deposit source ZIP. GitHub's automatically generated archives have a different container format and will fail the outer pin.

```sh
python3 -I -B -S capsule/verify.py --source "$HOME/Downloads/PQCR-v1.0.0-Source.zip"
```

The verifier checks the ZIP and [file inventory](../evidence/PQCR-200A/SHA256SUMS) against embedded SHA-256 values before unpacking into a fresh directory. It verifies all paths and contents before and after running the frozen code. The nested kit and archived report have separate pins. The original kit checks its own manifest and reconstructs the comparison from each record's saved answers, following correction links. The outer verifier also compares the successful reports byte for byte and checks agreement of provider answers and recorded native module identities.

Exit 0 prints one deterministic JSON record. A pin mismatch, failed audit, changed result, missing test, skip or runtime failure returns nonzero. The [CI workflow](../.github/workflows/excavation.yml) runs the capsule as an unprivileged user in a separate network namespace and compares stdout with the retained bytes. Local isolated Python flags restrict imports and bytecode writes. They do not disable networking.

## Observations

**OBSERVED · PQCR-200A local audit · 29 December 2026 UTC** (30 December in Adelaide). Base `84b2a8713278c71ba7cf53b034fd5f7f1b5f9961` with the PQCR-200A changes, Debian 13 x86-64, CPython 3.12.16. The verifier SHA-256 was `d928fda7493d52944b761ed7b69fde8aba14200e9fd685109f53602552fb1070`. Running `uv run --offline --no-project python -I -B -S capsule/verify.py` returned 0. All 129 files and 110 original tests passed. No tests were skipped.

| Frozen audit | Expected and observed | Kit exit | Chain | Comparison |
| --- | --- | ---: | ---: | --- |
| R1a | UNSUPPORTED | 1 | 1 | 20 unsupported rows retained |
| R1b | MATCH | 0 | 2 | Corrects R1a, 20/20 and identical report |
| R2 | MATCH | 0 | 1 | 20/20 and identical report |
| R3 | MATCH | 0 | 1 | 20/20 and identical report |

The unsupported observation is required evidence of the first attempt. Only that specific record may return 1. The three matches agree on all 15,327 bytes of the [archive report](../evidence/PQCR-001A/archive/report.json). The [result](../evidence/PQCR-200A/result.json) includes the full identities, counts and parent link. [Regression controls](../tests/test_capsule.py) exercise detached execution, altered inputs, correction loss, audit status, skipped tests and preservation of the working copies of historical evidence.

This is an audit of saved observations. It establishes no new live provider, platform, timing or proof result. Commit and publication identifiers are declarations tied to the reviewed inventory. The command does not contact GitHub, Figshare or QSOL-IMC or authenticate an operator. Bytes served by the remote deposit have not been independently compared here. For a fresh provider run follow the [v1 replay instructions](../README.md#replay-from-the-portable-kit).
