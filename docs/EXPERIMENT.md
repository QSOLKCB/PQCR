# Experiment record template

Copy this file into your study directory. Replace the prompts, update relative links and give the record a stable identifier. Mark unavailable fields explicitly and explain why. Read the [method](METHOD.md) before interpreting the results.

## Study

- Mission and run ID
- Researcher, UTC date and status (planned, exploratory, executed or replayed)
- Question, prediction and observation that would contradict it
- Standard, revision, applicable errata and parameter set
- Prior record or correction, if applicable

## Reproduction

- Full tested commit SHA and working tree changes
- OS, architecture, processor, toolchain, flags and library backends
- Public input sources, permissions, formats and SHA-256 digests
- Dependencies to prepare before disconnecting
- Working directory and exact offline commands
- Expected exit statuses and outputs
- Public artefact inventory, trusted reference and replay instructions

## Observations

Use one row per planned observation. Replace the placeholder row. Attach raw measurements separately when relevant.

| Case ID | Direction or environment | Expected | Observed and exit status | Classification | Evidence path |
| --- | --- | --- | --- | --- | --- |
| … | … | … | … | … | … |

- Planned total
- Matches, mismatches, execution errors, unsupported and unexecuted counts
- Reasons for missing observations and deviations from the plan
- For timings, units, sample count, warm-up, aggregation and exclusions

## Interpretation

Apply the [evidence labels](METHOD.md#evidence-labels) to each claim and cite its basis.

- What the recorded evidence supports
- Unresolved differences, limitations and alternative explanations
- Replay operator, environment changes, result and link to the replay record
- Next question or correction
