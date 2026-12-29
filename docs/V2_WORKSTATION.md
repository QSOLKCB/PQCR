# PQCR-205 and PQCR-206 · Independent workstation qualification

[Roadmap](../ROADMAP.md) · [Release scorecard](DURABLE_RECORD.md#release-scorecard) · [Returned checksums](../evidence/PQCR-205-206/R1/SHA256SUMS) · [Audit code](../scripts/workstation.py)

**R1 · 30 December 2026, Adelaide · REPRODUCED on Ubuntu x86-64.** EmergentMonk independently repeated the bounded admission proof and returned a verified package comparison. The review covers a separate operator running the project’s tools on a second x86-64 workstation. The [subsequent R2 review](INDEPENDENT_ARM64.md#reviewed-return) covers the predeclared Ubuntu 24.04 ARM64 target.

## Question and result

Can a workstation reproduce the exact admission corpus, discharge the same proof obligations and return a fresh comparison while preserving an unsuccessful attempt? The [admission study](CHECKED_BOUNDARY_II.md) requires the same first outcomes and zero unproved obligations. The [transfer study](DURABLE_RECORD.md) requires the unchanged package, full accounting for selected cases and a correction that verifies against its original parent.

| Observation | Workstation result | Evidence |
| --- | --- | --- |
| Admission decisions | 1,500/1,500 agreed, including 469 passes and 1,031 rejections. Both files matched the reference byte for byte. | [Case log](../evidence/PQCR-205-206/R1/parity/cases.tsv) · [Summary](../evidence/PQCR-205-206/R1/parity/summary.json) |
| GNATprove | All 15 package and subprogram entries analysed. 20 flow and 57 prover checks discharged. Zero justified and zero unproved. | [Transcript](../evidence/PQCR-205-206/R1/proof.txt) · [Report](../evidence/PQCR-205-206/R1/gnatprove.out) |
| Package audit | 66 payload members plus manifest, six CBOM bindings, four historical records and 52 protocol rows verified. No live cases requested. | [Audit-only return](../evidence/PQCR-205-206/R1/audit.json) |
| Unprepared comparison | All 76 live cases remained unresolved with reason `NOT_PREPARED`. Both collection and verification exited 1 as planned. | [Blocked parent](../evidence/PQCR-205-206/R1/blocked.json) |
| Prepared correction | 20/20 archive-v1, 32/32 archive-v2 and 24/24 ML-KEM-768 matched. Collection and verification exited 0. | [SETUP correction](../evidence/PQCR-205-206/R1/corrected.json) |
| Procedure | All 20 recorded exit codes matched their declared expectations. | [Stage log](../evidence/PQCR-205-206/R1/status.tsv) · [Environment](../evidence/PQCR-205-206/R1/environment.txt) |

**DERIVED.** The correction has a distinct run ID and cites the blocked file’s full digest and run ID. There were zero different, unsupported, failed or unresolved cases in the prepared run. Both archive decision tables and all ordered live classifications matched the [Debian reference](../evidence/PQCR-206/corrected.json). The reported native SHA-256 values for all three modules matched the [x86-64 update](../evidence/PQCR-203/update.json). Shared binaries limit claims about implementation diversity.

The workstation report occurs verbatim in the submitted transcript. Its 77 ordered source-location messages agree with the [hosted proof](../evidence/PQCR-205/gnatprove.txt). Solver shares and tool paths differ. Only the admission facts, predicates, stage selection and bounds in the [proof scope](CHECKED_BOUNDARY_II.md#proof-record) are covered. The earlier local Why3 socket failure remains part of the record.

## Provenance

- [Merged revision](https://github.com/QSOLKCB/PQCR/commit/90bf418ed367f4c9f5ddaa246a2c83ef5e6994d8) `90bf418ed367f4c9f5ddaa246a2c83ef5e6994d8`, tree `555f6132ddc1c5bad05409058a35d734afbcadd4`. The supplied runner exported this revision into a new directory.
- **DECLARED** by EmergentMonk on Ubuntu 26.04.1 LTS, kernel 7.0.0-48-generic, Ryzen 9 5950X, CPython 3.12.13 and uv 0.13.9. The recorded interval was 19:18:22–19:21:07 UTC on 29 December 2026. Start and finish identify the run only. No performance claim follows.
- The operator ran `bash PQCR-v2-qualify.sh --manual` after verifying runner SHA-256 `fc7fdf20fde9ed8a41efcafdc2235557f8677e31de5eac71392f71690b8445ec`. The operator confirmed disconnection for initial audit and the unprepared attempt, reconnected for pinned tool and wheel preparation, then confirmed disconnection for the build, proof and live replay. The [proof procedure](CHECKED_BOUNDARY_II.md#operator-replay) and [transfer procedure](DURABLE_RECORD.md#operator-handoff) give the underlying commands. This run used separate collector and reviewer directories, all three profiles and the x86-64 lock.
- The [pinned tools](../checked/prepare.sh) were GNAT 14.2.0, GPRbuild 22.0.0 and GNATprove 14.1.0-1. The [provider lock](../terrain/x86_64.txt) selects cryptography 50.0.0 and pqcrypto 0.3.4. The algorithms, public fixtures and controls follow [PQCR-204](SECOND_TERRAIN.md). No standards or parameter changes were introduced.
- The independently supplied terminal digests matched the received archive and all three JSON returns. The repository preserves all ten regular files byte for byte, including the submitted nine-entry checksum list. The tar wrapper and its local ownership metadata are omitted. The archive SHA-256 is `f7e912642b0f480cce891872c761f927a34af0b3f9e54284bc5f03a5bad3344f`.

The operator submission and separate review establish the basis for recording independent operation here. Each original receipt keeps `OPERATOR_DECLARED`, `independence=UNVERIFIED`, `CONTROL` and detached assurance `NOT_PRESENT`. The software cannot authenticate a person, attest hardware or observe physical disconnection. This comparison does not establish portability on the ARM64 target.

## Audit offline

From the repository root, use Python 3.11+ with the standard library. The first command needs only the checkout. The optional second command checks the original archive against the operator digest before reading its exact members in memory.

```sh
uv run --offline --no-project python -I -B -S scripts/workstation.py check
```

```sh
uv run --offline --no-project python -I -B -S scripts/workstation.py check \
  --archive /path/to/PQCR-v2-workstation.tar.gz
```

Expect exit 0 with ten verified files, 20 stages, 1,500 matches, 76 unresolved parent cases and 76 live matches in the correction. Invalid inputs or discrepancies exit 2. The checker regenerates the Python corpus, compares the saved proof and stages a trusted reviewer to verify all three returns. It neither runs a prover nor calls live providers. The [CI job](../.github/workflows/boundary.yml) performs a fresh Ada comparison and proof separately from this audit. [Regression controls](../tests/test_workstation.py) cover changed inputs and reconstructed checksums, omitted or added files, links, incorrect exits, proof drift and parent replacement.
