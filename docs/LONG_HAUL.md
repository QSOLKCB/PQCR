# PQCR-202A — THE LONG HAUL

[Roadmap](../ROADMAP.md) · [Package specification](PORTABLE_EVIDENCE.md) · [Runner](../scripts/long_haul.py) · [Raw attempts](../evidence/PQCR-202A/cycles.jsonl) · [Summary](../evidence/PQCR-202A/summary.json)

**Question.** Can repeated construction, local transfer, diagnostic tracing and interrupted writes preserve the identity and history of the PQCR-202 package? One accepted alteration, one lost attempt or one unexplained difference rules out qualification.

## Repeat the qualification

Use a Linux checkout with Python 3.11+ already installed. The standard library is sufficient. From the repository root, audit the retained run with the following command.

```sh
uv run --offline --no-project python -I -B -S scripts/long_haul.py check
```

The audit verifies the frozen input and recomputes the expected records and summary. To exercise the filesystem and interrupt workers again, run the complete schedule in a new directory. Keep the printed path for inspection even if a step fails.

```sh
(
  set -eu
  work=$(mktemp -d)
  echo "$work/run"
  uv run --offline --no-project python -I -B -S scripts/long_haul.py qualify "$work/run"
  uv run --offline --no-project python -I -B -S scripts/long_haul.py check "$work/run"
  cmp evidence/PQCR-202A/cycles.jsonl "$work/run/cycles.jsonl"
  cmp evidence/PQCR-202A/summary.json "$work/run/summary.json"
)
```

Exit 0 means `QUALIFIED`. Exit 1 means a recorded run failed qualification. Exit 2 indicates invalid input, an inconsistent record or a setup failure. A fresh run refuses an existing destination. Retain failed directories and use a new path for each repeat. [CI](../.github/workflows/long-haul.yml) repeats these steps with networking disabled. Run the [regression controls](../tests/test_long_haul.py) separately with `uv run --offline --no-project python -I -B -S -m unittest discover -s tests -p test_long_haul.py -v`.

## Experiment record

**OBSERVED · PQCR-202A, synthetic run 1.** Codex, 29 December 2026 UTC (30 December in Adelaide). Debian 13 x86-64, AMD EPYC 9V45, uv 0.13.15, CPython 3.12.16. Base commit `bb30d0522bbc85cf99908bb52fadcaa8a0f7a255` with the new runner below. The [package reader](../scripts/package.py) and all previous evidence are unchanged.

| Reference | SHA-256 |
| --- | --- |
| [Runner](../scripts/long_haul.py) | `205e7c87133c0e209939f856dea2c0fe2c0efa50f8794c066be64a2e565e12f1` |
| [615,825-byte ZIP](../evidence/PQCR-202/PQCR-202-v1.zip) | `0590064e9be5333a98866b976300ae1a4bd4db6f1a00fa39841c66a0a22bac07` |
| Package identity | `69a7f3bb3e7587ba49703d126d8018fd477c0654ac2c32a74b62488bf71c247d` |
| [3,300 JSON lines](../evidence/PQCR-202A/cycles.jsonl) | `c7a305ef300fcf966e2d938e5f35bacb2d0fd2c4a14732e458d1cba89dd059af` |

The schedule runs construction, transfer and parity in that order for 1,000 rounds. Every tenth round adds a recovery and a mutation. The runner verifies the complete package with its embedded readers before and after the schedule. Individual cycles exercise the following operations against that baseline.

| Cycle type | Expected | Observed |
| --- | --- | --- |
| Construction | Vary insertion order, check all 66 sources, rebuild the manifest and ZIP. Both identities must match. | 1,000/1,000 matched. |
| Transfer and restore | Write and copy the ZIP, check its digest, restore into a fresh tree, read back every member and repack. | 1,000/1,000 matched both digests. |
| Diagnostic parity | Compare plain and traced decisions, first rejection or accepted identity, and the expected stage trace. | 250 original cases accepted. The 250 extra, 250 missing and 250 changed inputs were rejected in both modes. |
| Recovery | Reject the incomplete copy, then retry from the original in a separate directory. Check the fragment again after recovery. | 100/100 restored, with all fragments unchanged. |
| Historical mutation | Recompute the affected metadata and package identity, then require the intended rejection from the reader. | 100 distinct ZIPs rejected at their expected checks. |

**Total** — 3,200 matched, zero mismatches, zero execution errors, zero unsupported and zero unexecuted. Qualification and audit both exited 0. A clean export on the same host with CPython 3.13.5 reproduced both files byte for byte. Historical unsupported and partial results remain in the package.

## Recovery and mutation controls

Each recovery cycle interrupts a disposable child at a predetermined byte or member boundary. The ZIP worker flushes and synchronises its prefix. The restore worker stops between member writes. Each path has 25 cooperative exits (75) and 25 self-terminations by SIGKILL (parent observes −9). The parent checks the fragment against the original transport pin. All 50 truncated ZIPs failed with `TRANSPORT_PIN`. Incomplete trees failed with `MISSING_OR_SPECIAL` (27) or `CLOSURE` (23).

The parent flushes attempt 1 before starting attempt 2. For example, cycle 31 records the first ZIP stop and the retry separately. The checkpoint and fragment digest remain in the log after temporary files are removed. A directory fragment is hashed as a deterministic ZIP of the written members.

Ten changes apiece target the ledger, original report, R1a, R1b, R2, R3 and partial CBOM. All 70 failed at `SOURCE_BYTES`. Another ten each failed at `MISSING_PARENT`, `CORRECTION_CYCLE` and `EVIDENCE_LINKS`. These controls pass the changed packages directly to the reader so the outer transport pin cannot mask the rejection stage.

## Qualification rules

Each line identifies the cycle, lane, sample, attempt and result. The audit checks the exact order and encoding, recomputes expected values and compares the complete summary, including the source and log digests. Qualification requires all five counts, 25 recoveries per mode and 100 different rejected mutations. Missing, duplicated, extra or reordered rows invalidate the record. An unexpected result remains a failure even after a successful retry. The runner records the first discrepancy and continues independent cycles when possible.

The three counters cover missing or different restored bytes or fragments (`silent_loss`), unexpected acceptance (`undeclared_acceptance`) and other outcome differences (`unexplained_drift`). All were zero.

**Scope.** This measures local package handling and recovery by a fresh copy from an intact source. It leaves power loss, failure of the parent process, durability over time and independent transfer to a different platform untested. The log supports reproducible comparison. It cannot authenticate its author or establish that a claimed run took place. No live providers, detached signatures, benchmarks or new cryptographic claims are involved.
