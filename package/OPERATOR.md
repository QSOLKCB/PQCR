# PQCR-202 · Offline operator instructions

Use Python 3.11 or newer with the standard library. Obtain the trusted verifier
and the expected ZIP SHA-256 independently of the incoming package. Use the
reviewed verifier outside the package for the first check. Do not execute code
from an unchecked transfer. The ZIP and its restored directory use the same pin.

```sh
python3 -I -B -S package.py verify PQCR-202-v1.zip --sha256 "$pin" --restore restored
python3 -I -B -S package.py verify restored --sha256 "$pin"
```

The destination must be new. Expect PACKAGE_VERIFIED, six checked runs, four
historical records and detached assurance NOT_PRESENT for an unsigned transfer.
Two partial runs and the unsupported first attempt belong in the record.
To recheck the CBOMs in a verified copy, run
`python3 -I -B -S restored/scripts/cbom.py check`.
To rebuild the exact ZIP run
`python3 -I -B -S restored/scripts/package.py build rebuilt.zip`.

For optional detached verification use the prepared archive environment and
omit -S. Add --signature FILE --key FILE --key-sha256 HEX to verify.
Obtain the key fingerprint separately. A failed or unavailable requested
check returns nonzero and prevents restoration. Keep all sidecars outside
the package. A digest comparison alone does not establish the sender,
creation time or legal custody. Preserve earlier copies and corrections.

The source inventory covers public PQCR evidence through the PQCR-201 merge
at 7a1bd83e248b7c7ec8793bdcdf90704a1ea3ef24 and PQCR-202 packaging tools.
CITATION.cff identifies the original v1.0.0 software deposit only.
See LICENSE and tests/vectors/NIST-NOTICE.txt for terms and attribution.
