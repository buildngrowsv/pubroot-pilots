#!/usr/bin/env bash
# Download maven-artifact 3.8.5, 3.9.16 and 4.0.0-rc-7 from Maven Central into java/lib and check each against the
# .sha1 published next to it. 3.9.16 is the reference (current stable Maven 3); 3.8.5 is the last release before the
# MNG-7539/MNG-7644 changes; 4.0.0-rc-7 is the Maven 4 release candidate.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p lib
for v in 3.8.5 3.9.16 4.0.0-rc-7; do
  u=https://repo1.maven.org/maven2/org/apache/maven/maven-artifact/$v/maven-artifact-$v.jar
  curl -fsSL "$u" -o lib/maven-artifact-$v.jar
  echo "$(curl -fsSL "$u.sha1" | cut -c1-40)  lib/maven-artifact-$v.jar" | sha1sum -c
done
