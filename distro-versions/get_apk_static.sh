#!/usr/bin/env bash
# Download apk-tools-static 2.14.13-r0 (Alpine v3.22 main, x86_64), check its sha256 and unpack apk.static to tools/.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p tools; cd tools
curl -fsSLO https://dl-cdn.alpinelinux.org/alpine/v3.22/main/x86_64/apk-tools-static-2.14.13-r0.apk
echo "d78d2a9ebadc8179b3b9063c3316e948f594c833db51eaeabe67f1d044245527  apk-tools-static-2.14.13-r0.apk" | sha256sum -c
tar -xzf apk-tools-static-2.14.13-r0.apk sbin/apk.static 2>/dev/null; mv sbin/apk.static . && rmdir sbin; ./apk.static --version
