"""PQCR-000C. In-memory protocol over public, deliberately fake tokens."""

from dataclasses import dataclass
import hashlib
import re

from .excavation import MANIFEST, SAMPLE
from .plan import matrix
from .receipt import require

# The trust configuration is selected by the plan, never by the bundle.
PINS = {"A": b"A" * 1952, "B": b"B" * 1952}
TOKENS = {"A": b"a" * 3309, "B": b"b" * 3309}
REQUIRED = {"sample.txt", "manifest.txt", "public.key", "manifest.sig"}
MAX_PAYLOAD = 4096
MAX_MANIFEST = 256


@dataclass(frozen=True)
class SimulatedProvider:
    """Both labels share one simulator. No keys, signing or external processes."""

    label: str
    mode: str = "normal"

    def verify(self, key, manifest, signature):
        if self.mode == "unsupported":
            raise NotImplementedError
        if self.mode == "timeout":
            raise TimeoutError
        if self.mode == "error":
            raise OSError
        if self.mode == "malformed":
            return b"invalid response"
        if self.mode == "reject":
            return False
        require(self.mode == "normal" and self.label in PINS, "unknown simulator setting")
        return manifest == MANIFEST and any(
            key == PINS[name] and signature == TOKENS[name] for name in PINS
        )


def bundle(signer, case):
    """Build each case from a fresh four-entry map. Never open a supplied name."""
    require(signer in PINS, "invalid signer")
    source = signer
    if case == "unexpected-signer":
        source = "B" if signer == "A" else "A"
    files = {"sample.txt": SAMPLE, "manifest.txt": MANIFEST,
             "public.key": PINS[source], "manifest.sig": TOKENS[source]}
    if case == "changed-payload":
        files["sample.txt"] += b"\n"
    elif case == "changed-manifest":
        files["manifest.txt"] = b"2" + MANIFEST[1:]
    elif case == "missing-signature":
        del files["manifest.sig"]
    else:
        require(case in ("unexpected-signer", "original"), "unknown synthetic case")
    return files


def _decision(stage=None):
    return {"status": "DECIDED", "decision": "REJECT" if stage else "ACCEPT",
            "first_failure": stage}


def evaluate(files, trusted_key, provider, *, trace=None):
    """Return only ledger fields. Optional diagnostics contain stage names only."""
    def enter(stage):
        if trace is not None:
            trace.append(stage)

    enter("REQUIRED_INPUT")
    if not REQUIRED.issubset(files):
        return _decision("REQUIRED_INPUT")
    enter("FILENAME_POLICY")
    if set(files) != REQUIRED or any(type(data) is not bytes for data in files.values()):
        return _decision("FILENAME_POLICY")
    key, signature = files["public.key"], files["manifest.sig"]
    payload, manifest = files["sample.txt"], files["manifest.txt"]
    if (len(key) != 1952 or len(signature) != 3309 or
            not 0 < len(payload) <= MAX_PAYLOAD or not 0 < len(manifest) <= MAX_MANIFEST):
        return _decision("FILENAME_POLICY")
    enter("KEY_TRUST")
    if key != trusted_key:
        return _decision("KEY_TRUST")
    enter("SIGNATURE")
    try:
        accepted = provider.verify(key, manifest, signature)
    except NotImplementedError:
        return {"status": "UNSUPPORTED", "reason": "CAPABILITY_MISSING"}
    except TimeoutError:
        return {"status": "EXECUTION_ERROR", "reason": "TIMEOUT"}
    except OSError:
        return {"status": "EXECUTION_ERROR", "reason": "PROVIDER_ERROR"}
    if type(accepted) is not bool:
        return {"status": "EXECUTION_ERROR", "reason": "MALFORMED_OUTPUT"}
    if not accepted:
        return _decision("SIGNATURE")
    enter("MANIFEST_FORMAT")
    if not re.fullmatch(rb"[0-9a-f]{64}  sample\.txt\n", manifest):
        return _decision("MANIFEST_FORMAT")
    enter("PAYLOAD_DIGEST")
    if hashlib.sha256(payload).hexdigest().encode("ascii") != manifest[:64]:
        return _decision("PAYLOAD_DIGEST")
    return _decision()


# Exercise failures on inputs whose ordinary decision would be REJECT.
FAULTS = {
    "PQCR-001.AA.original": "reject",
    "PQCR-001.AA.changed-manifest": "unsupported",
    "PQCR-001.AB.changed-manifest": "timeout",
    "PQCR-001.BA.changed-manifest": "malformed",
    "PQCR-001.BB.changed-manifest": "error",
}


def attempt(run_id, scenario="control", *, diagnostics=False):
    require(scenario in ("control", "faults", "interrupted"), "unknown scenario")
    observations, traces = [], {}
    for index, row in enumerate(matrix()["rows"]):
        case_id = row["id"]
        signer = row["expected_signer"]
        trace = [] if diagnostics else None
        if scenario == "interrupted" and index >= 7:
            outcome = {"status": "UNEXECUTED", "reason": "INTERRUPTED"}
        else:
            mode = FAULTS.get(case_id, "normal") if scenario == "faults" else "normal"
            adapter = SimulatedProvider(row["verifier"], mode)
            outcome = evaluate(bundle(signer, row["case"]), PINS[signer], adapter, trace=trace)
        observations.append({"id": case_id, **outcome})
        if diagnostics:
            traces[case_id] = trace
    return {"schema": "pqcr.synthetic-attempt.v1", "run_id": run_id,
            "correction": None, "observations": observations}, traces
