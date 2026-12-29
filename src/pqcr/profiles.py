"""PQCR-200. Closed, versioned archive declarations and offline admission."""

from pathlib import Path

from . import archive, plan
from .archive import digest
from .excavation import SAMPLE, local_path, pinned_bytes, read_public
from .receipt import MAX_BYTES, canonical, parse, require

ROOT = Path(__file__).resolve().parents[2]
V1 = "archive-v1"
V2 = "archive-v2"
FORMAT = "pqcr.jcs-subset.v1"
DOMAIN = b"PQCR/profile/v2\x00"
SOURCE = {
    V1: ("evidence/PQCR-001A", "6675f80f56de0af74c49b3868f528f2dc3774c255778b37ed9b8976d54b78342"),
    V2: ("evidence/PQCR-200", "71472f1773a02012f1d3868ad2923e69f43606a2008cd8c42d8c1f56f7896a8b"),
}
REPORT = "373ab35bded145d9c913b038bf2003887d2350e6d27e6d74492a848a26d9b153"
IMPORT_ID = "5486ea3940e160bdeb7f74e785f8f45ac25090be484252d1903435da0b7ae80f"
ADMISSION = "ff3a8f99f31ed8dcee04d5d64ade848b6ad387f29d3c5216d463453e5774fb11"
STAGES = ["REQUIRED_INPUT", "FILENAME_POLICY", "KEY_TRUST", "SIGNATURE",
          "MANIFEST_FORMAT", "PAYLOAD_DIGEST"]
EXTRA = ("oversize-payload", "extra-member", "short-signature")


def identity(profile):
    body = {k: v for k, v in profile.items() if k != "profile_identity"}
    return digest(DOMAIN + canonical(body))


def cases(name):
    if name == V1:
        return plan.matrix()["rows"]
    require(name == V2, "unknown profile")
    rows = []
    controls = plan.CASES + tuple((case, "FILENAME_POLICY") for case in EXTRA)
    for direction in ("AA", "BB", "AB", "BA"):
        for case, stage in controls:
            rows.append(dict(id=f"PQCR-200.{direction}.{case}", expected_signer=direction[0],
                             verifier=direction[1], case=case, expected_first_failure=stage,
                             expected_decision="REJECT" if stage else "ACCEPT"))
    return rows


def fixtures(root, name):
    """Use only fixed local paths. The bundle never supplies its own trust anchor."""
    folder, pin = SOURCE[name]
    pins = parse(pinned_bytes(root, folder + "/pins.json", pin))
    require(set(pins) == {"A", "B"} and pins["A"] != pins["B"], "invalid trust set")
    directory = local_path(root, folder + "/archive")
    names = {"A", "B", "report.json"} if name == V1 else {"A", "B"}
    require({p.name for p in directory.iterdir()} == names, "unexpected archive inventory")
    payload = SAMPLE if name == V1 else b"PQCR-200\n".ljust(4096, b".")
    manifest = digest(payload).encode() + b"  sample.txt\n"
    bundles = {}
    for label in "AB":
        base = local_path(directory, label)
        sizes = {"sample.txt": len(payload), "manifest.txt": 77, "public.key": 1952,
                 "manifest.sig": 3309}
        require({p.name for p in base.iterdir()} == sizes.keys(), "invalid fixture inventory")
        files = {k: read_public(base, k, n) for k, n in sizes.items()}
        require(all(len(files[k]) == n for k, n in sizes.items())
                and files["sample.txt"] == payload and files["manifest.txt"] == manifest
                and digest(files["public.key"]) == pins[label], "fixture or key pin mismatch")
        bundles[label] = files
    return bundles


def declaration(name, bundles):
    """Reference writer for the two reviewed revisions. No defaults from user input."""
    legacy = name == V1
    folder, pin = SOURCE[name]
    hashes = {role: {k: digest(v) for k, v in files.items()} for role, files in bundles.items()}
    record = dict(
        schema="pqcr.profile.v2", canonicalization=FORMAT, profile_id=name, profile_revision=1,
        status="IMPORTED" if legacy else "ADMITTED", supersedes=None,
        self_hash_exclusion="profile_identity",
        origin=dict(tag="v1.0.0", commit="928b342dd92f85ae0bf5ec8bb87eba655268e72a",
                    report_sha256=REPORT, reader="PQCR-006-v1") if legacy else dict(study="PQCR-200"),
        cryptography=dict(standard="FIPS 204", revision="2024-08-13",
                          errata_snapshot="potential updates 2026-07-31",
                          algorithm="ML-DSA", parameter_set="ML-DSA-65", operation="verify",
                          mode="pure", prehash="none", context_hex="", key_encoding="raw",
                          signature_encoding="raw-detached", public_key_bytes=1952, signature_bytes=3309),
        archive=dict(members=["manifest.sig", "manifest.txt", "public.key", "sample.txt"],
                     names="literal-ascii", paths="flat-no-links", payload_bytes=[1, 4096],
                     manifest_bytes=[1, 256], grammar="sha256-lowerhex64-two-spaces-sample.txt-LF.v1",
                     decision_order=STAGES, first_failure="first-rejecting-stage-or-null"),
        trust=dict(source=folder + "/pins.json", revision=1, pin_set_sha256=pin,
                   fingerprint="SHA-256", rotation="new-profile-revision",
                   revoked="deny", superseded="historical-only"),
        fixtures=dict(source=folder + "/archive", sha256=hashes, licence="LICENSE",
                      vectors=archive.VECTORS, vector_sha256=archive.VECTOR_SHA,
                      notice="tests/vectors/NIST-NOTICE.txt", citation="https://doi.org/10.6028/NIST.FIPS.204",
                      recipe="PQCR-001A" if legacy else "PQCR-200-dot-pad-4096",
                      mutations=[case for case, _ in plan.CASES[1:]] + ([] if legacy else list(EXTRA))),
        capability=dict(probe="pqcr.probe.v1", api="pure-verify-empty-context",
                        inputs=["raw-key", "manifest-bytes", "detached-signature"],
                        output="boolean", unavailable="UNSUPPORTED", providers=archive.PROVIDERS),
        evidence=dict(cases=cases(name), required=["id", "status", "decision", "first_failure"],
                      nondecision=["id", "status", "reason"], completion="one-result-per-planned-id",
                      exclude=["private-keys", "shared-secrets", "credentials", "raw-errors"]),
    )
    record["profile_identity"] = identity(record)
    return record


def decode(raw):
    record = parse(raw)
    require(type(record) is dict and canonical(record) == raw, "noncanonical profile")
    require(record.get("schema") == "pqcr.profile.v2" and record.get("canonicalization") == FORMAT,
            "unknown schema or canonicalization")
    require(type(record.get("profile_id")) is str and record["profile_id"] in SOURCE
            and record.get("profile_revision") == 1, "unknown profile revision")
    require(record.get("profile_identity") == identity(record), "profile identity mismatch")
    return record


def registry(directory, root=ROOT):
    require(directory.is_dir() and not directory.is_symlink()
            and not any(parent.is_symlink() for parent in directory.parents), "invalid registry directory")
    require({p.name for p in directory.iterdir()} == {name + ".json" for name in SOURCE},
            "unexpected registry inventory")
    pinned_bytes(root, archive.VECTORS, archive.VECTOR_SHA)
    pinned_bytes(root, "tests/vectors/NIST-NOTICE.txt",
                 "78e1c7e8b1027019408476bfdcfbd209887686a9c551755f8e9d435d28fd4183")
    result = {}
    for name in SOURCE:
        record = decode(read_public(directory, name + ".json", MAX_BYTES))
        require(record["profile_id"] not in result, "duplicate profile ID")
        require(record["profile_id"] == name, "profile filename mismatch")
        bundles = fixtures(root, name)
        # Compare the complete closed contract, including nested fields and plan order.
        require(record == declaration(name, bundles), "unreviewed profile declaration")
        result[name] = (record, bundles)
    require(result[V1][0]["profile_identity"] == IMPORT_ID, "v1 identity differs")
    old = pinned_bytes(root, SOURCE[V1][0] + "/archive/report.json", REPORT)
    require(len(old) == 15327 and [r["expected"] for r in parse(old)["rows"]] == cases(V1),
            "v1 import differs")
    admission = parse(pinned_bytes(root, "evidence/PQCR-200/admission.json", ADMISSION))
    candidate = result[V2][0]
    require(admission["profile_identity"] == candidate["profile_identity"]
            and admission["status"] == "MATCH"
            and [r["id"] for r in admission["rows"]] == [r["id"] for r in cases(V2)]
            and all(r["classification"] == "matched" for r in admission["rows"]),
            "missing profile admission")
    return result


def summary(records):
    return dict(schema="pqcr.registry.v1", canonicalization=FORMAT, providers="NOT_RUN",
                historical_report_sha256=REPORT, admission_sha256=ADMISSION,
                profiles=[dict(profile_id=name, revision=p["profile_revision"], status=p["status"],
                               profile_identity=p["profile_identity"], cases=len(p["evidence"]["cases"]))
                          for name, (p, _) in records.items()])
