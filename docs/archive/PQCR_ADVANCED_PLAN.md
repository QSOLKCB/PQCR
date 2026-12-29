# PQCR Advanced Development Plan

## Executive direction

PQCR is currently a **documentation-and-experiment-design project**, rather than a cryptographic library or benchmark suite. Its first proposed study is narrowly and appropriately framed: it asks whether two implementations can verify each other’s **ML-DSA-65** signatures over a fixed manifest during an offline replay, and it defines **20 planned observations** across four signer/verifier directions and five cases. The next development step should therefore be a compact, provider-neutral **research harness** that makes that study executable without becoming a new cryptographic implementation.[1]

> **Strategic rule:** PQCR should orchestrate established implementations, preserve public evidence, independently replay declared decisions, and state only what the recorded versions, fixtures, and environments support. It should not reimplement post-quantum primitives, claim certification, or turn byte integrity into signer trust.

The plan uses the five reviewed QSOLKCB repositories as **design sources and optional external tools**, not as unconditional runtime dependencies. That separation is important: PQCR can reuse proven patterns for canonical receipts, independent verification, scoped invariants, measurement, and checked parsers while keeping its cryptographic and research claims auditable at the PQCR repository boundary.

| Reviewed repository | Revision inspected | High-value pattern for PQCR | Recommended relationship |
|---|---:|---|---|
| QEC | `c10d2e3dd8d8fea57de8936941e9c4100b1cd430` | Canonical JSON/SHA-256 receipts, deterministic replay, explicit scope limits | Copy the *pattern*, not QEC code or domain concepts; create a PQCR-native receipt schema.[2] |
| QEC-ADA | `676d79ca3511bbe04abb7ee688fb8cb57b2aae37` | Typed admission, immutable receipts, observations that cannot alter the authoritative native result, bounded formal claims | Later optional Ada/SPARK verifier/parser lane; no cryptographic primitive port.[3] |
| INVARIANT | `eeaffa40ff2243c8350b72304ec45f6e3d502802` | Catalogued assumptions, counterexamples, independent reference lanes, proof-scope discipline | Maintain a PQCR invariant catalog and negative-fixture suite before optimizing.[4] |
| OPT | `90ac117a0cf9473b48f8a045bdb02fffce5941c8` | Problem contracts, lifecycle measurements, failed-run retention, evidence-gated optimization | Apply only after a correct serial reference harness exists.[5] |
| PROVENANCE | `2db834540e2f585ceda3be7ff7e46286c15d8b6c` | Canonical evidence identities, append-only custody, portable packages, independent verifier, detached trust records | Preferred optional archival envelope for recorded PQCR studies; retain PQCR’s own replay reader.[6] |
| PQCR | `118a5c62453b5190066ab733903a336f8f9de088` | Existing six-mission research sequence, method, experiment template, first study protocol | Implementation authority and final claim boundary.[1] |

## Evidence-driven target architecture

The proposed architecture deliberately places **provider execution**, **protocol decisions**, and **evidence verification** in different layers. A provider adapter may fail, be unavailable, or encode values differently. The PQCR protocol engine must classify that condition explicitly rather than reinterpret it as a rejection. The independent replay reader recomputes all non-provider checks from retained public files and verifies the recorded receipt without trusting the original workstation.

```mermaid
flowchart LR
    A[Public fixture source] --> F[Fixture builder]
    F --> I[Immutable fixture directory]
    I --> S[Provider A adapter]
    I --> T[Provider B adapter]
    S --> P[PQCR protocol engine]
    T --> P
    P --> R[Canonical run receipt]
    P --> M[Public evidence manifest]
    R --> V[Independent replay verifier]
    M --> V
    R --> C[Optional PROVENANCE custody and package]
    C --> X[Portable offline archive]
    X --> V
    V --> D[Decision table and study record]
```

### Component boundaries

| Component | Responsibility | Must not do | Acceptance condition |
|---|---|---|---|
| `pqcr-fixtures` | Build, validate, and hash public deterministic test inputs; materialize mutation cases from a pristine base directory | Generate or retain private keys | Rebuild emits byte-identical public fixture inventory from the recorded recipe. |
| `pqcr-provider-*` | Launch a pinned provider wrapper, marshal specified raw byte strings, return typed success/error result | Decide trust, archive acceptance, or alter source artifacts | Provider output includes executable/build identity, algorithm identifier, input/output lengths, exit status, and stderr digest. |
| `pqcr-protocol` | Apply the study’s required-input, trusted-key, signature, and manifest-digest checks in explicit order | Treat provider failure as a cryptographic reject | Every planned case has exactly one classified first failure or an execution/unsupported state. |
| `pqcr-receipt` | Serialize canonical run metadata, observations, counters, command declarations, and artifact digests | Include secrets, raw shared secrets, or environment credentials | Byte-stable serialization and recomputed identity match. |
| `pqcr-replay` | Recompute public hashes, verify provider-independent decisions, invoke selected verifier offline, compare the expected result table | Fetch keys, packages, or dependencies from the network | A clean-directory replay reports a complete comparison, including missing/unsupported cases. |
| `pqcr-measure` | Run a separately configured measurement workload and retain raw observations | Use timing as functional-conformance evidence | Timing receipt documents CPU, OS, pinning/warm-up, samples, clock, scope, and raw data. |
| `pqcr-archive` | Optionally map the completed study into a PROVENANCE bundle/package and detached trust sidecars | Claim identity or trusted time from a signature alone | Package verification and PQCR replay both succeed against the same retained public artifacts. |

## Phase plan and decision gates

The following sequence advances PQCR’s existing missions without front-loading abstraction. Each phase ends with a reviewable artifact and a **hard gate**. A failed gate produces retained negative evidence or a revised protocol; it does not trigger a silent workaround.

| Phase | Scope and primary deliverables | Dependencies | Exit gate |
|---|---|---|---|
| **0. Foundation hardening** | Add Python project metadata, a deterministic CLI, CI, schema versioning policy, threat/claim register, and a `study/` layout. Add offline-only test mode and a secrets-exclusion scanner. | Current PQCR documents | Fresh clone runs schema, fixture, and negative tests without network access after dependencies are prepared. |
| **1. PQCR-001 conformance corpus** | Encode the 1 original plus 4 mutation cases already specified in PQCR-001. Add an official-vector import manifest, exact standard/errata snapshot, source/license metadata, SHA-256 inventory, and test oracle. | Phase 0; official FIPS/ACVP materials | All five local cases assert the specified first failure; fixture inventory excludes private material. |
| **2. Provider adapter laboratory** | Implement two minimal adapters with distinct primary cryptographic codebases; normalize raw key/signature byte transport only through an explicit format descriptor. Implement capability probes and version capture. | Phase 1 | Matrix contains all four A/B directions. Any shared backend is detected and reported as wrapper interoperability, not independent-provider interoperability. |
| **3. PQCR-001 executed record** | Run 20 planned observations, preserve raw public bundles and per-observation results, generate the completed study record, and perform clean-directory replay. | Phase 2 | Counters sum to 20. Each non-executed or unsupported observation has a recorded reason. No provider error is counted as an expected rejection. |
| **4. Independent evidence lane** | Add a second protocol/replay implementation for parsing manifests and applying archive decisions. Package a public study bundle and, optionally, an independently verifiable PROVENANCE forensic package. | Phase 3 | Original and independent readers agree on every retained PQCR-001 public case, including all 4 negative mutations. |
| **5. PQCR-002 ML-KEM study** | Add a bidirectional ML-KEM-768 agreement protocol that compares shared secrets only in memory and publishes only agreement verdicts, public references, and metadata. Add malformed ciphertext/public-key and availability cases. | Phase 4 | Cross-provider directions are independently classified; no secret is present in files, logs, receipts, exceptions, or command-line arguments. |
| **6. PQCR-003 signature cost study** | Implement benchmark profiles for ML-DSA and SLH-DSA over identical archive workloads. Capture encoded sizes, latency distribution, peak memory definition, raw samples, host details, and functional parity. | Phase 4 | Functional test passes before timing; every reported statistic links to retained raw samples and an exact aggregation method. |
| **7. PQCR-004 migration corpus** | Version an archive corpus and provider/format compatibility registry. Test upgrades, downgrade/replay path, format declarations, unsupported semantics, and rollback. | Phases 3–6 | Every corpus item reports supported/unsupported/failed with a reason; no “compatible” label is inferred from a single current provider. |
| **8. PQCR-005 checked interfaces** | Specify the strict manifest grammar, literal filename policy, byte/line bounds, public-key and signature file bounds, and error taxonomy. Implement a small Ada/SPARK or equivalent checked reader with test fixtures shared with the primary implementation. | Stable Phase 1 grammar and corpus | All specified parser/security properties show tool version, assumptions, discharged obligations, and open obligations; refinement to runtime code is not overstated. |
| **9. PQCR-006 external replay and release** | Produce an offline replay kit, an independent operator record, correction protocol, release manifest, and retained prior evidence. | At least one executed study | A second operator reproduces the stated decision table from a clean environment or records a bounded discrepancy. |

## Phase 0: minimal foundation that can support research claims

The repository should first gain an implementation baseline, but that baseline should remain intentionally small. Use Python’s standard library for the fixture builder, canonical JSON writer, SHA-256, subprocess supervision, and the first replay reader. Provider code should be held behind subprocess adapters rather than linked directly into the evidence engine. This reduces accidental coupling to provider-native object formats, makes version capture visible, and permits the same public case to be replayed through different languages or tools.

The initial source layout should distinguish **stable contracts**, **test-only provider wrappers**, and **recorded evidence**.

| Path | Status | Purpose |
|---|---|---|
| `src/pqcr/fixture.py` | New | Exact fixture creation and mutation from a clean base directory. |
| `src/pqcr/protocol.py` | New | Ordered archive decision logic and exhaustive result classification. |
| `src/pqcr/receipt.py` | New | Canonical, versioned public receipt schema with self-hash exclusion. |
| `src/pqcr/replay.py` | New | Offline independent recomputation and decision comparison. |
| `src/pqcr/providers/` | New | Provider adapters, capability records, raw-byte format descriptors. |
| `studies/PQCR-001/` | New | Public protocol, fixtures, evidence inventory, executed records, and corrections. |
| `schemas/` | New | Strict JSON schemas and examples; compatibility policy. |
| `tests/` | New | Unit, mutation, end-to-end, golden receipt, and offline-network-denial tests. |
| `docs/` | Extend | Claim register, provider selection record, benchmark method, archive format, and security boundaries. |

The Phase 0 receipt should borrow three compatible practices, while retaining PQCR ownership: QEC’s canonical SHA-256 receipt pattern; INVARIANT’s explicit domain/counterexample/evidence-limit structure; and PROVENANCE’s separation of `OBSERVED`, `DECLARED`, and `DERIVED` claims.[2] [4] [6] A suggested top-level receipt has `schema`, `study_id`, `run_id`, `status`, `environment`, `standard`, `provider_instances`, `public_artifacts`, `observations`, `summary`, `limitations`, `receipt_identity`, and `self_hash_exclusion`. Unknown fields should fail closed for signed or replayable formats, while human-readable study notes can remain extensible.

## Phase 1–4: make PQCR-001 a high-value reference experiment

### Provider selection and independence policy

Select two providers only after a documented **provider-independence review**. The default candidate pair is a pinned `liboqs` wrapper and a pinned Bouncy Castle wrapper, because both publish support material for the relevant NIST algorithm families; this remains a selection hypothesis until each exact release and raw-format capability is tested.[10] [11] PQCR must record whether wrappers use the same native backend, FIPS draft identifiers, pre-standard parameter encodings, or implicit message preprocessing. If two wrappers share a backend, the result is useful for wrapper/API behavior but must not be counted as independent-provider evidence.

Before cross-provider signing, execute three layers in order.

| Test layer | Inputs | Expected evidence | Required interpretation |
|---|---|---|---|
| Standard-vector checks | Official vector import, pinned digest, declared test purpose | Provider-local pass/fail and raw format notes | Agreement with a vector supports only that input/operation. |
| Same-provider round trip | Generated disposable key, fixed 77-byte manifest | A→A and B→B verification result | Demonstrates each adapter’s local transport path, not cross-provider interoperability. |
| Cross-provider matrix | Exported raw public key/signature and exact manifest bytes | A→B and B→A result for all 5 cases | Supports only recorded cross-provider operation and encoding agreement. |

NIST published FIPS 203, FIPS 204, and FIPS 205 on 13 August 2024. The FIPS 203 and FIPS 204 publication pages also identify potential updates/errata; the study receipt must name the accessed publication/errata snapshot and its digest or persistent source reference.[7] [8] [9] NIST’s PQC archive identifies CAVP/ACVP vector resources for ML-KEM and ML-DSA; PQCR should retain an import manifest rather than vendoring untracked files.[12]

### Core state machine

The archive decision engine should be a pure, inspectable function over named files and an independently configured trusted public key. It must use an explicit order: required-file presence → literal filename and byte/bound checks → pinned-key equality → signature verification → manifest parsing → payload digest verification. This preserves PQCR-001’s intended first failures. The engine should return a structured classification such as `ACCEPT`, `REJECT_REQUIRED_INPUT`, `REJECT_FILENAME_POLICY`, `REJECT_KEY_TRUST`, `REJECT_SIGNATURE`, `REJECT_MANIFEST_FORMAT`, `REJECT_PAYLOAD_DIGEST`, `PROVIDER_ERROR`, `UNSUPPORTED`, or `HARNESS_ERROR`.

```mermaid
flowchart TD
    A[Open clean test directory] --> B{All required files present?}
    B -- No --> R1[REJECT_REQUIRED_INPUT]
    B -- Yes --> C{Only literal sample.txt policy and bounds pass?}
    C -- No --> R2[REJECT_FILENAME_POLICY]
    C -- Yes --> D{Supplied public key equals independently pinned key?}
    D -- No --> R3[REJECT_KEY_TRUST]
    D -- Yes --> E{Provider verifies detached signature on exact manifest bytes?}
    E -- No, valid provider decision --> R4[REJECT_SIGNATURE]
    E -- Provider unavailable/error --> X[UNSUPPORTED or PROVIDER_ERROR]
    E -- Yes --> F{Manifest exactly names sample.txt and expected SHA-256 syntax?}
    F -- No --> R5[REJECT_MANIFEST_FORMAT]
    F -- Yes --> G{Payload hash matches authenticated manifest?}
    G -- No --> R6[REJECT_PAYLOAD_DIGEST]
    G -- Yes --> H[ACCEPT]
```

The original protocol calls for **20 observations**; preserve exactly that core matrix in the first executed record. Add a separately labelled robustness suite rather than altering the primary result count: empty file, duplicate manifest line, CRLF, NUL byte, oversized file, path traversal string, malformed key length, malformed signature length, wrong algorithm/parameter tag, non-ASCII name, and unexpected extra file. These cases test the PQCR harness/parser policy, not FIPS 204 conformity. The PHASE-1 plan must state that distinction.

### Evidence package and independent replay

PQCR should publish two related, but non-identical, deliverables:

1. A **PQCR study bundle** with human-readable study record, protocol source, public fixtures, raw observation JSON, public provider-version records, public build instructions, digest inventory, and replay script.
2. An optional **PROVENANCE forensic package** around the retained PQCR artifacts. Its current package design binds member paths, SHA-256 identities, and byte counts; it keeps its own identity separate from detached signatures and anchors.[13]

This relationship must not conflate two signature systems. ML-DSA verifies the research archive’s signed manifest as the subject of the experiment. PROVENANCE’s current detached SSHSIG reference mechanism can later authenticate the package declaration, but its documentation explicitly states that signature verification alone does not establish human identity, legal authority, truth, intent, or trusted time.[14] Keeping both layers lets PQCR investigate post-quantum signature interoperability while using a mature archival envelope without calling the envelope’s SSHSIG signature a PQCR result.

## Phase 5: ML-KEM without secret leakage

PQCR-002 should inherit the replay discipline but use a different evidence shape. Each provider must generate a disposable ML-KEM-768 keypair; each direction should have one declared encapsulator and one decapsulator. The harness compares the two shared-secret values in memory using a constant-time primitive supplied by the provider/runtime where available, emits only an `AGREED`/`DISAGREED` decision and a public ciphertext/key reference, then clears mutable secret buffers where its language/runtime permits. No shared secret may appear in fixture files, receipts, exceptions, logs, command arguments, or test snapshots.

The case matrix should include both directions, local controls, declared-key/ciphertext length failures, tampered ciphertext, wrong-key decapsulation, malformed-format input, provider unavailable, and harness failure. A decapsulation API may deliberately yield a pseudorandom result on malformed input depending on its specification and provider API; therefore PQCR must record the observed comparison and API semantics, not impose a universal “reject” label. FIPS 203 is the authoritative standard source, while adapter behavior remains the provider’s documented implementation behavior.[7]

## Phase 6: performance research only after functional parity

PQCR-003 should not share a pass/fail gate with PQCR-001 or PQCR-002. Adopt OPT’s lifecycle principle: state the workload, feasible set, correctness constraint, objective, budget, and stopping rule before measuring; retain unsuccessful measurements; and report the full lifecycle separately from the operation-only timing.[5]

The benchmark corpus should contain at least three public archive sizes (small manifest-only, medium multi-file, and large deterministic payload), with identical workload definitions for ML-DSA and SLH-DSA. It should report signature/public-key/ciphertext encoded sizes as applicable, `n`, median, p95/p99 where sample counts justify them, raw sample files, warm-up count, core/CPU model, OS, compiler/build flags, provider release, and whether peak memory means process RSS or an allocator-specific measure. The decision must remain functional parity first; a measured difference applies only to the recorded host, versions, and workload.

## Phase 7–9: migration, checked interfaces, and independently reproduced records

PQCR-004 should promote the first study bundle into a **versioned historical corpus**, rather than treating a provider upgrade as an unstructured rerun. Every corpus fixture needs a format/version descriptor, expected decision, required algorithm/parameter set, original public key fingerprint, and a compatibility outcome for each provider revision. The migration report should make four outcomes visible: `SUPPORTED_AND_MATCHED`, `SUPPORTED_BUT_DIFFERENT`, `EXPLICITLY_UNSUPPORTED`, and `EXECUTION_FAILED`. A rollback test should prove that the prior provider/container/toolchain can still replay its own public corpus within the retained offline environment.

PQCR-005 should focus on the smallest security-sensitive boundary: parsing a manifest and enforcing resource/filename policy before calling a cryptographic provider. QEC-ADA shows the architectural value of a typed wrapper where observation/governance cannot alter the native mathematical authority; PQCR should apply that idea so a checked parser produces a constrained request and never silently “repairs” an archive.[3] A future Ada/SPARK artifact should prove only named grammar, bound, and decision-order properties under its stated model. It should not claim that a proof of the parser proves provider correctness, archive authenticity, or whole-system security.

PQCR-006 becomes credible only when an external operator can reproduce an archived table or report a discrepancy from a clean environment. Use PROVENANCE’s append-only correction model and QEC’s retained replay approach: publish a new correction record that references, but never rewrites, the prior run. The project’s own method already requires exact commits, dependencies, offline commands, public artifact inventory, expected/observed/interpreted separation, and preserved unsuccessful runs; make those non-negotiable CI-visible requirements.[15]

## Cross-cutting invariants, security controls, and CI

### PQCR invariant catalog

INVARIANT’s methodology is particularly valuable where a tempting optimization could weaken research evidence. Give each PQCR invariant an ID, domain, assumptions, counterexamples, executable reference, and evidence scope.[4]

| ID | Invariant | Enforcement method | Counterexample that must be retained |
|---|---|---|---|
| `PQCR-INV-001` | Receipt identity excludes only its declared self-identity field; all other declared public evidence is bound | Canonical serialization golden tests and recomputation | Change a non-excluded field and show identity mismatch. |
| `PQCR-INV-002` | `planned = matched + mismatched + execution_error + unsupported + unexecuted` | Receipt schema validation | Omit a case or double-count a result. |
| `PQCR-INV-003` | Provider failure is not an expected cryptographic rejection | Typed adapter error propagation | Simulate nonzero exit and assert `PROVIDER_ERROR`. |
| `PQCR-INV-004` | The trusted key source is independent from the archive under test | Separate trusted-config digest and negative unexpected-signer test | Archive carries a self-consistent but unpinned different public key. |
| `PQCR-INV-005` | No private key or ML-KEM shared secret enters public evidence | Secret pattern tests, allowlisted artifact inventory, redacted test failures | Intentional sentinel secret appearing in an emitted receipt. |
| `PQCR-INV-006` | The replay verifier consumes no network during declared offline replay | Namespace/sandbox network denial or a stubbed resolver | An adapter/replay path attempting remote fetch. |
| `PQCR-INV-007` | A benchmark result is admissible only after matching functional decision results | Pre-run conformance gate joins benchmark receipt | Altered provider output with superficially faster timing. |

### CI gates

PQCR currently has no workflow inventory in the inspected checkout. Add staged workflows instead of a single opaque “green” job. QEC, QEC-ADA, OPT, and PROVENANCE all demonstrate the benefit of split validation lanes with replay/formal/performance boundaries; PQCR should match that structure at a smaller scale.[2] [3] [5] [6]

| Workflow | Trigger | Network policy | Gate |
|---|---|---|---|
| `format-schema` | Every change | Not needed | Formatting, strict schemas, link checks, receipt canonicalization. |
| `unit-mutation` | Every change | Denied | Parser bounds, state-machine order, 5 core mutations, robustness corpus. |
| `provider-local` | Scheduled and manually dispatched | Preparation allowed; execution denied | Pinned provider availability, standard-vector import checks, same-provider controls. |
| `interop-offline` | Manual/release candidate | Denied after prepared environment | Complete 20-row PQCR-001 matrix, public receipt, clean replay. |
| `secrets-and-inventory` | Every change/release | Denied | Disallow private keys, shared-secret sentinels, credentials, and undeclared files. |
| `benchmark-characterization` | Manual | Denied after preparation | Raw samples and metadata only; no universal performance gate. |
| `archive-verify` | Release candidate | Denied | PQCR replay plus optional PROVENANCE package verification and detached-sidecar status. |
| `formal-parser` | Manual/release candidate after Phase 8 | Denied | Checked-interface tool output, theorem/obligation inventory, stated scope. |

### Optimization admission rule

No cache, parallelism, format compaction, or benchmark-driven change is eligible until it meets four conditions: complete semantic identity, retained serial/reference path, parity on all core and negative fixtures, and a target-host measurement with raw observations. This is a direct adaptation of OPT’s “correctness outranks speed” and INVARIANT’s domain-first transfer discipline.[5] [4] Potentially useful later optimizations include parallel *verification of independent bundles*, cache-by-complete-artifact identity, and content-addressed fixture reuse. Parallel signing/key generation and any secret-carrying parallel path should remain excluded until threat modeling and provider behavior justify it.

## Risk register and mitigation

| Risk | Why it matters | Mitigation and release-blocking condition |
|---|---|---|
| Two adapters use one crypto backend | A passing cross-wrapper test can be mistaken for independent interoperability | Record code path/provider identity; label result wrapper interoperability; block “independent” claim. |
| Raw key/signature encoding mismatch | Providers may support the same named algorithm but expose different container or byte encodings | Treat format descriptor as a first-class artifact; preserve conversion code and byte-length checks; test conversions separately. |
| FIPS/errata drift | A test’s standard basis can silently change | Pin publication/errata access date, source, and digest/reference in every receipt. |
| Provider nondeterminism | Signatures may vary while remaining valid | Compare decisions over defined bytes, never assume fresh signatures must match byte-for-byte. |
| Archive path confusion | Generic manifest readers may permit unintended files | Restrict PQCR-001 to one literal filename and bounded directory; test traversal/duplicate/NUL cases. |
| Secrets in evidence | ML-KEM studies can leak sensitive shared material through ordinary logs | In-memory comparison, subprocess protocol review, test sentinel, secret scanner, release inventory review. |
| Integrity/trust conflation | A digest or valid signature does not establish who is trusted | Independently pin signer key; keep PROVENANCE assurance dimensions and PQCR protocol conclusions separate.[14] |
| Timing overclaim | Microbenchmarks are host/workload specific | Functional gate first; raw measurements, scope statement, and no cross-host generalization.[15] |
| Formal overclaim | Parser proof can be mistaken for whole-system proof | Emit model/assumptions/obligations separately; explicitly list unproved refinement and provider properties. |
| Supply-chain instability | Provider builds and dependencies may disappear | Retain source/binary identity, build recipe, license/citation metadata, offline preparation manifest, and public replay kit. |

## Recommended first implementation backlog

The first pull-request series should remain narrow and mergeable. The ordering below builds the ability to disprove wrong claims before it creates provider-dependent success paths.

| PR | Scope | Completion evidence |
|---|---|---|
| 1 | `pyproject.toml`, package skeleton, CLI help, format/lint/test workflows, offline-test convention | Fresh checkout completes deterministic local unit suite. |
| 2 | Canonical receipt, artifact inventory, self-hash-exclusion validation, PQCR invariant registry | Golden receipt test and 3 tamper tests. |
| 3 | Fixture builder plus exact PQCR-001 original/4 mutation cases | Rebuilt inventory matches declared SHA-256 values; 5 expected protocol-only failures. |
| 4 | Pure archive-decision state machine and strict manifest parser | Ordered-first-failure test table plus malformed-input robustness suite. |
| 5 | Provider adapter contract, fake provider for deterministic CI, capability record | Fake adapter exercises success, reject, unsupported, timeout, and malformed output paths. |
| 6 | First real provider A adapter and local/vector controls | Pinned command, version record, public vector import manifest, A→A evidence. |
| 7 | Provider B adapter and cross-provider transport descriptor | All four directions execute; unsupported/conversion results remain explicit. |
| 8 | Study-runner, receipt writer, clean replay CLI, complete 20-row report | Independent clean-directory local replay reproduces results. |
| 9 | Optional PROVENANCE archival mapper and package verifier integration | PQCR replay and package verification agree on artifact identities. |
| 10 | External-operator kit and release workflow | Second operator’s result/correction record is published. |

## Explicit non-goals

This plan does **not** propose a PQCR primitive implementation, a certificate of provider conformance, production key management, a general-purpose archive format, a claim of post-quantum deployment suitability, long-term signer identity/revocation/timestamping, or a security proof. FIPS 204 and FIPS 205 specify signature schemes, while FIPS 203 specifies a key-encapsulation mechanism; PQCR’s proposed work is research harnessing and bounded interoperability/measurement around established implementations.[7] [8] [9] Those boundaries are what allow an advanced program to remain credible as it expands.

## Decision requested of maintainers

Proceed with **Phase 0 through Phase 3 as a single PQCR-001 execution program**, with the following release criterion: a public, offline-replayable evidence bundle contains the exact 20-row matrix, all expected/observed/interpretation fields, immutable source/provider identities, retained unsuccessful cases, and a clean-directory replay result. Treat PROVENANCE packaging as an optional Phase 4 enhancement and hold Ada/SPARK formalization until the manifest grammar and corpus stabilize. This sequencing delivers an auditable first result quickly while protecting the architecture needed for ML-KEM, SLH-DSA measurement, migration, and external reproduction.

## References

[1]: https://github.com/QSOLKCB/PQCR/tree/118a5c62453b5190066ab733903a336f8f9de088 "PQCR inspected revision"
[2]: https://github.com/QSOLKCB/QEC/tree/c10d2e3dd8d8fea57de8936941e9c4100b1cd430 "QEC inspected revision"
[3]: https://github.com/QSOLKCB/QEC-ADA/tree/676d79ca3511bbe04abb7ee688fb8cb57b2aae37 "QEC-ADA inspected revision"
[4]: https://github.com/QSOLKCB/INVARIANT/tree/eeaffa40ff2243c8350b72304ec45f6e3d502802 "INVARIANT inspected revision"
[5]: https://github.com/QSOLKCB/OPT/tree/90ac117a0cf9473b48f8a045bdb02fffce5941c8 "OPT inspected revision"
[6]: https://github.com/QSOLKCB/PROVENANCE/tree/2db834540e2f585ceda3be7ff7e46286c15d8b6c "PROVENANCE inspected revision"
[7]: https://csrc.nist.gov/pubs/fips/203/final "FIPS 203: Module-Lattice-Based Key-Encapsulation Mechanism Standard"
[8]: https://csrc.nist.gov/pubs/fips/204/final "FIPS 204: Module-Lattice-Based Digital Signature Standard"
[9]: https://csrc.nist.gov/pubs/fips/205/final "FIPS 205: Stateless Hash-Based Digital Signature Standard"
[10]: https://openquantumsafe.org/liboqs/algorithms/sig/ml-dsa.html "Open Quantum Safe liboqs ML-DSA documentation"
[11]: https://www.bouncycastle.org/documentation/specification_interoperability/ "Bouncy Castle specification and interoperability documentation"
[12]: https://csrc.nist.gov/projects/post-quantum-cryptography/pqc-archive "NIST Post-Quantum Cryptography Archive"
[13]: https://github.com/QSOLKCB/PROVENANCE/blob/2db834540e2f585ceda3be7ff7e46286c15d8b6c/docs/PACKAGE.md "PROVENANCE portable forensic package contract"
[14]: https://github.com/QSOLKCB/PROVENANCE/blob/2db834540e2f585ceda3be7ff7e46286c15d8b6c/docs/TRUST.md "PROVENANCE signatures and external anchoring boundaries"
[15]: https://github.com/QSOLKCB/PQCR/blob/118a5c62453b5190066ab733903a336f8f9de088/docs/METHOD.md "PQCR research method"
