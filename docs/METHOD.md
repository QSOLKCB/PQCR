# Research method

[Overview](../README.md) · [Experiment record](EXPERIMENT.md) · [First study](PQCR-001.md)

## Start with a question

Choose a specific operation, an input and an observable outcome. State what would contradict the expectation before interpreting a run. Exploratory work can start with an incomplete setup. Label it exploratory and keep the original observations when refining the protocol.

## Make a run repeatable

- Identify the full source commit and any local modifications. Capture the compiler, library, backend, parameter set and relevant configuration.
- Identify each public fixture by source, edition, permitted use and SHA-256 digest. Include a generation recipe for synthetic inputs. Record which standard and errata the experiment follows.
- Separate online preparation from offline execution. List the files and dependencies needed for a clean replay. Include the working directory, exact commands, exit statuses and expected outputs.
- Preserve public evidence and exclude secrets at collection time. Keep the digest inventory outside the set of files it hashes. State how a reviewer obtains a trusted copy of the inventory.

## Interpret results

| Observation | What it can support | What remains open |
| --- | --- | --- |
| Matches a published test vector | Agreement on that input and operation | Untested inputs and formal validation |
| Two providers agree | Interoperability for the recorded versions, formats and cases | Shared implementation dependencies and other environments |
| A contract is discharged | The named property under the stated assumptions | Properties outside the model |
| A run is faster | A measured difference under the recorded conditions | Performance on other machines and workloads |

For each case, record **expected**, **observed** and **interpretation** separately. Count matches, mismatches, execution errors, unsupported cases and cases never run. Their sum should equal the planned case count. An expected rejection is a match only if the intended check rejected the input.

## Measure cost separately

Check functional behaviour before interpreting timings. Identify the timed operation and exclude setup unless the question includes it. Record the clock, units, warm-up policy, sample count, CPU, thread count and build flags. Include raw observations and the method used to calculate median and tail latency. State whether memory figures cover the whole process or a particular allocation. Document exclusions and their effect.

## Replay and correction

A second run in a clean directory tests the instructions. An independent replay also records who repeated the study and what changed in their environment. Compare decisions for randomised operations and byte sequences only where the protocol defines a fixed output.

Give corrections a new record referencing the original commit and the affected cases. Keep the original evidence available unless it contains sensitive material. Follow the [security policy](../SECURITY.md) for sensitive findings.
