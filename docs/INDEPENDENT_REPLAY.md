# PQCR-006 — INDEPENDENT REPLAY

[Quick start](../README.md#replay-from-the-portable-kit) · [Operator instructions](../replay/OPERATOR.md) · [Version 1 ZIP](../evidence/PQCR-006/PQCR-006-v1.zip) · [Release manifest](../evidence/PQCR-006/release.json)

**QSOL-IMC · 006-R1 · 29 December 2026 UTC · Executed locally and in CI.** Can a clean environment reconstruct the [PQCR-001A decision table](SIGNED_ARCHIVE.md#observed-decisions) from a portable kit? We expected four matching public controls, 20 matching decisions and first failures, unchanged native provider binaries and an exact report. A single different stage or byte would contradict agreement. A missing prerequisite leaves the corresponding comparison open.

## Trust and transfer

Use the following values from a separately trusted revision. Check the ZIP **before extracting it or running its contents**. A substituted script could simply print a successful check. When moving machines, take the original ZIP and the prepared wheels, verify the ZIP again and extract into an empty directory. The manifest hash anchors the separate key fingerprints. The archive’s own keys cannot select their trust pins.

| Object | SHA-256 |
| --- | --- |
| PQCR-006-v1.zip (184,940 bytes) | `2e94197fb85326355ff0907134cc62ac0ba4165976ff3f83c923cb4518f0ab47` |
| release.json (22 inventoried members, excludes itself) | `2b65fa4d12b84fcb4b947c3e2f18bf6af87c81f18622cf23f865d936b4402f18` |
| Original public report (15,327 bytes) | `373ab35bded145d9c913b038bf2003887d2350e6d27e6d74492a848a26d9b153` |

The [builder](../replay/build.py) selects explicit public files and fixes ZIP ordering, timestamps, modes and storage. The manifest names the original [001A revision](https://github.com/QSOLKCB/PQCR/commit/ea339b733a2cb925090d6ff7f928b704b4c22bda) and [source snapshot](https://github.com/QSOLKCB/PQCR/commit/751922dc0d0b46aa0fd2c099eccb590dd9e3fe00). The [kit implementation](https://github.com/QSOLKCB/PQCR/commit/442287dc85459dd817519fb30c54007f5c93489d) adds the operator tools. Its tree matches the tested code and inputs. To rebuild from a trusted checkout offline, use a new destination.

```sh
(
  set -eu
  work=$(mktemp -d)
  python3 -I -B replay/build.py "$work/rebuilt.zip"
  cmp "$work/rebuilt.zip" evidence/PQCR-006/PQCR-006-v1.zip
)
```

The kit includes the unchanged [001B witness](../witness/verify.py), raw signed bundles, protocol, study record, public provider metadata, [NIST notice](../tests/vectors/NIST-NOTICE.txt), vector extract, MPL-2.0 licence and [lockfile](../uv.lock). The [001A profile and errata review](SIGNED_ARCHIVE.md#providers-and-formats) apply unchanged to pure ML-DSA-65 with empty context under FIPS 204, 13 August 2024. The two provider families and original test inputs are shared with that study.

## Observations

The [operator runner](../replay/run.py) uses the standalone witness to construct each test input, check its trust pin and evaluate stages. It calls the provider only for the rows that reach verification. It compares the reconstructed rows and the full encoded report to the frozen report. All case IDs, expected results, observations, classifications and native answers are in the records.

| Record | Expected | Observed | Exit |
| --- | --- | --- | ---: |
| [006-R1a](../evidence/PQCR-006/records/1ea1a86f370210c1088ee6a36673182d0a18b3adfad5131eabc49cc87075765a.json) · site packages disabled | No provider pair available | `UNSUPPORTED`, all 20 rows unsupported, no controls run | 1 |
| [006-R1b](../evidence/PQCR-006/records/a3db1b7d47a04bf0276f1086a5d664fde88d6b5dbd59a6aebde7572406401fff.json) · setup corrected | Exact report after restoring access to the locked providers | `MATCH`, 4 controls, 12 archive signature checks, 20 matching rows | 0 |
| [006-R2](../evidence/PQCR-006/records/6539040e38eb54e211166d99e37854ccfcb2c60cddf1fab6948f62457e81c798.json) · GitHub Actions | Same results after installing from transferred wheels on Ubuntu | `MATCH`, identical native hashes, answers and 15,327 report bytes | 0 |
| [006-R3](WORKSTATION_REPLAY.md) · EmergentMonk | Same table from a fresh workstation environment | `MATCH`, 20 matching rows, identical provider answers, native hashes and report bytes | 0 |

**OBSERVED on a second machine.** The [hosted job](https://github.com/QSOLKCB/PQCR/actions/runs/52447919393/job/162246615145) ran [`381e4aa3d358e22ab3280b000eaa2289a49bbaf8`](https://github.com/QSOLKCB/PQCR/commit/381e4aa3d358e22ab3280b000eaa2289a49bbaf8) on Ubuntu 24.04.5 x86-64 with CPython 3.12.3 and uv 0.13.15. The CPU model was not recorded. After online preparation the job installed the wheels with an empty cache and replayed in a network namespace. The standalone witness also emitted a report that matched with `cmp`. We reconstructed 006-R2 from the job’s logged metadata, native hashes and 16 provider answers and verified its exact SHA-256 against the runner’s file. This operator is automation.

**OBSERVED locally.** The local operator alias was `pqcr-local` on Debian 13 x86-64, AMD EPYC 9V45, CPython 3.12.16 and uv 0.13.15. The [preparation script](../replay/wheels.py) fetched the four wheels from the existing lockfile and checked sizes and SHA-256. A new environment installed them with the cache disabled using the [offline commands](../README.md#replay-from-the-portable-kit). The two native module hashes matched the [original environment](../evidence/PQCR-001A/environment.json). A used cryptography 50.0.0 with OpenSSL, B used pqcrypto 0.3.4 with PQClean. The checkout was outside the replay directory. Local offline flags are distinct from CI network isolation.

In a clean parent directory with the extracted kit, prepared environment and trusted `pin` set, we deliberately disabled site packages for 006-R1a. We then repeated all cases with the prepared interpreter for 006-R1b. Use the digest printed by your first run as `prior`. New UTC timestamps change record identities.

```sh
python3 -I -S -B kit/run.py --sha256 "$pin" run probes --operator pqcr-local
env/bin/python -I -B kit/run.py --sha256 "$pin" run probes --operator pqcr-local \
  --correct "$prior" --reason SETUP
```

**DERIVED.** The successful run accepted four originals. In each of AA, AB, BA and BB the four mutations failed at payload digest, signature, key trust and required input respectively. It had zero mismatches, execution errors, unsupported or unexecuted rows. The setup probe had zero matches. Its unsupported rows carry no verification verdict. A failed vector control leaves the table unexecuted. A provider error during the table remains an execution error for that row. A different native binary produces a separate discrepancy even if the table agrees.

## Reviewing and correcting a record

A record’s filename is the SHA-256 of its complete JSON bytes. Keep the digest separately. The writer publishes by hard link on a stable local filesystem and never replaces an existing file. Corrections append another full attempt with a parent digest and reason. Audit follows up to 64 records, verifies their identities and rederives each comparison from the recorded answers. A successful correction leaves the earlier outcome intact. The table above links both directions. Future corrections should extend that index and identify affected rows.

Audit checks consistency. It cannot authenticate a person, timestamp or machine, or establish that recorded calls actually ran. Retain operator notes separately and compare a live replay. A bad inventory, invalid history or setup failure before a record exists needs a separate redacted incident note. The [regression suite](../tests/test_replay.py) covers changed signatures, substituted manifests, wrong failure stages, broken links, provider errors, native drift and rehashed inconsistent claims.

**REPRODUCED.** [R3](WORKSTATION_REPLAY.md#comparison) records the separate operator’s comparison. The [workflow](../.github/workflows/replay.yml) audits that record and runs its own automated replay.

**Limits.** The ZIP is a study transfer file. Its digest does not establish authorship, long-term custody or certification. The release excludes wheels, the interpreter and uv. No signing keys or live services are required during replay.
