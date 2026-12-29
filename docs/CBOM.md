# PQCR-201 — THE CRYPTOGRAPHIC BILL OF MATERIALS

[Overview](../README.md) · [Roadmap](../ROADMAP.md) · [Registry](PROFILE_REGISTRY.md) · [Inventory code](../src/pqcr/cbom.py) · [Evidence digests](../evidence/PQCR-201/SHA256SUMS)

Can a reviewer identify the exact provider evidence behind a result, including a run that lacked a provider? We expected every profile probe to have a verifiable binding and a graph covering both roles. A lost unsupported result, acceptance of a substituted receipt or failure to recognise the deliberately shared backend would contradict that prediction.

## Audit without providers

Use the development checkout with Python 3.11+ and the standard library. No dependency installation, Git history or network service is needed.

```sh
uv run --offline --no-project python -I -B -S scripts/cbom.py check
uv run --offline --no-project python -I -B -S -m unittest discover -s tests -p test_cbom.py -v
```

The [audit command](../scripts/cbom.py) pins the SHA-256 inventory outside its seven files. It checks all three original probe bindings, three new runs and a separate synthetic fixture. A successful audit requires the partial observations to remain partial. The reader checks canonical bytes, profile membership, vector controls, stage order, row coverage, totals, provider facts, graph, gaps and receipt. It replays local policy using the saved verdicts. It performs no fresh cryptographic verification.

Check a single archived live run against a known outer digest with the same source revision.

```sh
uv run --offline --no-project python -I -B -S scripts/cbom.py verify \
  evidence/PQCR-201/live-v2.json \
  --sha256 9a6df0a69e99dc2d0c0ee485bdd9be9052117020e2e2bd3997da38a441d72912
```

## Record and verify a new run

[Prepare the two providers](../README.md#prepare-the-python-providers) once. After disconnecting, run from the repository root. This example keeps the JSON even if a provider is unavailable and propagates the result.

```sh
(
  set -eu
  work=$(mktemp -d)
  file="$work/archive-v2.json"
  live=0
  .venv/bin/python -I -B scripts/profiles.py probe archive-v2 > "$file" || live=$?
  sha256sum "$file"
  pin=$(sha256sum "$file" | cut -d' ' -f1)
  audit=0
  python3 -I -B -S scripts/cbom.py verify "$file" --sha256 "$pin" || audit=$?
  printf 'live=%s audit=%s\n' "$live" "$audit"
  [ "$live" -eq 0 ] && [ "$audit" -eq 0 ]
)
```

Use `archive-v1` to repeat the import probe. The local digest checks the round trip. A recipient must obtain a trusted digest independently of the transferred bytes. A hash supplied with a file cannot authenticate its author. The verifier expects the producing source inventory, profiles and lockfile. Use a matching checkout when examining older runs.

| Command | Exit 0 | Exit 1 | Exit 2 |
| --- | --- | --- | --- |
| `profiles.py probe` | Complete functional match | Discrepancy or unavailable capability with JSON, or a local failure without a result | Invalid arguments |
| `cbom.py verify` | Valid run with complete match | Valid run with incomplete or differing outcomes | Invalid input, binding or digest |
| `cbom.py check` | All six bindings and the synthetic control agree | — | Inventory or evidence failure |

## Record format and trust boundary

The [profile CLI](../scripts/profiles.py) now emits a canonical `pqcr.run.v1` object. The original `pqcr.probe.v1` object is under `observation`. Consumers of `rows` and `providers` should read them there. The top level retains `profile_id`, `status` and `summary`. Each new attempt receives a fresh run ID before the probe. Compare observation digests across equivalent runs. Expect distinct receipt identities.

| Part | Meaning |
| --- | --- |
| `cbom.declared` | Profile identity and file digest, standard and format, capability contract, vector identity, source inventory and [locked](../uv.lock) versions. The reference wheels target the CPython 3.12 Linux x86-64 preparation lane. |
| `cbom.observed` | Adapter probe and vector answers, native module SHA-256, and available host facts. The launcher records OS, numeric kernel release, architecture, Python version, isolated mode, locale encoding and available numeric CPU identifiers. Package metadata digests cover the launcher's decoded METADATA text re-encoded as UTF-8. The worker reports the loaded module separately. |
| `cbom.derived` | All provider nodes and pairwise relationships computed from the recorded facts. |
| `cbom.unresolved` | Missing runtime or implementation details, compiler flags, actual installed wheel origin, indirect dependencies, system library mapping and network isolation. The lock has no source distribution for pqcrypto. A launcher using `-S` may see no distribution metadata even when the separate workers can load a provider. |

The run and `pqcr.cbom.v1` use the [restricted JSON encoding](LEDGER.md#canonical-bytes-and-identity). The `pqcr.run-receipt.v1` receipt binds the run ID, profile identity, status and SHA-256 of the canonical observation and CBOM. Hash the ASCII prefix `PQCR/run-receipt/v1`, a zero byte and the canonical receipt excluding only `receipt_identity`. The CBOM never needs the receipt's future identity. The outer file digest covers every byte. The live reader limits input to 65,536 bytes, rejects links and rebuilds the entire run for comparison.

The three earlier [PQCR-200 observations](PROFILE_REGISTRY.md#observations-and-limits) retain their exact bytes. Retrospective records use stable aliases assigned during import and refer to those files by digest. They have no fabricated host snapshot. The historical revision is the trusted repository snapshot containing the observations. The declared wheels describe the reference preparation, including for the partial run. Actual installations can differ.

## Provider relationships

| Evidence | Front ends | Result |
| --- | --- | --- |
| [Live v2](../evidence/PQCR-201/live-v2.json) | A · cryptography → OpenSSL, B · pqcrypto → PQClean | DISTINCT_REPORTED_FAMILIES |
| [Partial](../evidence/PQCR-201/live-partial.json) | A available, B unsupported | UNRESOLVED |
| [Synthetic control](../evidence/PQCR-201/shared-openssl.json) | Binding and CLI over the same simulated OpenSSL module | SAME_NATIVE_BYTES |
| Same synthetic control | Either front end and a second simulated OpenSSL build | SHARED_FAMILY |

The synthetic fixture uses two labels for one digest and a different digest for the other build. It contains no observations. Equal hashes establish byte equality within the record. Different hashes can still represent a common codebase. Distinct family names cannot establish independent authorship or dependency separation.

## Local observations

**OBSERVED · 30 December 2026 Adelaide, 29 December UTC.** Debian 13 x86-64, CPython 3.12.16, uv 0.13.15. Base `36ac6f5a2ca5001cf21fedbff8a2795a8351eff1` with PQCR-201 changes. Each live CBOM contains the tested source file digests. The inventory module SHA-256 is `8d3f220290ab49cd70885d0fd8c9c1148e77bbe1440e85381a6f410d8132e005`.

| Original binding | New probe | Matched | Unsupported | Probe exit |
| --- | --- | ---: | ---: | ---: |
| [Import](../evidence/PQCR-201/import-probe.json) | [archive-v1](../evidence/PQCR-201/live-v1.json) | 20 | 0 | 0 |
| [Admission](../evidence/PQCR-201/admission.json) | [archive-v2](../evidence/PQCR-201/live-v2.json) | 32 | 0 | 0 |
| [Partial](../evidence/PQCR-201/partial.json) | [archive-v2 with only A available](../evidence/PQCR-201/live-partial.json) | 16 | 16 | 1 |

All three new canonical observations matched their predecessors byte for byte. All mismatched, execution error and unexecuted totals were zero. The first two runs used the prepared archive extra. The partial run used `uv run --offline --no-project python -I -B -S scripts/profiles.py probe archive-v2`. Worker availability depends on the local installation. An initial collector assumed every dependency had a source archive and stopped on pqcrypto. The collector now records the absent field and the corresponding gap explicitly.

[Offline CI](../.github/workflows/cbom.yml) tests evidence drift and the shared fixture. [Live CI](../.github/workflows/archive.yml) prepares wheels first, runs both profile probes and checks their receipts in separate network-denied processes. A successful check covers the recorded files and internal consistency. It does not establish host authenticity, exhaustive dependency discovery, security certification or cross-platform portability.
