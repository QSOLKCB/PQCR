# Security reporting

The [signed archive](docs/SIGNED_ARCHIVE.md) uses disposable research keys only. Keep the expected fingerprints under separate trusted control. Never provide real credentials or production keys. Keep all local outputs outside the allowlisted study tree. Use only synthetic inputs and non-sensitive public run IDs in [the ledger](docs/LEDGER.md). Keep a separate trusted copy of each identity. The ledger does not authenticate a producer. There are no supported production releases. Use synthetic inputs and disposable test keys for experiments.

[SHARED SECRETS](docs/SHARED_SECRETS.md) generates disposable keys internally. Keep the workers isolated. Never log local variables, private key bytes, shared values or their hashes. Share only the validated public report. Process exit does not guarantee memory erasure.

## Reporting a concern

For a harmless documentation error or a reproducibility question, open an issue with the affected path, commit SHA and expected behaviour.

For a sensitive finding, use **Security → Report a vulnerability** on GitHub if that option is available. Otherwise open a public issue asking the maintainers for a private reporting channel. Keep all technical details private until a channel is established. Report issues in an external library through that project's own security process.

In a private report, include the affected revision, environment, impact and a minimal description using synthetic data. Never send real credentials, private keys, shared secrets or unredacted production logs.

## Accidental disclosure

If private material has been published, stop distributing the affected artefact and alert the owner privately. Treat exposed credentials as compromised. The owner should revoke or rotate them promptly and coordinate removal of sensitive copies. A later commit alone cannot remove data from existing clones or history.
