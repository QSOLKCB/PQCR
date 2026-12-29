"""PQCR-200A. Recover and test the frozen v1.0.0 source and audit its saved answers."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

DATA = Path(__file__).resolve().parents[1] / "evidence/PQCR-200A"
SOURCE = DATA / "PQCR-v1.0.0-Source.zip"
SOURCE_SHA = "79748b523b762871e7f6c448f7f525b31baf17636e49fea7536729998667a471"
SUMS_SHA = "4ed79ee70a5c36b548d7d51a7d97484ba75c6fe7c08b2f283e1845ae94f40725"
KIT_SHA = "2e94197fb85326355ff0907134cc62ac0ba4165976ff3f83c923cb4518f0ab47"
RELEASE_SHA = "2b65fa4d12b84fcb4b947c3e2f18bf6af87c81f18622cf23f865d936b4402f18"
REPORT_SHA = "373ab35bded145d9c913b038bf2003887d2350e6d27e6d74492a848a26d9b153"
RECORDS = {
    "R1a": "1ea1a86f370210c1088ee6a36673182d0a18b3adfad5131eabc49cc87075765a",
    "R1b": "a3db1b7d47a04bf0276f1086a5d664fde88d6b5dbd59a6aebde7572406401fff",
    "R2": "6539040e38eb54e211166d99e37854ccfcb2c60cddf1fab6948f62457e81c798",
    "R3": "08d56c4604b7aaba590c3d24ae4c71e9bf1fbc07b97f3f1aa51e53772009f827",
}


def require(ok, stage):
    if not ok:
        raise ValueError(stage)


def pinned(path, digest, stage):
    require(not path.is_symlink() and path.is_file(), stage)
    with path.open("rb") as stream:
        data = stream.read(512 * 1024 + 1)
    require(len(data) <= 512 * 1024 and sha256(data).hexdigest() == digest, stage)
    return data


def inventory(root, sums):
    files = []
    for path in root.rglob("*"):
        require(not path.is_symlink(), "linked member")
        if not path.is_dir():
            require(path.is_file(), "special member")
            name = path.relative_to(root).as_posix()
            files.append((name, sha256(path.read_bytes()).hexdigest()))
    actual = "".join(f"{digest}  {name}\n" for name, digest in sorted(files))
    require(len(files) == 129 and actual.encode() == sums, "v1 file inventory")
    return len(files)


def child(root, *args):
    return subprocess.run([sys.executable, "-I", "-B", "-S", *args], cwd=root,
                          capture_output=True, timeout=120)


# Count executed tests in the frozen interpreter process, independent of log formatting.
SUITE = """
import json, unittest
suite = unittest.defaultTestLoader.discover('tests')
result = unittest.TextTestRunner().run(suite)
print(json.dumps(result.testsRun))
raise SystemExit(0 if result.wasSuccessful() and not result.skipped
                 and not result.expectedFailures else 1)
"""


def regression(root):
    proc = child(root, "-c", SUITE)
    require(proc.returncode == 0 and proc.stdout.strip() == b"110", "legacy suite")
    return int(proc.stdout)


def audit(root, kit):
    release = root / "evidence/PQCR-006"
    report = pinned(root / "evidence/PQCR-001A/archive/report.json", REPORT_SHA, "report")
    require(len(report) == 15327, "report size")
    with ZipFile(BytesIO(pinned(release / "PQCR-006-v1.zip", KIT_SHA, "kit"))) as archive:
        require(archive.read("archive/report.json") == report, "kit report")
        archive.extractall(kit)
    command = ["run.py", "--sha256", RELEASE_SHA]
    require(child(kit, *command, "check").returncode == 0, "kit check")
    store = release / "records"
    require({p.stem for p in store.iterdir()} == set(RECORDS.values()), "record inventory")
    results = {}
    reference = None
    for label, identity in RECORDS.items():
        raw = pinned(store / (identity + ".json"), identity, label)
        saved = json.loads(raw)
        parent = RECORDS["R1a"] if label == "R1b" else None
        require(saved["metadata"]["corrects"] == parent, label + " correction")
        proc = child(kit, *command, "audit", store, identity)
        unsupported = label == "R1a"
        require(proc.returncode == int(unsupported), label + " audit exit")
        result = json.loads(proc.stdout)
        require(result["record_sha256"] == identity and result["chain_length"] == (2 if parent else 1)
                and result["outcome"] == ("UNSUPPORTED" if unsupported else "MATCH")
                and result["summary"]["planned"] == 20
                and result["summary"]["unsupported" if unsupported else "matched"] == 20, label)
        if not unsupported:
            data = json.dumps(saved["comparison"], sort_keys=True, separators=(",", ":")).encode()
            require(result["report_sha256"] == REPORT_SHA and data == report, label + " report")
            pair = saved["answers"], saved["native"]
            if reference is None:
                reference = pair
            require(pair == reference, label + " answers or modules")
        results[label] = dict(result, exit_code=proc.returncode, corrects=parent)
    return results


def verify(source):
    sums = pinned(DATA / "SHA256SUMS", SUMS_SHA, "inventory pin")
    # Only unpack the very same bytes that passed the external pin, never reopen the input.
    data = pinned(source, SOURCE_SHA, "source pin")
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "PQCR-v1.0.0"
        with ZipFile(BytesIO(data)) as archive:
            names = archive.namelist()
            require(len(names) == len(set(names)) == 129, "source members")
            archive.extractall(tmp)
        count = inventory(root, sums)
        records = audit(root, Path(tmp) / "kit")
        tests = regression(root)
        inventory(root, sums)
    return dict(schema="pqcr.capsule.v1", scope="HISTORICAL_AUDIT", tag="v1.0.0",
                commit="928b342dd92f85ae0bf5ec8bb87eba655268e72a",
                tree="040e80c39f5bd5650cee7adf6cdd15359b74b4ee",
                doi="10.6084/m9.figshare.35508883.v1", accession="PQCR-100",
                source_sha256=SOURCE_SHA, inventory_sha256=SUMS_SHA, files=count,
                legacy_tests_passed=tests, kit_sha256=KIT_SHA, release_sha256=RELEASE_SHA,
                report_bytes=15327, report_sha256=REPORT_SHA, records=records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE, help="exact v1.0.0 deposit source ZIP")
    args = parser.parse_args()
    try:
        result = verify(args.source)
    except ValueError as exc:
        print("PQCR-200A failed:", exc, file=sys.stderr)
        return 1
    except (OSError, subprocess.SubprocessError, KeyError, TypeError):
        print("PQCR-200A failed to read or run the frozen release", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
