# Research invariants

[Foundation](EXCAVATION.md) · [Method](METHOD.md) · [Roadmap](../ROADMAP.md)

These are requirements for the named domains. The last column identifies the work that can establish evidence. Planned checks remain open. The [foundation tests](../tests/test_excavation.py) cover preparation. The [ledger tests](../tests/test_ledger.py) exercise synthetic receipts and corrections.

| ID | Domain and required property | Counterexample to retain | Evidence and owner |
| --- | --- | --- | --- |
| PQCR-INV-001 | Receipt identity binds every public field except the declared identity itself. | A limitation changes without changing the identity. | 000B · [golden bytes and tamper checks](LEDGER.md#canonical-bytes-and-identity) |
| PQCR-INV-002 | Planned cases equal matches + mismatches + execution errors + unsupported + unexecuted. | A missing observation disappears from the totals. | 000B · recompute all counts |
| PQCR-INV-003 | Provider failure cannot satisfy an expected rejection. | A timeout appears as an invalid signature. | 000C · [fault and error checks](../tests/test_glass.py). 004 · [compatibility classifications and rollback](../tests/test_migration.py) |
| PQCR-INV-004 | The expected key comes from a separate trusted source. | A different valid bundle supplies its own trust decision. | 000C checks the wrong synthetic signer against a separate pin. [001A](SIGNED_ARCHIVE.md) checks two real public keys against separately supplied fingerprints. |
| PQCR-INV-005 | Public output excludes private material. | A sentinel appears in a study file or diagnostic. | 000A checks fixed public inputs. 001A limits signing output to public keys and signatures and records stderr digests. [002](SHARED_SECRETS.md) isolates each exchange and [tests](../tests/test_kem.py) check sentinel exclusion and diagnostic suppression. |
| PQCR-INV-006 | Offline replay needs no network access. | A missing local input triggers a download. | CI isolates the test suite and full synthetic qualification and replay. 001A isolates signing and replay after wheel preparation. [004](PROVIDER_MIGRATION.md) repeats the provider switch and rollback offline. [001B](INDEPENDENT_WITNESS.md) runs the second reader in a fresh directory with network access disabled in CI. 002 repeats exchanges and checks a clean copy offline. |
| PQCR-INV-007 | Timings must reference a matching functional result. | A faster run skipped work. | [003](VERIFICATION_COST.md) checks all six pairings before timing. Each worker repeats its controls and checks every measured result. [Tests](../tests/test_cost.py) exercise failed gates and altered samples. |
| PQCR-INV-008 | Each planned ID occurs once. The observation ID set must exactly match the plan. | Twenty rows contain one duplicate and one omission. | 000A tests planned IDs. 000B checks the exact ordered IDs of synthetic observations. |
| PQCR-INV-009 | Independent writers encode the same admitted record as identical canonical bytes. | A Unicode arrow is escaped by one writer and emitted as UTF-8 by another. | [001B](INDEPENDENT_WITNESS.md) independently regenerates the 000B Unicode fixture and 001A archive report. [Tests](../tests/test_witness.py) detect equivalent JSON with different bytes. |
| PQCR-INV-010 | Enabling diagnostics preserves decisions, first failures and execution states. | Logging changes the handling of an error. | 000C · [1,110 byte-identical diagnostic pairs](GLASS_BOX.md#local-qualification-record) |

## Why a rejection needs a stage

A changed payload and a changed manifest should both be rejected. The first should reach the file digest check. The second should fail at signature verification. A single rejection bit loses that distinction. Keep the decision, first failing stage and execution status separate, then compare with the declared expectation. A provider that timed out supplied no cryptographic decision.
