# cpio: cpio archive readers vs GNU cpio 2.15

Differential test of nine cpio readers against GNU cpio 2.15 (`cpio -itv --numeric-uid-gid`).

- `gen_cases.py` writes the 99 fixed archives in `cases/` and `cases.json`.
- `ref.py` runs the reference listing and a sandboxed extraction.
- `py/adapt.py`, `go/main.go`, `rs/src/main.rs`, `js/adapt.js` are the library adapters.
- `analyze.py` builds the verdict matrices in `results/`.
- `realworld/` downloads 21 Rocky Linux 9 RPMs listed in `realworld/pins.txt`, extracts their cpio payloads with rpm2cpio,
  and records RPM and payload hashes in `realworld/sources.tsv`. The payloads and RPMs are deleted at the end of `run_all.sh`.
- `run_all.sh` rebuilds everything.

Libraries: pycpio 1.7.0, archivey 0.6.2, fs-explorer 0.5.0 (Python); cavaliergopher/cpio v1.0.1, aibor/cpio v0.1.0 (Go);
cpio 0.5.0, cpio_reader 0.1.2 (Rust); cpio-stream 1.4.3, node-cpio 1.0.0 (JavaScript).
