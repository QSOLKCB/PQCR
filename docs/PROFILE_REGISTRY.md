# PQCR-200 — THE PROFILE REGISTRY

[Overview](../README.md) · [Roadmap](../ROADMAP.md) · [Original proposal](archive/PQCR_V2_ROADMAP.md#pqcr-100--the-profile-registry) · [Verifier](../src/pqcr/profiles.py) · [Live probe](../src/pqcr/probe.py)

Can a reader recognise the exact archive policy and corpus before it loads a provider? We expected both reviewed declarations to pass offline and each altered declaration to fail, even with a recomputed identity. A second question asks whether the two prepared adapters agree on decisions and first failures at the upper payload boundary. An unexpected decision, wrong stage, missing case or provider error prevents a complete match.

## Reproduce the checks

From the development checkout with Python 3.11+ and the standard library, verify the registry and inspect a declaration. No network, Git history or wheels are needed.

```sh
uv run --offline --no-project python -I -B -S scripts/profiles.py check
uv run --offline --no-project python -I -B -S scripts/profiles.py show archive-v2 | python3 -m json.tool
uv run --offline --no-project python -I -B -S -m unittest discover -s tests -p test_profiles.py -v
```

`check --directory DIR` also accepts a transferred copy of the two JSON files. It uses the trusted checkout's pins, evidence and policies. It never opens a path supplied by the JSON. `show` emits the verified canonical bytes with no trailing newline. Use the [Time Capsule](TIME_CAPSULE.md) to audit the four saved attempts with the original reader.

For a live comparison, [prepare the locked wheels once](../README.md#prepare-the-python-providers), disconnect and run the following from the same checkout. The two output paths are new so a failed run remains available.

```sh
work=$(mktemp -d)
for id in archive-v1 archive-v2; do
  rc=0
  .venv/bin/python -I -B scripts/profiles.py probe "$id" > "$work/$id.json" || rc=$?
  printf '%s exit %s\n' "$id" "$rc"
  python3 -m json.tool "$work/$id.json"
done
```

A probe requires an explicit ID. From PQCR-201 onward the [run record](CBOM.md#record-format-and-trust-boundary) includes the original probe under `observation`, alongside its CBOM and receipt. Exit 0 means all planned decisions and stages matched. Exit 1 with JSON retains a discrepancy or missing capability. Invalid inputs or a failed local read return nonzero without a success report. For CI invoke the probe directly and honour its exit code. A second host may have different native module hashes.

## Closed declarations

| Revision 1 | Basis | Planned cases | Identity (SHA-256) |
| --- | --- | ---: | --- |
| [archive-v1](../profiles/archive-v1.json) | Imported by reference from [v1.0.0](TIME_CAPSULE.md) | 20 | `5486ea3940e160bdeb7f74e785f8f45ac25090be484252d1903435da0b7ae80f` |
| [archive-v2](../profiles/archive-v2.json) | Admitted against a [new public manifest](../evidence/PQCR-200/archive/A/manifest.txt) and [separate pins](../evidence/PQCR-200/pins.json) | 32 | `f8a2f593275afc901cf7e0863e115043790562730e278635da5f863a2ad55e31` |

Each `pqcr.profile.v2` declaration binds the standard, algorithm and format, exact archive policy, trust and fixture sources, provider interface, mutation catalogue, ordered case IDs, expected decisions and first failures, and evidence rules. Both are first revisions with no predecessor. The new profile coexists with the import. A key change requires a new reviewed revision. Neither declaration grants authority to substitute a new key.

The [writer and reader](../src/pqcr/profiles.py) use `pqcr.jcs-subset.v1`, the [ledger's restricted JSON encoding](LEDGER.md#canonical-bytes-and-identity). Hash the ASCII bytes `PQCR/profile/v2`, one zero byte and the canonical object excluding only the top-level `profile_identity`. Insert the lowercase digest and encode the entire object canonically. Limit each record to 65,536 bytes. A valid hash alone cannot admit a profile. The reader reconstructs each reviewed revision from fixed local sources and requires exact agreement, including nested keys, value types and list order.

The import identity, original report digest, vector digest, both pin-set digests and admission record digest are fixed outside the registry files. The admission record names its profile by digest. The declaration has no dependency on the later admission digest. A reviewer must trust the checkout and its pins independently. This is a closed two-profile registry. Adding a third requires an explicit policy change and new evidence.

## Fixtures and controls

Both profiles use the [original pure ML-DSA-65 interface](SIGNED_ARCHIVE.md#providers-and-formats) with empty context. The declarations identify [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) of 13 August 2024 and its 31 July 2026 potential updates notice. The [public NIST extract](../tests/vectors/ml-dsa-65.json) retains its [notice](../tests/vectors/NIST-NOTICE.txt). Each adapter must first accept case 45 and reject case 40. A is cryptography 50.0.0 with OpenSSL and B is pqcrypto 0.3.4 with PQClean. A failed vector control leaves the affected rows unexecuted. A missing adapter or an execution error is recorded separately. The other adapter can continue.

For v2, pad the nine bytes `PQCR-200\n` (LF terminator) on the right with ASCII periods to 4,096 bytes. Build the 77-byte manifest from the lowercase SHA-256 hex digest, two spaces, `sample.txt` and LF. For each adapter use the [isolated signing worker](../scripts/provider.py) once with that manifest. Split its public response at byte 1,952 into the public key and 3,309-byte signature. Freeze public files and separate key fingerprints after checking both signatures with both adapters. Signing again creates different identities. The probe only verifies the retained fixtures.

| Case in AA, BB, AB and BA | Change from a fresh original | Expected result |
| --- | --- | --- |
| original | None | ACCEPT |
| changed-payload | Replace the last period with `!` at the same length | PAYLOAD_DIGEST |
| changed-manifest | Replace the first digest character with `2` | SIGNATURE |
| unexpected-signer | Present the other signer's intact bundle | KEY_TRUST |
| missing-signature | Remove the signature | REQUIRED_INPUT |
| oversize-payload | Append one period for 4,097 bytes | FILENAME_POLICY |
| extra-member | Add an undeclared member | FILENAME_POLICY |
| short-signature | Remove the final signature byte | FILENAME_POLICY |

The imported profile retains the [original five cases](SIGNED_ARCHIVE.md#observed-decisions) per direction, including its original appended LF mutation. Public fixture bytes are checked before runtime mutations. Input guards run before signature verification. Every planned ID receives one classification.

## Observations and limits

**OBSERVED · 30 December 2026 Adelaide, 29 December UTC.** Local Debian 13 x86-64, CPython 3.12.16 and uv 0.13.15. Base `31ac91256ac771196769f7511042b45288e55f5a` with the PQCR-200 additions. The source hashes for [registry](../src/pqcr/profiles.py) and [probe](../src/pqcr/probe.py) were `d4e08e4ece807673918c6d2d2773869a5fb7c2f9471cc6f7cfd11a7c3c4817e2` and `68a5d620195d9ac8c01e334ad5916242aafb10853b4a1f4f480def8bc586a3fb` respectively.

| Run | Matched / planned | Other outcomes | Exit |
| --- | ---: | --- | ---: |
| [Live import probe](../evidence/PQCR-200/import-probe.json) | 20/20 | None | 0 |
| [Live v2 admission](../evidence/PQCR-200/admission.json) | 32/32 | None | 0 |
| [Partial v2 environment](../evidence/PQCR-200/partial.json) | 16/32 | B unsupported for all 16 of its rows | 1 |

The first two probes used the locked archive extra. The partial run used `uv run --offline --no-project python -I -B -S scripts/profiles.py probe archive-v2`. Its isolated provider workers could load A only. All three outputs repeated byte for byte on this host. The [negative tests](../tests/test_profiles.py) include 27 rehashed alterations plus missing pins, duplicate IDs and keys, illegal encodings, file drift, links and status propagation.

The first integration attempt modified the historical CLI and failed 11 migration tests because PQCR-004 checks its exact digest. The dedicated [registry CLI](../scripts/profiles.py) preserves that pin. The original [independent witness](INDEPENDENT_WITNESS.md) reconstructed all 15,327 report bytes and the capsule result remained identical. [Profile CI](../.github/workflows/profiles.yml) exercises the registry without providers. [Archive CI](../.github/workflows/archive.yml) runs the live probes after wheel preparation. Both deny network access during checks.

These results cover the specified fixtures and adapters. Registry admission records past controls. Only a fresh probe observes local availability. [PQCR-201](CBOM.md) records provider relationships and unresolved build details separately. No certification, fresh signer authentication or portability beyond the reported runs is claimed.
