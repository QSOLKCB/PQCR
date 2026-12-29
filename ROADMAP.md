# PQCR roadmap

[Project overview](README.md) · [Research method](docs/METHOD.md)

Each mission asks one question and names the evidence needed to answer it. The order is a proposed sequence, with no release dates attached. A reproducible disagreement is a useful result.

## From preparation to replay

The [preserved advanced plan](docs/archive/PQCR_ADVANCED_PLAN.md) records the proposal. The following sequence incorporates the [implementation decisions](docs/EXCAVATION.md) and [ten research invariants](docs/INVARIANTS.md). Evidence follows the [six labels](docs/METHOD.md#evidence-labels) in the research method. A missing prerequisite limits the conclusion we can draw. Record the gap and continue independent work.

| Mission | Status | Deliverable and evidence |
| --- | --- | --- |
| PQCR-000 · Foundations | Merged | [Study protocol](docs/PQCR-001.md), [record template](docs/EXPERIMENT.md) and research method. |
| PQCR-000A · THE EXCAVATION | Merged | [Donor and attribution register](docs/EXCAVATION.md), preserved plan, architecture, Python CLI, exact public inputs, 20 unique planned IDs, negative tests and CI. |
| [PQCR-000B · THE LEDGER](docs/LEDGER.md) | Implemented | [Replay a synthetic receipt](README.md#replay-a-synthetic-receipt) against frozen Unicode bytes. Verify identity exclusion, exact ID coverage, failure stages, all five totals and correction history. [Regression tests](tests/test_ledger.py) include rehashed inconsistent claims. |
| PQCR-000C · THE GLASS BOX | Proposed | Connect simulated adapter outcomes to the ledger before testing the full protocol engine. Exercise success, rejection, unsupported capability, timeout and malformed output. Compare diagnostics on and off. Run the separate engineering qualification below. |
| PQCR-001A · THE SIGNED ARCHIVE | Proposed | Pin two established providers. Check public vectors, local controls and raw encodings. Record backend independence and all four directions. Preserve 20 observations with expected, observed and interpreted fields, then replay from a clean directory. |
| PQCR-001B · THE INDEPENDENT WITNESS | Proposed | Use a separately implemented reader to compare canonical bytes and recompute decisions. Document disagreements. Optional PROVENANCE packaging must preserve public artefact identities. |

### Separate engineering qualification

PQCR-000C will exercise **1,000 synthetic cycles**. Record the schedule, environment, resource measurements, interruptions, recovery and every failed attempt. Check receipt determinism, replay, complete ID coverage, totals and diagnostic parity. Report resource trends against a declared baseline. Keep this count separate from the 20 observations in PQCR-001A.

The first real study expects four acceptances and sixteen rejections. Each direction contains an original, a changed payload, a changed manifest, an unexpected signer and a missing signature. Record the first failing check. Keep additional parser robustness cases in a separate suite. An execution error, unsupported case or unexecuted row must remain visible.

## Subsequent studies

| Mission | Status | Research question | Evidence for review |
| --- | --- | --- | --- |
| PQCR-002 · Shared secrets | Proposed | Can two ML-KEM-768 providers agree in both directions? | Record which side generated keys and which encapsulated. Compare secrets in memory. Publish only the agreement verdict, versions and public test references. |
| PQCR-003 · The cost of verification | Proposed | What does a second signature family cost on the same workload? | Report ML-DSA and SLH-DSA parameter sets, encoded sizes, verification latency distributions and peak memory, with raw observations and hardware details. |
| PQCR-004 · Provider migration | Proposed | Can a replacement verifier still read historical bundles? | Replay a fixed archive corpus before and after a provider change. Document format compatibility, explicit unsupported cases and rollback behaviour. |
| PQCR-005 · Checked interfaces | Proposed | Which properties of a manifest reader can we prove? | Specify bounds and parsing contracts in Ada/SPARK or an equivalent tool. Record tool versions, assumptions, discharged obligations and open ones. |
| PQCR-006 · Independent replay | Proposed | Can another operator reproduce an archived result without the original workstation? | Publish a versioned evidence bundle, SHA-256 inventory, offline instructions and a second operator's comparison with the original record. |

## How study status changes

- **Proposed** means the question is open. A contributor may explore it and record partial observations.
- **In progress** links to the work and the exact study design.
- **In review** means the deliverables are available for inspection. Include failed, missing and unsupported cases.
- **Recorded** links to the merged record and states what was observed. Reserve **independently reproduced** for a separate replay with its own evidence.

Keep prior records accessible when correcting a result. Link the correction in both directions and explain which conclusions changed. Update the [overview](README.md) when a runnable tool or published result becomes available.
