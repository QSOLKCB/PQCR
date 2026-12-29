# One-time connected setup for Linux x86-64. Use a fresh destination.
set -euo pipefail
dest=${1:?supply a new tool directory}
mkdir "$dest"
cd "$dest"

# Release hashes from the Alire index (see docs/CHECKED_INTERFACES.md).
fetch() {
  local tool=$1 version=$2 sha=$3
  local file="$tool-x86_64-linux-$version.tar.gz"
  curl --fail --location --retry 3 --silent --show-error \
    "https://github.com/alire-project/GNAT-FSF-builds/releases/download/$tool-$version/$file" -o "$file"
  echo "$sha  $file" | sha256sum -c -
  mkdir "$tool"
  tar xzf "$file" --strip-components=1 -C "$tool"
}
fetch gnat 14.2.0-1 06bb3def7f70371d601a5c8b93bc4933c50873a5e5ba26aa7ee3447dda687722
fetch gprbuild 22.0.0-1 24dfc1b54655edd4f85589e7e7dbd0bee24d087f25d5b0f13d3224fe7acf85b8
fetch gnatprove 14.1.0-1 f6ca6f8c214802b301cc7d9723f73fd088e26c4f0d80c7126993f27bf80494d4
