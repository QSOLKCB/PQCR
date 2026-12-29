# PQCR roadmap

[Project overview](README.md) · [Research method](docs/METHOD.md)

Each mission asks one question and names the evidence needed to answer it. The order is a proposed sequence, with no release dates attached. A reproducible disagreement is a useful result.

| Mission | Status | Research question | Evidence for review |
| --- | --- | --- | --- |
| PQCR-000 · Foundations | Documentation baseline | Can a contributor design and report a repeatable study? | Review the project scope, [instructions](AGENTS.md), record template and first study together. |
| [PQCR-001 · The signed archive](docs/PQCR-001.md) | Proposed | Can two implementations verify each other's ML-DSA-65 signatures offline? | A public fixture, independently pinned keys, a two-way results table and a clean replay. |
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
