# ar archive readers vs GNU ar 2.44

Differential test of eight ar readers against GNU ar (binutils) 2.44 on 77 fixed ar archives and 24 Debian 13 .deb packages.

- `gen_cases.py` writes the fixed cases to `cases/` and `cases.json`.
- `ref.py` runs `ar tvO` and records the listing (status, mode, uid, gid, size, name, offset, content hash).
- `py/adapt.py`, `go/main.go`, `rs/src/main.rs`, `js/adapt.js` and `js/run_each.sh` run the libraries and write one JSON record per archive.
- `analyze.py` compares the library records with the reference and writes the verdict matrix and the reasons for differences.
- `realworld/fetch_sources.sh` downloads the 24 pinned .deb packages; `realworld/sources.tsv` lists them with SHA-256 and size. The packages are deleted at the end of each run.
- `run_all.sh` rebuilds everything.

Reproduce: `cd js && npm ci && cd ..`, install the Python libraries in a virtual environment, then `PY=/path/to/venv/bin/python sh run_all.sh`.
