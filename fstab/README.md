# fstab Parser Differential Testing Pilot

Compares six pinned third-party `/etc/fstab` parser libraries in Python, Go, and Rust against `util-linux` `libmount` (`findmnt 2.41.5`) on 88 synthetic edge cases and 36 public `fstab` files from GitHub repositories.

## Reference & Libraries
- Reference: `findmnt` from `util-linux 2.41.5` (`findmnt --fstab --tab-file <file> --json --output SOURCE,TARGET,FSTYPE,OPTIONS,FREQ,PASSNO`)
- Python: `jc==1.27.0` (`jc.parsers.fstab`), `pyfstab==0.2.0`
- Go: `github.com/d-tux/go-fstab@v0.0.0-20141204152952-eb4090f26517`, `github.com/antage/mntent@v0.0.0-20141129103236-834970000c6c`
- Rust: `fstab=0.4.0`, `filesystem-table=0.1.2`

## Reproduce
```bash
python3 -m venv .venv && .venv/bin/pip install jc==1.27.0 pyfstab==0.2.0
PY=$PWD/.venv/bin/python bash fstab/run_all.sh
```

Only file lists and SHA-256 hashes of the real-world sample are committed (`realworld/sources.tsv`); raw downloaded files are deleted automatically on exit.
