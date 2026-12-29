"""Connected preparation only. Export the four locked CPython 3.12 Linux wheels."""

import argparse
import hashlib
from pathlib import Path
import subprocess
import tomllib

TAGS = {
    "cffi": "cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64",
    "cryptography": "cp311-abi3-manylinux_2_34_x86_64",
    "pqcrypto": "cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64",
    "pycparser": "py3-none-any",
}


def selected(lock):
    packages = {p["name"]: p for p in tomllib.loads(lock.decode())["package"]}
    for name, tag in TAGS.items():
        package = packages[name]
        filename = f"{name}-{package['version']}-{tag}.whl"
        wheel, = [w for w in package["wheels"] if w["url"].endswith("/" + filename)]
        if not wheel["url"].startswith("https://files.pythonhosted.org/packages/"):
            raise ValueError("unexpected wheel source")
        yield filename, wheel


def prepare(folder):
    folder.mkdir()
    for filename, wheel in selected((Path(__file__).parent / "uv.lock").read_bytes()):
        target = folder / filename
        subprocess.run(["curl", "-q", "-fsS", "--retry", "3", "--max-time", "180",
                        "-o", target, wheel["url"]], check=True)
        with target.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if target.stat().st_size != wheel["size"] or "sha256:" + digest != wheel["hash"]:
            target.unlink()
            raise ValueError("wheel differs")
        print("Verified", filename)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    prepare(parser.parse_args().destination)
