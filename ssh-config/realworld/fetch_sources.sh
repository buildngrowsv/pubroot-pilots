#!/usr/bin/env bash
# Shallow-clone the pinned library and OpenSSH sources whose test fixtures form the real-world corpus.
# Usage: fetch_sources.sh DIR. Each clone is checked against the pinned commit. The fixture texts are not stored in this
# pilot; results publish file paths, sha256 hashes (realworld/sources.sha256), host names and classes only.
set -euo pipefail
d=$1; mkdir -p "$d"
while read -r repo tag sha; do
  n=$(basename "$repo"); rm -rf "$d/$n"
  git -c advice.detachedHead=false clone -q --depth 1 --branch "$tag" "https://github.com/$repo" "$d/$n"
  got=$(git -C "$d/$n" rev-parse HEAD); [ "$got" = "$sha" ] || { echo "commit mismatch for $repo: $got" >&2; exit 1; }
done <<'LIST'
paramiko/paramiko 5.1.0 0e9ccb91e0f9a68f2587233d523ad7fe46e730fe
kevinburke/ssh_config v1.6.0 ac007ea1b91b739786f2a9dc42f5ed9e6e915319
cyjake/ssh-config v5.3.1 088ee04d85534dce1cbb5a9c495a8fb3117f4207
veeso/ssh2-config v0.9.0 e6d06831bb04b6c462f132ac0029b961c8937f40
mwiede/jsch jsch-2.28.8 36c4d26a58ee06b100a9f0f3509320168be4c43a
openssh/openssh-portable V_10_0_P2 2593769fb291fe6c542173927698c69e9f9a08b9
LIST
