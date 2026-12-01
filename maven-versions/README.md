# maven-versions

Supports the Pubroot draft on Maven version ordering outside Maven (batch 10, 2026-12-01).

107 fixed version pairs (`cases.json`, written by `gen_cases.py`) are compared by `ComparableVersion` from
maven-artifact 3.9.16, the current Maven 3 release (the reference; `java/Ref.java` via `ref.py`), by maven-artifact
3.8.5 (the last release before the MNG-7539/MNG-7644 changes) and 4.0.0-rc-7 (the Maven 4 release candidate), and by
five re-implementations used by scanners, SBOM tools and dependency tools:

- Go: go-mvn-version (masahiro331; used by Trivy), osv-scalibr `semantic` ("Maven"; used by OSV-Scanner)
- Python: univers `MavenVersion` (aboutcode; used by VulnerableCode)
- Rust: mvn_version 0.1.0 `ComparableVersion`
- Node: maven-artifact-version 0.0.1 `ComparableVersion` (a TypeScript port)

Classes per (pair, comparator), from `analyze.py`: A agrees, W different relation, R rejects, L accepts what the
reference rejects, X inconsistent (no relation holds, or compareTo and equals disagree in maven-artifact). Groups:
Q qualifier order and aliases, C case, P padding, S separators and MNG-7644, N numbers, T timestamps and snapshots,
U unknown qualifiers, R practical pairs from real artifacts, E unusual strings.

Real-world sets:

- `realworld/versions.json` (`fetch_metadata.py`, 2026-12-01 EST, hashes in `metadata.sha256`): the version lists in
  maven-metadata.xml of 50 widely used artifacts on Maven Central (9,506 versions). `build_pairs.py` makes every pair
  among each artifact's 80 most recent versions: 127,906 pairs. `latest.py` reports which version each comparator
  takes as the newest of those.
- `realworld/osv_pairs.tsv.gz` (`build_osv_pairs.py`, from the OSV Maven export fetched 2026-12-01 10:30 EST, hash in
  `osv_maven.sha256`): for each affected package with an enumerated version list, (listed version, fixed version) for
  every fixed event, 409,081 distinct pairs over 2,358 packages; the comparison a scanner makes.

Reproduce (JDK 21, Node 24, Python 3.13, Go 1.27, Rust 1.85):

    java/get_jars.sh
    python3 -m venv .venv && .venv/bin/pip install -r py/requirements.txt
    (cd js && npm ci)
    PY=.venv/bin/python ./run_all.sh

Outputs: `results/cases.report.txt` (full matrix), `results/cases.{ref,libs,summary}.json`,
`results/{realworld,osv}.{report.txt,summary.json}` (deviation rows only), `results/latest.txt`, `results/*.txt`,
`results/versions.txt` (with jar sha1). About 1 minute. No keys. Cost: $0.
