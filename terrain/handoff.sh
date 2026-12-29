#!/bin/sh
# Run from the repository root. Transfer only the listed public inputs.
set -eu
dest=${1:?Supply a new destination}
mkdir -m 700 -- "$dest"
for file in scripts/package.py terrain/study.py terrain/live.py terrain/aarch64.txt \
            terrain/x86_64.txt kem/study.py kem/worker.py evidence/PQCR-203/update.json \
            evidence/PQCR-202/PQCR-202-v1.zip; do
    mkdir -p -- "$dest/${file%/*}"
    cp -- "$file" "$dest/$file"
done
