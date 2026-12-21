# git-index: git index files across six libraries, against git ls-files

Pilot for a Pubroot paper. Each case is a git index file (.git/index, versions 2, 3 and 4). The reference is
git ls-files --stage -z --debug (git 2.47.3) run with GIT_INDEX_FILE pointing at the case file inside a fresh SHA-1
repository (ref.py). Each library reads the same file:

- dulwich 1.2.22 read_index (Python)
- GitPython 3.2.1 git.index.fun.read_cache (Python)
- pygit2 1.21.1 (libgit2 1.9.8) Index(path).read() (Python; stages recovered from Index.conflicts)
- go-git v5.19.5 plumbing/format/index decoder (Go)
- gix-index 0.47.0 File::at (Rust)
- isomorphic-git 1.45.14 walk with STAGE() (JavaScript, public API)

Compared: accept/reject, and for accepted files the ordered list of (path, mode, object name, stage), plus the
skip-worktree and intent-to-add bits where the library reports them (pygit2 and isomorphic-git do not).

Verdicts (analyze.py): A agree, Ao same entries in a different order, D entries differ, S entries agree but a stage or
flag differs, V library rejects an index git reads, F library reads an index git rejects, R both reject, C crash.

Fixed cases: 117 synthetic index files in cases/ (cases.json describes them).
Real-world sample: index files written by git for shallow clones of 20 public GitHub repositories at pinned commits
(realworld/pins.txt), each as checked out (version 2), rewritten as version 4, and with skip-worktree set on the first
path (version 3): 60 files. Only the list of repositories, commits, SHA-256 hashes and sizes is committed
(realworld/sources.tsv); the real-world report replaces paths with hash prefixes. Copies are deleted after each run.

Reproduce: PY=/path/to/venv/bin/python sh run_all.sh (run npm ci in js/ first).
Outputs: results/cases.report.txt (matrix), cases.why.txt (differences), realworld.report.txt, realworld.why.txt, versions.txt.
