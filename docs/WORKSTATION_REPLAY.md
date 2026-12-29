# PQCR-006-R3 — INDEPENDENT WORKSTATION REPLAY

[Replay study](INDEPENDENT_REPLAY.md) · [Workstation record](../evidence/PQCR-006/records/08d56c4604b7aaba590c3d24ae4c71e9bf1fbc07b97f3f1aa51e53772009f827.json) · [Returned file hashes](../evidence/PQCR-006/R3/SHA256SUMS) · [Roadmap](../ROADMAP.md#independent-operator-milestone)

**29 December 2026 · Operator `EmergentMonk` · REPRODUCED for the PQCR-001A public archive.** Could a separate operator recover the original decision table using the portable v1 kit on an Ubuntu workstation? The [study](INDEPENDENT_REPLAY.md#observations) required four matching controls, the same decisions and first failures for all 20 rows, equal native module hashes and a byte-identical report. R3 met every condition.

## Comparison

| Run | Environment | Python / uv | Decisions and first failures | Report bytes |
| --- | --- | --- | ---: | ---: |
| [R1b](../evidence/PQCR-006/records/a3db1b7d47a04bf0276f1086a5d664fde88d6b5dbd59a6aebde7572406401fff.json) · local | Debian 13 · AMD EPYC 9V45 | 3.12.16 / 0.13.15 | 20/20 | 15,327 |
| [R2](../evidence/PQCR-006/records/6539040e38eb54e211166d99e37854ccfcb2c60cddf1fab6948f62457e81c798.json) · automated | Ubuntu 24.04.5 · GitHub Actions | 3.12.3 / 0.13.15 | 20/20 | 15,327 |
| [R3](../evidence/PQCR-006/records/08d56c4604b7aaba590c3d24ae4c71e9bf1fbc07b97f3f1aa51e53772009f827.json) · workstation | Ubuntu 26.04.1 LTS · Ryzen 9 5950X | 3.12.13 / 0.13.9 | 20/20 | 15,327 |

**OBSERVED.** The [live replay](../evidence/PQCR-006/R3/result.json) and [provider-free audit](../evidence/PQCR-006/R3/audit.json) both returned `MATCH` and [exited 0](../evidence/PQCR-006/R3/status.txt). R3 is a new record with chain length one. It leaves the [unsupported R1a attempt and its correction](INDEPENDENT_REPLAY.md#observations) intact.

**DERIVED.** The three successful records agree on all 16 provider answers, both native module hashes and the entire [original report](../evidence/PQCR-001A/archive/report.json). Four answers are public vector controls. Twelve are archive signature checks. In each of AA, AB, BA and BB the following outcomes matched.

| Case | Expected decision and first failure | Observed | Reached signature verification |
| --- | --- | ---: | --- |
| Original | Accept | 4/4 | Yes |
| Changed payload | Reject at `PAYLOAD_DIGEST` | 4/4 | Yes |
| Changed manifest | Reject at `SIGNATURE` | 4/4 | Yes |
| Unexpected signer | Reject at `KEY_TRUST` | 4/4 | No |
| Missing signature | Reject at `REQUIRED_INPUT` | 4/4 | No |

There were no mismatches, execution errors, unsupported cases or unexecuted rows in R3. The signed manifest still verified in the changed-payload cases. The reader rejected the payload when its digest differed. The per-case record retains each input digest, trace, expected decision and observation.

## Evidence and scope

- The [submitted revision](../evidence/PQCR-006/R3/revision.txt) is [`032c6fc4489f9aa2c9b67965d21600f9abba8f65`](https://github.com/QSOLKCB/PQCR/commit/032c6fc4489f9aa2c9b67965d21600f9abba8f65). The [environment log](../evidence/PQCR-006/R3/environment.txt) identifies Linux 7.0.0-48-generic x86-64 and the v1 ZIP and manifest hashes. The record timestamp is `2026-12-29T04:44:44.339588Z`.
- The [frozen profile](SIGNED_ARCHIVE.md#providers-and-formats) uses pure ML-DSA-65 with empty context, cryptography 50.0.0 and pqcrypto 0.3.4. The same FIPS 204 edition, errata review and [public controls](SIGNED_ARCHIVE.md#public-controls) apply. The [release manifest](../evidence/PQCR-006/release.json) binds the witness, protocol, fixtures, notices and wheel requirements.
- The submitted `PQCR-006-results.tar.gz` had SHA-256 `c608adda73759f9481d985b4f18a6583c7e6b9b538b0443f53b3bf9ca72dc50c`. All six regular files are retained byte for byte. The operator JSON lives in the existing record store and the other five files in `evidence/PQCR-006/R3`. The repository omits the tar wrapper and its local ownership metadata. The added checksum list covers the six files.
- The [report](../evidence/PQCR-001A/archive/report.json) SHA-256 is `373ab35bded145d9c913b038bf2003887d2350e6d27e6d74492a848a26d9b153`. The R3 record has its own digest because it includes the operator, time, environment and provider answers.

**DECLARED.** The operator supplied the alias and workstation details. The recorded procedure uses offline installation from four prepared wheels in a fresh environment. The files alone cannot attest to physical network isolation, identity or trusted time. The reproduction concerns this public archive and these shared implementations. It does not establish independent provider development, certification or deployment suitability.

## Audit R3 without providers

From a trusted checkout, use Python 3.11+ and GNU coreutils. This checks the returned files, verifies the kit before extraction, rederives the comparison from stored answers and compares it with both returned summaries.

```sh
(
  set -eu
  sha256sum --strict --check evidence/PQCR-006/R3/SHA256SUMS
  work=$(mktemp -d)
  zip=evidence/PQCR-006/PQCR-006-v1.zip
  echo "2e94197fb85326355ff0907134cc62ac0ba4165976ff3f83c923cb4518f0ab47  $zip" | sha256sum -c -
  python3 -I -B -m zipfile -e "$zip" "$work/kit"
  python3 -I -S -B "$work/kit/run.py" \
    --sha256 2b65fa4d12b84fcb4b947c3e2f18bf6af87c81f18622cf23f865d936b4402f18 \
    audit evidence/PQCR-006/records 08d56c4604b7aaba590c3d24ae4c71e9bf1fbc07b97f3f1aa51e53772009f827 \
    > "$work/r3.json"
  cmp "$work/r3.json" evidence/PQCR-006/R3/result.json
  cmp "$work/r3.json" evidence/PQCR-006/R3/audit.json
  cat "$work/r3.json"
)
```

Expect `MATCH`, chain length one and 20 matches. The [regression tests](../tests/test_replay.py) also compare R3 to R1b, R2 and the original report. [Replay CI](../.github/workflows/replay.yml) audits R3 separately from its own live provider run.

## Repeat the live comparison

Follow the [portable kit instructions](../README.md#replay-from-the-portable-kit) with a fresh directory and your own public alias. The R3 operator prepared the wheels while connected and used the following commands from the parent of the newly extracted `kit`. Here `base` identifies the preparation directory containing `wheels`.

```sh
pin=2b65fa4d12b84fcb4b947c3e2f18bf6af87c81f18622cf23f865d936b4402f18
python3 -I -B kit/run.py --sha256 "$pin" check
uv venv --offline --no-cache --no-python-downloads --python 3.12 env
uv pip install --offline --no-cache --no-index --find-links "$base/wheels" \
  --only-binary :all: --require-hashes --python env/bin/python -r kit/requirements.txt
env/bin/python -I -B kit/run.py --sha256 "$pin" run records --operator "$operator" > result.json
id=$(python3 -I -c 'import json; print(json.load(open("result.json"))["record_sha256"])')
python3 -I -S -B kit/run.py --sha256 "$pin" audit records "$id" > audit.json
```

For R3, `operator` was `EmergentMonk`. A new timestamp changes the record identity. Compare the report and retain any disagreement using the [correction procedure](INDEPENDENT_REPLAY.md#reviewing-and-correcting-a-record).
