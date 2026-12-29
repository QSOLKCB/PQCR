# PQCR — Post-Quantum Cryptography Research

**QSOL-IMC · Adelaide, South Australia · Independent research**

Can a researcher verify a signed archive years after the original signing software has disappeared?

PQCR studies how to use standardised post-quantum cryptography in software that people can run, inspect and reproduce offline. Our first proposed experiment gives two implementations the same public evidence and asks whether they reach the same verdict.

**Project status — documentation and experiment design.** There is no PQCR cryptographic library, executable test suite or published benchmark yet.

[Roadmap](ROADMAP.md) · [First experiment](docs/PQCR-001.md) · [Research method](docs/METHOD.md) · [Contributing](CONTRIBUTING.md)

## Try the first step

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

Later work covers migration between providers, resource use on ordinary computers and formal checks on the software that handles evidence. We use established cryptographic libraries. A successful experiment supports a claim about the tested versions and inputs only.

## Australian context

The Australian Signals Directorate [recommends planning for migration](https://www.cyber.gov.au/publication/planning-for-post-quantum-cryptography) and completing the transition to post-quantum cryptography by the end of 2030. Its [Information Security Manual](https://www.cyber.gov.au/ism/latest/guidelines-for-cryptography) describes algorithm and parameter choices for the environments it covers. PQCR is independent. These references provide context and imply no government affiliation, validation or endorsement.

## Participate

- **Researchers** can use the [experiment record](docs/EXPERIMENT.md) to propose a study or report a replication.
- **Contributors** can follow the [review checklist](CONTRIBUTING.md) and [repository instructions](AGENTS.md).
- **Security reporters** should read [SECURITY.md](SECURITY.md) before sharing details.

When citing work in progress, include QSOL-IMC, the project title, the experiment identifier and the full Git commit SHA. For published results, also identify the exact evidence bundle used.

## Licence

[Mozilla Public License 2.0](LICENSE). External standards, test data and libraries retain their respective terms.
