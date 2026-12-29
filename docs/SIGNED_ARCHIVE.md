# PQCR-001A — THE SIGNED ARCHIVE

[Replay instructions](../README.md#verify-the-signed-archive) · [Protocol](PQCR-001.md) · [20-row report](../evidence/PQCR-001A/archive/report.json) · [Execution metadata](../evidence/PQCR-001A/environment.json)

**Study record · QSOL-IMC · 29 December 2026.** Can two established ML-DSA-65 providers verify one another's signatures over the same 77-byte research manifest? We predicted agreement on each original and on the first failure of each of four mutations. A single different decision, stage or missing outcome would leave that prediction unmet.

## Observed decisions

Each cell gives the archive decision or the first check that rejected the case. Directions identify the expected signer and the verifier. The two diagonal rows are local controls.

| Direction | Original | Changed payload | Changed manifest | Other signer | No signature |
| --- | --- | --- | --- | --- | --- |
| A → A | Accept | Payload digest | Signature | Key trust | Required input |
| A → B | Accept | Payload digest | Signature | Key trust | Required input |
| B → A | Accept | Payload digest | Signature | Key trust | Required input |
| B → B | Accept | Payload digest | Signature | Key trust | Required input |

**20 matched, 0 mismatched, 0 execution errors, 0 unsupported and 0 unexecuted.** Twelve cases invoked a signature verifier. Eight of those signatures verified, including the four changed payload cases where the signed manifest stayed intact. Four changed manifests failed verification. The eight remaining cases stopped before provider invocation. These counts exclude the four public vector checks.

The tested [implementation](https://github.com/QSOLKCB/PQCR/commit/547581636342b7b3dca6dd7042d09fa09ad90e76) ran on Linux x86-64 with CPython 3.12.16 and uv 0.13.15. A clean export with the locked wheels reproduced the complete report. A fresh signing run and replay from a separate public copy also returned 0. New keys and signatures produce new inventories. Compare decisions between runs and exact bytes when replaying one run.

## Providers and formats

| Label | Pinned distribution | Observed native implementation | Public format |
| --- | --- | --- | --- |
| A | cryptography 50.0.0 | OpenSSL 4.0.1 | Raw public key via public_bytes_raw, detached signature |
| B | pqcrypto 0.3.4 | PQClean MLDSA65 CLEAN | Native raw public key and detached signature |

We selected these implementations because both exposed pure ML-DSA-65 with empty context through available Linux wheels. The [worker](../scripts/provider.py) uses separate native paths. A uses the cryptography MLDSA65 classes. B uses the pqcrypto ML-DSA-65 module backed by PQClean. The worker reports the OpenSSL version for A and the named binding for B. The native files have distinct SHA-256 digests. This supports a comparison of the two recorded implementations. It does not establish independent development of every dependency or exclude common upstream code.

The implementation uses [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final), published 13 August 2024, including the Table 2 lengths. The publication page was checked on 29 December 2026 and flags potential updates dated 31 July 2026. The experiment uses the published pure external interface and makes no claim of validation against every erratum. No prehash, PEM, DER or context prefix is added by PQCR. A passes an empty context explicitly and B uses the empty-context API.

The [lockfile](../uv.lock) pins package versions and wheel hashes. Upstream wheels are used as built. Compiler flags were not independently recovered. The execution metadata records native binary hashes, source hashes, interpreter, platform and each call's operation, byte lengths, exit status and stderr digest. It describes the producer. Replay reports its own runtime identities and checks the deterministic report. It does not authenticate the original machine or revalidate its environment metadata.

## Public controls

Before signing or replay, both workers must accept the positive vector and reject the negative vector. Both checks matched for each worker. These are two specific examples from the [NIST ACVP-Server snapshot](https://github.com/usnistgov/ACVP-Server/tree/3adf0837732eab0f801b387692b2db2166687208/gen-val/json-files), with versioned source paths and Git blob IDs in the [public extract](../tests/vectors/ml-dsa-65.json).

| Group and case | Derivation | Expected |
| --- | --- | --- |
| sigGen group 3, case 45 | Public key, message and signature from internalProjection. Checked the signature against expectedResults. Used as a positive verification input. | Accept |
| sigVer group 3, case 40 | Public key, message and signature from prompt. The corresponding expectedResults entry has testPassed false. | Reject |

Both vectors specify pure ML-DSA-65, external interface and empty context. Only public fields were retained. [NIST notice and modification statement](../tests/vectors/NIST-NOTICE.txt). The checks establish agreement on these inputs. They confer no ACVP or FIPS certification.

## What is trusted

The experiment pins the SHA-256 of each generated public key in [pins.json](../evidence/PQCR-001A/pins.json) before writing the distributable bundles. The archive reader requires a separate trusted file. For this reproduction, the trust source is the reviewed repository revision. If you transfer the archive, obtain the pins independently from a trusted copy of that revision. An untrusted party supplying both files can replace both.

- [A bundle](../evidence/PQCR-001A/archive/A/manifest.txt) uses key fingerprint `cd57a516b9c8980300008d1bf444290bb03bb0ca3212f7df5d1eead8efb3bc0f`.
- [B bundle](../evidence/PQCR-001A/archive/B/manifest.txt) uses key fingerprint `3551cc7711b543d0f223320220d9e3f09326a758345e2e8e7c3539387944cc37`.
- The retained report SHA-256 is `373ab35bded145d9c913b038bf2003887d2350e6d27e6d74492a848a26d9b153`.
- The public vector extract SHA-256 is `4ddfbbd7eba7fff4a671dc4983f06fdb9109b8c784da4929a4543f01414b54cb`.

Each signing worker generates one disposable key pair and signs once. Its only successful output is the 1,952-byte public key followed by the 3,309-byte signature. Private material remains in the short-lived worker. Core dumps are disabled there. The study does not establish secure memory erasure or production key custody.

## Repeat with new keys

After the [one-time preparation](../README.md#prepare-the-python-providers), run from the repository root. The target run directory must be new. Keep it outside the frozen study inventory.

```sh
work=$(mktemp -d)
printf 'Study directory: %s/new\n' "$work"
.venv/bin/python -I -B scripts/pqcr.py archive run "$work/new"
cp -R "$work/new/archive" "$work/clean"
.venv/bin/python -I -B scripts/pqcr.py archive replay "$work/clean" --pins "$work/new/pins.json"
```

The [study runner](../src/pqcr/archive.py) performs local directions before cross-provider directions, then records rows in stable plan order. Mutations are made in memory from pristine inputs. A missing or malformed file in the retained inventory is a replay error. Each recorded row contains the planned case, input digests, observed status, first failure when applicable, trace and classification. The report uses the separate `pqcr.archive.v1` schema. Synthetic receipts stay unchanged.

Exit 0 requires vector agreement and 20 matching cases. Replay also requires a byte-identical regenerated report. Execution failures, malformed responses and unsupported providers cannot satisfy an expected rejection. A preparation failure can prevent the matrix from starting. Preserve the incomplete directory for diagnosis and choose a fresh directory for a retry. Study inputs must be stable local files during use.

**Remaining questions.** Both 001A executions share the same protocol reader. [PQCR-001B](INDEPENDENT_WITNESS.md) repeats the checks with a separately implemented reader. This study leaves long-term verification, revocation, trusted timestamps, deployment suitability and general conformance open.
