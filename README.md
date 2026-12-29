# PQCR — Post-Quantum Cryptography Research

**QSOL-IMC · Adelaide, South Australia · Independent research**

Can a researcher verify a signed archive years after the original signing software has disappeared?

PQCR studies how to use standardised post-quantum cryptography in software that people can run, inspect and reproduce offline. Our first proposed experiment gives two implementations the same public evidence and asks whether they reach the same verdict.

**PQCR-000B — THE LEDGER** records synthetic attempts offline. It checks all 20 case IDs, distinguishes an unexpected rejection from a provider error and keeps corrections alongside earlier records. The example uses declared test data. No cryptographic provider ran.

[Roadmap](ROADMAP.md) · [First experiment](docs/PQCR-001.md) · [Research method](docs/METHOD.md) · [Contributing](CONTRIBUTING.md)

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

Without uv, start the Python commands at `python` using your installed interpreter.

```sh
uv run --offline --no-project python -I -B scripts/pqcr.py check
uv run --offline --no-project python -I -B scripts/pqcr.py matrix
uv run --offline --no-project python -I -B -m unittest discover -s tests -v
```

The first command verifies the [preserved plan](docs/archive/PQCR_ADVANCED_PLAN.md), the [donor register](docs/donors.json) and the two exact sample files. To compare any of the 15 pinned files against local donor sources, see [THE EXCAVATION](docs/EXCAVATION.md#verify-a-local-donor).

The second command prints **expectations** for A → A, A → B, B → A and B → B. Each direction has one original and four mutations. That makes **4 expected acceptances and 16 expected rejections**. A timeout cannot count as a rejection. The [ten research invariants](docs/INVARIANTS.md) explain how we will check the evidence.

Next, **PQCR-000C — THE GLASS BOX** will test simulated providers and qualify the harness over 1,000 synthetic cycles. Real interoperability and independent replay follow in PQCR-001A and 001B. See [how we classify evidence](docs/METHOD.md#evidence-labels).

## Inspect the first study

[Recreate the sample archive](docs/PQCR-001.md#recreate-the-sample) with a shell and SHA-256. This checks the exact bytes that a future implementation will sign. The experiment separates three questions.

| Question | Evidence |
| --- | --- |
| Did the file change? | Compare its digest with the authenticated manifest. |
| Did the expected key sign the manifest? | Verify the signature using a public key trusted independently of the archive. |
| Can someone else repeat the check? | Supply the public inputs, versions, commands and expected decisions. |

A matching checksum alone cannot establish who supplied the file. An archive that carries its own public key still needs an independent reason to trust that key.

## Research programme

| Standard | Purpose | Proposed study |
| --- | --- | --- |
| [FIPS 204 · ML-DSA](https://csrc.nist.gov/pubs/fips/204/final) | Digital signatures | Check signed manifests across two implementations. |
| [FIPS 203 · ML-KEM](https://csrc.nist.gov/pubs/fips/203/final) | Shared secret establishment | Check agreement between providers without recording secrets. |
| [FIPS 205 · SLH-DSA](https://csrc.nist.gov/pubs/fips/205/final) | Stateless hash-based signatures | Measure signature size and verification cost on the same archive. |

Later work covers migration between providers, resource use on ordinary computers and formal checks on the software that handles evidence. Future studies will use established cryptographic libraries. A successful experiment supports a claim about the tested versions and inputs only.

## Australian context

The Australian Signals Directorate [recommends planning for migration](https://www.cyber.gov.au/publication/planning-for-post-quantum-cryptography) and completing the transition to post-quantum cryptography by the end of 2030. Its [Information Security Manual](https://www.cyber.gov.au/ism/latest/guidelines-for-cryptography) describes algorithm and parameter choices for the environments it covers. PQCR is independent. These references provide context and imply no government affiliation, validation or endorsement.

## Participate

- **Researchers** can use the [experiment record](docs/EXPERIMENT.md) to propose a study or report a replication.
- **Contributors** can follow the [review checklist](CONTRIBUTING.md) and [repository instructions](AGENTS.md).
- **Security reporters** should read [SECURITY.md](SECURITY.md) before sharing details.

When citing work in progress, include QSOL-IMC, the project title, the experiment identifier and the full Git commit SHA. For published results, also identify the exact evidence bundle used.

## Licence

[Mozilla Public License 2.0](LICENSE). External standards, test data and libraries retain their respective terms.
