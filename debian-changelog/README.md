# Debian changelog parsers vs dpkg-parsechangelog

Differential test of four third-party `debian/changelog` parsers against the reference implementation,
`dpkg-parsechangelog` 1.22.22 (dpkg's `Dpkg::Changelog::Debian`), run with `--all --format rfc822`.

| library | version | entry point |
|---|---|---|
| python-debian | 1.1.1 | `debian.changelog.Changelog(bytes)` (defaults, strict=False) |
| pault.ag/go/debian | v0.21.4 | `changelog.Parse(reader)` |
| debian-changelog (Rust crate) | 0.2.26 | `text.parse::<ChangeLog>()` |
| deb-changelog (npm) | 1.0.9 | `new ChangeLog(text)`, `chunk()`, `parse(stanza)` |

Compared per entry: source, version, distribution, urgency, maintainer (`Name <address>`) and date (raw string;
for go-debian, which keeps only a parsed `time.Time`, its Unix time against dpkg's `Timestamp`). Classes, from
`analyze.py`: **A** agree; **D** agree except urgency letter case; **W** a count or field differs; **R** library fails
where dpkg reads at least one entry; **L** library returns entries where dpkg reads none; **B** both read nothing.

## Inputs

* `gen_cases.py` -> `cases.json`: 95 hand-written cases in seven groups (H header line, T trailer line, D dates,
  B body, F file structure, O old formats, E encoding). No expected values are written; dpkg is the oracle.
  The only maintainer in the cases is the placeholder `Jane Roe <jane@example.org>` (and variants).
* `realworld/sources.tsv`: 500 source packages from trixie `main`, chosen as the 500 names with the lowest sha1
  among those whose `debian/changelog` sources.debian.org serves at the trixie version (520 names tried; 20 were not served: a 404, or four failed attempts, at selection time).
  The file lists package, version, changelog sha256 and size only. `realworld/fetch_sources.sh` fetches the files
  into `results/.rw/` and checks the hashes; `run_all.sh` deletes them after the run because changelogs carry
  maintainer names and addresses. The real-world report (`--no-values`) holds classes, entry indexes and field
  names, never field values.

## Run

    DC_PY=/path/to/python-with-python-debian CARGO=cargo ./run_all.sh

`tools/get_dpkg.sh` downloads `dpkg-dev` and `libdpkg-perl` 1.22.22 from deb.debian.org (sha256-checked) and unpacks
them with `dpkg-deb -x`; nothing is installed system-wide. Outputs: `results/cases.report.txt`,
`results/cases.summary.json`, `results/realworld.report.txt`, `results/realworld.summary.json`,
`results/realworld.why.txt` (shape counts behind the real-world refusals) and `results/versions.txt`.
Two runs in this tree and one from a clean `git archive` export gave byte-identical results (versions.txt aside).

## Headline (from results/)

Fixed cases (95, 104 dpkg entries), agree = A + D + B: python-debian 88, debian-changelog (Rust) 63,
deb-changelog (npm) 55, go-debian 50. Real-world (500 changelogs, 8,743 entries), files agreeing:
python-debian 500, Rust 488, go-debian 428 (70 refused, 64 of them over a space-padded one-digit day such as
`Mon,  1 Jan`), npm 50 (450 refused: its header pattern takes the package name as `\w+` and the maintainer as two
words).
