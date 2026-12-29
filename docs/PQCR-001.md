# PQCR-001 — The signed archive

[Roadmap](../ROADMAP.md) · [Method](METHOD.md) · [Blank record](EXPERIMENT.md)

**Proposed study.** Can two implementations verify each other's signatures on the same research manifest, with no network access during verification?

The sample below is reproducible today. All signature outcomes are expectations for a future experiment. The study covers offline verification at the time of replay. Long-term key custody, revocation and trusted timestamps remain separate questions.

## Recreate the sample

Run this in a POSIX shell with GNU coreutils. It creates a temporary directory, prints the manifest and checks the file. It leaves the two public files in that directory for inspection.

```sh
(
    set -eu
    work=$(mktemp -d)
    cd "$work"
    printf 'Working directory: %s\n' "$work"
    printf 'PQCR sample 01\n' > sample.txt
    sha256sum sample.txt > manifest.txt
    cat manifest.txt
    sha256sum --check manifest.txt
)
```

Expected contents of `manifest.txt` follow. The line has two ASCII spaces before the filename and ends with one LF. The file contains exactly 77 bytes.

```text
13ff848cc7c6f51faef679254c9f91fc098b185972c291e74bce675010863f5a  sample.txt
```

The final check should print `sample.txt: OK`. Compare the generated line with the published line too. Regenerating both files from the same mistaken input could otherwise produce a passing check. Use this shell demonstration only with the locally generated sample.

## Proposed protocol

1. Choose two maintained implementations, A and B. Record versions, build options and underlying providers. If they share a backend, describe the result as wrapper interoperability.
2. Use pure ML-DSA-65 under [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final), an empty context and the exact bytes of `manifest.txt`. Exchange the raw public key (1,952 bytes) and detached signature (3,309 bytes) as specified in Table 2. Document any conversion required by the libraries.
3. Each signer generates a disposable key pair and signs the manifest once. Each bundle contains `sample.txt`, `manifest.txt`, `public.key` and `manifest.sig`. Pin each public key in a separate trusted test configuration before distributing the bundles. Identify the expected signer in that configuration. Retain only public material for replay.
4. Run each bundle through both verifiers offline. Check for all four files, compare the supplied public key with the expected key, verify the detached signature, then check the file against the authenticated manifest. Restrict the reader to the single literal filename `sample.txt` inside the test directory.
5. Apply each case below separately, starting from the original bundle each time. Record the first failed check and the final decision. Repeat from a clean directory using the saved public fixtures.

## Expected decisions

| Case | Single change | Expected first failure | Archive decision |
| --- | --- | --- | --- |
| Original | None | None | Accept |
| Changed payload | Append one LF to the sample only | File digest | Reject |
| Changed manifest | Change the first hex digit from `1` to `2` and keep the signature | Signature verification | Reject |
| Unexpected signer | Supply the other signer's valid bundle while keeping the expected signer fixed | Key trust | Reject |
| Missing signature | Omit the detached signature | Required input | Reject |

Record all five cases for A → A, A → B, B → A and B → B. This gives **20 planned observations**. A → B means A signs and B verifies. A provider error, missing capability or unexecuted case cannot count as an expected rejection.

[Print the planned matrix](../README.md#run-the-foundation-checks) to inspect the stable case IDs. The totals are four expected acceptances and sixteen expected rejections. Each future observation must preserve execution status separately from the archive decision and first failed check. Additional robustness cases belong in a separate suite.

## What to publish

Include the public fixtures, SHA-256 fingerprints of the pinned public keys and their source, provider identities, exact commands, the [experiment record](EXPERIMENT.md) and a row per observation. Keep private signing material out of the bundle. Replaying a saved signature tests agreement on the decision. Fresh signatures may differ in bytes.

Report disagreements even if only one direction fails. A complete agreement would apply to this fixture, these implementations and this parameter set. It would leave general conformance and production suitability untested.
