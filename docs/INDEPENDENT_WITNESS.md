# PQCR-001B — THE INDEPENDENT WITNESS

[Quick start](../README.md#run-the-independent-witness) · [Protocol](PQCR-001.md) · [Reader](../witness/verify.py) · [Tests](../tests/test_witness.py)

**QSOL-IMC · 29 December 2026 · Executed and replayed.** Can we recover the result of [THE SIGNED ARCHIVE](SIGNED_ARCHIVE.md) from its public inputs without running the producer? We expected all four directions to agree on every decision and first failure. One differing stage, missing case, failed control or different report byte would break agreement.

## Observations and disagreements

**Observed.** The witness matched all four public vector checks and all 20 archive cases. Each rejection below names the first failed check. The [original rows](../evidence/PQCR-001A/archive/report.json) contain the exact traces, observations and input digests recovered by the witness.

| Signer → verifier | Original | Changed payload | Changed manifest | Unexpected signer | Missing signature |
| --- | --- | --- | --- | --- | --- |
| A → A | Accept | Payload digest | Signature | Key trust | Required input |
| A → B | Accept | Payload digest | Signature | Key trust | Required input |
| B → A | Accept | Payload digest | Signature | Key trust | Required input |
| B → B | Accept | Payload digest | Signature | Key trust | Required input |

**Derived.** Twelve rows reached signature verification. The four originals and four changed payloads still had valid signatures over the manifest. Four changed manifests failed verification. Eight rows stopped before a library call. The real archive had zero mismatches, execution errors, unsupported or unexecuted cases.

| Reconstructed record | Bytes | Complete file SHA-256 |
| --- | ---: | --- |
| Archive report ([comparison](../evidence/PQCR-001B/archive.json)) | 15,327 | `373ab35bded145d9c913b038bf2003887d2350e6d27e6d74492a848a26d9b153` |
| Ledger receipt ([comparison](../evidence/PQCR-001B/ledger.json)) | 6,702 | `bf70768ce5ab13ba0c96c8e869e92f10360ec2cd261e8cb65dc19fb311a71a4d` |

Both comparisons exited 0. The synthetic receipt retained 15 matches, two mismatches, one execution error, one unsupported case and one unexecuted case. Its [identity](LEDGER.md#canonical-bytes-and-identity) excludes the identity field. The table hashes the entire reconstructed files. Each comparison also identifies the exact reader source by SHA-256.

**Fresh run.** The two readers agreed on a second archive with fresh disposable keys. Its report digest was `d21a68f27b276785f33e3763b23ae5cbf118ec7b6b6b06272c20efefd78af47e`. This was a transient integration check. Only the original public archive is retained. Compare exact bytes within a run and decisions across runs.

**Deliberate disagreements.** Replacing A's signature with B's in a disposable copy produced exit 1 and empty stdout. Both verifiers rejected A's original and changed payload at the signature check. A separate test simulated acceptance of the changed manifest. The payload digest then failed, which still disagreed with the expected signature failure. These probes are separate from the 20 study rows.

## Replay without the producer

Start at the repository root after [preparing the pinned wheels](../README.md#prepare-the-python-providers). The local replay used Linux x86-64, AMD EPYC 9V45, CPython 3.12.16, uv 0.13.15 and the [locked wheels](../uv.lock) from cache. The tested [implementation](https://github.com/QSOLKCB/PQCR/commit/dd759de2cdb1e3b72b5f146c47bb1e3b2f233f9f) builds on [merged 001A](https://github.com/QSOLKCB/PQCR/commit/ea339b733a2cb925090d6ff7f928b704b4c22bda). The original code, evidence, lockfile and advanced plan are unchanged.

The pins below come from a trusted checkout. When receiving an archive from someone else, obtain the pins separately from a trusted source. Substituting both the pins and the archive would change the trust decision. Use stable local files throughout replay.

```sh
(
  set -eu
  python="$PWD/.venv/bin/python"
  work=$(mktemp -d)
  cp witness/verify.py tests/vectors/ml-dsa-65.json evidence/PQCR-001A/pins.json "$work/"
  cp -R evidence/PQCR-001A/archive tests/fixtures/ledger "$work/"
  cd "$work"
  "$python" -I -B verify.py archive archive --pins pins.json --vectors ml-dsa-65.json \
    --emit-report > rebuilt.json
  cmp rebuilt.json archive/report.json
  "$python" -I -B verify.py ledger ledger --emit-report > receipt.json
  cmp receipt.json ledger/golden.json
  printf 'Both records matched in %s\n' "$work"
)
```

To test fresh inputs, follow [the signing instructions](SIGNED_ARCHIVE.md#repeat-with-new-keys) and use the same shell from the repository root.

```sh
.venv/bin/python -I -B witness/verify.py archive "$work/clean" --pins "$work/new/pins.json"
```

The [workflow](../.github/workflows/archive.yml) copies just the reader and public inputs into a fresh directory, runs Python in isolated mode with networking disabled and compares both regenerated files using `cmp`. It repeats the archive check on new keys and exercises the substituted signature. The checkout still exists elsewhere on the runner.

## What the witness knows

- It imports no PQCR code. It derives the 20 case IDs, mutations, stage order and expected decisions locally. The supplied report stays opaque until a final byte comparison. The reader checks the exact directory inventories, key fingerprints, fixed sample and manifest, and rejects symlinks at the inventory entries.
- It uses the same [FIPS 204 profile and public controls](SIGNED_ARCHIVE.md#public-controls) as 001A. The 13 August 2024 publication and its 31 July 2026 potential updates notice remain the reference. A calls cryptography 50.0.0 with OpenSSL 4.0.1 and B calls pqcrypto 0.3.4 with PQClean. Both verify pure ML-DSA-65 with empty context. The reader has no signing operation.
- A separate encoder writes the restricted canonical JSON directly, including UTF-8 text and ordered arrays. The ledger mode accepts only the pinned [synthetic attempt](../tests/fixtures/ledger/attempt.json). It rebuilds classifications, counts, sample metadata and identity before comparing the [golden bytes](../tests/fixtures/ledger/golden.json). It does not check arbitrary correction chains.
- A successful command prints a comparison. With `--emit-report` it writes the exact reconstructed bytes instead. Exit 1 indicates an input, execution or agreement failure. Exit 2 indicates a usage error. A provider exception or malformed response cannot count as a rejection. Once controls pass, the reader collects case disagreements across all directions. Report drift identifies the first differing zero-based byte and the expected row when available.

**Unresolved.** The two readers share Python, SHA-256, public fixtures and cryptographic providers. Agreement here concerns the archive protocol and record encoding. The [R3 workstation study](WORKSTATION_REPLAY.md) later repeated the archive comparison with a separate operator. Custody, provider certification and long-term validity remain open. Preserve any disagreement with both revisions, trusted input digests, command, exit status and redacted diagnostic. Keep the original record unchanged.
