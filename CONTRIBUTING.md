# Contributing to PQCR

[Project overview](README.md) · [Roadmap](ROADMAP.md) · [Security reporting](SECURITY.md)

Documentation corrections, new study proposals, replication reports and negative findings are welcome. For a small correction, open a focused pull request explaining the change. For a larger proposal, identify the question and the smallest observation that could answer it.

## Prepare a study

1. Choose a [mission](ROADMAP.md) or explain the new question. Identify the operation, named standard and implementation versions.
2. Copy the [record template](docs/EXPERIMENT.md) into the study directory. Keep expected behaviour separate from observed results.
3. Follow the [research method](docs/METHOD.md). Provide a local replay path and describe any prerequisites that must be acquired in advance.
4. Review the public files for secrets, personal data, redistribution rights and attribution. Cite the original source for external fixtures. Where redistribution is unclear, link to the source and describe how to verify the input.

## Local checks

From the repository root, review both staged and unstaged edits. Include new files in the review before submitting.

```sh
git status --short
git diff --check
git diff --cached --check
```

Preview changed Markdown. Follow each relative link, including heading fragments, and check external references against the original publication. If the [sample](docs/PQCR-001.md#recreate-the-sample) changes, run it in a fresh directory and compare the manifest bytes and digest with the documented values.

Run the [foundation checks](README.md#run-the-foundation-checks). For protocol or ledger changes, also [qualify and replay the synthetic schedule](README.md#run-the-glass-box). Review any digest difference before changing a frozen fixture. For archive changes, [prepare the optional wheels and replay](README.md#verify-the-signed-archive), then [run a fresh study](docs/SIGNED_ARCHIVE.md#repeat-with-new-keys). Preserve the original evidence. Use a local checkout of a donor only when checking its [selected source files](docs/EXCAVATION.md#verify-a-local-donor). Keep the preserved plan byte-identical and record amendments in the active documentation. State which checks you ran locally and which remain unverified.

## Submit for review

Use a topic branch targeting `main`. Give the reviewer a short description of the change, the relevant mission and the evidence behind any new claim. Include limitations and unexpected outcomes. Link related work and preserve credit for earlier contributions.

See [AGENTS.md](AGENTS.md) for repository conventions and [LICENSE](LICENSE) for the project's MPL-2.0 terms.
