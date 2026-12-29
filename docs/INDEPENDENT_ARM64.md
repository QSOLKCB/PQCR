# PQCR-204-R2 — THE INDEPENDENT ARM64 REPLAY

[Plan 1](../terrain/PLAN.md) · [Manual workflow](../.github/workflows/terrain-r2.yml) · [Hosted steps](../.github/actions/arm64-replay/action.yml) · [Offline reader](../terrain/r2.py) · [Tests](../tests/test_terrain_r2.py)

**REPRODUCED · 30 December 2026, Adelaide.** EmergentMonk operated the [declared target](../terrain/PLAN.md) and independently verified the resulting records on x86-64. Both archive tables and all 76 live comparisons matched. The [first hosted run](../evidence/PQCR-204/arm64.json) remains an automated observation.

## Reviewed return

**Operator statement, confirmed by Trent Slade (EmergentMonk).** Codex prepared the workflow and frozen handoff. EmergentMonk supplied the package digest, initiated the replay, downloaded the result and submitted it for review. The operator also returned a separate local verification and confirmed disconnection at the workstation prompt.

**Provenance.** [Run 52599410256, attempt 1](https://github.com/QSOLKCB/PQCR/actions/runs/52599410256/attempts/1) began on 29 December 2026 at 19:44:16 UTC. The GitHub event, actor and triggering account agree with the [request](../evidence/PQCR-204-R2/hosted/provenance.json). EmergentMonk used `workflow_dispatch` on `main` at [b40118743e0befa6d131f6f0d314333317b9a419](https://github.com/QSOLKCB/PQCR/commit/b40118743e0befa6d131f6f0d314333317b9a419). The [job log](https://github.com/QSOLKCB/PQCR/actions/runs/52599410256/job/162761123612) records the Ubuntu ARM64 image and network namespace command. Both returns report Ubuntu 24.04 AArch64 and Python 3.12.3.

| Returned evidence | Observed result | Exit |
| --- | --- | ---: |
| [Unprepared control](../evidence/PQCR-204-R2/hosted/blocked.json) | Package verified, 20 + 32 protocol rows matched, 76 live cases unresolved | 1 |
| [Prepared replay](../evidence/PQCR-204-R2/hosted/return.json) | Same package and protocol, 52 ML-DSA-65 and 24 ML-KEM-768 matches, zero other outcomes | 0 |
| [Workstation review](../evidence/PQCR-204-R2/local/verification.json) | Both returns verified on [Ubuntu 26.04.1 x86-64](../evidence/PQCR-204-R2/local/environment.txt) with Python 3.14.4 and uv 0.13.9 | [0](../evidence/PQCR-204-R2/local/status.txt) |

Both attempts verified the same 66-member package, six CBOM bindings and four historical records. Detached assurance stayed `NOT_PRESENT`. The [PQCR-203 reference](../evidence/PQCR-203/update.json) and the ARM64 return agree on every expected outcome. All three observed native modules differed in SHA-256 from x86-64. The workstation reader checked the records without calling providers.

**Review decision.** Operator separation is accepted for this run based on the confirmed roles, manual event, matching provenance and separate offline return. Both original receipts keep `OPERATOR_DECLARED` and `independence=UNVERIFIED`. A PR rehearsal cannot meet this condition. Local isolation is operator-declared. The evidence supports these versions and operations. It cannot establish physical hardware identity, broader platform support or certification.

## Audit the retained return

From the checkout root, run the standard-library check with Python 3.11 or later.

```sh
uv run --offline --no-project python -I -B -S terrain/r2.py check
```

The reader checks both exact file inventories, checksums and sentinels, reconstructs the hosted comparison and compares the entire regenerated report to the submitted 2,634 bytes. Expect exit 0, eight verified files, 76 unresolved control cases and 76 live matches. A changed file, additional member or different verification result fails the audit. [Terrain CI](../.github/workflows/terrain.yml) runs it with networking denied before provider preparation.

The review checked the ZIP against GitHub and the local archive against the operator's terminal digest. Only the eight public files are retained. The following digests distinguish the transport archives from their contents.

| Object | SHA-256 |
| --- | --- |
| GitHub artifact ZIP | `ac73d59bae4cc0ad432ca68f4233e89be3a4bd162bb281d3c2290fb97412f91d` |
| [Hosted SHA256SUMS](../evidence/PQCR-204-R2/hosted/SHA256SUMS) | `d7b0be2ce77cbd9dc6d46ea2094bbc034578b0cbe0c831de48afc510360adf9e` |
| Workstation tar.gz | `7aa9ae396b218bf3a00160099b28c9d765e3e7b25b1642fc84508d1ffe87bf98` |
| [Local SHA256SUMS](../evidence/PQCR-204-R2/local/SHA256SUMS) | `40067887bc75f2283928852fb5ddca368c4de80a8d79afbf324f7bd95cee23b6` |
| Verification JSON | `98462e0b9d3c3f8a4d3781521e1c5f3c802a4c37ee62d5f2e641d347bd1f9fdf` |

The remaining instructions describe a fresh attempt. Keep its revision and evidence digest separate from the reviewed pair.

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
