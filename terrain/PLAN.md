# PQCR-204 — THE SECOND TERRAIN · Plan 1

**Declared before target execution.** Use the [PQCR-203 update](../evidence/PQCR-203/update.json) on Debian Linux x86-64 as the reference. Select Ubuntu 24.04 Linux AArch64 with CPython 3.12 on GitHub's `ubuntu-24.04-arm` runner as the target. Use a fresh Debian x86-64 control and a second control with live preparation omitted. Keep the same versions of cryptography, pqcrypto, cffi and pycparser. Select wheels by architecture from the [existing lock](../uv.lock).

The hosted actor is `github-actions`, under project automation. The separate operator slot is reserved for a person other than the preparer running the frozen handoff on the declared target. Record that operator's public alias at collection. A reviewer must confirm separation and provenance outside the returned file. Neither an alias nor a hosted runner establishes independent operation.

## Expectations and counterexamples

1. Check the PQCR-202 ZIP against the external pin, verify the inventory, corrections and evidence, restore into a new directory, and verify again without providers. A changed or incomplete transfer must stop before loading any transferred code.
2. Reconstruct both archive decision tables using recorded signature answers. Expect the same 20 and 32 canonical rows and first failures. A different byte or answer defeats that comparison.
3. After separate preparation, run the pinned ML-DSA-65 vector pair on both providers for both profiles and replay all 52 cases. Repeat the 24 ML-KEM-768 role and guard cases using fresh disposable keys. Compare outcomes to the 76 reference rows. Compare native identities separately. Expect different modules across architectures.
4. Record missing capability, unexecuted cases, worker failure and disagreement separately. A blocked run should retain its successful earlier layers and exit 1. Deny networking after preparation in CI. Keep the original evidence and every returned file separate.

The question concerns fixed public evidence and functional interoperability. No timing, hardware provenance, certification, physical CPU or general portability claim follows. The independent-operator release condition remains open until a separate return is reviewed.
