"""PQCR-203. Fixed workloads and provider-free derivation of one phase."""
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]
from pqcr import archive, cbom, profiles
from pqcr.excavation import pinned_bytes, read_public
from pqcr.receipt import canonical, parse, require

PHASES = ("baseline", "update", "rollback")
NAMES = (profiles.V1, profiles.V2)
KEM = "ML-KEM-768"
DSA = "ML-DSA-65"
KEM_PIN = "5db7c6292a4c72ff971f4b0e495c14441bae6c4a2071fd1af3fdd99e7c06871d"
PINS = {"baseline": "106da976c23771015b04bc051c2945d7a6678b6fad9de62747981897b85ad673",
        "update": "12532594461e68005f39e11e9c789e925b081f9e62a701decf648e1eb7b369eb"}
OPENSSL = {
    "baseline": ("48.0.0", "OpenSSL 4.0.0 14 Apr 2026",
                 "5156c422f65c5f911be1cbda8ebdc886e13b44bef884365fddc39b9fcd0329e6"),
    "update": ("50.0.0", "OpenSSL 4.0.1 9 Jun 2026",
               "613ec570594be2691ce18fe8aa51aa4716584c0e586ec97dd790c4b9757b5a83"),
}
PQCLEAN = {
    DSA: ("PQCLEAN_MLDSA65_CLEAN", "9d854e633ec04c2640fa71ee07591456445f131b1205ccd2a478b421f902f59e"),
    KEM: ("PQCLEAN_MLKEM768_CLEAN", "ec7d74591ec4c08b45c9e0149d7e638d5921bc31a915ebd94c2d80145a927abc"),
}
METADATA = {
    "baseline": "43f08e5fe52da6c825e5ee189bd985ee1537860020332dcbcbc5da5679dec906",
    "update": "d4e345f82cb783877d73261f00303577cdf20d13229176c2d03a0a5603cb3ab5",
    "B": "3cc0d35b107fc84c73f54ef3dcd1f8a343c98fa5f717e2ab985b9ea5b35325f7",
}
MATCH = "SUPPORTED_AND_MATCHED"
DIFFERENT = "SUPPORTED_BUT_DIFFERENT"
UNSUPPORTED = "EXPLICITLY_UNSUPPORTED"
FAILED = "EXECUTION_FAILED"
UNKNOWN = "UNRESOLVED"
CLASSES = (MATCH, DIFFERENT, UNSUPPORTED, FAILED, UNKNOWN)
ERRORS = ("PROVIDER_ERROR", "MALFORMED_OUTPUT", "TIMEOUT", "WORKER_FAILED", "IDENTITY_DRIFT")
ABSENT = "ENVIRONMENT_UNAVAILABLE"
SKIP = "CONTROL_BLOCKED"
VECTORS = ["ACCEPT", "REJECT"]
WARMUP, SAMPLES = 3, 30


def build(phase):
    return "update" if phase == "update" else "baseline"


def reference(phase, algorithm, label):
    if label == "A":
        version, backend, native = OPENSSL[build(phase)]
        return dict(package="cryptography", version=version, backend=backend, native_sha256=native)
    backend, native = PQCLEAN[algorithm]
    return dict(package="pqcrypto", version="0.3.4", backend=backend, native_sha256=native)


def corpus():
    registry = profiles.registry(ROOT / "profiles")
    history = parse(pinned_bytes(ROOT, "evidence/PQCR-002/report.json", KEM_PIN))
    kem = [{k: row[k] for k in ("id", "case", "key_generator", "encapsulator", "decapsulator", "expected")}
           for row in history["rows"]]
    return registry, kem


def declaration(phase, registry, kem):
    selected = build(phase)
    raw = pinned_bytes(ROOT, f"agility/{selected}.txt", PINS[selected])
    wheels = {}
    for line in raw.decode("ascii").splitlines():
        name, pin = line.split("==")
        version, sha = pin.split(" --hash=sha256:")
        wheels[name] = dict(version=version, sha256=sha)
    sources = set(cbom.SOURCES) | {"agility/" + n + ".py" for n in ("protocol", "study", "worker")}
    sources.update(("witness/verify.py", "kem/worker.py"))
    return dict(build=selected, requirements_sha256=PINS[selected], wheels=wheels,
                sources={n: archive.digest(read_public(ROOT, n, 65536)) for n in sorted(sources)},
                archive_profiles={name: registry[name][0]["profile_identity"] for name in NAMES},
                report_sha256=profiles.REPORT, admission_sha256=profiles.ADMISSION,
                vectors_sha256=archive.VECTOR_SHA, kem_report_sha256=KEM_PIN,
                kem_profile_sha256=cbom.sha(dict(algorithm=KEM, encoding="raw", roles=kem)))


def blocked(info, controls):
    if isinstance(info, str):
        return info
    if controls != VECTORS:
        return next((code for code in controls if code in ERRORS or code == "UNSUPPORTED"), SKIP)
    return None


def kem_block(providers, row):
    statuses = [providers[k] for k in (row["key_generator"], row["encapsulator"])]
    return next((s for s in statuses if s in ERRORS),
                "UNSUPPORTED" if "UNSUPPORTED" in statuses else None)


def classify(expected, *answers):
    if any(a in ERRORS for a in answers):
        return FAILED
    if "UNSUPPORTED" in answers:
        return UNSUPPORTED
    if SKIP in answers or ABSENT in answers:
        return UNKNOWN
    return MATCH if all(a == expected for a in answers) else DIFFERENT


def timing(sample, eligible):
    if not eligible:
        require(sample is None, "unqualified timing")
        return
    require(type(sample) is dict and sample.keys() == {"status", "ns"}, "timing fields")
    values = sample["ns"]
    require(type(values) is list and all(type(v) is int and v > 0 for v in values), "invalid time")
    require((sample["status"] == "COMPLETE" and len(values) == SAMPLES) or
            (sample["status"] in ERRORS + ("DIFFERENT", "UNSUPPORTED") and len(values) < SAMPLES),
            "timing status")


def validate(raw, phase):
    if "error" in raw:
        require(raw == {"error": raw["error"]} and raw["error"] in ERRORS + (ABSENT,), "phase failure")
        return
    require(raw.keys() == {"environment", "providers", "controls", "archive", "kem", "timings"},
            "phase fields")
    cbom.validate_environment(raw["environment"])
    require(raw["environment"]["isolated"] == 1, "runtime")
    require(raw["providers"].keys() == {DSA, KEM}, "algorithms")
    for algorithm, pair in raw["providers"].items():
        require(pair.keys() == {"A", "B"}, "provider labels")
        for label, info in pair.items():
            require(info == reference(phase, algorithm, label) or info in ERRORS + ("UNSUPPORTED",),
                    "provider identity")
            if isinstance(info, dict):
                pin = METADATA[build(phase) if label == "A" else "B"]
                require(raw["environment"]["metadata_sha256"][label] == pin, "distribution drift")
    require(raw["controls"].keys() == {"A", "B"}, "control labels")
    for label, answers in raw["controls"].items():
        available = isinstance(raw["providers"][DSA][label], dict)
        require(type(answers) is list and len(answers) == (2 if available else 0)
                and all(a in VECTORS + list(ERRORS) + ["UNSUPPORTED"] for a in answers), "controls")
    require(raw["timings"].keys() == set(NAMES), "timing profiles")


def phase_record(run, phase, raw, inputs):
    registry, kem = inputs
    validate(raw, phase)
    error = raw.get("error")
    observed = {"error": error} if error else {k: raw[k] for k in ("environment", "providers")}
    bill = dict(schema="pqcr.agility-cbom.v1", run_id=run, phase=phase,
                declared=declaration(phase, registry, kem), observed=observed)
    controls = raw.get("controls", {})
    answers = iter(raw.get("archive", []))
    exchanges = iter(raw.get("kem", []))
    rows = []
    measurements = []
    for name in NAMES:
        cases = registry[name][0]["evidence"]["cases"]
        group = []
        for case in cases:
            label = case["verifier"]
            stop = error or blocked(raw["providers"][DSA][label], controls[label])
            pair = [error, error] if error else next(answers, None)
            require(type(pair) is list and len(pair) == 2, "archive coverage")
            allowed = ["ACCEPT", *profiles.STAGES, "UNSUPPORTED", *ERRORS]
            require(pair == [stop, stop] if stop else all(a in allowed for a in pair), "archive status")
            expected = case["expected_first_failure"] or "ACCEPT"
            group.append(dict(id=case["id"], profile=name, verifier=label, expected=expected,
                              observed=pair[0], witness=pair[1], classification=classify(expected, *pair)))
        rows.extend(group)
        eligible = all(r["classification"] == MATCH for r in group)
        sample = raw.get("timings", {}).get(name)
        timing(sample, eligible)
        if sample is not None:
            measurements.append(dict(profile=name, case_id=cases[0]["id"], warmup=WARMUP,
                                     planned=SAMPLES, clock="perf_counter_ns", **sample))
    for case in kem:
        stop = error or kem_block(raw["providers"][KEM], case)
        answer = error or next(exchanges, None)
        permitted = (["AGREED", "DISAGREED"] if case["expected"] in ("AGREED", "DISAGREED")
                     else [case["expected"]])
        require(answer == stop if stop else answer in permitted + ["UNSUPPORTED", *ERRORS], "KEM status")
        rows.append(dict(**case, profile=KEM, observed=answer,
                         classification=classify(case["expected"], answer)))
    require(not list(answers) and not list(exchanges), "extra answers")
    counts = Counter(row["classification"] for row in rows)
    summary = {k: counts[k] for k in CLASSES}
    receipt = dict(run_id=run, phase=phase, cbom_sha256=cbom.sha(bill),
                   observations_sha256=cbom.sha(raw), rows_sha256=cbom.sha(rows))
    receipt["receipt_identity"] = archive.digest(b"PQCR/agility/v1\0" + canonical(receipt))
    return dict(schema="pqcr.agility-phase.v1", cbom=bill, receipt=receipt,
                controls=controls, rows=rows, timings=measurements, summary=summary)


def reconstruct(doc, run, phase, inputs):
    raw = doc["cbom"]["observed"].copy()
    if "error" not in raw:
        raw["controls"] = doc["controls"]
        raw["archive"] = [[r["observed"], r["witness"]] for r in doc["rows"] if r["profile"] in NAMES]
        raw["kem"] = [r["observed"] for r in doc["rows"] if r["profile"] == KEM]
        raw["timings"] = dict.fromkeys(NAMES)
        for sample in doc["timings"]:
            raw["timings"][sample["profile"]] = {k: sample[k] for k in ("status", "ns")}
    return phase_record(run, phase, raw, inputs)
