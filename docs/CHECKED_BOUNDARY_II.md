# PQCR-205 — THE CHECKED BOUNDARY II

[Roadmap](../ROADMAP.md) · [Portable package](PORTABLE_EVIDENCE.md) · [Earlier SPARK study](CHECKED_INTERFACES.md) · [Method](METHOD.md)

## Study

**PQCR-205-R1 · 29 December 2026 UTC · Codex · executed.** Can two readers agree on the first failing rule when a package contains overlapping faults? The prediction was exact three-way agreement between the declared outcome, Python and compiled Ada. A rejection at the wrong stage counts as a mismatch. An execution failure cannot satisfy a negative control.

The [v2 proposal](archive/PQCR_V2_ROADMAP.md#pqcr-105--the-checked-boundary-ii) sets a minimum of 800 cases, 20 negatives, coverage of every release member class and zero unproved checks for the scoped claim. The local policy is called `pqcr.boundary.v1`. No cryptographic standard, erratum or provider parameter changes here.

## Inputs and first outcome

The [Python projection](../boundary/policy.py) first runs the unchanged [PQCR-202 verifier](../scripts/package.py) on the [public ZIP](../evidence/PQCR-202/PQCR-202-v1.zip) with SHA-256 `0590064e9be5333a98866b976300ae1a4bd4db6f1a00fa39841c66a0a22bac07`. It sorts the 66 payload paths and the manifest together, checks the 16 fixture digests against the two profiles and resolves four replay identities to slots. The payload has 25 JSON files, 17 Python sources, 14 plain texts, eight binary files, one Markdown file and one ZIP. The original unsupported R1a and its correction R1b remain intact.

The [specification](../boundary/admission.ads) and [body](../boundary/admission.adb) take a schema, a count, a fixed array of member facts and four parent indices. Each used slot contains a byte name, size, role and owner. Only the first applicable row decides the outcome.

| Outcome | Condition |
| --- | --- |
| `UNKNOWN_SCHEMA` | Schema differs from `pqcr.package.v1`. |
| `MEMBER_COUNT` | Count outside 1–80, including the manifest. |
| `NAME_POLICY` | Name outside 1–128 bytes or a component violates the rules below. |
| `DUPLICATE_PATH` | Two complete paths agree after ASCII case folding. |
| `MEMBER_BYTES` | A member exceeds 262,144 bytes. |
| `TOTAL_BYTES` | All member sizes together exceed 1,048,576 bytes. |
| `PROFILE_LINK` | Either profile is absent or repeated, lacks a fixture, or a fixture owner fails to identify its matching profile by one-based slot. Every other owner must be zero. |
| `HISTORY` | Any of R1a, R1b, R2 and R3 occurs other than once. |
| `MISSING_PARENT` | Any parent is unresolved, even if another chain cycles. |
| `CORRECTION_CYCLE` | A chain fails to reach zero within four steps. |
| `MODEL_PASS` | All model checks passed. Full package verification is still required. |

Names use nonempty slash-separated components with ASCII letters, digits, hyphens, underscores and dots. A component cannot end in a dot. This excludes both dot segments. The stem before the first dot cannot be CON, PRN, AUX, NUL, COM1–COM9 or LPT1–LPT9 in any ASCII case. No Unicode normalisation or general filesystem equivalence is assumed.

The input types accommodate one over-limit value each for count (81), name length (129) and size (262,145). Owners range from 0 to 81. Parents 1–4 select R1a, R1b, R2 and R3 in that order. Zero ends a chain and 5 marks a missing identity. A fifth visited vertex would repeat one of four vertices. The model permits any rooted forest. The frozen package verifier separately checks the actual history, identities and reasons.

## Observations

**OBSERVED · executable comparison.** Revision `5127a77e90253fa5698f38dbf7f0573e4a8d7a38` contains the exact sources and [summary](../evidence/PQCR-205/summary.json) from the local run. Debian 13 x86-64, AMD EPYC 9V45, CPython 3.12.16, GNAT 14.2.0 and GPRbuild 22.0.0 produced 1,500 matches, zero mismatches and zero execution errors. All cases ran. A clean tree export repeated both output files byte for byte. No timings were collected.

The [generator](../boundary/corpus.py) supplies 1,500 distinct frames. One uses the original facts. Five edits per entry exercise traversal, oversize members, dangling owners, zero lengths and case aliases. Additional controls cover every possible single byte between two letters, every length from 0 to 129, counts 0–81, exact size boundaries, missing and repeated roles, schema changes and combined faults. The 625 in-range parent assignments cover 125 rooted forests and 500 cycles. The expected labels use reachability from roots, Python calls the package verifier’s visited-set walk, and Ada follows four links.

The [case log](../evidence/PQCR-205/cases.tsv) records the ID, SHA-256 of each input frame and three outcomes. Its digest is `5b82f5174fadd1e0e1dfcda3d9eddeeac636b1e93e4b87bd6685d8985794648f`. The [batch adapter](../boundary/decide.adb) reads generated frames only. ASCII lines carry the schema, count and four parent digits followed by one line per member with size, owner, numeric role and hex name. Roles follow the enumeration in the specification, starting at zero. Each output is one stage and LF. A timeout, nonzero exit, stderr or malformed response invalidates the batch. The [runner](../boundary/parity.py) preserves every row and the first failure. Exit 0 means agreement, 1 means differences or execution errors and 2 means an input, audit or output error. The offline audit reconstructs the required all-match transcript using Python and compares exact stored bytes. Only a fresh run executes Ada.

## Proof record

**PROVEN within the supplied model.** The [offline hosted run](https://github.com/QSOLKCB/PQCR/actions/runs/52584217428/job/162708762058) at `ac2361bb5db8233cb89d1df7dfdadc463d7a2bf5` analysed the Admission package and all 14 subprograms on Ubuntu 24.04 x86-64. The [transcript](../evidence/PQCR-205/gnatprove.txt) includes the tool versions, source hashes and full report. It omits CI timestamps, replaces runner directories with relative paths and trims trailing whitespace. The CPU model was unavailable.

GNATprove discharged **77 checks**. Flow covered five data dependencies, one initialisation and 14 termination checks. Provers discharged 37 runtime checks, 14 assertions and six functional contract checks. Zero were justified or unproved. The postconditions specify outcome order against the named predicates, graph results and arithmetic bounds on totals and occurrences. These bounds alone do not prove the mathematical sum or multiplicity. Differential tests exercise those computations and the path predicates.

The proof assumes accurate member roles, links, sizes and bytes. It excludes their extraction, I/O, symlink races, ZIP and JSON decoding, the batch adapter, hashing, authentication, provider behaviour and equivalence of the compiled binary. Synthetic edits change facts in memory. A model pass on an edited input gives no authority to restore that package.

**Earlier attempts.** The local full proof initially stopped because the sandbox denied the Why3 Unix socket. Local flow analysis passed separately. A [second hosted run](https://github.com/QSOLKCB/PQCR/actions/runs/52584818557/job/162710836938) on the differential revision reproduced both files byte for byte and discharged all 77 checks with networking disabled.

**REPRODUCED · independent workstation.** On 30 December 2026 in Adelaide, EmergentMonk [repeated the proof](V2_WORKSTATION.md) on Ubuntu 26.04.1 LTS x86-64. The [report](../evidence/PQCR-205-206/R1/gnatprove.out) records 20 flow and 57 prover checks with zero justified or unproved. The case log and summary matched byte for byte. The solver shares changed while the obligation messages agreed.

## Operator replay

Start from a clean trusted checkout. For the retained audit alone, use the [README command](../README.md#pqcr-205--the-checked-boundary-ii). For a fresh replay, prepare Python 3.11+ and the [hash-pinned Linux x86-64 tools](../checked/prepare.sh) once while connected. See the [tool provenance](CHECKED_INTERFACES.md#reproduction-environment). The GNATprove 14.1.0-1 build identifies itself as `0.0w`.

```sh
work=$(mktemp -d)
bash checked/prepare.sh "$work/tools"
```

Disconnect and keep the same shell in the checkout root. The [project](../boundary/boundary.gpr) enables Ada 2022, assertions and overflow checks. The [proof command](../boundary/prove.sh) selects only Admission at level 1 and fails on warnings or undischarged checks.

```bash
(
  set -euo pipefail
  export PATH="$work/tools/gnat/bin:$work/tools/gprbuild/bin:$work/tools/gnatprove/bin:$PATH"
  export LIBRARY_PATH="$work/tools/gnat/lib64"
  git rev-parse HEAD
  gprbuild -p -P boundary/boundary.gpr
  replay=0
  uv run --offline --no-project python -I -B -S boundary/parity.py run "$work/run" || replay=$?
  cases=0
  summary=0
  cmp evidence/PQCR-205/cases.tsv "$work/run/cases.tsv" || cases=$?
  cmp evidence/PQCR-205/summary.json "$work/run/summary.json" || summary=$?
  proof=0
  bash boundary/prove.sh 2>&1 | tee "$work/proof.txt" || proof=$?
  echo "replay=$replay cases=$cases summary=$summary proof=$proof"
  test "$replay$cases$summary$proof" = 0000
)
```

Return a public operator label, UTC date, full revision, OS, CPU, tool versions, both comparison results, exit codes and proof transcript. Preserve a failed attempt with its stage and sanitised diagnostic. Solver percentages may vary. Compare the source hashes, analysed units and discharged, justified and unproved counts. Review paths before sharing. The [workflow](../.github/workflows/boundary.yml) repeats these steps in isolated network namespaces.
