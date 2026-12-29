# Working in PQCR

These instructions apply throughout the repository. Read [README.md](README.md) and the relevant [roadmap](ROADMAP.md) entry before editing. Inspect the current branch and working tree first. Preserve unrelated edits.

## Scope

- Work on defensive integration, functional correctness, interoperability, reproducibility and measurement using established implementations.
- Keep experiments local and use synthetic data or public test fixtures with clear provenance. Keep production data, credentials, private keys and shared secrets out of the repository, logs and PRs.
- Separate library behaviour from the decisions made by PQCR's own software. Never describe a local result as certification, a security proof or approval for deployment.
- Keep changes on a topic branch. Leave merging, tagging, publishing and deployment to the maintainer unless explicitly requested.

## Tools

Prefer small, inspectable changes. For Python, prefer the standard library and `uv run`. Use `uv add` and commit the lockfile when a project needs dependencies. Prefer Bun for JavaScript tests if that tooling is introduced. Keep offline replay independent of hosted services. Document any one-time dependency acquisition separately.

## Evidence

1. Read the [method](docs/METHOD.md). Use the [record template](docs/EXPERIMENT.md) for an experiment.
2. Record the exact tested revision, commands, inputs and environment. Distinguish executed observations, expected outcomes and inferences.
3. Preserve unsuccessful runs. If a check cannot run, give the reason and limit the claim accordingly. Continue independent checks.
4. Check standards against the issuing body's publication and errata. Record the version used. Keep third-party attribution and the existing licence intact.

## Before handing over

For documentation, follow the [local checks](CONTRIBUTING.md#local-checks), inspect rendered Markdown and verify relative links and heading fragments. Keep mission IDs and status consistent across documents.

For executable changes, run the [foundation checks](README.md#run-the-foundation-checks) and the smallest relevant offline replay. Keep the [archived proposal](docs/archive/PQCR_ADVANCED_PLAN.md) unchanged. Report the commands, outcomes, skipped cases and remaining uncertainties. Never invent a build command, test count or CI result.
