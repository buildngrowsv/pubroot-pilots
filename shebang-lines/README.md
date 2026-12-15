# Shebang-line parsers vs the Linux kernel

Differential test of five library functions that read a script's `#!` line against what Linux actually executes.
The reference is an `execve` of the script: Linux 6.12 (`fs/binfmt_script.c`) and, for `/usr/bin/env` lines, GNU
coreutils `env` 9.7 (Debian trixie `coreutils` 9.7-3 and `libc6` 2.41-12+deb13u5, downloaded and sha256-checked by
`tools/get_tools.sh`). Each case runs in a throwaway root (`ref.py`): merged-/usr symlinks, libc, the real `env`, and
a static probe program (`probe/`) copied to every absolute path named on the line and to `/usr/bin/<name>` for every
word on it. `.runner` (`runner/`) chroots into the root inside an unprivileged user, mount and PID namespace
(`unshare -r -m -p -f`, a fresh `/proc`) and calls `execve("/s")` directly, so no libc or shell fallback hides an
`ENOEXEC`. The probe prints the path of the executable that ran (`/proc/self/exe`) and its argv. Outcomes: the
program that ran and its arguments, the `execve` errno, an `env` error, or "no exit in 10 s".

| library | version | entry point (default options) | returns |
|---|---|---|---|
| identify (Python) | 2.6.20 | `identify.identify.parse_shebang_from_file(path)` | command words |
| file-identify (Rust) | 0.5.0 | `file_identify::parse_shebang_from_file(path)` | command words |
| shebang-command (npm) | 2.0.0 | `shebangCommand(content as UTF-8)` | command string, split at the first space here |
| mvdan.cc/sh/v3 fileutil (Go) | v3.15.0 | `fileutil.Shebang(content)` | shell name or "" |
| github.com/go-enry/go-enry/v2 (Go) | v2.9.6 | `enry.GetLanguagesByShebang("", content, nil)` | languages |

Compared (`analyze.py`): for the three command libraries, (basename of the first word, remaining words) against
(basename of the file that ran, its arguments without the script path); the libraries resolve `env` forms
themselves. mvdan and go-enry return a name, not a command, so each is compared with its own answer for
`#!/usr/bin/P`, P the program that ran (nothing if nothing ran). Classes: **A** same program and arguments, **P**
same program, different arguments, **W** different program, **N** library reports nothing where a program runs,
**L** library reports a program where execution fails or never finishes, **B** neither; agree = A + B. A library
run is killed after 20 s (class R).

## Inputs

* `gen_cases.py` -> `cases.json`: 82 hand-written scripts in groups B basic forms, Q whitespace and line ends,
  X bytes and encodings, L the 256-byte buffer, N nested interpreters, E `env` forms.
* `realworld/sources.tsv`: 400 installed scripts, one per package, from Debian trixie `main` binary packages of
  at most 300 kB that install files in `usr/bin` or `usr/sbin`, taken in sha1(name) order (440 packages tried).
  `realworld/fetch_sources.sh` downloads the .debs from deb.debian.org and extracts the scripts.
* `realworld/sources_gh.tsv`: 200 scripts selected for `env -S` lines: GitHub code search for "/usr/bin/env -S"
  (1,000 results, 841 repositories), one script per repository whose first line starts with `#!` and names env,
  the 200 with the lowest sha1(repo/path). Listed: repository, commit, path, sha256. `realworld/fetch_sources_gh.sh`
  fetches them at the listed commit. This sample is chosen for one feature and is reported on its own.
* Fetched files go to git-ignored `results/.rw*/`, which `run_all.sh` deletes after the run; only lists and hashes
  are kept, and the real-world reports carry classes only (`--no-values`). `realworld/why.py` counts line shapes
  and the program names that ran, without quoting content.

## Run

    SB_PY=/path/to/python-with-identify CARGO=cargo ./run_all.sh

Needs Linux x86_64 with unprivileged user namespaces, dpkg-deb, curl, Go >= 1.24, Rust >= 1.88, Node >= 20.
Outputs in `results/`: `cases.report.txt`, `cases.summary.json`, `cases.ref.json`, `cases.libs.json`,
`realworld.*` (Debian) and `realworld-gh.*` (GitHub) reports, summaries and `why.txt`, `versions.txt`. The `env`
errors in the GitHub sample depend on the run's working directory and PATH (relative interpreters, `-P` search
paths) or are options GNU env rejects. Two runs in this tree and one from a clean `git archive` export gave
byte-identical results.
