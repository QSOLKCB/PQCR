"""PQCR-001B. Standalone, read-only witness for the two fixed PQCR contracts."""

import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys


VECTOR_SHA = "4ddfbbd7eba7fff4a671dc4983f06fdb9109b8c784da4929a4543f01414b54cb"
ATTEMPT_SHA = "a0e004986397aeec59c48438e20134772262b3a2350486b3bf32c3ceca633179"
SAMPLE = b"PQCR sample 01\n"
SUFFIX = b"  sample.txt\n"
SIZES = {"sample.txt": 15, "manifest.txt": 77, "public.key": 1952, "manifest.sig": 3309}
LIMIT = 65536


class Disagreement(Exception):
    """Only fixed labels and locally constructed case IDs may appear in diagnostics."""


def check(ok, label):
    if not ok:
        raise Disagreement(label)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path, limit=LIMIT):
    check(not path.is_symlink() and path.is_file(), "regular file required")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    check(len(data) <= limit, "file exceeds bound")
    return data


def inventory(folder, names):
    check(not folder.is_symlink() and folder.is_dir(), "directory required")
    check({p.name for p in folder.iterdir()} == set(names), "inventory differs")


# Independent writer for the v1 subset. Only locally constructed or digest-pinned
# records reach this writer. Stored reports are compared as opaque bytes.
ESCAPES = {chr(i): f"\\u{i:04x}" for i in range(32)}
ESCAPES.update(dict(zip('\b\t\n\f\r"\\', (r'\b', r'\t', r'\n', r'\f', r'\r', r'\"', r'\\'))))


def encode(value, depth=0):
    if value is None:
        return b"null"
    if type(value) is int and 0 <= value < 2**53:
        return str(value).encode("ascii")
    if type(value) is str:
        text = "".join(ESCAPES.get(c, c) for c in value)
        return ('"' + text + '"').encode("utf-8")
    check(depth < 12, "nesting limit")
    if type(value) is list:
        return b"[" + b",".join(encode(v, depth + 1) for v in value) + b"]"
    check(type(value) is dict and all(type(k) is str and k.isascii() for k in value),
          "outside JSON profile")
    pairs = (encode(k) + b":" + encode(value[k], depth + 1) for k in sorted(value))
    return b"{" + b",".join(pairs) + b"}"


def plan():
    rows = []
    for direction in ("AA", "AB", "BA", "BB"):
        for case, failure in (("original", None), ("changed-payload", "PAYLOAD_DIGEST"),
                              ("changed-manifest", "SIGNATURE"), ("unexpected-signer", "KEY_TRUST"),
                              ("missing-signature", "REQUIRED_INPUT")):
            rows.append(dict(id=f"PQCR-001.{direction}.{case}", case=case,
                             expected_signer=direction[0], verifier=direction[1],
                             expected_decision="REJECT" if failure else "ACCEPT",
                             expected_first_failure=failure))
    return dict(schema="pqcr.plan.v1", status="PLANNED", rows=rows)


def classify(expected, observed):
    if observed["status"] != "DECIDED":
        return observed["status"].lower()
    if (observed["decision"] == expected["expected_decision"] and
            observed["first_failure"] == expected["expected_first_failure"]):
        return "matched"
    return "mismatched"


def totals(rows):
    counts = dict(planned=len(rows), matched=0, mismatched=0, execution_error=0,
                  unsupported=0, unexecuted=0)
    for row in rows:
        counts[row["classification"]] += 1
    return counts


def ledger(folder):
    """Reconstruct the Unicode fixture, including unsuccessful observations."""
    raw = read(folder / "attempt.json")
    check(digest(raw) == ATTEMPT_SHA, "synthetic attempt differs")
    attempt = json.loads(raw)
    matrix = plan()
    results = []
    for expected, obs in zip(matrix["rows"], attempt["observations"], strict=True):
        check(expected["id"] == obs["id"], "synthetic case order differs")
        results.append(dict(expected, classification=classify(expected, obs)))
    manifest = digest(SAMPLE).encode("ascii") + SUFFIX
    artifacts = [dict(name=name, bytes=len(data), sha256=digest(data))
                 for name, data in (("sample.txt", SAMPLE), ("manifest.txt", manifest))]
    body = dict(schema="pqcr.receipt.v1", study_id="PQCR-001", scope="SYNTHETIC",
                self_hash_exclusion="receipt_identity", attempt=attempt,
                plan_sha256=digest(encode(matrix)), public_artifacts=artifacts,
                limitations=["A → B denotes a planned direction. No provider ran."],
                results=results, summary=totals(results))
    body["receipt_identity"] = digest(b"PQCR/receipt/v1\0" + encode(body))
    check(encode(body) == read(folder / "golden.json"), "ledger bytes differ")
    return body


def providers():
    # Use public verification APIs directly. No signing worker or private inputs.
    try:
        check(version("cryptography") == "50.0.0" and version("pqcrypto") == "0.3.4",
              "unsupported provider version")
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PublicKey
        from pqcrypto.sign import ml_dsa_65
    except (ImportError, OSError):
        raise Disagreement("providers unavailable") from None

    def openssl(key, message, signature):
        public = MLDSA65PublicKey.from_public_bytes(key)
        try:
            result = public.verify(signature, message, context=b"")
        except InvalidSignature:
            return False
        check(result is None, "malformed OpenSSL response")
        return True

    return {"A": openssl, "B": ml_dsa_65.verify}


def verify(fn, key, message, signature):
    try:
        answer = fn(key, message, signature)
    except NotImplementedError:
        raise Disagreement("unsupported provider operation") from None
    except Disagreement:
        raise
    except Exception:
        raise Disagreement("provider execution error") from None
    check(type(answer) is bool, "malformed provider response")
    return answer


def controls(vector_path, backends):
    raw = read(vector_path)
    check(digest(raw) == VECTOR_SHA, "vector set differs")
    cases = json.loads(raw)["cases"]
    results = []
    for label in "AB":
        for case in cases:
            values = (bytes.fromhex(case[k]) for k in ("pk", "message", "signature"))
            accepted = verify(backends[label], *values)
            observed = "ACCEPT" if accepted else "REJECT"
            check(observed == case["expected"], f"control differs {label} {case['tcId']}")
            results.append(dict(provider=label, source=case["source"], tcId=case["tcId"],
                                expected=case["expected"], observed=observed))
    return results


def load_inputs(folder, trust):
    inventory(folder, ("A", "B", "report.json"))
    check(not trust.resolve().is_relative_to(folder.resolve()), "external pins required")

    # Allow insignificant whitespace in the external pins.
    def unique(pairs):
        check(len(dict(pairs)) == len(pairs), "duplicate pin")
        return dict(pairs)

    pins = json.loads(read(trust).decode("utf-8"), object_pairs_hook=unique)
    check(type(pins) is dict and pins.keys() == {"A", "B"} and pins["A"] != pins["B"],
          "invalid pins")
    bundles = {}
    for label in "AB":
        directory = folder / label
        inventory(directory, SIZES)
        files = {k: read(directory / k, n) for k, n in SIZES.items()}
        check(all(len(files[k]) == n for k, n in SIZES.items()), "bundle length differs")
        check(files["sample.txt"] == SAMPLE and
              files["manifest.txt"] == digest(SAMPLE).encode("ascii") + SUFFIX,
              "pristine sample differs")
        check(digest(files["public.key"]) == pins[label], "key pin differs " + label)
        bundles[label] = files
    return pins, bundles


def specimen(bundles, signer, case):
    source = signer
    if case == "unexpected-signer":
        source = "B" if signer == "A" else "A"
    files = bundles[source].copy()
    if case == "missing-signature":
        files.pop("manifest.sig")
    elif case == "changed-manifest":
        files["manifest.txt"] = b"2" + files["manifest.txt"][1:]
    elif case == "changed-payload":
        files["sample.txt"] += b"\n"
    return files


def stages(files, pin, backend):
    """Evaluate lazily. The caller stops iteration at the first failed check."""
    yield "REQUIRED_INPUT", SIZES.keys() <= files.keys()
    key, sig = files["public.key"], files["manifest.sig"]
    payload, manifest = files["sample.txt"], files["manifest.txt"]
    yield "FILENAME_POLICY", (files.keys() == SIZES.keys() and
                              all(type(data) is bytes for data in files.values()) and
                              len(key) == 1952 and len(sig) == 3309 and
                              1 <= len(payload) <= 4096 and 1 <= len(manifest) <= 256)
    yield "KEY_TRUST", digest(key) == pin
    yield "SIGNATURE", verify(backend, key, manifest, sig)
    hex_digest = manifest[:64]
    yield "MANIFEST_FORMAT", (manifest[64:] == SUFFIX and
                              all(c in b"0123456789abcdef" for c in hex_digest))
    yield "PAYLOAD_DIGEST", digest(payload).encode("ascii") == hex_digest


def evaluate(expected, files, pin, backend):
    trace = []
    failure = None
    for name, passed in stages(files, pin, backend):
        trace.append(name)
        if not passed:
            failure = name
            break
    obs = dict(id=expected["id"], status="DECIDED", first_failure=failure,
               decision="ACCEPT" if failure is None else "REJECT")
    return dict(expected=expected, observed=obs, stages=trace,
                input_sha256={name: digest(data) for name, data in files.items()},
                classification=classify(expected, obs))


def archive(folder, trust, vectors, backends):
    pins, bundles = load_inputs(folder, trust)
    checks = controls(vectors, backends)
    matrix = plan()
    rows = []
    differences = []
    for expected in matrix["rows"]:
        signer = expected["expected_signer"]
        files = specimen(bundles, signer, expected["case"])
        try:
            row = evaluate(expected, files, pins[signer], backends[expected["verifier"]])
        except Disagreement as error:
            differences.append(f"{expected['id']} {error}")
            continue
        rows.append(row)
        if row["classification"] != "matched":
            differences.append(f"{expected['id']} observed {row['observed']['first_failure'] or 'ACCEPT'}")
    check(not differences, ", ".join(differences))
    report = dict(schema="pqcr.archive.v1", study_id="PQCR-001A", algorithm="ML-DSA-65",
                  mode="pure", context_hex="", pins_sha256=pins, controls=checks,
                  providers={"A": "cryptography-50.0.0/OpenSSL", "B": "pqcrypto-0.3.4/PQClean"},
                  vector_sha256=VECTOR_SHA, plan_sha256=digest(encode(matrix)),
                  rows=rows, summary=totals(rows))
    # The supplied report has no influence on which checks run or what they expect.
    recorded = read(folder / "report.json")
    rebuilt = encode(report)
    if recorded != rebuilt:
        index = next((i for i, (a, b) in enumerate(zip(recorded, rebuilt)) if a != b),
                     min(len(recorded), len(rebuilt)))
        # Locate a differing byte in the trusted reconstruction. Never print input text.
        for row in rows:
            chunk = encode(row)
            start = rebuilt.index(chunk)
            if start <= index < start + len(chunk):
                raise Disagreement(f"report differs at byte {index} near {row['expected']['id']}")
        raise Disagreement(f"report differs at byte {index}")
    return report


def comparison(record):
    raw = encode(record)
    result = dict(schema="pqcr.witness.v1", agrees_with=record["schema"],
                  bytes=len(raw), sha256=digest(raw), summary=record["summary"],
                  reader_sha256=digest(read(Path(__file__))))
    if "receipt_identity" in record:
        result.update(scope="SYNTHETIC", receipt_identity=record["receipt_identity"])
    else:
        rows = record["rows"]
        result.update(scope="PUBLIC_ARCHIVE", controls=len(record["controls"]),
                      accepted=sum(r["observed"]["decision"] == "ACCEPT" for r in rows),
                      rejected=sum(r["observed"]["decision"] == "REJECT" for r in rows),
                      signature_checks=sum("SIGNATURE" in r["stages"] for r in rows))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    public = commands.add_parser("archive")
    public.add_argument("--pins", type=Path, required=True)
    public.add_argument("--vectors", type=Path,
                        default=Path(__file__).resolve().parent.parent / "tests/vectors/ml-dsa-65.json")
    for command in (public, commands.add_parser("ledger")):
        command.add_argument("folder", type=Path)
        command.add_argument("--emit-report", action="store_true",
                              help="write exact reconstructed bytes only on agreement")
    args = parser.parse_args()
    try:
        if args.mode == "ledger":
            record = ledger(args.folder)
        else:
            record = archive(args.folder, args.pins, args.vectors, providers())
        data = encode(record) if args.emit_report else encode(comparison(record)) + b"\n"
        sys.stdout.buffer.write(data)
    except Disagreement as error:
        print("PQCR-001B:", error, file=sys.stderr)
        return 1
    except (OSError, ValueError, RecursionError, RuntimeError):
        print("PQCR-001B: input or runtime error", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
