# Unified diff parsers vs git apply

Differential test of eight unified-diff (patch) parsers against `git apply --numstat`, git's own patch reader
(git 2.47.3, Debian trixie; run outside any repository with system and global config disabled; `--summary` is
recorded alongside). For each patch, git reports the files it would touch and the lines added and deleted in each,
or rejects the patch.

| library | version | entry point (default options) |
|---|---|---|
| unidiff (Python) | 1.0.1 | `PatchSet(text)`: `source_file`, `target_file`, `added`, `removed`, `is_binary_file` |
| whatthepatch (Python) | 1.0.7 | `parse_patch(text)`: `header.old_path/new_path`, `changes` |
| parse-diff (npm) | 0.14.0 | `parseDiff(text)`: `from`, `to`, `additions`, `deletions` |
| diff (npm, jsdiff) | 9.0.0 | `parsePatch(text)`: `oldFileName`, `newFileName`, hunk lines |
| github.com/bluekeyes/go-gitdiff (Go) | v0.9.0 | `gitdiff.Parse(r)`: `OldName`, `NewName`, `IsBinary`, fragment `LinesAdded/LinesDeleted` |
| github.com/sourcegraph/go-diff (Go) | v0.11.0 | `diff.ParseMultiFileDiff(b)`: `OrigName`, `NewName`, hunk bodies |
| patch (Rust) | 0.7.0 | `Patch::from_multiple(text)`: `old.path`, `new.path`, hunk lines |
| unidiff (Rust) | 0.4.1 | `PatchSet::parse(text)`: `source_file`, `target_file`, `added()`, `removed()` |

Compared (`analyze.py`): the list of (path, lines added, lines deleted). A library's path is its new name, or its
old name when the new one is empty or `/dev/null`, and matches git's path as is or after removing one leading
directory (git applies with `-p1`; some libraries strip `a/` and `b/`, others do not). For binary files git reports
`-`; unidiff (Python) and go-gitdiff must flag them, and for the libraries without a binary flag the reference is
0 added, 0 deleted. git's "No valid patches in input" counts as an empty list. Classes: **A** same list, **W** both
read the patch and the lists differ (missing file, extra file, path, counts, binary), **R** the library fails,
crashes or runs over 20 s where git reads the patch, **L** the library reports files for a patch git rejects, **B**
git rejects and the library fails or reports nothing; agree = A + B.

## Inputs

* `gen_cases.py` -> `cases.json`: 92 hand-written patches in groups S structure, H hunk headers and line counts,
  N file names and headers, G git extended headers, B binary, E line ends and bytes, T text around patches.
* `realworld/sources.tsv`: 400 patches, one per package, from Debian trixie `main` source packages in format
  "3.0 (quilt)" with a debian.tar.xz of at most 200 kB, taken in sha1(name) order (745 packages tried); in each, the
  patch listed in `debian/patches/series` whose sha1(package/path) sorts lowest. Listed: package, version,
  tarball, tarball sha256, patch path, patch sha256, size. `realworld/fetch_sources.sh` downloads the tarballs from
  deb.debian.org into git-ignored `results/.rw/`, which `run_all.sh` deletes after the run, because patch headers
  carry author names and addresses. Only the list and hashes are published; the real-world report keeps classes and
  difference kinds only (`--no-values`), and `realworld/why.py` counts patch features without quoting content.

## Run

    UD_PY=/path/to/python-with-unidiff-and-whatthepatch CARGO=cargo ./run_all.sh

Needs git, curl, Python 3, Go >= 1.24, Rust >= 1.88, Node >= 20. Outputs in `results/`: `cases.report.txt`,
`cases.summary.json`, `cases.ref.json`, `cases.libs.json`, `realworld.report.txt`, `realworld.summary.json`,
`realworld.why.txt`, `versions.txt`. Two runs in this tree and one from a clean `git archive` export gave
byte-identical results.
