# PQCR-206 — THE DURABLE RECORD

[Roadmap](../ROADMAP.md) · [Coordinator](../durable/study.py) · [Operator card](../durable/OPERATOR.md) · [Tests](../tests/test_durable.py) · [Workflow](../.github/workflows/durable.yml)

## Study and observations

Can another machine audit the public evidence and return a comparison without replacing a failed attempt? The prediction is that both readers reconstruct the same decisions, an unavailable interpreter leaves all requested cases visible, and a prepared retry verifies only with the exact original parent. Any silent loss, altered source, incorrect classification or accepted substitute defeats that result.

**OBSERVED · PQCR-206-R1 · 30 December 2026 Adelaide, 29 December UTC.** Codex used Debian 13 x86-64, AMD EPYC 9V45, CPython 3.12.16 and uv 0.13.15. [Revision 3ccfec0](https://github.com/QSOLKCB/PQCR/commit/3ccfec0b57f861c59c810f477d7fd237d7efa5ac) contains the tested handoff and [record pins](../durable/records.sha256). Public inputs and provider versions follow [PQCR-204](SECOND_TERRAIN.md). No algorithm, parameter, standard or errata change was made.

| Return | Protocol rows | Requested live observations | Collection and verification exit |
| --- | ---: | --- | ---: |
| [Audit only](../evidence/PQCR-206/audit.json) | 52/52 | None requested | 0 |
| [Blocked](../evidence/PQCR-206/blocked.json) | 52/52 | 76 unresolved, no interpreter supplied | 1 |
| [Correction](../evidence/PQCR-206/corrected.json) | 52/52 | 20 archive-v1, 32 archive-v2 and 24 ML-KEM-768 matched | 0 |

The correction records reason `SETUP` and the SHA-256 of the complete blocked file. It has zero mismatches, unsupported cases, execution failures or unresolved rows. Local native module digests matched the [PQCR-203 update](../evidence/PQCR-203/update.json). The prepared local interpreter already contained cryptography 50.0.0, pqcrypto 0.3.4, cffi 2.1.1 and pycparser 3.12. Wheel acquisition was not repeated locally.

**REPRODUCED by automation.** [Ubuntu 24.04 x86-64](https://github.com/QSOLKCB/PQCR/actions/runs/52589424216/job/162726726932) and [Ubuntu 24.04 ARM64](https://github.com/QSOLKCB/PQCR/actions/runs/52589424216/job/162726727604) each prepared a collector and a separate reviewer directory, retained a blocked comparison, installed pinned wheels, matched all 76 live cases and verified the correction. Linux network namespaces denied networking during collection and review. Fresh run IDs, environment details and native identities can differ. The 615,825 original ZIP bytes stayed unchanged.

**REPRODUCED by a separate operator.** EmergentMonk’s [Ubuntu x86-64 qualification](V2_WORKSTATION.md) independently repeated the audit, preserved the blocked parent and matched 76/76 in the correction. The [v1 workstation return](WORKSTATION_REPLAY.md) remains separate. The [R2 review](INDEPENDENT_ARM64.md#reviewed-return) covers the independent ARM64 replay.

## Operator handoff

### 1. Receive

From a trusted checkout the sender runs the following commands. Use a new destination and transfer only the resulting `incoming` directory. Share the expected digests over a separate trusted channel. The operator needs Linux and Python 3.11+ for the audit, without Git, a signing key or any service.

```sh
work=$(mktemp -d)
echo "$work"
uv run --offline --no-project python -I -B -S durable/study.py stage "$work/incoming"
```

On the receiving machine set `work` to the absolute parent of the received directory. Keep it in the same shell for the following commands. Choose a public alias of 1–40 ASCII letters, digits, underscores or hyphens. Compare these pins to the trusted reference, then disconnect. Stop if either check fails. Use the same checks on the reviewer’s own copy. Keep the directory read-only with no concurrent writers.

```sh
operator=YOUR_ALIAS
(
  set -eu
  cd "${work:?Set work to the parent directory}/incoming"
  sha256sum --check <<'PINS'
1dd57ac5b7351f1bd666ae356acd2136ca83110e6ba63633ac41c58a92590da2  durable/study.py
0590064e9be5333a98866b976300ae1a4bd4db6f1a00fa39841c66a0a22bac07  evidence/PQCR-202/PQCR-202-v1.zip
PINS
)
```

### 2. Audit offline

```sh
(
  set -eu
  cd "${work:?}/incoming"
  python3 -I -B -S durable/study.py run ../audit.json --operator "${operator:?}"
  sha256sum ../audit.json
)
```

The coordinator checks the exact directory inventory and the other eleven digests before loading transferred helpers. The frozen [package verifier](PORTABLE_EVIDENCE.md) checks the ZIP and restored tree, including the ledger witness, v1 import, all four historical records, six CBOM bindings and both profiles. The [terrain reader](../terrain/study.py) replays the two tables with recorded answers. `AUDIT_ONLY` is a valid return. Skip to step 5 for this option.

### 3. Prepare only if requesting live observations

This is the **connected** phase. On Linux x86-64 or ARM64 prepare a fresh CPython 3.12 environment using the architecture-specific wheel hashes. The [x86-64](../terrain/x86_64.txt) and [ARM64](../terrain/aarch64.txt) locks declare wheel inputs. The live observations record metadata and loaded module identities separately.

```sh
(
  set -eu
  cd "${work:?}/incoming"
  arch=$(uname -m)
  case "$arch" in x86_64|aarch64) ;; *) exit 2 ;; esac
  uv venv --python 3.12 ../providers
  uv pip sync --python ../providers/bin/python --only-binary :all: \
    --require-hashes "terrain/$arch.txt"
)
```

### 4. Execute offline

Disconnect. Choose one or more profiles by removing unwanted options. The example repeats the blocked control deliberately, then links a prepared retry. If preparation failed, keep the blocked record and stop before the retry. For a direct live comparison omit the blocked command and both parent options and reason. Never reuse an output name.

```sh
(
  set -eu
  cd "${work:?}/incoming"
  reader() { python3 -I -B -S durable/study.py "$@"; }
  set -- --operator "${operator:?}" --profile archive-v1 --profile archive-v2 --profile ML-KEM-768
  rc=0
  reader run ../blocked.json "$@" || rc=$?
  test "$rc" = 1
  parent=$(sha256sum ../blocked.json | cut -d' ' -f1)
  test -x ../providers/bin/python
  result=0
  reader run ../corrected.json "$@" --python ../providers/bin/python \
    --parent ../blocked.json --parent-sha256 "$parent" --reason SETUP || result=$?
  test "$result" -le 1
  sha256sum ../blocked.json ../corrected.json
  exit "$result"
)
```

### 5. Return and review

Review the JSON before sharing. Return the original files, their SHA-256 digests by a separate trusted channel, the revision, public alias, isolation and preparation notes, and an explanation of discrepancies. Exclude credentials, paths, hostnames, raw provider output and private material. If intake failed before a valid receipt could exist, keep the failed bytes locally and report the stage, expected and observed digests, exit status and a sanitised reason.

The reviewer starts from their **own verified handoff**, with the received records outside it. Use the separately obtained lowercase SHA-256 values for `audit_pin`, `blocked_pin` and `corrected_pin`. Run only the lines corresponding to the returned files.

```sh
(
  set -eu
  cd "${work:?}/incoming"
  reader() { python3 -I -B -S durable/study.py "$@"; }
  reader verify ../audit.json --sha256 "${audit_pin:?}"
  rc=0
  reader verify ../blocked.json --sha256 "${blocked_pin:?}" || rc=$?
  test "$rc" = 1
  reader verify ../corrected.json --sha256 "${corrected_pin:?}" \
    --parent ../blocked.json --parent-sha256 "$blocked_pin"
)
```

Exit 0 means audit-only success or a full match for the **requested** profiles. Exit 1 means a valid incomplete or different comparison. Exit 2 covers invalid evidence, inputs or publication failure. The [repository audit](../README.md#pqcr-206--the-durable-record) expects all three retained outcomes, including exit 1 for the blocked parent.

## Record rules and limits

- The `pqcr.replay.v2` receipt binds the original package, coordinator digest, environment, operator declaration, requested profiles, protocol comparison and ordered case digest. Its identity hashes the domain `PQCR/replay/v2` followed by NUL and canonical receipt bytes excluding the identity field. The independently supplied file pin covers the whole return.
- The `pqcr.durable-cbom.v1` bill binds the same run ID, profile identities, reference, lock digest, native comparisons and exact observations. The reader reconstructs each classification and first difference from validated outcomes. Reported environment facts remain declarations. Elapsed times and build provenance are outside this comparison.
- One `pqcr.correction.v2` edge may reference a fully verified original with a different run ID, identical actor, operator kind and profile selection. Reasons are `SETUP` or `RECHECK`. Further independent attempts can be new comparisons. Parentless corrections, cycles and chains of corrections are rejected.
- Each object uses the project’s `pqcr.jcs-subset.v1` encoding. Verification compares the complete canonical reconstruction to the returned bytes. Unknown fields, duplicate keys, noncanonical bytes and files over 65,536 bytes fail closed. Output uses exclusive publication outside the handoff. Retain each original file and pin separately.
- The [negative tests](../tests/test_durable.py) cover changed ZIP and helper bytes, symlinks, added files, wrong pins, altered and rehashed claims, substituted or missing parents, malformed records and sentinel controls. The fixed public inventory and bounded fields limit exposure. Pattern scans cannot identify every possible secret. Detached assurance is `NOT_PRESENT`. File equality cannot establish authorship, isolation, trusted time or long-term storage durability.

## Release scorecard

**v2.0.0 final qualification · 30 December 2026, Adelaide.** All ten [original criteria](archive/PQCR_V2_ROADMAP.md#release-scorecard) are satisfied for the recorded scope. The assessment covers the retained runs and controls. The [published release](https://github.com/QSOLKCB/PQCR/releases/tag/v2.0.0) includes the qualification records and [offline verification instructions](../README.md#verify-the-release-offline).

| Criterion | Evidence supporting acceptance |
| --- | --- |
| v1 regression | The [time capsule](../evidence/PQCR-200A/result.json) restored 129 files and passed the original 110 tests. The four historical results include the unsupported attempt and its correction. |
| Profile registry | [One import and one admission](PROFILE_REGISTRY.md) cover 20 and 32 cases. The [registry tests](../tests/test_profiles.py) reject 27 rehashed invalid declarations. |
| CBOM coverage | All retained v2 live runs carry or link to bills of materials. The [six bindings](CBOM.md#local-observations), [agility phases](AGILITY_MATRIX.md), [terrain returns](INDEPENDENT_ARM64.md#reviewed-return) and [durable returns](../durable/records.sha256) preserve missing capabilities, including the 16 unsupported profile cases. |
| Package integrity | [Two clean transfers](PORTABLE_EVIDENCE.md#local-observations-and-limits) reproduced 615,825 bytes. [3,200 synthetic cycles](LONG_HAUL.md) include 100 recoveries and 100 rejected mutations. Power loss remains untested. |
| Agility | [Baseline, update and rollback](AGILITY_MATRIX.md#observations) matched 228/228 cases. [Unavailable rollback](../evidence/PQCR-203-unavailable/matrix.json) kept 76 unresolved cases. |
| Platform diversity | [EmergentMonk’s ARM64 replay](INDEPENDENT_ARM64.md#reviewed-return) matched 76/76 against x86-64. The [blocked control](../evidence/PQCR-204-R2/hosted/blocked.json) kept 76 unresolved. All three native module digests changed across architectures. |
| Formal evidence | Ada and Python agreed on [1,500 cases](CHECKED_BOUNDARY_II.md#observations), including 1,031 rejections. The [independent proof](../evidence/PQCR-205-206/R1/proof.txt) repeated 77/77 checks. [Proof limits](CHECKED_BOUNDARY_II.md#proof-record) exclude providers, ZIP decoding and compiled equivalence. |
| Independent operation | The [x86-64 operator return](V2_WORKSTATION.md) includes the audit, blocked parent and verified correction. [ARM64 provenance](../evidence/PQCR-204-R2/hosted/provenance.json) and the [2,634-byte local report](../evidence/PQCR-204-R2/local/verification.json) support the separate operator decision. |
| Evidence hygiene | The [package](PORTABLE_EVIDENCE.md), [durable](../durable/study.py), [workstation](../scripts/workstation.py) and [R2 checks](INDEPENDENT_ARM64.md#audit-the-retained-return) enforce closed inventories. The reviewed returns had zero undeclared members and zero private-key or shared-secret sentinel findings. |
| Offline operation | [Transfer CI](../.github/workflows/durable.yml), [R2 collection](../.github/actions/arm64-replay/action.yml) and [review](../.github/workflows/terrain.yml) deny external networking during audit and replay. Preparation and upload are separate. Workstation disconnection is operator-declared. |

### Release decisions

- **Research complete.** Each planned study has evidence or a recorded limitation. The [unsupported R1a](INDEPENDENT_REPLAY.md), [failed detached signature](PORTABLE_EVIDENCE.md#local-observations-and-limits), blocked parents and unavailable rollback remain part of the record.
- **Portable evidence demonstrated.** The separate operator verified package closure, history, identities and both decision tables on the [predeclared target](../terrain/PLAN.md). Offline review reproduced the workstation report byte for byte.
- **Live portability demonstrated for these builds.** The prepared ARM64 run matched both archive profiles and ML-KEM-768. Functional agreement is distinct from binary identity and gives no assurance of general portability or deployment suitability.
