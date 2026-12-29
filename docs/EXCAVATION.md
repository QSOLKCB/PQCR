# PQCR-000A — THE EXCAVATION

[Quick start](../README.md#run-the-foundation-checks) · [Roadmap](../ROADMAP.md) · [Invariants](INVARIANTS.md) · [Machine-readable register](donors.json)

## Preserved proposal and decisions

The [advanced development plan](archive/PQCR_ADVANCED_PLAN.md) is the original 33,337-byte proposal. Its SHA-256 is `b45b0bd3af4a3e879e12d07a8c3cfcb70d33cae92347327c9753471416f7a271`. Keep this copy unchanged. The roadmap and [study protocol](PQCR-001.md) govern implementation. Record later decisions separately.

- The first study has **one valid case and four mutations per direction**. The proposal's backlog item 3 says five failures. A correct run should accept the original.
- Introduce simulated provider outcomes before testing the full decision sequence. An unavailable provider has no signature verdict.
- Preserve the four directions and five cases as a fixed matrix. Count parser robustness tests and the future 1,000-cycle engineering qualification separately.
- Start with three commands for inspection and one for comparing local source files. Introduce receipts, adapters, independent replay and optional packaging as their questions arise.

## Donor and attribution register

All five sources are QSOLKCB projects. The references below credit the upstream work and pin the exact revisions inspected. The [register](donors.json) includes the SHA-256 of each selected file, including the upstream licence. Only design ideas carry over. The PQCR implementation contains no imported donor modules, proof sources or research fixtures. No donor is required at runtime.

| Source and revision | Root licence | Pattern adopted or reserved | Deliberate boundary |
| --- | --- | --- | --- |
| [QEC](https://github.com/QSOLKCB/QEC/tree/c10d2e3dd8d8fea57de8936941e9c4100b1cd430) | MPL-2.0 | Rebuild a public sample from its recipe and compare exact bytes. | Leave decoder dependencies and the QEC JSON dialect upstream. |
| [QEC-ADA](https://github.com/QSOLKCB/QEC-ADA/tree/676d79ca3511bbe04abb7ee688fb8cb57b2aae37) | MPL-2.0 | Bound local reads, check paths, preserve limitations. | A later parser proof must establish its own assumptions and scope. |
| [INVARIANT](https://github.com/QSOLKCB/INVARIANT/tree/eeaffa40ff2243c8350b72304ec45f6e3d502802) | Apache-2.0 | State a domain and keep counterexamples. | A finite case table establishes only the checked cases. |
| [OPT](https://github.com/QSOLKCB/OPT/tree/90ac117a0cf9473b48f8a045bdb02fffce5941c8) | Apache-2.0 | Check the complete list of expected IDs. Later retain failed attempts and compare serial runs. | Process completion alone cannot establish a correct observation. |
| [PROVENANCE](https://github.com/QSOLKCB/PROVENANCE/tree/2db834540e2f585ceda3be7ff7e46286c15d8b6c) | MPL-2.0 | Separate expectations, observations and their basis. Reserve optional archival packaging for 001B. | Keep archive custody separate from the signer under test. |

For future code reuse, identify the exact files and authors, review file-level licences and upstream notices, retain applicable attribution and record modifications. The current register covers selected paths only.

## Verify a local donor

From the PQCR root, point the command at an existing donor directory. The expected names are `QEC`, `QEC-ADA`, `INVARIANT`, `OPT` and `PROVENANCE`.

```sh
uv run --offline --no-project python -I -B scripts/pqcr.py donors
uv run --offline --no-project python -I -B scripts/pqcr.py verify-source OPT ../OPT
```

The second command checks the recorded licence and execution-evidence example. It reads only listed files, with a 1 MiB limit per file. The supplied directory is a trusted local starting point. Use a stable, read-only snapshot. Links below the root and paths containing parent references are rejected. The comparison establishes byte equality for those files only. It does not check Git history, authenticate upstream ownership, import code or attest to the whole build.

## Architecture and trust boundaries

| Layer | Responsibility | Status |
| --- | --- | --- |
| Input checks | Compare the archived plan and donor register with pinned digests. Check the public sample against a fixed recipe. | 000A |
| Study plan | Expand five declared cases over four ordered directions to stable IDs. | 000A |
| Receipt | Bind public inputs, expected and observed results, classification, limitations and corrections. | 000B |
| Provider and protocol | Separate adapter execution status from protocol decisions. Test with simulated responses first. | 000C, then 001A |
| Replay | Independently read the public evidence and recompute decisions. Optionally package it for custody. | 001B |

The foundation reads a local checkout with Python's standard library. No keys, signatures or network requests are needed. The [sample](../studies/PQCR-001/public/sample.txt) and [manifest](../studies/PQCR-001/public/manifest.txt) are the entire allowed study inventory at this stage. The checker rejects extra entries and any byte change, including a changed sample paired with its own new checksum. Keep local outputs outside `studies/`. Extend the inventory deliberately when a later mission introduces an artefact.

## Format policy

- `pqcr.donors.v1` fixes five records with repository, 40-character Git commit, licence identifier and a map of relative file paths to lowercase SHA-256 digests. The register must match its pinned bytes before use. A reviewed change to these pins must explain the new scope and preserve the historical proposal.
- `pqcr.plan.v1` is a generated JSON object with `status=PLANNED` and ordered `rows`. Each row identifies the expected signer, verifier, case, expected decision and first failure. The original has a null first failure. For an unexpected signer the ID retains the **expected** identity, even though the supplied bundle changes.
- Readers of a given version should reject unknown fields and unsupported versions. Change the version for structural or semantic changes. Preserve old records with their original interpretation. The CLI's indented JSON is for inspection. See the [000B canonical receipt contract](LEDGER.md).
- Exit codes are 0 for successful checks or output, 1 for an input failure and 2 for argument errors. Redirected JSON goes to standard output. Failures go to standard error.

## Risks and limits

| Risk | Control today | Remaining limitation |
| --- | --- | --- |
| Someone replaces both a file and a local checksum | Check against a pinned recipe or digest in a reviewed revision. | The operator needs a trusted copy of PQCR. |
| Accidental disclosure in study data | Accept exactly two known public byte strings. Suppress unexpected filenames and file contents in diagnostics. | This is a closed inventory check. Other repository paths still require human review. |
| Missing work looks like success | Verify unique planned IDs and stages in tests. Label output PLANNED. | [000C observations](GLASS_BOX.md) cover simulated execution only. |
| Accidental network dependency | Use standard-library commands and run the CI tests in a separate network namespace after checkout. | Local `uv --offline` controls dependency resolution. It cannot isolate arbitrary code from the network. |
| Misleading agreement | Keep distinct signer, verifier and first failure fields. | Future adapters must disclose shared backends and version identities. |
