# distro-versions

Supports the Pubroot draft "Linux Package Version Comparators Checked Against dpkg, rpm and apk-tools" (batch 10,
2026-12-01).

184 fixed version pairs (`cases.json`, written by `gen_cases.py`; 69 Debian, 62 RPM, 53 Alpine) are compared by the
native tool of each family (the reference, `ref.py`) and by the comparator libraries that vulnerability scanners and
SBOM tools use:

- Debian, reference `dpkg --compare-versions` (dpkg 1.22.22): go-deb-version (knqyf263), osv-scalibr `semantic`
  ("Debian"), python-debian `debian_support.Version` (pure-Python NativeVersion; python-apt is not installed),
  univers `DebianVersion`, deb-version-compare (npm), debversion (Rust crate)
- RPM, reference rpm 4.20.1 through its Lua API (`rpm.ver(a) < rpm.ver(b)`, i.e. rpmverCmp on epoch, version and
  release): go-rpm-version (knqyf263), osv-scalibr ("Red Hat"), univers `RpmVersion`, rpm-version (Rust crate), and three
  comparators that take version strings only, run on the 36 RPM pairs whose strings hold no `:` and no `-`:
  cavaliergopher/rpm `CompareVersions`, sassoftware/go-rpmutils `Vercmp`, rpm-vercmp (PyPI)
- Alpine, reference `apk.static version -t` (apk-tools 2.14.13, `./get_apk_static.sh`): go-apk-version (knqyf263),
  osv-scalibr ("Alpine"), univers `AlpineLinuxVersion`

Classes per (pair, library), from `analyze.py`: A agrees (same relation, or both reject), W different relation,
R library rejects a pair the tool orders (Rw: the tool only warned), L library orders a pair the tool rejects,
X inconsistent (none of <, =, > holds between the library's two objects), NA no API. Groups: E epoch, T tilde,
C caret, R revision/release, Z leading zeros and long numbers, L letters and case, S separators and suffixes,
P practical distribution strings, I invalid or unusual strings.

Real-world sets (`realworld/`, built from public data fetched 2026-12-01 10:10-10:16 EST; hashes in
`realworld/sources.sha256`; refetch with `realworld/fetch_sources.sh`):

- `rw_cases.json` (`build_pairs.py`): 54,075 advisory checks. Debian security tracker, bookworm and trixie: (current
  repository version, fixed_version), 25,109 pairs. Alpine v3.22 secdb: (APKINDEX version, secfixes version), 1,400.
  OSV AlmaLinux: every pair of distinct fixed versions of one package in one stream (12 most recent per package), 27,566.
- `up_cases.json` (`build_upgrades.py`): 46,263 upgrade pairs, the same source package in two releases. Debian bookworm
  -> trixie 20,471; Fedora 44 -> 45 source EVRs 22,240, plus 4,006 version-part pairs for the string-only RPM
  comparators; Alpine v3.21 -> v3.22 main + community 3,552. `up_counts.json` counts version features
  (tilde, caret, epoch, VCS suffixes and so on).

Reproduce (Debian 13 with dpkg 1.22.22 and rpm 4.20.1, Node 24, Python 3.13, Go 1.27, Rust 1.85):

    ./get_apk_static.sh
    python3 -m venv .venv && .venv/bin/pip install -r py/requirements.txt
    (cd js && npm ci)
    PY=.venv/bin/python ./run_all.sh

Outputs: `results/cases.report.txt` (full per-pair matrix), `results/cases.{ref,libs,summary}.json`,
`results/{realworld,upgrades}.{report.txt,summary.json}` (deviation rows only), `results/*.txt` (summaries),
`results/versions.txt`. About 2.5 minutes on 4 CPU cores. No keys. Cost: $0.

Not included: apk-version (Rust crate; it compiles a copy of apk-tools' own version.c, so it is the reference code,
not a re-implementation), Grype's internal comparators (not a separate module), Trivy (it calls the knqyf263 libraries
tested here).
