"""PQCR-000B. Closed, synthetic PQCR-001 records and deterministic replay."""

import hashlib
import json
import re

from .excavation import CheckError, MANIFEST, SAMPLE
from .plan import matrix

MAX_BYTES = 65536
DOMAIN = b"PQCR/receipt/v1\x00"
STAGES = ("REQUIRED_INPUT", "KEY_TRUST", "SIGNATURE", "PAYLOAD_DIGEST",
          "FILENAME_POLICY", "MANIFEST_FORMAT")
REASONS = {
    "EXECUTION_ERROR": ("TIMEOUT", "PROVIDER_ERROR", "HARNESS_ERROR", "MALFORMED_OUTPUT"),
    "UNSUPPORTED": ("CAPABILITY_MISSING",),
    "UNEXECUTED": ("NOT_RUN", "INTERRUPTED"),
}
CATEGORIES = ("matched", "mismatched", "execution_error", "unsupported", "unexecuted")


def require(ok, message):
    if not ok:
        raise CheckError(message)


def _object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def _uint(token):
    require(token.isdecimal() and len(token) <= 16 and int(token) <= 2**53 - 1,
            "expected unsigned safe integer")
    return int(token)


def _profile(value, depth=0):
    if type(value) in (list, dict):
        require(depth < 12, "excessive JSON nesting")
    if type(value) is dict:
        for key, item in value.items():
            require(type(key) is str and key.isascii(), "expected ASCII field name")
            _profile(item, depth + 1)
    elif type(value) is list:
        for item in value:
            _profile(item, depth + 1)
    elif type(value) is int:
        require(0 <= value <= 2**53 - 1, "expected unsigned safe integer")
    elif type(value) is str:
        require(not re.search(r"[\ud800-\udfff]", value), "invalid Unicode scalar")
    else:
        require(value is None, "unsupported JSON value")


def canonical(value):
    """Restricted JCS domain. All property names are ASCII, all numbers exact."""
    _profile(value)
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def parse(raw):
    require(type(raw) is bytes and len(raw) <= MAX_BYTES, "invalid input size or type")
    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=_object,
                         parse_int=_uint, parse_constant=_uint, parse_float=_uint)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise CheckError("invalid UTF-8 JSON") from None
    _profile(obj)
    return obj


def _fields(obj, *keys):
    require(type(obj) is dict and obj.keys() == set(keys), "unexpected or missing fields")


def check_id(identity):
    require(type(identity) is str and re.fullmatch("[0-9a-f]{64}", identity),
            "invalid receipt identity")


def _classify(row, expected):
    require(type(row) is dict and row.get("id") == expected["id"],
            "missing, duplicate, unknown or out-of-order case")
    status = row.get("status")
    if status == "DECIDED":
        _fields(row, "id", "status", "decision", "first_failure")
        decision, stage = row["decision"], row["first_failure"]
        require((decision == "ACCEPT" and stage is None) or
                (decision == "REJECT" and stage in STAGES), "inconsistent decision")
        if (decision, stage) == (expected["expected_decision"], expected["expected_first_failure"]):
            return "matched"
        return "mismatched"
    _fields(row, "id", "status", "reason")
    require(type(status) is str and status in REASONS and row["reason"] in REASONS[status],
            "invalid execution status or reason")
    return status.lower()


def _build(attempt):
    _fields(attempt, "schema", "run_id", "correction", "observations")
    require(attempt["schema"] == "pqcr.synthetic-attempt.v1", "unsupported attempt schema")
    run_id = attempt["run_id"]
    require(type(run_id) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", run_id),
            "invalid public run ID")
    link = attempt["correction"]
    if link is not None:
        _fields(link, "parent", "reason")
        check_id(link["parent"])
        require(link["reason"] in ("TRANSCRIPTION", "STATUS", "STAGE"), "invalid correction reason")

    plan = matrix()
    observations = attempt["observations"]
    require(type(observations) is list and len(observations) == len(plan["rows"]),
            "one row required per planned case")
    counts = dict.fromkeys(CATEGORIES, 0)
    results = []
    for row, expected in zip(observations, plan["rows"], strict=True):
        category = _classify(row, expected)
        counts[category] += 1
        results.append({**expected, "classification": category})

    body = {
        "schema": "pqcr.receipt.v1",
        "study_id": "PQCR-001",
        "scope": "SYNTHETIC",
        "limitations": ["A → B denotes a planned direction. No provider ran."],
        "attempt": attempt,
        "plan_sha256": hashlib.sha256(canonical(plan)).hexdigest(),
        "public_artifacts": [
            {"name": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
            for name, raw in (("sample.txt", SAMPLE), ("manifest.txt", MANIFEST))
        ],
        "results": results,
        "summary": {"planned": len(results), **counts},
        "self_hash_exclusion": "receipt_identity",
    }
    identity = hashlib.sha256(DOMAIN + canonical(body)).hexdigest()
    return {**body, "receipt_identity": identity}


def seal(raw):
    """Produce canonical bytes from a validated synthetic attempt."""
    return canonical(_build(parse(raw)))


def verify(raw):
    """Rebuild all fields from the embedded attempt and local v1 contract."""
    received = parse(raw)
    require(type(received) is dict, "expected receipt object")
    expected = _build(received.get("attempt"))
    require(canonical(expected) == raw, "receipt differs from canonical replay")
    return expected
