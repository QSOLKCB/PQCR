# PQCR-005 — CHECKED INTERFACES

[Offline replay](../README.md#check-the-manifest-reader) · [SPARK contracts](../checked/archive_policy.ads) · [Implementation](../checked/archive_policy.adb) · [Proof report](../evidence/PQCR-005/gnatprove.txt)

**QSOL-IMC · 005-R1 · 29 December 2026 UTC · Executed.** Can the reader expose digest text only after the required checks succeed, while preserving the exact signed bytes? We predicted that the SPARK contracts would discharge and that the executable would agree with the [Glass Box](../src/pqcr/glass.py) on every shared case. One unproved obligation, different stop point or changed digest would leave the corresponding prediction unmet.

## What the interface guarantees

The [PQCR-001 protocol](PQCR-001.md#protocol) fixes one manifest format. The package has no provider, file or network calls. Its caller adds each inventory entry once, uses `Preflight` to decide whether to request verification and supplies the actual verdict to `Inspect`. The latter rechecks the gate. The table gives the first applicable result.

| Input or condition | Result |
| --- | --- |
| Any of `sample.txt`, `manifest.txt`, `public.key`, `manifest.sig` missing | `REQUIRED_INPUT` |
| Extra or duplicate entry, payload outside 1–4,096 bytes, manifest outside 1–256 bytes, key length other than 1,952 or signature length other than 3,309 | `FILENAME_POLICY` |
| Caller reports a key that does not match its independent pin | `KEY_TRUST` |
| Preflight passes | `VERIFY_SIGNATURE` permits the request |
| Caller reports an invalid signature, unavailable provider or execution failure | `SIGNATURE`, `UNSUPPORTED` or `EXECUTION_ERROR`, respectively |
| Positive verdict but malformed manifest | `MANIFEST_FORMAT` |
| Positive verdict and exact grammar | `DIGEST_READY` with the original first 64 bytes |

The grammar admits exactly 77 bytes. Bytes 1–64 are lowercase ASCII hexadecimal digits, 65–66 are spaces, 67–76 spell `sample.txt` and 77 is LF. There is one line. No case conversion, path resolution, whitespace trimming or newline repair occurs. The name never selects a path. A change from one valid hex digit to another can still yield `DIGEST_READY` given a synthetic positive verdict. Only the caller can compare the payload digest and decide archive acceptance.

The raw ML-DSA-65 lengths follow Table 2 of [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final), 13 August 2024. We checked the publication and the 31 July 2026 potential updates on 29 December 2026. This study uses the lengths only. All other limits come from the local protocol.

## Proof record

The [hosted run](https://github.com/QSOLKCB/PQCR/actions/runs/52444610478/job/162235739735) tested [`7c987b0b2a03ddd1c08832784a0cf48662a9d7a6`](https://github.com/QSOLKCB/PQCR/commit/7c987b0b2a03ddd1c08832784a0cf48662a9d7a6) against unchanged main `0fdf5f8b6258daa66eb6538d34cc6012caa05759`. The [retained extract](../evidence/PQCR-005/gnatprove.txt) contains the runtime totals, source diagnostics and analysis summary with log prefixes removed. SHA-256 of that file is `ce41096b246c646acde2e8bdf5fbad6d300f4767093f4a664c9c915401768615`. Use the reviewed revision as the reference. Solver attribution and step counts can vary on replay.

**PROVEN within the SPARK model.** GNATprove analysed all eight package and subprogram entries in `Archive_Policy`. It reported 9 flow results and 19 prover results, with zero justified or unproved checks and zero Assume statements.

| Obligation | Discharged | Scope |
| --- | ---: | --- |
| Functional postconditions | 3 | `Add` preserves earlier lengths and flags repeated or unknown names. `Preflight` selects the ordered gate. `Inspect` returns exactly the specified outcome and the unchanged digest on success. |
| Loop invariants | 4 | Initialisation and preservation for the inventory scan and hex prefix scan |
| Run-time checks | 12 | Range, index and result discriminant checks generated for the unit |
| Data dependencies | 3 | Declared absence of global data access |
| Termination | 6 | Implicit termination checks listed in the report |

**DECLARED assumptions.** The literal names, inequalities and grammar in the specification define the policy. Each length fits Ada Natural, with −1 reserved internally for absence. The caller supplies a complete inventory and a 256-character buffer whose declared prefix contains the same bytes passed for verification. The trust flag and verdict describe that same snapshot. The model assumes valid Ada values, the toolchain and solver semantics.

**UNRESOLVED outside the model.** File enumeration, symlinks, races, resource exhaustion, reliable I/O, key provenance, provider behaviour, actual call scheduling, hashing and compiled-code equivalence remain outside proof. The result establishes a decision function over supplied facts. It establishes neither archive authenticity nor a proof about the Python reader. The [R3 workstation replay](WORKSTATION_REPLAY.md) covers the signed archive only. Independent repetition of the SPARK proof remains open.

## Executable comparisons

The [Linux adapter](../checked/read_manifest.adb) reads binary stdin to EOF or byte 257, whichever comes first. Byte 257 ensures an oversized input cannot be mistaken for a valid prefix. It supplies fixed valid metadata, trust and a positive signature verdict. Its output is the stage alone on rejection (exit 1), `DIGEST_READY` followed by the exact digest on success (exit 0), or `EXECUTION_ERROR` on a read error (exit 2). It never loads a provider.

The [comparison runner](../checked/parity.py) gives the Glass Box the same positive stub. Both acceptance and `PAYLOAD_DIGEST` mean the Python parser reached the digest comparison. We check the Ada status, stdout bytes, exit code and empty stderr. The [sample](../studies/PQCR-001/public/manifest.txt) and both PQCR-001A manifests are project public fixtures with identical SHA-256 `d6c8ec3226b00faa196e718ac2ca67735ba4f568a39e40c725ce7b313459177c`.

| Case group | Expected | OBSERVED on the hosted run |
| --- | --- | --- |
| [Ada policy tests](../checked/test_policy.adb) | Exact first outcomes including combined failures and boundary lengths | 34/34 matched, exit 0 |
| Public and synthetic stdin cases | Same grammar stage as Python and exact extracted text | 601/601 matched, exit 0 |
| [Full flow and proof](../checked/prove.sh) | All obligations discharged | 28/28, exit 0 |

The 601 inputs comprise three fixtures, all lengths 0–257 by truncation or padding with `x`, NUL at each of 77 positions, all 256 first bytes and seven named edits. The edits cover another valid digest, uppercase, CRLF, a second line, traversal, a UTF-8 byte order mark and a tab. The reader returned 21 digests, 578 format failures and two size failures. Across 635 runtime cases there were zero mismatches, execution errors, unsupported or unexecuted tests. The injected unavailable and failed verdicts count as matches only for their respective expected statuses.

## Reproduction environment

Use the [README commands](../README.md#check-the-manifest-reader) from the repository root. The [CI workflow](../.github/workflows/checked.yml) prepares the tools online and runs the build, comparisons and proof in Linux network namespaces without elevated privileges. The host was Ubuntu 24.04.5 x86-64 with Python 3.12.3. CPU model was not recorded. There are no timing claims.

The [setup script](../checked/prepare.sh) checks the Linux x86-64 archives against the Alire index entries for [GNAT](https://github.com/alire-project/alire-index/blob/stable-1.3.0/index/gn/gnat_native/gnat_native-14.2.1.toml), [GPRbuild](https://github.com/alire-project/alire-index/blob/stable-1.3.0/index/gp/gprbuild/gprbuild-22.0.1.toml) and [GNATprove](https://github.com/alire-project/alire-index/blob/stable-1.3.0/index/gn/gnatprove/gnatprove-14.1.1.toml). The actual builds are GNAT 14.2.0, GPRbuild 22.0.0 and GNATprove 14.1.0-1. The last reports `0.0w` on its first version line. It bundles Why3 1.6.0+git, CVC5 1.1.2, Z3 4.13.0 and Alt-Ergo 2.4.0. The [project](../checked/checked.gpr) enables Ada 2022, assertions and overflow checks. Proof runs at level 1 with warnings and unproved checks treated as errors.

**Earlier local attempt.** Debian 13 x86-64, AMD EPYC 9V45, Python 3.12.16 and the same pinned tools passed the runtime tests and a separate `--mode=flow` run. The first full local run stopped with `Operation not permitted` connecting to the Why3 Unix socket. That attempt supplied no full proof. A clean local export repeated the runtime results. The hosted proof above ran separately.
