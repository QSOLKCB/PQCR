# PQCR-203 — THE AGILITY MATRIX

[Roadmap](../ROADMAP.md) · [Protocol](../agility/protocol.py) · [Worker](../agility/worker.py) · [Collector and audit](../agility/study.py) · [Regression tests](../tests/test_agility.py)

**Question.** Does changing the cryptography wheel and its bundled OpenSSL preserve the decisions and first failures of both registered archives and the role outcomes of ML-KEM-768? Can a fresh process in the baseline environment reproduce the original observations?

**DECLARED.** A different decision, first failure, witness answer or KEM outcome contradicts the functional prediction. A changed baseline identity on return prevents a rollback match. The update target is the version already pinned by PQCR v1. The earlier build is a separate experimental baseline. The [original lock](../uv.lock), historical signatures and previous records remain fixed.

## Observations

**OBSERVED · 30 December 2026 Adelaide, 29 December UTC.** Codex ran the study on Debian 13 x86-64, AMD EPYC 9V45, CPython 3.12.16 and uv 0.13.15. The tested base was `58243ad3da0435ecaeafb597a322323cfea6f99b` with the PQCR-203 additions. Each phase records its source SHA-256 inventory. The [complete run](../evidence/PQCR-203/matrix.json) has ID `cf4b5921df9d4dd997c20119a8979461`.

| Phase | A · cryptography / OpenSSL | archive-v1 | archive-v2 | ML-KEM-768 | Timed calls |
| --- | --- | ---: | ---: | ---: | ---: |
| [Baseline](../evidence/PQCR-203/baseline.json) | 48.0.0 / 4.0.0 | 20/20 | 32/32 | 24/24 | 60 |
| [Update](../evidence/PQCR-203/update.json) | 50.0.0 / 4.0.1 | 20/20 | 32/32 | 24/24 | 60 |
| [Rollback](../evidence/PQCR-203/rollback.json) | 48.0.0 / 4.0.0 | 20/20 | 32/32 | 24/24 | 60 |

All 228 rows matched. There were zero disagreements, unsupported cases, execution failures or unresolved cases. The update changed A's version, backend, distribution metadata and native module digest. B's pqcrypto 0.3.4 PQClean modules stayed fixed. The return process recovered the original observed inventory and all 76 outcomes. Both collection and verification exited 0. A clean export repeated all 228 outcomes and observed provider inventories. CPython 3.13.5 audited a copy without providers.

**Negative control.** A [second run](../evidence/PQCR-203-unavailable/matrix.json) with ID `8037b6c0c49f401dbbdc7655b0c9711d` used a deliberately absent rollback executable. [Baseline](../evidence/PQCR-203-unavailable/baseline.json) and [update](../evidence/PQCR-203-unavailable/update.json) each retained 76 matches. [Rollback](../evidence/PQCR-203-unavailable/rollback.json) recorded `ENVIRONMENT_UNAVAILABLE`, 76 unresolved rows and zero samples. Both collection and audit exited 1. No other failures occurred.

## Repeat the study

From the checkout root, audit either result with the standard library. The second command should exit 1. The audit checks internal consistency and the supplied digest. A fresh provider run is a separate operation.

```sh
uv run --offline --no-project python -I -B -S agility/study.py check
uv run --offline --no-project python -I -B -S agility/study.py verify \
  evidence/PQCR-203-unavailable \
  --sha256 114e9b1195c087ee0d22a7fbc155b88e19468095a4451bd44e2f6dd3a08452f4
```

The trusted [complete matrix pin](../agility/matrix.sha256) is `d176f5ddc9ed70352b559454618dbb70cc9d29058f2220e0415e23a2996314a5`. Use a trusted checkout for the reader and pin. Preserve the original run and use a fresh output directory for each attempt.

**Prepare once** on Linux x86-64 with CPython 3.12 and glibc 2.34 or newer. Use a new directory for the [baseline](../agility/baseline.txt) and [update](../agility/update.txt) environments. Setup can download missing wheels. With all four packages per environment cached, add `--offline` to both uv commands as in the local preparation.

```sh
work=$(mktemp -d)
(
  set -eu
  echo "${work:?Missing preparation directory}"
  for build in baseline update; do
    uv venv --python 3.12 "$work/$build"
    uv pip sync --python "$work/$build/bin/python" --only-binary :all: \
      --require-hashes "agility/$build.txt"
  done
)
```

**Disconnect and run** in the same shell. If you start a new shell, restore `work` to the printed directory first. The subshell saves the output location before running. It checks the copy even for incomplete results.

```sh
(
  set -eu
  : "${work:?Set work to the prepared directory}"
  out=$(mktemp -d)
  echo "$out"
  rc=0
  uv run --offline --no-project python -I -B -S agility/study.py run "$out/run" \
    --baseline "$work/baseline/bin/python" --update "$work/update/bin/python" \
    > "$out/result.json" || rc=$?
  cat "$out/result.json"
  [ "$rc" -le 1 ] || exit "$rc"
  pin=$(python3 -I -B -S -c 'import json,sys; print(json.load(sys.stdin)["matrix_sha256"])' < "$out/result.json")
  cp -R "$out/run" "$out/copy"
  audit=0
  uv run --offline --no-project python -I -B -S agility/study.py verify \
    "$out/copy" --sha256 "$pin" || audit=$?
  [ "$audit" -eq "$rc" ] && [ "$rc" -eq 0 ]
)
```

Add `--rollback "$work/absent/bin/python"` to the run command to repeat the negative control. By default rollback launches the baseline interpreter again. A missing interpreter preserves the planned rows. Worker errors also leave the other phases eligible to run. Exit 0 requires complete functional and timing records, the selected change and restored baseline. Exit 1 retains an incomplete or different result. Exit 2 indicates invalid input, evidence or local I/O. The [workflow](../.github/workflows/agility.yml) prepares wheels first and denies network access during execution and copy verification.

## What the results cover

- **ML-DSA-65.** The [registry](PROFILE_REGISTRY.md) checks both fixture sets, external pins, historical report and admission record. Each phase runs the two pinned [public controls](../tests/vectors/NIST-NOTICE.txt) on each verifier. The matrix uses the registered inputs and ordered cases with an explicit phase-specific provider binding. A row records `ACCEPT` or the first failing stage, alongside the [witness](INDEPENDENT_WITNESS.md) result. The witness reads the v1 inputs independently. For v2 it shares the generated specimen. Both readers use the same verifier adapter. A provider failure cannot satisfy a rejection.
- **ML-KEM-768.** The [PQCR-002 report](../evidence/PQCR-002/report.json) fixes roles and expectations. Each case uses a fresh isolated process and disposable keys. AA, BB, AB and BA name the key owner and encapsulator. The owner decapsulates. Per phase four originals agreed and eight changed-ciphertext or wrong-key comparisons disagreed. Twelve malformed inputs stopped at the PQCR length or format checks. Only an outcome leaves the worker. No key, ciphertext, shared value or fingerprint of these values enters the new records. The [original study](SHARED_SECRETS.md) and [archive profile](PROFILE_REGISTRY.md) retain the standards and errata scope.
- **Timing.** For each profile, both readers must match every row and both verifier controls must pass before measurement. One serial worker repeats the AA original in memory, including public key import, signature verification, manifest parsing and payload comparison. Three warm-ups precede 30 raw `perf_counter_ns` observations per profile per phase. Each call must accept. A failed series retains its completed prefix separately from admitted sample totals. Setup, witness and KEM work are outside the timer. The 180 samples in the successful run support inspection of that workload only. No speed threshold or ranking applies.
- **Classification.** `SUPPORTED_AND_MATCHED` requires exact agreement. `SUPPORTED_BUT_DIFFERENT` records a conflicting outcome. `EXPLICITLY_UNSUPPORTED` covers a missing capability. `EXECUTION_FAILED` covers errors including malformed responses, timeouts and identity drift. `UNRESOLVED` covers missing environments and cases blocked by a disagreeing vector control.

## Record and limitations

The collector allocates a run ID before invoking workers. Each phase has a declared and observed CBOM, vector results, ordered cases, timing series and a receipt binding run, phase and canonical CBOM, observation and row digests. Receipt identity hashes the ASCII domain `PQCR/agility/v1`, a zero byte and the [canonical receipt](LEDGER.md#canonical-bytes-and-identity) excluding its own identity. The matrix binds all three file digests and derives both changes. The provider-free audit reconstructs each phase and the matrix from the fixed corpus and retained answers, then compares exact bytes.

Compare decisions, first failures, roles and implementation identities across runs. Expect fresh run IDs, timing samples and file hashes. The record cannot authenticate a host or prove execution. Wheel hashes constrain preparation. Module hashes describe the loaded extensions. Upstream build flags, indirect dependencies and installed wheel provenance remain unresolved. Switching prepared interpreters tests a local rollback. In-place upgrades, another architecture, independent operator replay and secure erasure remain outside the result.
