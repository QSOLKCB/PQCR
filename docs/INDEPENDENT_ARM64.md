# PQCR-204-R2 — THE INDEPENDENT ARM64 REPLAY

[Plan 1](../terrain/PLAN.md) · [Manual workflow](../.github/workflows/terrain-r2.yml) · [Hosted steps](../.github/actions/arm64-replay/action.yml) · [Offline reader](../terrain/r2.py) · [Tests](../tests/test_terrain_r2.py)

**DECLARED · Awaiting an operator return and review.** Can someone other than the preparer take the frozen [second terrain handoff](SECOND_TERRAIN.md#operator-handoff) to GitHub-hosted Ubuntu 24.04 ARM64 and repeat the offline comparison? The original [automated return](../evidence/PQCR-204/arm64.json) remains separate. The [reference inputs, versions and limitations](SECOND_TERRAIN.md) are unchanged.

## Dispatch from main

1. Review the source on `main`, including the workflow and the [nine-file handoff](../terrain/handoff.sh). Save the full revision. Confirm the ZIP digest against a trusted copy of the earlier PQCR-202 pin. Stop on any difference.
2. In **Actions → PQCR-204-R2 independent ARM64 replay → Run workflow**, select **main**. Paste the checked 64-character ZIP digest alone. Confirm the declaration only if you are a separate operator from the preparer and will review the run. Your GitHub login will be public.
3. Open the run and compare its commit with the one you reviewed. Keep the run URL, attempt number and **Evidence SHA-256** from the job summary. If the revision changed, retain the attempt and review the new source before dispatching again.

From your trusted checkout, run the following before dispatch.

```sh
(
  set -eu
  git switch main
  git pull --ff-only origin main
  test -z "$(git status --porcelain)"
  git rev-parse HEAD
  pin=0590064e9be5333a98866b976300ae1a4bd4db6f1a00fa39841c66a0a22bac07
  printf '%s  %s\n' "$pin" evidence/PQCR-202/PQCR-202-v1.zip | sha256sum --check
  echo "$pin"
)
```

## What runs

The job checks the actor, triggering account, workflow, revision and external ZIP pin. A retry by a different account must start a fresh dispatch. The runner stages the nine pinned files and prepares CPython 3.12 with [hash-locked ARM64 wheels](../terrain/aarch64.txt) while connected. It then runs the collector, workers and trusted reader inside an unprivileged network namespace with no external interface. The runner itself stays connected for orchestration and artifact upload.

| Observation | Expected outcome | Record |
| --- | --- | --- |
| Package and protocol, both attempts | Verified restore of 66 members, six runs and four historical records. Both tables match 20 and 32 rows including first failures. | Both receipts |
| Interpreter deliberately omitted | 76 unresolved live cases, exit 1 | `blocked.json` |
| Prepared replay | 52 ML-DSA-65 and 24 ML-KEM-768 matches, exit 0 | `return.json` |
| Native build comparison | Report each module against x86-64 separately | `return.json` → `cbom.native_vs_x86` |

A preparation failure selects an unavailable interpreter and keeps the failed job visible. A valid incomplete or different comparison still produces evidence and fails the job. An invalid transfer or unverifiable return stops publication. Keep the run link even if there is no artifact. Never replace an earlier attempt.

## Verify the downloaded evidence

Download the **PQCR-204-workflow_dispatch-RUN-ATTEMPT** artifact and extract it into a fresh directory. Use the same reviewed checkout. Disconnect before running the following from the repository root. Supply the **Evidence SHA-256** from the job summary when prompted. It hashes the exact `SHA256SUMS` file and differs from the input ZIP digest and GitHub's artifact digest.

```sh
(
  set -eu
  read -r -p 'Extracted directory (absolute path)  ' folder
  read -r -p 'Evidence SHA-256 from the job summary  ' pin
  uv run --offline --no-project python -I -B -S terrain/r2.py verify \
    "$folder" --sha256 "$pin" --revision "$(git rev-parse HEAD)"
)
```

The standard-library reader accepts exactly `SHA256SUMS`, `provenance.json`, `blocked.json` and `return.json`. It checks the external digest before interpreting JSON, screens for the [existing sentinels](../durable/study.py), rebuilds both receipts from local pinned inputs and checks the actor, host, preparation and exit codes. No provider installation is required. Exit 0 means functional agreement, 1 retains a valid incomplete or different comparison and 2 indicates invalid evidence or setup. A PR rehearsal runs the same steps as `AUTOMATION` and the manual reader rejects its bundle.

## Return and review

Compare the recorded workflow URL, source SHA, public operator, triggering actor, run ID and attempt against GitHub. Save the artifact before it expires. Share the four reviewed files, send the evidence digest by a separate trusted channel and include a statement in your own words covering the following points.

- Who operated the replay, who prepared the handoff and how their roles differed
- Reviewed revision, independent pin source, run URL and attempt
- Hosted environment, wheel preparation, isolation observed in the job, local verification result and any deviations or prior failures

A reviewer repeats the offline check, compares the statement and records against the GitHub run, and records a separate decision under the [release criteria](../ROADMAP.md#synthetic-endurance-and-release-decisions). Both receipts keep `independence=UNVERIFIED`. The declaration, account and checksums alone cannot establish operator independence, physical hardware or network isolation. A valid discrepancy can inform the portable evidence decision while limiting the live portability claim.
