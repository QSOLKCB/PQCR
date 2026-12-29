# PQCR-003 — THE COST OF VERIFICATION

[Offline commands](../README.md#measure-verification-cost) · [Retained report](../evidence/PQCR-003/report.json) · [Runner](../cost/bench.py) · [Tests](../tests/test_cost.py)

**QSOL-IMC · 29 December 2026 UTC · Executed and audited.** How much of an archive check depends on the signature family? We compared ML-DSA-65 and SLH-DSA-SHA2-192s on identical resident inputs. We expected a larger signature and a longer median signature check for the selected SLH-DSA profile. A smaller encoding or a lower median on any workload would call that prediction into question.

## Observed results

The 28 controls matched. All six workers completed both scopes with no failed or discarded measured samples. Times below are microseconds, in **median / p95 / p99** order. Each workload link opens its raw nanosecond samples. The last column gives the peak resident set of the entire worker in KiB.

| Workload and samples | Algorithm | Signature only (µs) | Archive (µs) | Peak KiB |
| --- | --- | ---: | ---: | ---: |
| [Small](../evidence/PQCR-003/ML-DSA-65.small.json) | ML-DSA-65 | 124.207 / 176.103 / 216.104 | 132.618 / 176.945 / 206.910 | 13,528 |
| [Small](../evidence/PQCR-003/SLH-DSA-SHA2-192s.small.json) | SLH-DSA-SHA2-192s | 382.323 / 604.025 / 804.846 | 379.098 / 588.191 / 795.542 | 13,476 |
| [Medium](../evidence/PQCR-003/ML-DSA-65.medium.json) | ML-DSA-65 | 126.449 / 213.840 / 547.560 | 637.786 / 925.126 / 1,676.312 | 14,552 |
| [Medium](../evidence/PQCR-003/SLH-DSA-SHA2-192s.medium.json) | SLH-DSA-SHA2-192s | 355.853 / 434.981 / 516.734 | 857.615 / 970.564 / 1,065.376 | 14,508 |
| [Large](../evidence/PQCR-003/ML-DSA-65.large.json) | ML-DSA-65 | 127.001 / 166.750 / 205.067 | 4,091.319 / 4,417.347 / 4,801.993 | 21,724 |
| [Large](../evidence/PQCR-003/SLH-DSA-SHA2-192s.large.json) | SLH-DSA-SHA2-192s | 379.779 / 462.993 / 594.090 | 4,425.440 / 5,093.139 / 7,181.938 | 21,676 |

| Raw encoding | Public key | Detached signature | Combined |
| --- | ---: | ---: | ---: |
| ML-DSA-65 | 1,952 B | 3,309 B | 5,261 B |
| SLH-DSA-SHA2-192s | 48 B | 16,224 B | 16,272 B |

On this host, the median archive check for SLH-DSA took about 2.86 times as long on the small workload and 1.08 times as long on the large one. Both large checks hash the same 8 MiB. The relative gap narrowed as that common work grew. These are ratios of separate medians. They cannot isolate the exact cost of hashing. Sampling noise can put one scope's median slightly below the other's, as in the small SLH-DSA row.

The SLH-DSA public key was 1,904 bytes smaller and its signature was 12,915 bytes larger. A deployment that already holds a public key would pay only the signature cost per manifest. Neither signature scheme produces a ciphertext.

## Workload and correctness

The [corpus](../cost/corpus.py) generates the payloads before timing. Each manifest line is the lowercase SHA-256 of the corresponding bytes, two spaces, the literal filename and LF. All payloads and manifests are public.

| Profile | Files in memory | Signed bytes |
| --- | --- | ---: |
| Small | Only the [001A manifest](../studies/PQCR-001/public/manifest.txt). No payload check. | 77 |
| Medium | 16 files named `part-00.bin` through `part-15.bin`. Each contains its zero-based index byte repeated 65,536 times. | 1,248 |
| Large | `large.bin` contains bytes 0 through 255 in order, repeated 32,768 times. | 76 |

Each family signs those same three manifests. The test fixtures in `cost/fixtures/` contain two raw public keys and six detached signatures. We generated a disposable key per family with OpenSSL 3.5.10 `genpkey`, exported the public key with `pkey -pubout` and signed each manifest with `pkeyutl -sign -rawin` and the default empty context. Private key material stayed in the generation process and local pipes. The reader requires only the public files. The corpus pins all eight files by length and SHA-256.

The [verification binding](../cost/evp.py) uses system `libcrypto.so.3`, the default provider and the one-shot EVP interface with no external digest. We used [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) and [FIPS 205](https://csrc.nist.gov/pubs/fips/205/final), both published 13 August 2024. The publication pages were checked on 29 December 2026. FIPS 204 lists potential updates dated 31 July 2026. The study uses the published interfaces and makes no certification or exhaustive errata claim. We selected the compact SHA2-192s variant to examine signature size alongside verification cost. The results apply to these two parameter sets.

Before timing, the runner checks the following outcomes across both families and all three workloads.

- The original must pass the public key pin, signature and any payload checks.
- A changed manifest or changed signature must fail signature verification.
- A changed public key must fail the trust check before signature verification.
- For medium and large archives, replacing the first payload with an empty file must fail the payload digest check.

This yields six original and 22 negative controls. A provider error cannot count as an expected rejection. A failed preflight prevents timing and leaves a failure record. Each [worker](../cost/measure.py) repeats its own controls. If it fails, the runner retains available raw results, continues with other workers and withholds the aggregate report. A timeout or abrupt process exit may leave only a status for that worker.

## Measurement method

One serial Python process per pairing runs in the order shown in the table. Each scope gets 10 warm-ups and then 201 measured operations, with the order of the two scopes alternating each round. No adaptive stopping, outlier trimming or retries. Each worker has a 120-second limit. A failed verification stops that worker. The clock is Python's monotonic `perf_counter_ns`. All 2,412 measured operations returned success.

- **Signature only** starts with an imported public key. Time includes Python dispatch, EVP context allocation, initialisation, one-shot verification and context release.
- **Archive** starts with the resident raw key, detached signature, manifest and any payloads. Time includes checking the public key pin, importing and releasing the key, signature verification, rebuilding the manifest from the payloads and comparing it when payloads are present.
- Both scopes exclude startup, disk I/O, corpus construction, key generation and signing. The archive scope measures a complete verification of the defined in-memory workload. It excludes persistence, transport and producer costs.
- For percentile p, sort the samples and take one-based rank `ceil(p × 201 / 100)`. The median, p95 and p99 use ranks 101, 191 and 199. The p99 estimate is the third-highest observation and is sensitive to scheduling.
- Linux `/proc/self/status` supplies `VmHWM` after both scopes. It includes Python, native code, payloads, setup and controls. It cannot distinguish individual allocations or attribute small RSS differences to a signature implementation.

## Reproduction and limits

The [tested implementation](https://github.com/QSOLKCB/PQCR/commit/289273bb2480d6eb87a1b7c97a34ff335b1f1a3e) is based on [merged PQCR-002](https://github.com/QSOLKCB/PQCR/commit/5520c07c83527c07797dee7331913a85fa88e4bc). We ran the [README commands](../README.md#measure-verification-cost) from the repository root on Debian 13 x86-64, AMD EPYC 9V45, CPython 3.13.5, OpenSSL 3.5.10. One thread ran with the inherited CPU allowance 0–8. No core was pinned. The report records the kernel, time, CPU and compiler flags reported by OpenSSL. Frequency scaling and other host activity were uncontrolled.

The retained report SHA-256 is `27e191cf4d6fc110bf4f5a83f3d083823ae3464918e29b286ba30a1c5db8998c`. Obtain this digest from a trusted revision. The audit regenerates workload descriptors, checks the raw file hashes and recorded controls, recomputes every percentile and compares the canonical report bytes. A separate clean export passed the controls, collected a fresh run and verified its copy. A new run has its own digest. Keep it separately for later checks.

The [CI workflow](../.github/workflows/cost.yml) runs live controls and audits the retained data offline. Manual dispatch also collects fresh samples. Exit 0 indicates success, 1 indicates an input, execution or evidence failure and 2 indicates incorrect arguments. Timing and memory have no CI thresholds. A historical audit cannot establish that another machine will observe the same costs.
