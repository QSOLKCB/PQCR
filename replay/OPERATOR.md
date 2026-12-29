# PQCR-006 v1 operator instructions

Can a clean machine recover the PQCR-001A table and exact report? Use an operator alias suitable for publication. Keep your own dated notes about who ran the study, where the kit came from and how this machine differs. A local run or automated job cannot establish a second operator’s identity.

1. Obtain the ZIP digest and release manifest digest independently from the reviewed PQCR-006 study record. Check the ZIP with SHA-256 **before extraction or execution**. Extract only the matching file to a fresh directory called `kit`. The pinned manifest binds the witness, separate key pins, protocol, original observations, versions, public fixtures, notices and lockfile. An untrusted copy cannot supply its own trust anchor.
2. On a connected machine with Python 3.11+ and curl, run `python3 -I -B kit/wheels.py wheels`. Transfer the four wheels separately. You can reuse them on Linux x86-64 with glibc 2.34+, CPython 3.12 and uv. Leave the kit unchanged. The historical documents `protocol.md` and `study.md` retain their original repository-relative links.
3. From the parent directory, disconnect. Set `pin` to the trusted release.json SHA-256 and `operator` to your public alias. Use a fresh environment and a record directory outside the kit.

```sh
(
  set -eu
  python3 -I -B kit/run.py --sha256 "$pin" check
  uv venv --offline --no-cache --no-python-downloads --python 3.12 env
  uv pip install --offline --no-cache --no-index --find-links wheels \
    --only-binary :all: --require-hashes --python env/bin/python -r kit/requirements.txt
  env/bin/python -I -B kit/run.py --sha256 "$pin" run records --operator "$operator"
)
```

A run prints its record SHA-256 and comparison. Expect four controls, 20 matching rows including four acceptances, and 15,327 identical report bytes. Exit 1 preserves a disagreement or incomplete attempt. Exit 2 means the input, history or command failed validation. Keep the failing record. If setup fails before execution, retain the failed command and a redacted explanation separately.

4. Audit the record using its separately retained digest. Set `id` to the printed value. Audit checks stored claims and links without loading providers. It exits 1 for an intact unsuccessful run.

```sh
python3 -I -B kit/run.py --sha256 "$pin" audit records "$id"
```

5. To correct a run, repeat the run command with `--correct "$id" --reason SETUP` (or `RECHECK`). Keep every ancestor. The correction covers the full table. Disclose affected rows and explain the change in your notes. Send the record chain, digests, trusted revision, command, UTC date, environment differences and interpretation to the maintainer for review. Exclude private paths, credentials and raw diagnostics. A changed kit requires a separate release.
