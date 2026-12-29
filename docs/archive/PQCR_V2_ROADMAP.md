# PQCR Roadmap to v2.0.0 — The Portable Crypto-Agility Record

## Purpose

PQCR v1.0.0 established an offline-first, reproducible research baseline for one fixed archive protocol: ML-DSA-65 interoperability, ML-KEM-768 agreement, verification-cost characterization, a provider migration replay, a checked manifest interface, and independent workstation replay. The tagged release at commit `928b342dd92f85ae0bf5ec8bb87eba655268e72a` reports **110/110 regression tests**, **20/20 ML-DSA-65 archive observations**, **24/24 ML-KEM-768 observations**, **2,412 timed operations**, **50/50 migration observations**, **28/28 discharged Ada/SPARK obligations**, and **three successful replay environments** that reconstructed the same **15,327-byte** archive report.[1]

Version 2.0.0 should not expand PQCR into a generic cryptographic product or a new primitive implementation. It should turn the v1 result into a **portable, versioned research record for cryptographic agility**: an evidence system that can expose algorithm/provider changes, preserve the historical evidence required to assess them, and reproduce decision tables across deliberately varied environments.

> **v2.0.0 release thesis:** An independent operator can obtain a versioned PQCR evidence package, verify its public inventory and correction history offline, run selected reproducible studies on a supported second environment, and distinguish unchanged evidence, supported change, incompatibility, unavailability, execution failure, and unresolved assurance claims.

This direction aligns with NIST’s migration work, which emphasizes visibility/risk management plus interoperability and benchmarking of standardized PQC algorithms, and with NIST’s definition of crypto agility as environment-specific capability to replace/adapt cryptography without interrupting a running system.[2] [3] It also supports the Australian Signals Directorate’s call for practical PQC trials, cryptographic bills of materials (CBOMs), and ongoing validation after transition.[4]

## Release boundary

| Item | v1.0.0 baseline | v2.0.0 target | Explicitly out of scope |
|---|---|---|---|
| Archive study | One fixed 77-byte manifest, ML-DSA-65, 20-row matrix | Versioned archive profiles with a compatibility matrix and preservation rules | General archive-format standard or arbitrary untrusted archive extraction |
| Providers | Two Python-backed providers plus a system OpenSSL replacement for one study | Provider/implementation inventory and controlled update studies; target at least 3 distinguishable implementation paths where supported | Provider certification, FIPS validation, or production endorsement |
| Platforms | Debian 13, Ubuntu 24.04 CI, Ubuntu 26.04 workstation; Linux x86-64 focus | At least one materially different replay environment, selected before execution and reported honestly | Claiming universal OS/CPU portability from a small sample |
| Evidence | Canonical receipts, public reports, ZIP replay kit, correction chain | Detached, verifiable long-term evidence package with explicit retention/transfer/custody state | Trusted timestamps, legal identity proof, global append-only guarantees |
| Formal methods | 28 discharged SPARK obligations for supplied manifest policy | Independent proof repetition plus an expanded, bounded contract at one high-risk interface | Whole-program, provider, compiler, OS, or machine-code verification |
| Performance | One-host ML-DSA-65 vs SLH-DSA-SHA2-192s study | Controlled update/platform comparison with matched functional gates and raw observations | Hardware ranking or general performance claims |

The v2 release must preserve v1’s ten research invariants. In particular, public receipt identity continues to bind all non-self fields; all planned observations remain accounted for; provider failures cannot masquerade as rejections; trust pins remain separate from untrusted archives; secrets remain excluded; and offline replay must not reach the network.[5]

## Why v2 is a major release

The transition from v1 to v2 changes the **research object**. Version 1 demonstrated a fixed protocol and retained its evidence. Version 2 adds versioned profile selection, evidence-package portability, provider updates, and cross-environment replay. These changes require new schema/version boundaries, new compatibility classifications, and a richer release acceptance case. They should be introduced under new `v2` contracts rather than silently broadening the meaning of v1 records.

| Compatibility rule | v2 policy |
|---|---|
| v1 evidence | Immutable. Verify and retain with the v1 verifier; never rewrite report bytes or correction records. |
| v2 evidence | New identifiers and schemas. A v2 reader may import v1 evidence through an explicit adapter, but must preserve original v1 bytes and original identities. |
| Study profiles | Every archive/KEM/benchmark profile includes algorithm, parameter set, context, byte-encoding specification, fixture revision, trust-pin revision, and status. |
| Provider update | A new provider build/release is a distinct observation, never an implicit replacement for old evidence. |
| Unsupported capability | First-class classification. It is neither success nor a cryptographic rejection. |
| Corrected conclusion | A new correction/assessment record cites affected source records, states changed inference, and retains prior evidence. |

## Architecture target

The v2 architecture should retain the small, inspectable v1 core and add three bounded layers: a **profile registry**, a **cryptographic bill of materials**, and a **portable evidence package**. Provider adapters remain subprocess-isolated. The PQCR protocol layer remains responsible for its own decision ordering and error taxonomy; it must not delegate trust or failure classification to a provider’s string output.

```mermaid
flowchart LR
    S[Standards and public vectors] --> R[Versioned profile registry]
    P[Provider and build facts] --> B[Research CBOM]
    R --> H[PQCR study harness]
    B --> H
    H --> O[Raw observations]
    H --> Q[Canonical study receipt]
    Q --> I[Independent PQCR verifier]
    O --> I
    Q --> E[Portable evidence package]
    B --> E
    R --> E
    E --> T[Offline transfer and retention]
    T --> I
    I --> C[Compatibility and replay matrix]
```

### Design laws

| Law | v2 enforcement |
|---|---|
| **Profiles, not defaults** | No algorithm, parameter set, encoding, context, provider capability, or trusted key is inferred from a current default. |
| **Observe before interpret** | Raw public outputs, status, stderr digest, timing samples, and environment facts are retained before aggregate claims are derived. |
| **Retain distinctions** | `SUPPORTED_AND_MATCHED`, `SUPPORTED_BUT_DIFFERENT`, `EXPLICITLY_UNSUPPORTED`, `EXECUTION_FAILED`, and `UNRESOLVED` are never collapsed. |
| **Offline replay is independent** | Audit/verification commands work with public local files only and fail closed when a required input is absent. Live study preparation is separately documented. |
| **No secret-bearing evidence** | Private keys, shared secrets, credentials, and core material remain outside receipts, archives, command lines, crash reports, and diagnostics. |
| **Preserve historical truth** | v1 and earlier v2 records survive corrections and migrations unchanged; later assessments may add links but cannot modify them. |
| **Measurement follows functional parity** | No benchmark sample is admissible until its matching functional controls pass for the exact provider/profile/environment. |

## Generation II missions

The plan has seven delivery missions. Each mission has a stable identifier, one primary question, explicit expected evidence, and a release gate. There are no calendar promises: progress is evidenced by reviewed records, not date estimates.

| Mission | Working title | Research question | Primary release artifact |
|---|---|---|---|
| PQCR-100 | **THE PROFILE REGISTRY** | Can PQCR select and replay a declared crypto/archive profile without relying on mutable defaults? | Strict versioned profile schema, v1 import, capability matrix, negative profiles |
| PQCR-101 | **THE CRYPTOGRAPHIC BILL OF MATERIALS** | Can a study identify its crypto providers, implementations, algorithms, parameters, builds, and dependency boundaries sufficiently for later comparison? | Canonical research CBOM plus provider identity probes |
| PQCR-102 | **THE PORTABLE EVIDENCE PACKAGE** | Can an offline package preserve study identity, inventory, correction links, provenance declarations, and verification outcomes through transfer? | Package specification, builder, verifier, tamper/omission tests |
| PQCR-103 | **THE AGILITY MATRIX** | What happens to fixed historical profiles when selected provider builds, interfaces, or environments change? | Controlled provider-update and profile-compatibility study |
| PQCR-104 | **THE SECOND TERRAIN** | Can the package and selected studies replay on a predeclared, materially different operating environment? | Independent environment study and comparison record |
| PQCR-105 | **THE CHECKED BOUNDARY II** | Can a high-risk v2 package/profile admission boundary be formally checked and independently repeated? | Expanded checked component, proof record, independent proof replay |
| PQCR-106 | **THE DURABLE RECORD** | Can a second independent operator receive, audit, run, and return a package result without altering earlier evidence? | v2 release kit, transfer protocol, external operator record/correction path |

## PQCR-100 — The Profile Registry

### Objective

PQCR v1 uses one tightly controlled ML-DSA-65 archive profile. v2 should make the profile explicit and versioned before it attempts more interoperability. A profile is a declaration, not proof that an implementation supports it. The implementation must probe and record capability separately.

Each `pqcr.profile.v2` record should bind the following public information:

| Field group | Required fields |
|---|---|
| Identity | `schema`, `profile_id`, `profile_revision`, `status`, `supersedes`, `self_hash_exclusion`, canonical profile identity |
| Cryptography | Standard identifier/revision/errata snapshot, algorithm, parameter set, operation, context/prehash policy, raw/container encoding identifier, required byte lengths |
| Archive policy | Required member set, literal-name policy, path/symlink policy, size bounds, manifest grammar/version, decision order, expected stage taxonomy |
| Trust policy | Pin-set identity, key fingerprint algorithm, trusted-key source/revision, rotation policy, revoked/superseded status semantics |
| Fixture policy | Source, license/notice/citation references, generation recipe, content identities, allowed mutation catalog |
| Provider capability | Required API capabilities, accepted input forms, output form, known unsupported semantics, capability-probe version |
| Evidence policy | Planned case IDs, required result fields, completion invariant, public-output exclusions |

The first v2 registry should include: (1) an immutable import descriptor for the v1 ML-DSA-65 signed archive; (2) a negative profile that is invalid because it lacks a separate trust pin; (3) a negative profile that declares ambiguous encoding; and (4) a new candidate archive profile, admitted only after its fixtures and controls pass. Keeping invalid declarations in tests gives the registry a sharp boundary rather than a permissive configuration format.

**Acceptance gate.** A fresh standard-library verifier must parse/validate all admitted profiles and reject malformed, ambiguous, unknown-version, duplicate-ID, hash-drift, and self-trust profiles. The old v1 report must still be verified byte-for-byte by the v1 reader. The test suite must include at least 1 valid v1 import, 1 valid v2 candidate, and 12 profile/schema rejection cases.

## PQCR-101 — The Cryptographic Bill of Materials

### Objective

A research result about interoperability or migration is weak if it names only an API wrapper. NIST’s migration work highlights cryptographic discovery/inventory; ASD likewise identifies the CBOM as a way to capture products, software, libraries, algorithms, protocols, parameters, versions, and configurations in context.[2] [4] PQCR should create a **research CBOM** for each run without asserting that it inventories a whole production system.

The `pqcr.cbom.v1` record should capture declared and observed facts separately.

| Section | Examples | Evidence label |
|---|---|---|
| Study binding | Profile identity, study/source revision, receipt identity, run ID | `DECLARED` |
| Environment | OS release, architecture, runtime version, locale, CPU identity where available, execution isolation mode | `OBSERVED` or `DECLARED` with field-level source |
| Provider chain | Adapter revision, package/version/hash, native module or shared-library digest, compiler/build flags where recoverable, API feature probe | `OBSERVED` / `UNRESOLVED` |
| Cryptographic use | Algorithm, parameter set, context/prehash behavior, public-key/ciphertext/signature lengths, encoding identifier | `DECLARED` plus probe result |
| Dependencies | Lockfile identity, wheel/source archive identities, system library mapping, external standard/vector identities | `DECLARED` / `DERIVED` |
| Gaps | Build flags unavailable, indirect dependency unknown, non-deterministic host detail, unavailable provider capability | `UNRESOLVED` |

This mission must explicitly detect shared implementation paths. For example, a wrapper backed by the same OpenSSL instance as another adapter is valuable as an API comparison but not an independent cryptographic codebase comparison. The v1 migration study already documented that the original `cryptography` provider and system replacement share an OpenSSL codebase; v2 should encode such relationships rather than leave them in prose.[6]

**Acceptance gate.** Every live v2 study produces a CBOM whose public files are hashed, whose entries can be schema-validated offline, and whose missing facts are visible. The release must include at least one graph of provider relationships covering every v2 study provider and must demonstrate detection of one intentional shared-backend fixture.

## PQCR-102 — The Portable Evidence Package

### Objective

v1 supplies a ZIP kit and canonical receipts, but long-term packaging and custody remain open. PQCR v2 should create a self-contained **public evidence package** that preserves source identities and supports offline verification after copying. This is not a claim of trusted time, signer identity, legal chain of custody, or indefinite storage durability.

The package design should follow a simple closure rule: a package manifest binds every member except its own identity field using portable relative paths, byte count, media type, and SHA-256. It embeds, but never rewrites, v1 receipts and reports. Optional detached signatures/anchors remain external assurance dimensions and must never change the package identity.

```mermaid
flowchart TD
    A[Verify source study records] --> B[Stage public members only]
    B --> C[Generate member inventory]
    C --> D[Create canonical package manifest]
    D --> E[Verify staged package]
    E --> F[Publish immutable package directory or archive]
    F --> G[Offline verifier]
    G --> H{All members, identities, links and schemas valid?}
    H -- Yes --> I[PACKAGE_VERIFIED]
    H -- No --> J[PACKAGE_FAILED with retained reasons]
```

| Package member class | Required behavior |
|---|---|
| Study records and raw public observations | Preserve original bytes and original identity/digest. |
| Profiles and CBOMs | Bind their exact revisions and schema identifiers. |
| Fixture inventory | Record member path, byte count, SHA-256, origin, license/citation/notice reference, and public/private status. |
| Correction graph | Carry immutable record identities and named parent/correction relationships; reject cycles and unresolved references. |
| Replay software | Include source identity and exact instructions; do not make replay correctness depend on network fetch. |
| Provenance declaration | Optional external-research/source attribution binding; maintain declared versus observed distinction. |
| Assurance sidecars | Optional; report `NOT_PRESENT`, `VERIFIED`, `FAILED`, or `UNAVAILABLE` separately from package integrity. |

PROVENANCE is a suitable optional interoperability target, not a mandatory PQCR runtime dependency. Its forensic-package contract separates member integrity from detached trust artifacts and requires package verification to reject undeclared files, unexpected directories, symbolic links, member hash/size drift, embedded-evidence failure, and metadata drift.[7] PQCR should reuse this separation of concepts while retaining a small native verifier for its own schema.

**Acceptance gate.** The package builder/verifier must pass a transfer test in two clean directories and reject at least these 10 mutations: missing member, added member, renamed member, changed byte, changed byte count, manifest/member inconsistency, undeclared symlink, malformed profile link, correction cycle, and detached-signature failure. The package must contain no private key, shared-secret sentinel, credential, or build-cache path. A release package audit must succeed without cryptographic providers installed.

## PQCR-103 — The Agility Matrix

### Objective

The core v2 experiment tests evolution rather than a single point-in-time swap. For each admitted profile, select updates along a declared axis: provider release, provider implementation path, system library release, or interface format. Execute a fixed historical corpus before/after the update, perform rollback where possible, and distinguish capability/unavailability/errors from protocol disagreement.

The matrix should initially stay narrow: **one ML-DSA archive profile** and **one ML-KEM profile** from v1, then one admitted candidate signature profile only if provider support and public controls are available. NIST defines crypto agility as implementation-environment-specific, so small, explicit matrices are stronger than a broad but untraceable compatibility claim.[3]

| Dimension | Required comparisons | Interpretation boundary |
|---|---|---|
| ML-DSA archive profile | Baseline provider set, selected update set, rollback, independent replay reader | Agreement applies only to named profile, bytes, provider versions, and environment. |
| ML-KEM profile | Both cross-directions before/after update; malformed-input behavior retained separately | No shared secret in evidence. Provider-specific invalid-ciphertext semantics are described, not normalized into a false reject label. |
| Format/encoding | Exact raw/container conversion control where an adapter requires it | Conversion success does not prove primitive conformance. |
| Signature cost | Same profile/provider before/after with functional gate; raw samples retained | Differences are environment- and workload-scoped. |
| Capability | Required/optional/unsupported features per provider | Unsupported is not a failed cryptographic check. |

**Acceptance gate.** Each selected provider change has a CBOM delta, a profile-bound corpus, a baseline observation, an updated observation, and a rollback observation when rollback is technically available. Every row receives exactly one classification: `SUPPORTED_AND_MATCHED`, `SUPPORTED_BUT_DIFFERENT`, `EXPLICITLY_UNSUPPORTED`, `EXECUTION_FAILED`, or `UNRESOLVED`. The release accepts a negative result, but never hides it by replacing the old provider record.

## PQCR-104 — The Second Terrain

### Objective

v1 produced three matching Linux x86-64 results using shared public inputs and provider binaries. v2 should test a deliberately distinct terrain, chosen before execution. The first target should be selected from practical support constraints and reported precisely; reasonable candidates are a different CPU architecture supported by the selected providers or a non-Linux operating system with independently prepared dependencies. It is better to publish a fully characterized `EXPLICITLY_UNSUPPORTED` result than to claim cross-platform coverage without a runnable environment.

The study must distinguish three layers:

| Layer | Required comparison | Success criterion |
|---|---|---|
| Package audit | Verify public package inventory, correction graph, and v1 import records without provider installation | Exact package-verifier outcome and identities match baseline. |
| Protocol replay | Run provider-independent reader/parser and regenerate fixed public decision summaries | Same decision table and canonical output where profile defines byte determinism. |
| Live provider study | Run selected profile’s standard vectors and archive/KEM controls after local preparation | Each row is accounted for; supported matches are not conflated with unsupported/error cases. |

The platform report must name toolchain, provider binary/module identities, architecture, OS version, preparation procedure, unavailable capabilities, and whether the operator is independent. It should not claim that a successful virtualized/emulated run establishes native hardware performance. The milestone for v2 is **one independently operated second terrain result** plus an openly retained result for every infeasible planned portion.

**Acceptance gate.** A second operator executes the package audit in a clean destination and returns an evidence record. For the selected live profile, either the complete profile matrix is reproduced or each non-executed case is classified and retained. The report must compare byte-for-byte only fields declared deterministic; random public-key/signature material must be compared through defined decisions and identities rather than naive byte equality.

## PQCR-105 — The Checked Boundary II

### Objective

PQCR-005 proved a compact policy over supplied inventory facts, exact grammar, trusted-key status, and supplied provider verdict. The v2 checked boundary should expand **one** high-risk local component, not attempt to prove the whole package or provider stack. The recommended target is the v2 **package admission and profile-link policy**, because it determines which evidence files may be trusted as inputs to replay.

The checked model should cover a bounded, declared subset: member-name grammar, portable-path rejection, member-count/byte bounds, duplicate detection, profile-to-fixture/correction references, correction-graph acyclicity within a fixed bound, and stage/error selection. It should maintain the v1 rule that file collection, symlink races, actual I/O, hashing implementation, provider behavior, and compiled-code equivalence remain outside the formal model unless separately brought into scope.[8]

| Work item | Evidence required |
|---|---|
| Formal specification | Named v2 policy, inputs, bounds, error taxonomy, and all assumptions. |
| Executable checker | Ada/SPARK or comparable independently checked implementation; no provider/network calls. |
| Differential test corpus | Shared cases with Python verifier, including valid packages, boundary lengths, duplicate paths, path traversal, cycles, missing links, and unknown schemas. |
| Proof run | Toolchain identity, source identity, discharged/unproved obligation counts, preserved logs. |
| Independent repetition | A second operator repeats the proof or records inability with environment details. |

**Acceptance gate.** The v2 checked component has zero unproved obligations in the scoped target or is released only with remaining obligations explicitly `UNRESOLVED` and outside the v2 proof claim. Its executable must agree with the primary verifier on at least 800 generated/boundary cases, including every release-package member class and at least 20 negative cases. A new claim must say exactly what is proved and what remains outside the model.

## PQCR-106 — The Durable Record

### Objective

This final mission assembles v2 into a release candidate that another operator can audit and extend without mutating the original evidence. The transfer workflow must support receipt of a package, offline audit, optional live execution, submission of a new result, and creation of a correction or comparison edge. It must not require the original workstation, a hosted service, or access to a private signing key.

The operator protocol should have five stages:

1. **Receive:** obtain package bytes and a trusted out-of-band digest/reference.
2. **Audit:** verify package closure, profile registry, CBOM links, correction graph, and retained v1 import evidence offline.
3. **Prepare:** acquire declared dependencies only in a clearly marked connected phase; record resulting local identities.
4. **Execute:** disconnect, run the selected audit and live-study command, retain all outcomes and diagnostics subject to public-output policy.
5. **Return:** submit a public record that binds source package identity, operator alias, environment facts, requested profile IDs, result classifications, and any discrepancy explanation.

**Acceptance gate.** A separately operated v2 package audit is recorded. At least one record is a successful comparison or a useful bounded discrepancy; in either case, the original package is unchanged and the new record verifies as a child/comparison artifact. The release notes list every independent operator and all known unsuccessful/unsupported transfer attempts.

## Cross-cutting release controls

### Schema and compatibility policy

Every machine-readable v2 record must specify its schema identifier and canonicalization version. Unknown schema versions fail closed for verification decisions. Human-facing documentation can evolve, but its citation/source binding must record the relevant revision.

| Record | Proposed schema | Required verifier behavior |
|---|---|---|
| Profile | `pqcr.profile.v2` | Reject unknown fields in the signed/canonical core, malformed algorithm/format IDs, duplicate profile revision, ambiguous trust source. |
| CBOM | `pqcr.cbom.v1` | Preserve declared/observed/unresolved separation; do not promote an absent build fact to observed. |
| Package | `pqcr.package.v1` | Recompute inventory and closure; reject path escape, duplicates, undeclared entries, and identity mismatch. |
| Compatibility record | `pqcr.compatibility.v2` | Verify exact profile/CBO​M/corpus references; require one defined classification per case. |
| External replay record | `pqcr.replay.v2` | Bind package/profile identity, operator declaration, environment fields, result table, and comparison method. |
| Correction edge | `pqcr.correction.v2` | Require immutable parents and a stated reason; prohibit cycles and rewriting parent content. |

### Security and evidence policy

| Risk | v2 control | Release-blocking condition |
|---|---|---|
| Secret leakage | Sentinel scans, artifact allowlist, subprocess protocol review, no raw KEM secrets in persistent interfaces | Any private/shared secret or credential in a staged package or unredacted diagnostic. |
| Path traversal or archive confusion | Literal portable-path policy, no symlink acceptance, bounded extraction/staging, checked admission policy | Package verifier follows a link, accepts an absolute/parent path, or permits conflicting normalized names. |
| Supply-chain ambiguity | CBOM with lock/source/binary identities and explicitly unresolved build facts | A live result lacks provider/package identity or falsely calls an unobserved dependency fact known. |
| Trust conflation | Separate integrity, signature/anchor, trusted-key pin, and provider-verdict dimensions | A report calls digest verification, a detached signature, or a self-carried key sufficient proof of identity/trust. |
| Update masking | Baseline/update/rollback records and preserved prior artifacts | A provider update overwrites a previous observation or result classification. |
| Benchmark overclaim | Functional gates, raw timings, host details, matched workload definition | A timing claim lacks raw samples or admits a failed functional pairing. |
| Formal overclaim | Formal scope, assumptions, discharged obligations, runtime/parity results, and exclusions published together | Documentation implies provider/whole-program proof from local policy proof. |
| Network dependence | Network-denied audit/replay lanes and separate preparation instructions | A declared offline audit/replay downloads or queries a remote service. |

### Continuous-integration lanes

The existing six workflows (`archive`, `checked`, `cost`, `excavation`, `migration`, and `replay`) provide a useful v1 base. v2 should retain all of them and add narrowly scoped lanes rather than a single monolithic workflow.

| Workflow | Purpose | Network expectation | Mandatory for v2.0.0 |
|---|---|---|---|
| `foundation-v1-compat` | Preserve 110 v1 tests and archived v1 verification behavior | Denied | Yes |
| `profiles` | Validate profile registry, imports, negative schemas, canonical bytes | Denied | Yes |
| `cbom` | Validate CBOM schemas, provider graph, unresolved-field handling | Denied for fixtures | Yes |
| `package` | Build/verify package and execute mutation/transfer tests | Denied | Yes |
| `agility` | Run retained corpus against prepared provider environments; preserve all classifications | Preparation separate; execution denied | Yes |
| `second-terrain` | Audit submitted selected-environment record and run reproducible checks where runner supports it | Denied after preparation | Yes, with clear runner scope |
| `checked-v2` | Build, parity-test, and formally analyze checked admission component | Tool preparation separate | Yes |
| `performance-update` | Audit raw samples and run manual matched characterization | Manual, network denied after preparation | Yes for audit; no performance threshold |
| `release-integrity` | Verify release inventory, citations, SBOM/CBOM links, package closure, and reproducibility documentation | Denied | Yes |

## Release scorecard

The following scorecard is the proposed **minimum evidence** to call the release v2.0.0. It is not a performance contest. A negative but well-accounted result can satisfy a mission; an incomplete/hidden result cannot.

| Category | v2.0.0 minimum | Evidence required |
|---|---:|---|
| v1 regression preservation | 110 legacy tests remain passing, plus any intentionally revised count documented | CI record and public command output |
| Profile registry | 1 v1 import, 1 v2 admitted profile, 12+ invalid-profile cases | Schema tests and canonical fixtures |
| CBOM coverage | 100% of v2 live provider runs have CBOM records | CBOM identity links in every run receipt |
| Package integrity | 2 clean-directory transfer verifications; 10+ tamper/closure negatives | Package test logs and retained fixtures |
| Agility study | Baseline/update records for ML-DSA and ML-KEM profiles; rollback where technically available | Compatibility matrix and CBOM deltas |
| Platform diversity | 1 separately operated materially different environment, or an explicit unsupported record for each blocked capability | Replay/package audit record and environment evidence |
| Formal evidence | 1 expanded checked policy; 800+ executable parity cases; independent proof replay attempted | Proof log, parity report, limitations |
| Independent operation | 1 external v2 package audit/return record | Immutable child/comparison record |
| Evidence hygiene | 0 private-key/shared-secret sentinel findings; 0 undeclared package members | Release audit output |
| Offline behavior | All audit/replay workflow lanes execute with network denied after preparation | CI records and offline instructions |

## Dependency and sequencing map

```mermaid
flowchart TD
    A[PQCR v1.0.0 immutable baseline] --> B[PQCR-100 Profile Registry]
    A --> C[PQCR-101 Research CBOM]
    B --> D[PQCR-102 Evidence Package]
    C --> D
    B --> E[PQCR-103 Agility Matrix]
    C --> E
    D --> F[PQCR-104 Second Terrain]
    E --> F
    D --> G[PQCR-105 Checked Boundary II]
    B --> G
    C --> G
    D --> H[PQCR-106 Durable Record]
    E --> H
    F --> H
    G --> H
    H --> I[v2.0.0 release candidate]
```

The order matters. The registry and CBOM come first because the package must know what it carries and the agility study must know what changed. Evidence packaging then creates the handoff subject for second-terrain replay. Formalization follows stable admission rules rather than a moving schema. The durable-record mission closes the release only after the evidence can cross an operator boundary.

## Recommended pull-request sequence

| PR | Scope | Definition of done |
|---|---|---|
| 1 | Add Generation II roadmap, mission templates, and v1 compatibility policy | Roadmap links are valid; v1 artifacts are explicitly immutable. |
| 2 | Implement profile schema/canonical writer/reader and v1 import descriptor | Valid/invalid profile suite passes; old archive replay unchanged. |
| 3 | Add provider capability probe contract and CBOM schema | Synthetic and live-fixture CBOMs validate; shared-backend relationship test passes. |
| 4 | Add package staging, closure manifest, and standard-library verifier | Transfer plus 10 mutation cases pass without providers. |
| 5 | Add v2 package documentation, correction-graph rules, and optional external provenance mapper | Offline audit uses only staged public data. |
| 6 | Implement ML-DSA provider-update matrix against fixed historical profile | Baseline/update/rollback classifications and CBOM deltas retained. |
| 7 | Implement ML-KEM provider-update matrix with secret-exclusion regression suite | Both directions and malformed cases accounted for; no secret exposure. |
| 8 | Add matched update/platform benchmark audit lane | Functional gate precedes every sample; raw results verified. |
| 9 | Execute selected second-terrain package/protocol study | Operator record plus retained unsupported outcomes included. |
| 10 | Specify and implement checked package/profile admission policy | Differential corpus passes; formal proof pipeline documented. |
| 11 | Obtain independent proof replay or preserve a bounded inability report | Source/toolchain/obligation comparison completed. |
| 12 | Build v2 transfer kit and obtain independent package audit/return record | Original package intact; returned record verifies. |
| 13 | Release-candidate audit, citation/archive preparation, and v2 tag review | All scorecard rows have linked evidence or explicit release decision. |

## Non-goals and claims discipline

v2 must not claim broad cryptographic security, standardized-provider certification, production deployment readiness, secure erasure, general operating-system portability, legal chain of custody, trusted time, long-term key validity, revocation completeness, resistance to side channels, or whole-system formal verification. FIPS 203, FIPS 204, and FIPS 205 remain the algorithm standards; PQCR is a bounded research harness around established implementations.[9] [10] [11]

A completed v2 release instead supports carefully bounded claims: named profiles and providers exhibited recorded compatibility behavior; package identity/inventory and defined correction links verified on recorded bytes; selected environments reproduced or failed to reproduce named decisions; and a named checked model establishes stated properties under stated assumptions.

## Maintainer decision

Adopt **“The Portable Crypto-Agility Record”** as the v2.0.0 release theme and start with **PQCR-100, PQCR-101, and PQCR-102**. Those three missions create the shared contract needed for all later work and preserve the value of the v1 evidence rather than merely repeating it. Defer new algorithms and broad platform claims until profiles, provider identities, and portable evidence are stable. Treat an independently operated second-terrain replay and a bounded checked admission component as the two decisive v2 release milestones.

## References

[1]: https://github.com/QSOLKCB/PQCR/releases/tag/v1.0.0 "PQCR v1.0.0 — The Reproducible Archive"
[2]: https://www.nccoe.nist.gov/applied-cryptography/migration-to-pqc "NIST NCCoE: Migration to Post-Quantum Cryptography"
[3]: https://csrc.nist.gov/projects/crypto-agility "NIST Crypto Agility project"
[4]: https://www.cyber.gov.au/publication/planning-for-post-quantum-cryptography "Australian Signals Directorate: Planning for post-quantum cryptography"
[5]: https://github.com/QSOLKCB/PQCR/blob/v1.0.0/docs/INVARIANTS.md "PQCR v1 research invariants"
[6]: https://github.com/QSOLKCB/PQCR/blob/v1.0.0/docs/PROVIDER_MIGRATION.md "PQCR-004 provider migration study"
[7]: https://github.com/QSOLKCB/PROVENANCE/blob/2db834540e2f585ceda3be7ff7e46286c15d8b6c/docs/PACKAGE.md "PROVENANCE portable forensic package contract"
[8]: https://github.com/QSOLKCB/PQCR/blob/v1.0.0/docs/CHECKED_INTERFACES.md "PQCR-005 checked interfaces"
[9]: https://csrc.nist.gov/pubs/fips/203/final "FIPS 203: Module-Lattice-Based Key-Encapsulation Mechanism Standard"
[10]: https://csrc.nist.gov/pubs/fips/204/final "FIPS 204: Module-Lattice-Based Digital Signature Standard"
[11]: https://csrc.nist.gov/pubs/fips/205/final "FIPS 205: Stateless Hash-Based Digital Signature Standard"
