# PQCR roadmap

[Project overview](README.md) · [Research method](docs/METHOD.md)

## v1.0.0 — THE REPRODUCIBLE ARCHIVE

Released on **29 December 2026** at [`928b342dd92f85ae0bf5ec8bb87eba655268e72a`](https://github.com/QSOLKCB/PQCR/commit/928b342dd92f85ae0bf5ec8bb87eba655268e72a). All six original missions are implemented. The [workstation replay](docs/WORKSTATION_REPLAY.md) reproduced the signed archive’s 20 decisions and first failures and all 15,327 report bytes. The evidence for the other studies is listed separately below.

[Release notes](https://github.com/QSOLKCB/PQCR/releases/tag/v1.0.0) · [Figshare DOI 10.6084/m9.figshare.35508883.v1](https://doi.org/10.6084/m9.figshare.35508883.v1) · [Replay v1.0.0](README.md#replay-from-the-portable-kit) · [Open research questions](#open-research-questions)

## From preparation to replay

The [preserved advanced plan](docs/archive/PQCR_ADVANCED_PLAN.md) records the proposal. The released programme incorporates the [implementation decisions](docs/EXCAVATION.md) and [ten research invariants](docs/INVARIANTS.md). Evidence follows the [six labels](docs/METHOD.md#evidence-labels) in the research method. A missing prerequisite limits the conclusion we can draw. Record the gap and continue independent work.

| Mission | Status | Deliverable and evidence |
| --- | --- | --- |
| PQCR-000 · Foundations | Released | [Study protocol](docs/PQCR-001.md), [record template](docs/EXPERIMENT.md) and research method. |
| PQCR-000A · THE EXCAVATION | Released | [Donor and attribution register](docs/EXCAVATION.md), preserved plan, architecture, Python CLI, exact public inputs, 20 unique planned IDs, negative tests and CI. |
| [PQCR-000B · THE LEDGER](docs/LEDGER.md) | Released | [Replay a synthetic receipt](README.md#replay-a-synthetic-receipt) against frozen Unicode bytes. Verify identity exclusion, exact ID coverage, failure stages, all five totals and correction history. [Regression tests](tests/test_ledger.py) include rehashed inconsistent claims. |
| [PQCR-000C · THE GLASS BOX](docs/GLASS_BOX.md) | Released | [Run 1,000 synthetic cycles](README.md#run-the-glass-box) through ordered checks, simulated provider outcomes, ledger replay and diagnostic comparisons. Retain fault and interruption probes separately. |
| [PQCR-001A · THE SIGNED ARCHIVE](docs/SIGNED_ARCHIVE.md) | Released | [Replay the signed archive](README.md#verify-the-signed-archive). OpenSSL and PQClean matched four public vector checks and all 20 archive decisions across four directions. The [record](evidence/PQCR-001A/archive/report.json) preserves case digests, stages and outcomes. |
| [PQCR-001B · THE INDEPENDENT WITNESS](docs/INDEPENDENT_WITNESS.md) | Released | [Run the second reader](README.md#run-the-independent-witness). It matched all 20 decisions and first failures, rebuilt the [15,327-byte archive report](evidence/PQCR-001A/archive/report.json) and reproduced the [Unicode ledger fixture](tests/fixtures/ledger/golden.json). |

### Separate engineering qualification

The [000C qualification record](docs/GLASS_BOX.md#local-qualification-record) reports **1,000 synthetic cycles**, 20,000 matching control rows, 100 fault probes and ten cooperative interruptions. All 1,110 receipt pairs matched with diagnostics off and on. The [resource readings](docs/GLASS_BOX.md#evidence-and-resource-readings) compare ten windows with the first 100 cycles. Real process-crash recovery remains open.

### Real provider evidence

PQCR-001A recorded four acceptances and sixteen rejections. Twelve cases reached a signature provider. Eight stopped at earlier checks. Each direction contains an original, a changed payload, a changed manifest, an unexpected signer and a missing signature. Record the first failing check. Keep additional parser robustness cases in a separate suite. An execution error, unsupported case or unexecuted row must remain visible.

PQCR-001B also checked a fresh run and a deliberately substituted signature. The [comparison record](docs/INDEPENDENT_WITNESS.md#observations-and-disagreements) distinguishes protocol agreement from a separate operator's replay. The [workstation study](docs/WORKSTATION_REPLAY.md) records the separate operator’s result. Optional PROVENANCE packaging remains open and must preserve public artefact identities.

## Shared secrets and subsequent studies

[Run PQCR-002](README.md#run-the-shared-secret-study) to repeat the ML-KEM-768 exchanges with disposable keys. The retained report supports a structural check against a trusted digest. Repeating the cryptographic comparisons requires new keys. The [study record](docs/SHARED_SECRETS.md) separates the twelve in-memory comparisons, twelve input checks and two injected failure probes.

| Mission | Status | Research question | Evidence for review |
| --- | --- | --- | --- |
| [PQCR-002 · SHARED SECRETS](docs/SHARED_SECRETS.md) | Released | Can two ML-KEM-768 providers agree in both directions? | [24/24 cases matched](evidence/PQCR-002/report.json). Four originals agreed. Eight changed-ciphertext or wrong-key cases disagreed. Twelve malformed inputs stopped at PQCR checks. |
| [PQCR-003 · THE COST OF VERIFICATION](docs/VERIFICATION_COST.md) | Released | How does archive size affect verification cost for two signature families? | [Run the benchmark](README.md#measure-verification-cost). 28 controls matched before 2,412 timed operations. The [report](evidence/PQCR-003/report.json) binds six raw files, encoded sizes, median, p95, p99, host and worker peak RSS. |
| [PQCR-004 · PROVIDER MIGRATION](docs/PROVIDER_MIGRATION.md) | Released | Can a replacement verifier still read historical bundles? | [Repeat the switch](README.md#replay-provider-migration). Ten historical cases matched on the replacement. Both original verifiers matched before and after the switch. The [record](evidence/PQCR-004/report.json) binds the original report digest to the rollback check. |
| [PQCR-005 · CHECKED INTERFACES](docs/CHECKED_INTERFACES.md) | Released | Which properties of a manifest reader can we prove? | [Run the Ada reader](README.md#check-the-manifest-reader) and [repeat the proof](README.md#repeat-the-spark-proof). GNATprove discharged [28 checks](evidence/PQCR-005/gnatprove.txt). All 34 policy tests and 601 manifest comparisons matched. |
| [PQCR-006 · INDEPENDENT REPLAY](docs/INDEPENDENT_REPLAY.md) | Released | Can another operator reproduce an archived result without the original workstation? | [Run the v1 kit](README.md#replay-from-the-portable-kit). The local and hosted replays each recovered 20/20 rows and the original 15,327 bytes. The [record chain](docs/INDEPENDENT_REPLAY.md#observations) preserves the earlier unsupported attempt. |
| [PQCR-006-R3 · INDEPENDENT WORKSTATION REPLAY](docs/WORKSTATION_REPLAY.md) | Recorded | Does a separately operated workstation reproduce the public archive? | [Audit R3](docs/WORKSTATION_REPLAY.md#audit-r3-without-providers). All 20 decisions and first failures, 16 provider answers, two native module hashes and 15,327 report bytes matched R1b and R2. |

The [PQCR-003 workflow](.github/workflows/cost.yml) checks public fixtures and audits the retained timings separately from the earlier studies. Timing runs are manual. No machine has to beat a latency or memory threshold.

The [PQCR-004 corpus](migration/corpus.json) freezes the first study’s public inputs, format, key fingerprints and expected decisions. [Migration CI](.github/workflows/migration.yml) distinguishes disagreements, unavailable capabilities and execution failures. The rollback test covers an already prepared environment. PQCR-006-R3 repeated the original archive comparison from prepared wheels. The full migration and rollback sequence remains a separate test.

[PQCR-005 CI](.github/workflows/checked.yml) checks the SPARK contracts and tests the compiled reader separately. The [proof boundary](docs/CHECKED_INTERFACES.md#proof-record) leaves file collection, provider calls and the relationship between the model and the binary open. The [PQCR-006 kit](evidence/PQCR-006/PQCR-006-v1.zip) targets the original signed archive. It requires neither Ada nor the signing software.

### Independent operator milestone

**Reproduced for the PQCR-001A public archive.** On 29 December 2026, `EmergentMonk` returned a [separate workstation record](evidence/PQCR-006/records/08d56c4604b7aaba590c3d24ae4c71e9bf1fbc07b97f3f1aa51e53772009f827.json) from Ubuntu 26.04.1 LTS. [Replay CI](.github/workflows/replay.yml) audits the submitted answers before preparing its own providers. The [scope and evidence](docs/WORKSTATION_REPLAY.md#evidence-and-scope) distinguish the verified comparison from operator-supplied environment details.

Further operators can follow the [transfer instructions](replay/OPERATOR.md) and return either a match or a discrepancy. Preserve version 1 and prior attempts when publishing corrections.

## Open research questions

These are candidate studies beyond v1.0.0. Each needs its own evidence before a result can be claimed.

| Question | Evidence to collect |
| --- | --- |
| Can a different operating system or CPU architecture reproduce the archive? | Record the toolchain and native binaries, then compare decisions, first failures and report bytes. Preserve any unsupported cases. |
| Can a second operator repeat the [SPARK proof](docs/CHECKED_INTERFACES.md#proof-record)? | Compare the source, assumptions, tool versions and discharged or outstanding obligations. |
| How do provider updates affect [migration](docs/PROVIDER_MIGRATION.md) and [verification cost](docs/VERIFICATION_COST.md)? | Replay the historical corpus before and after the switch, check rollback and retain raw timings on matched workloads. |
| Can a long-term evidence package preserve the original record identities? | Check the public inventory and correction history after transfer and recovery. Document how the trusted digests were obtained. |

## How study status changes

- **Proposed** means the question is open. A contributor may explore it and record partial observations.
- **In progress** links to the work and the exact study design.
- **In review** means the deliverables are available for inspection. Include failed, missing and unsupported cases.
- **Released** means the implementation and supporting material are included in a published version.
- **Recorded** links to the merged record and states what was observed. Reserve **independently reproduced** for a separate replay with its own evidence.

Keep prior records accessible when correcting a result. Link the correction in both directions and explain which conclusions changed. Update the [overview](README.md) when a runnable tool or published result becomes available.
