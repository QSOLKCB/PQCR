"""Live verification of an explicitly selected, reviewed public profile."""

from collections import Counter

from . import archive, glass
from .excavation import CheckError, pinned_bytes
from .profiles import FORMAT, V2
from .receipt import CATEGORIES, check_id, classify, parse, require


def specimen(bundles, name, signer, case):
    if case == "changed-payload" and name == V2:
        files = bundles[signer].copy()
        files["sample.txt"] = files["sample.txt"][:-1] + b"!"
    elif case == "oversize-payload":
        files = bundles[signer].copy()
        files["sample.txt"] += b"."
    elif case == "extra-member":
        files = dict(bundles[signer], extra=b"x")
    elif case == "short-signature":
        files = bundles[signer].copy()
        files["manifest.sig"] = files["manifest.sig"][:-1]
    else:
        files = archive._case(bundles, signer, case)
    return files


def capability(provider, vectors):
    checks = []
    try:
        info = parse(provider.call("probe"))
        require(type(info) is dict and set(info) == {"package", "version", "backend", "native_sha256"}
                and all(type(v) is str for v in info.values()), "invalid provider metadata")
        check_id(info["native_sha256"])
        if provider.label == "A":
            require((info["package"], info["version"]) == ("cryptography", "50.0.0")
                    and info["backend"].startswith("OpenSSL "), "unexpected OpenSSL adapter")
        else:
            require((info["package"], info["version"], info["backend"]) ==
                    ("pqcrypto", "0.3.4", "PQCLEAN_MLDSA65_CLEAN"), "unexpected PQClean adapter")
        for vector in vectors:
            answer = provider.verify(*(bytes.fromhex(vector[k]) for k in ("pk", "message", "signature")))
            require(type(answer) is bool, "malformed vector response")
            checks.append(dict(source=vector["source"], tcId=vector["tcId"], expected=vector["expected"],
                               observed="ACCEPT" if answer else "REJECT"))
        matched = len(checks) == 2 and all(c["observed"] == c["expected"] for c in checks)
        return dict(status="MATCH" if matched else "CONTROL_FAILURE", observed=info, controls=checks)
    except NotImplementedError:
        return dict(status="UNSUPPORTED", controls=checks)
    except (CheckError, OSError):
        return dict(status="EXECUTION_ERROR", controls=checks)


def run(profile, bundles):
    vectors = parse(pinned_bytes(archive.ROOT, archive.VECTORS, archive.VECTOR_SHA))["cases"]
    providers = {key: archive.Provider(key) for key in profile["capability"]["providers"]}
    probes = {k: capability(provider, vectors) for k, provider in providers.items()}
    rows, counts = [], Counter()
    for expected in profile["evidence"]["cases"]:
        signer, verifier = expected["expected_signer"], expected["verifier"]
        status = probes[verifier]["status"]
        if status == "MATCH":
            files = specimen(bundles, profile["profile_id"], signer, expected["case"])
            outcome = glass.evaluate(files, bundles[signer]["public.key"], providers[verifier])
        elif status == "UNSUPPORTED":
            outcome = dict(status="UNSUPPORTED", reason="CAPABILITY_MISSING")
        elif status == "EXECUTION_ERROR":
            outcome = dict(status="EXECUTION_ERROR", reason="PROVIDER_ERROR")
        else:
            outcome = dict(status="UNEXECUTED", reason="NOT_RUN")
        observation = dict(id=expected["id"], **outcome)
        category = classify(observation, expected)
        counts[category] += 1
        rows.append(dict(observation, classification=category))
    totals = dict(planned=len(rows), **{k: counts[k] for k in CATEGORIES})
    return dict(schema="pqcr.probe.v1", canonicalization=FORMAT, profile_id=profile["profile_id"],
                profile_identity=profile["profile_identity"], providers=probes,
                status="MATCH" if counts["matched"] == len(rows) else "INCOMPLETE_OR_DIFFERENT",
                rows=rows, summary=totals)
