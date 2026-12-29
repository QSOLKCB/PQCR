"""Declared expectations for PQCR-001. No observations are generated here."""

from itertools import product

CASES = (
    ("original", None),
    ("changed-payload", "PAYLOAD_DIGEST"),
    ("changed-manifest", "SIGNATURE"),
    ("unexpected-signer", "KEY_TRUST"),
    ("missing-signature", "REQUIRED_INPUT"),
)


def matrix():
    rows = []
    for signer, verifier in product("AB", repeat=2):
        for case, stage in CASES:
            rows.append({
                "id": f"PQCR-001.{signer}{verifier}.{case}",
                "expected_signer": signer,
                "verifier": verifier,
                "case": case,
                "expected_decision": "ACCEPT" if stage is None else "REJECT",
                "expected_first_failure": stage,
            })
    return {"schema": "pqcr.plan.v1", "status": "PLANNED", "rows": rows}
