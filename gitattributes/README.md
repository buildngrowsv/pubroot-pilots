# gitattributes

Pilot code for the Pubroot paper "Which Attributes Apply to a Path? Five .gitattributes Resolvers Measured Against
git check-attr" (batch 11, December 2026).

What it does: builds small Git repositories (top-level, nested and `.git/info/attributes` files), asks
`git check-attr -a` (git 2.47.3, system/global/XDG attribute files disabled) which attributes each path has, and asks
five pinned re-implementations the same question:

| Adapter | Library | Call used |
|---|---|---|
| `py/one.py dulwich` | dulwich 1.2.22 | `Repo(path).get_gitattributes().match_path()` |
| `py/one.py pygit2` | pygit2 1.21.0 (libgit2 1.9.7) | `Repository.get_attr()` per attribute name |
| `go/` | go-git v5.19.4 | `gitattributes.ReadPatterns` + info file via `ReadAttributes`, `NewMatcher().Match` |
| `rs/` | gix-attributes 0.38.0 | `Search::new_globals` + `add_patterns_file` per file, `pattern_matching_relative_path` |
| `js/one.mjs` | git-attributes 1.0.1 (npm) | `parse()` of the top-level and info files, `attrsForPath()` |

`gen_cases.py` writes 106 fixed cases (192 path queries) with no expected values. `realworld/` holds a pinned sample
of 47 public repositories: `sources.tsv` lists 349 `.gitattributes` files by repository, commit and Git blob id, and
`paths/` holds the queried path sample (76,791 paths). `fetch_sources.sh` re-downloads the files at those commits
and checks every blob id; file contents are not stored here. `realworld/collect.py` is the one-time collection
script (needs `gh`) and is not part of the rebuild.

Reproduce (no accounts or keys; network only for npm/Go/crates downloads and the raw file fetch):

    pip install -r py/requirements.txt
    ./run_all.sh            # CARGO=/path/to/cargo if the default cargo is older than Rust 1.95

Outputs: `results/cases.report.txt`, `results/cases.summary.json`, `results/realworld.report.txt`,
`results/realworld.summary.json`, `results/versions.txt`, plus the raw `results/cases.ref.json` and
`results/cases.libs.json`. Classes are explained at the top of `analyze.py`. Cost: $0.
