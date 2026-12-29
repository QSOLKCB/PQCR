# PQCR-204 — THE SECOND TERRAIN

[Plan](../terrain/PLAN.md) · [Collector and reader](../terrain/study.py) · [Live bridge](../terrain/live.py) · [Tests](../tests/test_terrain.py) · [CI](../.github/workflows/terrain.yml) · [Roadmap](../ROADMAP.md)

**Question.** Can Ubuntu ARM64 recover the public package and match the Linux x86-64 observations when the native modules change? The [declared plan and tested code](https://github.com/QSOLKCB/PQCR/commit/66f0b573fef59eef7c499d5488920ca99c5003d4) precede the [first hosted ARM64 job](https://github.com/QSOLKCB/PQCR/actions/runs/52581587989/job/162699622540). The comparison uses the [PQCR-203 update](../evidence/PQCR-203/update.json) from base `35324fbf7bdbecf242bd9c245c8ae28689310a98`.

## Recorded results

**OBSERVED · 30 December 2026 Adelaide, 29 December UTC.** Each run used a clean handoff. The table counts the provider-free archive replay separately from fresh live calls.

| Return | Package | Protocol rows | Live archive v1 / v2 | Live KEM | Exit |
| --- | --- | ---: | ---: | ---: | ---: |
| [Debian 13 x86-64](../evidence/PQCR-204/control.json) | Verified | 52/52 | 20/20 · 32/32 | 24/24 | 0 |
| [Debian without preparation](../evidence/PQCR-204/blocked.json) | Verified | 52/52 | 52 unresolved | 24 unresolved | 1 |
| [Ubuntu 24.04 ARM64](../evidence/PQCR-204/arm64.json) | Verified | 52/52 | 20/20 · 32/32 | 24/24 | 0 |

Codex ran the Debian controls on AMD EPYC 9V45 with CPython 3.12.16 and uv 0.13.15. The target actor was `github-actions`, image `ubuntu-24.04-arm`, runner 2.338.2, Linux 7.0.0 and CPython 3.12.3. The CPU model was unavailable. CI staged only the listed files, ran an unprepared check, prepared wheels with pip, then repeated collection and verification with networking disabled. The first hosted live record was recovered from the job log and audited on x86-64 against SHA-256 `e5d7cf38093027ffcb5e653498ebeca4a1315910a4d088362c267cc294a6f3de`.

**DERIVED.** Each prepared run had 76 matches, zero mismatches, zero unsupported, zero execution failures and zero unresolved cases. In the deliberately unprepared control, the earlier layers still matched and all 76 live cases stayed unresolved. The [record index](../terrain/records.sha256) pins the three complete files, including their original run IDs and receipts.

## What was compared

1. **Package.** The [trusted verifier](../scripts/package.py) checks the [PQCR-202 transfer](PORTABLE_EVIDENCE.md) before import, stages it into a fresh temporary directory and verifies the restored tree again. Both checks cover the package identity, 66 payload members, six CBOM bindings, ledger, historical report and four replay records, including R1a's unsupported result and R1b's correction. Detached assurance is `NOT_PRESENT`. Invalid transfers stop before live execution.
2. **Protocol.** The reader regenerates the [registered](PROFILE_REGISTRY.md) mutations and evaluates stages using saved signature answers. It compares each canonical row with the retained observation and checks the ordered IDs and first failures against PQCR-203. The two table digests matched on both architectures. This layer invokes no live signature provider.
3. **Live.** The [pinned vector pair](../tests/vectors/NIST-NOTICE.txt) runs on both verifiers for each profile. The [archive probe](../src/pqcr/probe.py) records decisions and first failures. The separate [KEM worker](../kem/worker.py) uses fresh disposable inputs for AA, BB, AB and BA. Four originals agreed, eight changed-ciphertext or wrong-key comparisons disagreed, and twelve malformed inputs stopped at the declared guards. Only role outcomes enter the return. The [archive](SIGNED_ARCHIVE.md) and [KEM](SHARED_SECRETS.md) studies document the standards, vector provenance and errata limits.
4. **Implementation.** Both runs used cryptography 50.0.0 with OpenSSL 4.0.1 and pqcrypto 0.3.4 with PQClean. The OpenSSL binding and the two PQClean extensions each changed digest on ARM64. The CBOM records the observed modules, runtime, preparation file digest, profile identities and comparison against x86-64. The release versions stayed fixed. Run IDs and module hashes are allowed to differ.

The receipt binds the package, protocol, operator declaration, host and SHA-256 values of the CBOM, attempts and 76 classifications. Its identity hashes the ASCII domain `PQCR/terrain/v1`, a zero byte and the [canonical](LEDGER.md#canonical-bytes-and-identity) receipt excluding its own identity. Verification requires a separately supplied digest of the whole record and reconstructs the public comparisons. A failed worker never counts as a correct rejection. The five [roadmap categories](../ROADMAP.md#identity-and-compatibility-rules) keep unsupported capability distinct from a missing interpreter, disagreement or execution error.

## Operator handoff

For the hosted target, follow [PQCR-204-R2](INDEPENDENT_ARM64.md). The original [terrain workflow](../.github/workflows/terrain.yml) records automation even on manual dispatch. The commands below remain available for a direct handoff.

Use a trusted checkout for the tools and pins. The original ZIP contains the archive readers. The KEM scripts and the later reference travel alongside it. The [handoff script](../terrain/handoff.sh) copies only these public inputs and the terrain tools. Start at the checkout root. Keep the printed path and use the same shell. All preparation is separate from the offline run.

```sh
work=$(mktemp -d)
(
  set -eu
  echo "${work:?Missing work directory}"
  sh terrain/handoff.sh "$work/incoming"
  cd "$work/incoming"
  arch=$(uname -m)
  case "$arch" in aarch64|x86_64) ;; *) exit 2 ;; esac
  uv venv --python 3.12 "$work/providers"
  uv pip sync --python "$work/providers/bin/python" --only-binary :all: \
    --require-hashes "terrain/$arch.txt"
)
```

[ARM64](../terrain/aarch64.txt) is the selected Ubuntu target. [x86-64](../terrain/x86_64.txt) is a Linux control. With Python and all wheels cached, add `--offline` to both uv commands. The hosted lane uses the same wheel digests. Disconnect before collection. Set `operator` to your public alias. Do not use a credential or private identifier.

```sh
(
  set -eu
  cd "${work:?Set work to the printed path}/incoming"
  reader() { python3 -I -B -S terrain/study.py "$@"; }
  out=$(mktemp -d)
  echo "$out"
  rc=0
  reader run "$out/return.json" --operator "${operator:?Set your public operator alias}" \
    --python "$work/providers/bin/python" || rc=$?
  [ "$rc" -le 1 ] || exit "$rc"
  pin=$(sha256sum "$out/return.json" | cut -d' ' -f1)
  echo "$pin"
  audit=0
  reader verify "$out/return.json" --sha256 "$pin" || audit=$?
  [ "$audit" -eq "$rc" ] && [ "$rc" -eq 0 ]
)
```

Omit the entire `--python` option to repeat the blocked control. Exit 0 means the functional comparison matched, 1 retains a valid incomplete or different outcome, and 2 indicates invalid inputs, evidence or local execution setup. A matching x86-64 run remains a `CONTROL`. Output files are exclusive. Keep failed records and choose a new file for every retry.

Return only the reviewed `return.json`, its digest by a separate trusted channel, and an operator statement describing the host, preparation, isolation, revision and any deviations. A reviewer can run `python3 -I -B -S terrain/study.py verify return.json --sha256 "$pin"` in the trusted checkout. Audit all retained evidence with `uv run --offline --no-project python -I -B -S terrain/study.py check`. The latter succeeds only when the two successful records and the expected incomplete control agree.

## Limits

**Independent operation remains unverified.** The hosted run demonstrates functional agreement across the two recorded architectures. A separate operator must still return a reviewed result on the selected target for the roadmap release condition. A public alias, host fields and a matching digest cannot authenticate the operator or hardware. The study makes no inference about physical CPU speed, native execution versus emulation, build provenance, broader portability or security certification.
