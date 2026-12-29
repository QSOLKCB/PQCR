# ![PQCR — Post-Quantum Cryptography Research](docs/assets/pqcr.svg)

[![Release v2.0.0](docs/assets/badges/release.svg)](https://github.com/QSOLKCB/PQCR/releases/tag/v2.0.0)
[![v2.0.0 release criteria satisfied, 10 of 10](docs/assets/badges/missions.svg)](docs/DURABLE_RECORD.md#release-scorecard)
[![v2.0.0 regression tests passed, 209 of 209](docs/assets/badges/tests.svg)](#run-the-foundation-checks)
[![ARM64 live cases matched, 76 of 76](docs/assets/badges/arm64.svg)](docs/INDEPENDENT_ARM64.md#reviewed-return)
[![SPARK admission checks discharged, 77 of 77](docs/assets/badges/spark.svg)](docs/CHECKED_BOUNDARY_II.md#proof-record)
[![Mozilla Public License 2.0](docs/assets/badges/licence.svg)](LICENSE)

## v2.0.0 — THE PORTABLE CRYPTO-AGILITY RECORD

**Released 30 December 2026 in Adelaide.** PQCR is an offline-first research project from QSOL-IMC. Can another operator reproduce the same cryptographic decisions on a different processor?

[EmergentMonk’s Ubuntu ARM64 replay](docs/INDEPENDENT_ARM64.md#reviewed-return) matched **76/76 live cases** against the Linux x86-64 reference. All three native module hashes changed. Without providers, the control still verified the package and reconstructed both archive tables, leaving all 76 live cases unresolved. These results apply to the tested builds and inputs.

[Release notes](https://github.com/QSOLKCB/PQCR/releases/tag/v2.0.0) · [Scorecard](docs/DURABLE_RECORD.md#release-scorecard) · [Roadmap](ROADMAP.md) · [Research method](docs/METHOD.md) · [Cite v2.0.0](#cite-v200) · [v1.0.0 archive DOI](#cite-v100)

### Verify the release offline

For a first audit, download the [evidence package](https://github.com/QSOLKCB/PQCR/releases/download/v2.0.0/PQCR-202-v1.zip) and [standalone verifier](https://github.com/QSOLKCB/PQCR/releases/download/v2.0.0/PQCR-202-verify.py) into one directory. The `v1` in the ZIP name identifies the package format. From that directory on Linux, use Python 3.11+ and GNU coreutils with a trusted copy of these SHA-256 pins.

```sh
echo 'f09c280328484fa46d002a25a50ce6457da92da5ad5606fdcb5ad850af48128b  PQCR-202-verify.py' | sha256sum -c - &&
  python3 -I -B -S PQCR-202-verify.py verify PQCR-202-v1.zip \
    --sha256 0590064e9be5333a98866b976300ae1a4bd4db6f1a00fa39841c66a0a22bac07
```

Expect `PACKAGE_VERIFIED`, 66 payload members, six run records and four historical attempts. This audits recorded evidence without running providers. Detached signature assurance is optional and reads `NOT_PRESENT` here.

| Other release files | Use |
| --- | --- |
| [Operator kit](https://github.com/QSOLKCB/PQCR/releases/download/v2.0.0/PQCR-v2.0.0-Operator-Kit.zip) | [Repeat the transfer](docs/DURABLE_RECORD.md#operator-handoff) and optionally prepare providers for live comparison. |
| [Qualification records](https://github.com/QSOLKCB/PQCR/releases/download/v2.0.0/PQCR-v2.0.0-Qualification.zip) | Inspect the retained outcomes, controls and proof reports behind the scorecard. |
| [Source archive](https://github.com/QSOLKCB/PQCR/releases/download/v2.0.0/PQCR-v2.0.0-Source.zip) | Run the studies below from the extracted root of the [tagged source](https://github.com/QSOLKCB/PQCR/tree/v2.0.0). |
| [SHA-256 checksums](https://github.com/QSOLKCB/PQCR/releases/download/v2.0.0/PQCR-v2.0.0-SHA256SUMS.txt) | With all six files together, run `sha256sum -c PQCR-v2.0.0-SHA256SUMS.txt` to check the five payloads. |

## Studies in v2.0.0

### PQCR-200A — THE TIME CAPSULE

Can a future reader still recover v1 after the working code changes? From the v2 source root, run this offline with Python 3.11+ and the standard library.

```sh
uv run --offline --no-project python -I -B -S capsule/verify.py
```

The verifier restores all 129 tagged files in a temporary directory and runs the original 110 tests. The frozen reader audits four saved records. Success requires R1a to remain unsupported, R1b to correct it and R1b, R2 and R3 each to match all 20 rows and the 15,327-byte report. This historical check needs no Git history or provider wheels. For fresh provider observations, use the [portable kit](#replay-from-the-portable-kit).

[Inspect the result](evidence/PQCR-200A/result.json) · [Check an independent source ZIP](docs/TIME_CAPSULE.md) · [Original v2 proposal](docs/archive/PQCR_V2_ROADMAP.md)

### PQCR-200 — THE PROFILE REGISTRY

The [registry](docs/PROFILE_REGISTRY.md) imports the original 20-case archive by reference. A second profile uses new signed fixtures at the 4,096-byte payload limit. Both prepared adapters matched [all 32 v2 cases](evidence/PQCR-200/admission.json), including the 4,097-byte rejection. A [partial installation](evidence/PQCR-200/partial.json) returned 16 matches, 16 unsupported rows and exit 1.

Check both declarations, external pins, fixture bytes and retained admission evidence offline with the standard library.

```sh
uv run --offline --no-project python -I -B -S scripts/profiles.py check
```

For a fresh capability check, [prepare the providers](#prepare-the-python-providers) once and select a profile explicitly.

```sh
.venv/bin/python -I -B scripts/profiles.py probe archive-v1
.venv/bin/python -I -B scripts/profiles.py probe archive-v2
```

[Inspect the import](profiles/archive-v1.json) · [Inspect the new profile](profiles/archive-v2.json) · [Read the controls and limitations](docs/PROFILE_REGISTRY.md#fixtures-and-controls)

### PQCR-201 — THE CRYPTOGRAPHIC BILL OF MATERIALS

Each profile probe now returns a [run record](docs/CBOM.md#record-format-and-trust-boundary) with its original result under `observation`, a cryptographic bill of materials (CBOM) and a receipt binding both by SHA-256. The CBOM separates the locked dependencies from the builds the adapters observed. Missing facts stay visible.

Audit all six records and the shared OpenSSL control offline with Python 3.11+ and the standard library.

```sh
uv run --offline --no-project python -I -B -S scripts/cbom.py check
```

The [full v2 run](evidence/PQCR-201/live-v2.json) matched 32/32 cases. The [partial run](evidence/PQCR-201/live-partial.json) preserved 16 unsupported rows and returned exit 1. The [synthetic control](evidence/PQCR-201/shared-openssl.json) distinguishes two front ends sharing identical native bytes from two builds of the same family.

[Record and verify a new run](docs/CBOM.md#record-and-verify-a-new-run) · [Provider relationships](docs/CBOM.md#provider-relationships) · [Evidence digests](evidence/PQCR-201/SHA256SUMS)

### PQCR-202 — THE PORTABLE EVIDENCE PACKAGE

The [portable ZIP](evidence/PQCR-202/PQCR-202-v1.zip) carries the public inputs and readers needed to check both profiles, six CBOM records, the original ledger receipt and four historical attempts. Two clean transfers verified and a restored copy rebuilt the same 615,825 bytes.

Verify the package offline from this checkout with Python 3.11+ and the standard library.

```sh
uv run --offline --no-project python -I -B -S scripts/package.py verify \
  evidence/PQCR-202/PQCR-202-v1.zip \
  --sha256 0590064e9be5333a98866b976300ae1a4bd4db6f1a00fa39841c66a0a22bac07
```

Expect `PACKAGE_VERIFIED` and 66 public members. Detached assurance reads `NOT_PRESENT` unless requested separately. A recipient needs an independently trusted [verifier](scripts/package.py) and digest.

[Transfer and restore](docs/PORTABLE_EVIDENCE.md#verify-a-transfer) · [Optional signature check](docs/PORTABLE_EVIDENCE.md#optional-detached-verification) · [Checksums](evidence/PQCR-202/SHA256SUMS)

### PQCR-202A — THE LONG HAUL

**3,200 of 3,200 synthetic cycles qualified.** The package kept its identity across 1,000 builds and 1,000 local transfers and restores. Diagnostics agreed in 1,000 comparisons. All 100 interrupted copies were rejected, all 100 fresh retries restored the original bytes and all 100 historical mutations failed at the expected check.

Audit the [3,300 attempt records](evidence/PQCR-202A/cycles.jsonl) offline. Each interruption and its retry share one cycle number.

```sh
uv run --offline --no-project python -I -B -S scripts/long_haul.py check
```

[Repeat the full run on Linux](docs/LONG_HAUL.md#repeat-the-qualification) · [Qualification summary](evidence/PQCR-202A/summary.json) · [Tests](tests/test_long_haul.py)

The run used local files and disposable workers. Power loss remains untested. [PQCR-204-R2](docs/INDEPENDENT_ARM64.md#reviewed-return) covers the separate ARM64 transfer.

### PQCR-203 — THE AGILITY MATRIX

**228/228 functional observations matched.** The [baseline](evidence/PQCR-203/baseline.json) used cryptography 48.0.0 with OpenSSL 4.0.0. The [update](evidence/PQCR-203/update.json) moved to the v1 archive environment, cryptography 50.0.0 with OpenSSL 4.0.1. [Rollback](evidence/PQCR-203/rollback.json) restored the baseline identities and outcomes. PQCrypto stayed at 0.3.4.

Each phase checked 20 historical and 32 admitted ML-DSA-65 archive cases plus 24 fresh ML-KEM-768 cases. The [separate missing-rollback run](evidence/PQCR-203-unavailable/matrix.json) preserved 152 matches and 76 unresolved rows.

Audit the complete matrix offline without installing either provider environment.

```sh
uv run --offline --no-project python -I -B -S agility/study.py check
```

[Prepare and repeat the live study](docs/AGILITY_MATRIX.md#repeat-the-study) · [CBOM changes](evidence/PQCR-203/matrix.json) · [Scope and timing controls](docs/AGILITY_MATRIX.md#what-the-results-cover)

### PQCR-204 — THE SECOND TERRAIN

**Ubuntu 24.04 ARM64 matched all 76 live cases from the x86-64 reference.** The [hosted return](evidence/PQCR-204/arm64.json) verified the 66-member package, reproduced both canonical archive tables without providers and then matched 52 live ML-DSA-65 cases and 24 fresh ML-KEM-768 cases. All three native modules had different SHA-256 digests on ARM64.

Audit the ARM64 return, the [x86-64 control](evidence/PQCR-204/control.json) and the [unprepared run](evidence/PQCR-204/blocked.json) offline. The last record deliberately retains 76 unresolved live cases.

```sh
uv run --offline --no-project python -I -B -S terrain/study.py check
```

The first ARM64 run used project automation. [Study and limits](docs/SECOND_TERRAIN.md) · [Run a separate replay](docs/SECOND_TERRAIN.md#operator-handoff) · [Record digests](terrain/records.sha256)

### PQCR-204-R2 — THE INDEPENDENT ARM64 REPLAY

**Independent replay accepted.** EmergentMonk [dispatched the Ubuntu 24.04 ARM64 run](https://github.com/QSOLKCB/PQCR/actions/runs/52599410256/attempts/1). The [control](evidence/PQCR-204-R2/hosted/blocked.json) verified both archive tables and preserved 76 unresolved live cases. The [prepared run](evidence/PQCR-204-R2/hosted/return.json) matched **76/76**. The offline reader reproduced the [Ubuntu x86-64 verification report](evidence/PQCR-204-R2/local/verification.json) byte for byte.

Check both returns and the workstation report offline with Python 3.11+ and no provider installation.

```sh
uv run --offline --no-project python -I -B -S terrain/r2.py check
```

The receipts retain `independence=UNVERIFIED`. The [operator review](docs/INDEPENDENT_ARM64.md#reviewed-return) documents the separate decision and its limits. [Run another comparison](docs/INDEPENDENT_ARM64.md#dispatch-from-main).

### PQCR-205 — THE CHECKED BOUNDARY II

**Ada and Python agreed on the first outcome in all 1,500 admission cases.** The [case log](evidence/PQCR-205/cases.tsv) records 469 passes and 1,031 rejections. It covers every entry in the portable package and all 625 ways to link four correction records to each other or to no parent.

Audit the [retained results](evidence/PQCR-205/summary.json) offline with Python alone. This regenerates the cases, checks each decision and verifies the saved proof transcript against the policy sources.

```sh
uv run --offline --no-project python -I -B -S boundary/parity.py check
```

GNATprove [discharged 77/77 checks](evidence/PQCR-205/gnatprove.txt) for the bounded policy over supplied facts. ZIP parsing, hashing, provider behaviour and compiled equivalence remain outside the proof. [Read the scope](docs/CHECKED_BOUNDARY_II.md) or [rebuild and repeat the proof](docs/CHECKED_BOUNDARY_II.md#operator-replay). EmergentMonk [repeated the proof and reproduced both parity files](docs/V2_WORKSTATION.md) on Ubuntu x86-64.

### PQCR-206 — THE DURABLE RECORD

A separate operator can now [receive a 12-file handoff](docs/DURABLE_RECORD.md#operator-handoff), audit the original ZIP without providers and return a comparison for any selection of the two archives and ML-KEM-768. Each retry gets a new file. A correction requires the original record and its digest.

The [audit-only return](evidence/PQCR-206/audit.json) verified six CBOM bindings and four historical records. The [unprepared attempt](evidence/PQCR-206/blocked.json) kept all 76 live cases unresolved. After preparation, the [linked correction](evidence/PQCR-206/corrected.json) matched **76/76**. The original package stayed byte-identical.

Verify all three retained returns offline with Python 3.11+ and the standard library.

```sh
uv run --offline --no-project python -I -B -S durable/study.py check
```

The audit expects the blocked result and makes no live provider calls. [Ubuntu x86-64 and ARM64 automation](https://github.com/QSOLKCB/PQCR/actions/runs/52589424216) repeated the transfer. The [v2 review](docs/DURABLE_RECORD.md#release-scorecard) links the independent returns for both platforms.

### Independent v2 workstation qualification

**EmergentMonk reproduced 1,500/1,500 admission decisions, discharged 77/77 SPARK checks and matched 76/76 live cases** on an Ubuntu 26.04.1 LTS Ryzen 9 5950X workstation. The [independent return](docs/V2_WORKSTATION.md) preserves the audit, the deliberately blocked comparison and the verified correction. This x86-64 run satisfies the independent PQCR-205 and PQCR-206 repetitions.

Audit the ten returned files offline without a compiler or providers.

```sh
uv run --offline --no-project python -I -B -S scripts/workstation.py check
```

## v1.0.0 — THE REPRODUCIBLE ARCHIVE

[![v1.0.0 archive DOI 10.6084/m9.figshare.35508883.v1](docs/assets/badges/doi.svg)](https://doi.org/10.6084/m9.figshare.35508883.v1)

**Released 29 December 2026.** The original six studies cover signed archives, shared secrets, verification costs, provider migration, Ada/SPARK interface checks and independent replay. The Figshare DOI identifies this four-file v1.0.0 deposit only.

[Release notes](https://github.com/QSOLKCB/PQCR/releases/tag/v1.0.0) · [Cite v1.0.0](#cite-v100) · [Tagged source](https://github.com/QSOLKCB/PQCR/tree/v1.0.0) · [Replay the archive](#replay-from-the-portable-kit)

### PQCR-006-R3 — Independent workstation replay

**A separate operator matched all 20 decisions and first failures and reproduced the 15,327-byte report exactly.** On 29 December 2026, `EmergentMonk` ran the [portable kit](evidence/PQCR-006/PQCR-006-v1.zip) on Ubuntu 26.04.1 LTS with a Ryzen 9 5950X. Both verifiers accepted each of the two original bundles. All 16 altered cases failed at the expected check.

| Replay | Environment | Decisions | Report |
| --- | --- | ---: | --- |
| [R1b · Local](docs/INDEPENDENT_REPLAY.md#observations) | Debian 13 · Python 3.12.16 | 20/20 | Byte-identical |
| [R2 · CI](evidence/PQCR-006/records/6539040e38eb54e211166d99e37854ccfcb2c60cddf1fab6948f62457e81c798.json) | Ubuntu 24.04.5 · Python 3.12.3 | 20/20 | Byte-identical |
| [R3 · Workstation](evidence/PQCR-006/records/08d56c4604b7aaba590c3d24ae4c71e9bf1fbc07b97f3f1aa51e53772009f827.json) | Ubuntu 26.04.1 · Python 3.12.13 | 20/20 | Byte-identical |

The three runs shared the same public inputs and provider binaries. The [study record](docs/WORKSTATION_REPLAY.md) explains the scope of the comparison and preserves the submitted evidence. [Audit R3 without installing providers](docs/WORKSTATION_REPLAY.md#audit-r3-without-providers) or run your own comparison below.

## Replay from the portable kit

To replay the original signed archive, start with a fresh checkout of [`v1.0.0`](https://github.com/QSOLKCB/PQCR/commit/928b342dd92f85ae0bf5ec8bb87eba655268e72a). If you already have that revision, start at the repository root.

```sh
git clone --branch v1.0.0 --depth 1 https://github.com/QSOLKCB/PQCR.git PQCR-v1.0.0
cd PQCR-v1.0.0
```

The [v1 ZIP](evidence/PQCR-006/PQCR-006-v1.zip) contains public inputs, code, provider requirements and instructions. From a trusted checkout with Python 3.11+ and GNU coreutils, inspect the kit and audit the local correction chain offline. This first step needs no provider wheels.

```sh
work=$(mktemp -d)
printf 'Replay directory %s\n' "$work"
zip=evidence/PQCR-006/PQCR-006-v1.zip
pin=2b65fa4d12b84fcb4b947c3e2f18bf6af87c81f18622cf23f865d936b4402f18
echo "2e94197fb85326355ff0907134cc62ac0ba4165976ff3f83c923cb4518f0ab47  $zip" | sha256sum -c - &&
  python3 -I -B -m zipfile -e "$zip" "$work/kit" &&
  python3 -I -B "$work/kit/run.py" --sha256 "$pin" check &&
  python3 -I -B "$work/kit/run.py" --sha256 "$pin" audit evidence/PQCR-006/records \
  a3db1b7d47a04bf0276f1086a5d664fde88d6b5dbd59a6aebde7572406401fff
```

Expect `MATCH` and a chain length of two. Audit recomputes the comparison from recorded provider answers. For a **live replay**, use the same shell and prepare the four locked wheels once with network access and curl.

```sh
python3 -I -B "$work/kit/wheels.py" "$work/wheels"
```

If changing machines, transfer the original ZIP and `wheels` and extract the verified ZIP again. On the receiving machine, set `work` to their parent directory and set `pin` from the trusted value above. Verify the [transfer before executing any code](docs/INDEPENDENT_REPLAY.md#trust-and-transfer). Disconnect and run with Linux x86-64, glibc 2.34+, CPython 3.12 and uv installed. Replace `local-replay` with a public operator alias when contributing evidence.

```sh
(
  set -eu
  cd "$work"
  uv venv --offline --no-cache --no-python-downloads --python 3.12 env
  uv pip install --offline --no-cache --no-index --find-links wheels \
    --only-binary :all: --require-hashes --python env/bin/python -r kit/requirements.txt
  env/bin/python -I -B kit/run.py --sha256 "$pin" run records --operator local-replay
)
```

Keep the printed record digest and the new `records` directory even when a run fails. [Read the operator instructions](replay/OPERATOR.md) for auditing, correcting or submitting a comparison.

## Studies in v1.0.0

**[PQCR-006 — INDEPENDENT REPLAY](docs/INDEPENDENT_REPLAY.md)** packages the public signed archive with its standalone witness and a [versioned inventory](evidence/PQCR-006/release.json). The [correction record](evidence/PQCR-006/records/a3db1b7d47a04bf0276f1086a5d664fde88d6b5dbd59a6aebde7572406401fff.json) links the successful local replay to its earlier unsupported attempt.

**[PQCR-005 — CHECKED INTERFACES](docs/CHECKED_INTERFACES.md)** models the signed archive’s file policy, decision order and 77-byte manifest grammar in Ada/SPARK. GNATprove discharged **28/28 checks** in the policy package. The executable passed 34 policy tests and matched the Python reader on **601/601 manifest cases**. The proof covers the parser and its supplied inputs. Signature verification and payload hashing remain separate.

**[PQCR-004 — PROVIDER MIGRATION](docs/PROVIDER_MIGRATION.md)** recovered the expected decisions and first failures for **10/10 historical cases** with system OpenSSL 3.5.10. The two original providers matched all 20 cases before the switch and all 20 after it. On rollback the original reader reproduced the entire 15,327-byte archive report.

**[PQCR-003 — THE COST OF VERIFICATION](docs/VERIFICATION_COST.md)** compared ML-DSA-65 with SLH-DSA-SHA2-192s on one Linux host. All 28 functional controls matched before timing. On the 8 MiB workload, median signature checks took 0.127 ms and 0.380 ms respectively. Including key checks, key import and payload hashing brought those medians to 4.091 ms and 4.425 ms.

**[PQCR-002 — SHARED SECRETS](docs/SHARED_SECRETS.md)** recorded agreement in **both ML-KEM-768 cross-provider directions** and both local controls. All 24 cases matched their expected outcomes. Twelve compared secrets in memory and twelve checked how PQCR handles malformed inputs. The [public report](evidence/PQCR-002/report.json) contains decisions, provider requirements and fingerprints of public inputs.

**[PQCR-001B — THE INDEPENDENT WITNESS](docs/INDEPENDENT_WITNESS.md)** rebuilt the signed archive report without the original PQCR software. The second reader matched **20/20 decisions** and **all 15,327 report bytes**. It accepted all four originals and rejected each of the sixteen mutations at the expected stage. Both readers use the same two pinned cryptographic libraries.

**[PQCR-001A — THE SIGNED ARCHIVE](docs/SIGNED_ARCHIVE.md)** tested ML-DSA-65 signatures across OpenSSL and PQClean. Both providers verified the same 77-byte manifest. The [original report](evidence/PQCR-001A/archive/report.json) records the first failing check for each mutation.

## Check the manifest reader

With GNAT, GPRbuild and Python 3.11+ already installed on Linux, run these offline from the repository root. No Python wheels or cryptographic provider are needed.

```sh
(
  set -eu
  gprbuild -p -P checked/checked.gpr
  checked/obj/test_policy
  python3 -I -B checked/parity.py
  checked/obj/read_manifest < studies/PQCR-001/public/manifest.txt
)
```

Expect 34 policy matches, 601 manifest comparisons and `DIGEST_READY` followed by the 64 original hex digits. This stdin demo supplies a synthetic positive signature verdict. A readable digest alone cannot establish authenticity.

### Repeat the SPARK proof

For the same Linux x86-64 tools as CI, run this **once with network access**. You need Bash, curl, tar, sha256sum, a native Linux build environment and a new destination directory. Keep the directory for offline use.

```sh
bash checked/prepare.sh "$HOME/pqcr-005-tools"
```

Then run offline. The proof needs local Unix sockets. Use the same environment variables for the runtime commands above to repeat them with the pinned compiler.

```sh
tools="$HOME/pqcr-005-tools"
export PATH="$tools/gnat/bin:$tools/gprbuild/bin:$tools/gnatprove/bin:$PATH"
export LIBRARY_PATH="$tools/gnat/lib64"
bash checked/prove.sh
```

[Inspect the proof report](evidence/PQCR-005/gnatprove.txt) · [Review the assumptions and open questions](docs/CHECKED_INTERFACES.md#proof-record)

## Measure verification cost

**No Python wheels are needed for PQCR-003.** From the repository root, use Python 3.11+ to audit the [saved report](evidence/PQCR-003/report.json) against all six raw sample files. This step only checks the recorded evidence.

```sh
python3 -I -B cost/bench.py verify evidence/PQCR-003 \
  --sha256 27e191cf4d6fc110bf4f5a83f3d083823ae3464918e29b286ba30a1c5db8998c
```

For a fresh measurement, use Linux with the system OpenSSL 3.5 default provider and both signature families available. The first command checks the public signatures and negative controls. The second repeats those checks before timing. It creates a new directory for each run.

```sh
(
  set -eu
  /usr/bin/python3 -I -B cost/bench.py check
  work=$(mktemp -d)
  printf 'Measurement directory: %s/run\n' "$work"
  /usr/bin/python3 -I -B cost/bench.py run "$work/run"
)
```

Each worker runs 10 warm-ups and collects 201 samples per scope. [Inspect the raw timings, median, p95, p99 and peak RSS](docs/VERIFICATION_COST.md#observed-results). Expect timings to vary by machine and run.

## Prepare the Python providers

PQCR-001A, the archive mode of PQCR-001B, live PQCR-002 exchanges, the original verifiers in PQCR-004 and live PQCR-200 probes use the same locked wheels. On a **first checkout** with an empty cache, run this once with package access on Linux x86-64.

```sh
uv sync --locked --no-build --extra archive --python 3.12
```

Use `--offline` on later syncs only when those wheels are cached. If uv reports a missing wheel such as `pqcrypto==0.3.4`, stop and repeat the connected setup above. A passing standard-library test suite checks the harness. The live provider commands below must also succeed to establish interoperability. Preserve any earlier unsupported report and use a fresh output directory.

## Replay provider migration

Check the [retained migration report](evidence/PQCR-004/report.json) against the [versioned corpus](migration/corpus.json) with Python 3.11+ and the standard library. This audits recorded observations without loading any provider.

```sh
python3 -I -B migration/study.py verify evidence/PQCR-004 \
  --sha256 d5f98360a0cd8392824a2af6fea5ceb53c1c2bda993cce0d9e70ae511812327c
```

For a live run, [prepare the original wheels](#prepare-the-python-providers) first. The replacement uses the Linux system OpenSSL 3.5.x default provider. Run from the repository root with a new output directory.

```sh
(
  set -eu
  work=$(mktemp -d)
  printf 'Migration directory: %s/run\n' "$work"
  .venv/bin/python -I -B migration/study.py run "$work/run"
)
```

Expect 50 matches and `RESTORED` on the supported setup. The runner switches readers in fresh processes without changing installed packages. A failed replacement still triggers rollback and exits nonzero. [Interpret the outcomes and check a public copy](docs/PROVIDER_MIGRATION.md#reading-the-report).

## Run the shared secret study

To check the retained report from a trusted checkout, use Python 3.11+ and the standard library. This checks the published digest, roles, observations and counts. The record contains no private keys or shared values.

```sh
uv run --offline --no-project python -I -B kem/study.py verify evidence/PQCR-002 \
  --sha256 5db7c6292a4c72ff971f4b0e495c14441bae6c4a2071fd1af3fdd99e7c06871d
```

To repeat the exchanges, use the [same one-time wheel setup](#prepare-the-python-providers) as the signature study. Then run offline from the repository root on Linux x86-64.

```sh
work=$(mktemp -d)
printf 'Study directory: %s/new\n' "$work"
.venv/bin/python -I -B kem/study.py run "$work/new"
```

Expect four original `AGREED` verdicts, 24 matches and two separate fault probes. In `AB`, A generates the keys and decapsulates while B encapsulates. New keys change the public fingerprints and report digest. [Read the case definitions and limits](docs/SHARED_SECRETS.md#what-the-cases-test).

## Verify the signed archive

[Read the study record](docs/SIGNED_ARCHIVE.md) · [Inspect the public report](evidence/PQCR-001A/archive/report.json) · [Review the key fingerprints](evidence/PQCR-001A/pins.json)

After [preparing the Python providers](#prepare-the-python-providers), replay the public bundles offline. Keep the pins separate from any untrusted archive.

```sh
.venv/bin/python -I -B scripts/pqcr.py archive replay evidence/PQCR-001A/archive \
  --pins evidence/PQCR-001A/pins.json
```

Expect four matching NIST vector checks, 20 matching archive rows and report SHA-256 `373ab35bded145d9c913b038bf2003887d2350e6d27e6d74492a848a26d9b153`. [Repeat with fresh disposable keys](docs/SIGNED_ARCHIVE.md#repeat-with-new-keys) to create another study. The results apply to these providers, versions and inputs. The archive contains only public evidence.

## Run the independent witness

After the same one-time setup, run the [standalone reader](witness/verify.py) from the repository root. It takes its expectations from the protocol and reads the stored report only after it finishes the checks.

```sh
.venv/bin/python -I -B witness/verify.py archive evidence/PQCR-001A/archive \
  --pins evidence/PQCR-001A/pins.json
uv run --offline --no-project python -I -B witness/verify.py ledger tests/fixtures/ledger
```

The first command should reproduce the [archive comparison](evidence/PQCR-001B/archive.json), including 12 signature checks. The second uses only the standard library to rebuild a separate [6,702-byte synthetic receipt](tests/fixtures/ledger/golden.json). Both commands exit 1 on disagreement. [Compare the exact bytes or run from a clean directory](docs/INDEPENDENT_WITNESS.md#replay-without-the-producer).

## Replay a synthetic receipt

Run from the repository root with Python 3.11+ and uv installed. The commands use only the Python standard library. Keep the printed identity with the directory if you want to replay the record later.

```sh
store=$(mktemp -d)
identity=$(uv run --offline --no-project python -I -B scripts/pqcr.py ledger add "$store" tests/fixtures/ledger/attempt.json)
printf 'Ledger directory: %s\n' "$store"
uv run --offline --no-project python -I -B scripts/pqcr.py ledger verify "$store" "$identity"
cmp "$store/$identity.json" tests/fixtures/ledger/golden.json
```

The example deliberately includes unsuccessful cases. A valid receipt preserves them all.

| Planned | Matched | Mismatched | Execution error | Unsupported | Unexecuted |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 20 | 15 | 2 | 1 | 1 | 1 |

One changed payload was rejected at the signature check instead of the file digest check. That is a mismatch even though rejection was expected. [Try recording a correction](docs/LEDGER.md#try-a-correction) and verify both versions, or read the [receipt format](docs/LEDGER.md#canonical-bytes-and-identity).

## Run the foundation checks

These checks run the current checkout. The [Time Capsule](docs/TIME_CAPSULE.md) runs the 110 tests shipped with v1.0.0 separately. These commands use Python 3.11+ and the standard library. Without uv, start each command at `python` using your installed interpreter.

```sh
uv run --offline --no-project python -I -B scripts/pqcr.py check
uv run --offline --no-project python -I -B scripts/pqcr.py matrix
uv run --offline --no-project python -I -B -m unittest discover -s tests -v
```

The first command verifies the [preserved plan](docs/archive/PQCR_ADVANCED_PLAN.md), the [donor register](docs/donors.json) and the two exact sample files. To compare any of the 15 pinned files against local donor sources, see [THE EXCAVATION](docs/EXCAVATION.md#verify-a-local-donor).

The second command prints **expectations** for A → A, A → B, B → A and B → B. Each direction has one original and four mutations. That makes **4 expected acceptances and 16 expected rejections**. A timeout cannot count as a rejection. The [ten research invariants](docs/INVARIANTS.md) describe the evidence checks.

## Run the Glass Box

Use a fresh directory on a local filesystem with hard-link support. The example needs about 9 MiB on Linux. Keep the printed path for later replay.

```sh
work=$(mktemp -d)
printf 'Qualification directory: %s/run\n' "$work"
uv run --offline --no-project python -I -B scripts/pqcr.py glass qualify "$work/run"
cmp tests/fixtures/glass/summary.json "$work/run/summary.json"
uv run --offline --no-project python -I -B scripts/pqcr.py glass replay "$work/run"
```

Each control exercises the same 20 planned cases. The runner also checks 1,110 pairs of receipts with diagnostics off and on. The 100 injected mismatches, 300 simulated errors, 100 unsupported cases and 130 unexecuted rows belong to the separate probes. All ten retries reproduced their first seven rows.

[Inspect a trace and the qualification record](docs/GLASS_BOX.md) · [Frozen summary](tests/fixtures/glass/summary.json) · [Evidence labels](docs/METHOD.md#evidence-labels)

## Inspect the first study

[Recreate the sample archive](docs/PQCR-001.md#recreate-the-sample) with a shell and SHA-256. This checks the exact 77 bytes signed in PQCR-001A. The experiment separates three questions.

| Question | Evidence |
| --- | --- |
| Did the file change? | Compare its digest with the authenticated manifest. |
| Did the expected key sign the manifest? | Verify the signature using a public key trusted independently of the archive. |
| Can someone else repeat the check? | Supply the public inputs, versions, commands and expected decisions. |

A matching checksum alone cannot establish who supplied the file. An archive that carries its own public key still needs an independent reason to trust that key.

## Research programme

| Standard | Purpose | Study |
| --- | --- | --- |
| [FIPS 204 · ML-DSA](https://csrc.nist.gov/pubs/fips/204/final) | Digital signatures | Check signed manifests across two implementations. |
| [FIPS 203 · ML-KEM](https://csrc.nist.gov/pubs/fips/203/final) | Shared secret establishment | Check agreement between providers without recording secrets. |
| [FIPS 205 · SLH-DSA](https://csrc.nist.gov/pubs/fips/205/final) | Stateless hash-based signatures | Measure signature size and verification cost on the same archive. |

The provider integrations use established cryptographic libraries. A successful experiment supports a claim about the tested versions and inputs only.

## Australian context

The Australian Signals Directorate [recommends planning for migration](https://www.cyber.gov.au/publication/planning-for-post-quantum-cryptography) and completing the transition to post-quantum cryptography by the end of 2030. Its [Information Security Manual](https://www.cyber.gov.au/ism/latest/guidelines-for-cryptography) describes algorithm and parameter choices for the environments it covers. PQCR is independent. These references provide context and imply no government affiliation, validation or endorsement.

## Cite v2.0.0

[Slade, Trent](https://orcid.org/0009-0002-4515-9237) (2026). *PQCR v2.0.0 — The Portable Crypto-Agility Record*. QSOL-IMC. [GitHub release](https://github.com/QSOLKCB/PQCR/releases/tag/v2.0.0), revision [`d82742926a4534273084f61d7c86482a363daba7`](https://github.com/QSOLKCB/PQCR/commit/d82742926a4534273084f61d7c86482a363daba7).

For a specific result, include its study ID and evidence digest. The [citation file](CITATION.cff) records the original Figshare deposit below.

## Cite v1.0.0

[Slade, Trent](https://orcid.org/0009-0002-4515-9237) (2026). *PQCR — Post-Quantum Cryptography Research: The Reproducible Archive* (v1.0.0). Figshare. Software. [DOI 10.6084/m9.figshare.35508883.v1](https://doi.org/10.6084/m9.figshare.35508883.v1)

The DOI covers the four-file software deposit. It includes the complete source archive, a standalone copy of the [replay kit](evidence/PQCR-006/PQCR-006-v1.zip), a guide and SHA-256 checksums. When citing an individual replay, include the study ID and the record’s SHA-256 digest.

[Citation file](CITATION.cff) · [QSOL-IMC record PQCR-100](https://qsol-imc.com/research/accessions/pqcr-100/) · [Release commit `928b342dd92f85ae0bf5ec8bb87eba655268e72a`](https://github.com/QSOLKCB/PQCR/commit/928b342dd92f85ae0bf5ec8bb87eba655268e72a) · [Replay kit inventory](https://github.com/QSOLKCB/PQCR/blob/v1.0.0/evidence/PQCR-006/release.json)

## Participate

- **Researchers** can use the [experiment record](docs/EXPERIMENT.md) to propose a study or report a replication.
- **Contributors** can follow the [review checklist](CONTRIBUTING.md) and [repository instructions](AGENTS.md).
- **Security reporters** should read [SECURITY.md](SECURITY.md) before sharing details.

When citing work in progress, include QSOL-IMC, the project title, the experiment identifier and the full Git commit SHA. For published results, also identify the exact evidence bundle used.

## Licence

The tagged source includes the [Mozilla Public License 2.0](LICENSE). The depositor selected [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) for the v1.0.0 Figshare item. External standards, test data and libraries retain their respective terms.
