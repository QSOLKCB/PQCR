# PQCR roadmap

[Project overview](README.md) · [Research method](docs/METHOD.md)

## v2.0.0 — THE PORTABLE CRYPTO-AGILITY RECORD

**PQCR-205 and PQCR-206 independently repeated on Ubuntu x86-64.** [EmergentMonk’s workstation return](docs/V2_WORKSTATION.md) verifies the bounded proof and the package comparison. The [release scorecard](docs/DURABLE_RECORD.md#release-scorecard) still requires an independent return on the declared ARM64 target. v1.0.0 remains the published release.

The [original proposal](docs/archive/PQCR_V2_ROADMAP.md) is preserved verbatim. This roadmap governs implementation. [PQCR-100](https://qsol-imc.com/research/accessions/pqcr-100/) remains the institutional accession for v1.0.0. The proposed missions 100–106 become 200–206 in order. Two additional missions cover preservation before import and endurance before live comparisons.

### Mission sequence and minimum evidence

| Mission | Status | What must be demonstrated |
| --- | --- | --- |
| [PQCR-200A · THE TIME CAPSULE](docs/TIME_CAPSULE.md) | Implemented | Recover all 129 tagged files independently of current code. Run 110 frozen tests and audit R1a, R1b, R2 and R3 with the original reader. Preserve the correction and compare all 15,327 report bytes. [Local result](evidence/PQCR-200A/result.json) |
| [PQCR-200 · THE PROFILE REGISTRY](docs/PROFILE_REGISTRY.md) | Implemented | The [v1 import](profiles/archive-v1.json) preserves 20 cases. The [new profile](profiles/archive-v2.json) matched [32/32 controls](evidence/PQCR-200/admission.json) across four directions. [Tests](tests/test_profiles.py) reject 27 rehashed alterations and additional malformed inputs. The [partial run](evidence/PQCR-200/partial.json) retains 16 unsupported rows. |
| [PQCR-201 · THE CRYPTOGRAPHIC BILL OF MATERIALS](docs/CBOM.md) | Implemented | [Six verified bindings](docs/CBOM.md#local-observations) cover three retained probes and three fresh runs, including partial results. Each new profile probe emits a CBOM and receipt. The [shared OpenSSL control](evidence/PQCR-201/shared-openssl.json) covers identical bytes and different builds of one family. Installed wheel origins and indirect dependencies remain unresolved. |
| [PQCR-202 · THE PORTABLE EVIDENCE PACKAGE](docs/PORTABLE_EVIDENCE.md) | Implemented | [66 public members](evidence/PQCR-202/result.json), two clean transfers and a byte-identical rebuild. The [tests](tests/test_package.py) cover inventory drift, broken evidence links and correction cycles. A changed [detached signature](docs/PORTABLE_EVIDENCE.md#optional-detached-verification) fails separately from package integrity. Independent second-terrain transfer remains open. |
| [PQCR-202A · THE LONG HAUL](docs/LONG_HAUL.md) | Implemented | [3,200/3,200 synthetic cycles qualified](evidence/PQCR-202A/summary.json). The [3,300 records](evidence/PQCR-202A/cycles.jsonl) include 50 cooperative stops, 50 forced worker exits and all 100 retries. All 100 distinct historical mutations were rejected. |
| [PQCR-203 · THE AGILITY MATRIX](docs/AGILITY_MATRIX.md) | Implemented | [228/228 functional rows](evidence/PQCR-203/matrix.json) across baseline, update and rollback. Two archive profiles, fresh ML-KEM-768 cases in both directions, CBOM differences and 180 gated raw timings. A [missing rollback](evidence/PQCR-203-unavailable/matrix.json) retained all 76 unresolved cases. |
| [PQCR-204 · THE SECOND TERRAIN](docs/SECOND_TERRAIN.md) | Implemented · independent return pending | [Predeclared Ubuntu ARM64](terrain/PLAN.md) verified the package and reproduced both decision tables. [Hosted replay](evidence/PQCR-204/arm64.json) matched 76/76 live cases with different module digests. The [blocked control](evidence/PQCR-204/blocked.json) preserved 76 unresolved cases. A separate operator must still [return a record](docs/SECOND_TERRAIN.md#operator-handoff). |
| [PQCR-204-R2 · THE INDEPENDENT ARM64 REPLAY](docs/INDEPENDENT_ARM64.md) | Manual workflow ready · review pending | A separate operator checks the ZIP pin, dispatches on Ubuntu 24.04 ARM64, verifies the downloaded control and live records offline and submits a statement. Review the run provenance and separation before crediting independent operation. |
| [PQCR-205 · THE CHECKED BOUNDARY II](docs/CHECKED_BOUNDARY_II.md) | Independently reproduced · x86-64 | [Workstation GNATprove](evidence/PQCR-205-206/R1/gnatprove.out) discharged 77/77 checks. All [1,500 decisions](evidence/PQCR-205-206/R1/parity/summary.json) including 1,031 rejections reproduced byte for byte across the corpus covering all six payload classes. |
| [PQCR-206 · THE DURABLE RECORD](docs/DURABLE_RECORD.md) | Independent return verified · x86-64 | EmergentMonk’s [audit](evidence/PQCR-205-206/R1/audit.json) and [76 unresolved cases](evidence/PQCR-205-206/R1/blocked.json) remain linked to the [76/76 correction](evidence/PQCR-205-206/R1/corrected.json). [Repeat the review](docs/V2_WORKSTATION.md#audit-offline). |

### Identity and compatibility rules

- Keep the [ten invariants](docs/INVARIANTS.md) and [evidence labels](docs/METHOD.md#evidence-labels). Use the [experiment template](docs/EXPERIMENT.md) to declare workloads, negative controls, acceptance criteria and limits before each study. Preserve v1 formats, identities and reader. A new interpretation gets a new record.
- Assign a run ID before collecting a profile, CBOM and observations. A receipt references their digests. The CBOM shares the run ID and never needs the future receipt digest. Hash canonical bytes excluding only the defined self-identity field. Version incompatible schemas explicitly and reject unknown required semantics.
- The package manifest inventories its payload. Keep its own digest and the outer package pin outside their respective inputs. Check exact names, sizes, digests and reference closure before replay. Corrections point to prior identities and give a reason. Reject cycles and missing parents. Derive reverse links without editing historical records.
- Report detached assurance as `NOT_PRESENT`, `VERIFIED`, `FAILED` or `UNAVAILABLE` against independently supplied trust pins. A failed signature blocks a signature claim. Keep the inventory verdict visible even when assurance fails.
- Compare package integrity, decisions and first failures, report bytes, native binary identity, shared implementation lineage, timing and formal evidence separately. Preserve every planned row, including unexecuted work. Classify compatibility as `SUPPORTED_AND_MATCHED`, `SUPPORTED_BUT_DIFFERENT`, `EXPLICITLY_UNSUPPORTED`, `EXECUTION_FAILED` or `UNRESOLVED`, with the original observation and reason retained.

### Synthetic endurance and release decisions

PQCR-202A completed **1,000 constructions, 1,000 transfer and restore cycles, 1,000 diagnostic parity comparisons, 100 interruption and recovery probes and 100 historical mutations**. The [offline audit](docs/LONG_HAUL.md#qualification-rules) checks each interruption and retry separately and retains the first failure. It found zero silent losses, zero undeclared acceptances and zero unexplained drift. The recovery test covers interrupted workers on one host. Power loss remains untested. A failed qualification limits the claim while other studies can proceed.

| Decision | Evidence required |
| --- | --- |
| Research complete | Every planned case and scorecard item has a linked outcome or an explicit explanation of the gap. Include unsupported, failed and unexecuted work. |
| Portable evidence demonstrated | An independent operator on the predeclared different environment verifies package closure, history and identities offline and returns a valid comparison. |
| Live portability demonstrated | On that second terrain a named supported profile completes with matching functional results for every required case. Report exact byte and build comparisons separately. |

The [current review](docs/DURABLE_RECORD.md#release-scorecard) maps the [original scorecard](docs/archive/PQCR_V2_ROADMAP.md#release-scorecard) to evidence. Next, obtain a separate operator’s [Ubuntu 24.04 ARM64 return](docs/INDEPENDENT_ARM64.md#return-and-review) and evaluate the two portability decisions above. Require zero private-key or shared-secret sentinel findings, zero undeclared members and network-denied audit and replay after preparation. Report proof limitations, unresolved capabilities and unsuccessful attempts in the release notes. The v1 DOI and accession continue to identify v1 alone.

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

The [000C qualification record](docs/GLASS_BOX.md#local-qualification-record) reports **1,000 synthetic cycles**, 20,000 matching control rows, 100 fault probes and ten cooperative interruptions. All 1,110 receipt pairs matched with diagnostics off and on. The [resource readings](docs/GLASS_BOX.md#evidence-and-resource-readings) compare ten windows with the first 100 cycles. Process-crash recovery for the 000C ledger remains open.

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

The [PQCR-004 corpus](migration/corpus.json) freezes the first study’s public inputs, format, key fingerprints and expected decisions. [Migration CI](.github/workflows/migration.yml) distinguishes disagreements, unavailable capabilities and execution failures. The rollback test covers an already prepared environment. PQCR-006-R3 repeated the original archive comparison from prepared wheels. [PQCR-203](docs/AGILITY_MATRIX.md) separately tested a release change and rollback in two prepared environments on one host.

[PQCR-005 CI](.github/workflows/checked.yml) checks the SPARK contracts and tests the compiled reader separately. The [proof boundary](docs/CHECKED_INTERFACES.md#proof-record) leaves file collection, provider calls and the relationship between the model and the binary open. The [PQCR-006 kit](evidence/PQCR-006/PQCR-006-v1.zip) targets the original signed archive. It requires neither Ada nor the signing software.

### Independent operator milestone

**Reproduced for the PQCR-001A public archive.** On 29 December 2026, `EmergentMonk` returned a [separate workstation record](evidence/PQCR-006/records/08d56c4604b7aaba590c3d24ae4c71e9bf1fbc07b97f3f1aa51e53772009f827.json) from Ubuntu 26.04.1 LTS. [Replay CI](.github/workflows/replay.yml) audits the submitted answers before preparing its own providers. The [scope and evidence](docs/WORKSTATION_REPLAY.md#evidence-and-scope) distinguish the verified comparison from operator-supplied environment details.

Further operators can follow the [transfer instructions](replay/OPERATOR.md) and return either a match or a discrepancy. Preserve version 1 and prior attempts when publishing corrections.

## Open research questions

These questions from v1.0.0 motivate the v2 missions above. Each needs its own evidence before a result can be claimed.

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
- **Implemented** means the code and local evidence are available for review ahead of release.
- **Released** means the implementation and supporting material are included in a published version.
- **Recorded** links to the merged record and states what was observed. Reserve **independently reproduced** for a separate replay with its own evidence.

Keep prior records accessible when correcting a result. Link the correction in both directions and explain which conclusions changed. Update the [overview](README.md) when a runnable tool or published result becomes available.
