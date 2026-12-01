#!/usr/bin/env bash
# Download JSch 2.28.8 (com.github.mwiede:jsch, the maintained fork) from Maven Central to java/lib and check its .sha1.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p lib
u=https://repo1.maven.org/maven2/com/github/mwiede/jsch/2.28.8/jsch-2.28.8.jar
curl -fsSL "$u" -o lib/jsch-2.28.8.jar
echo "$(curl -fsSL "$u.sha1" | cut -c1-40)  lib/jsch-2.28.8.jar" | sha1sum -c
