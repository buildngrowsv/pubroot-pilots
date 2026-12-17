# terminfo-entries: compiled terminfo parsers vs ncurses

Differential test of seven libraries that read compiled terminfo entries (term(5) legacy format, magic 0432, and the
ncurses 6.1+ 32-bit number format, magic 01036, with the extended capability section) against ncurses 6.5 libtinfo.

| Library | Version | Language |
|---|---|---|
| term | 1.2.1 | Rust |
| terminfo | 0.9.0 | Rust |
| termini | 1.0.0 | Rust |
| terminfo-lean | 0.1.2 | Rust |
| github.com/xo/terminfo | v1.3.1 | Go |
| github.com/Nvveen/Gotty | v0.0.0-20120604004816-cd527374f1e5 | Go |
| blessed (Tput.parseTerminfo) | 0.1.81 | JavaScript |

Reference (ref.py): ncurses 6.5 (Debian trixie libtinfo6 6.5+20250216-2). Primary reader: _nc_read_file_entry(), the
function setupterm() uses to load a file, called through ctypes with the ncurses 6.5 TERMTYPE2 layout. Cross-check:
setupterm() with use_env(FALSE) and tigetflag/tigetnum/tigetstr on the same names; ref.py stores 'same', 'differs'
or 'refused (err=N)' per entry (setupterm refuses hardcopy and generic entries by design).

Compared model: names (the '|' fields), true booleans, numbers (negative values count as absent), strings as bytes,
standard and extended capabilities. terminfo (Rust), termini (Rust) and Gotty (Go) cannot list what they parsed,
so they are asked for every ncurses capability name plus the extended names the reference found.

Inputs:
- cases.json: 94 synthetic entries (44 compiled by ncurses tic 6.5 from terminfo source, 50 built byte by byte,
  many malformed). Bytes are stored, so reruns do not need tic. REGEN=1 regenerates with gen_cases.py.
- Real-world sample: every compiled entry in Debian trixie ncurses-term and ncurses-base 6.5+20250216-2
  (1,843 unique files). realworld/debs.sha256 pins the packages; realworld/sources.tsv lists path, SHA-256 and size.
  The run downloads the packages, compares, and deletes the extracted copies; only lists and hashes are kept.

Run (Linux x86_64, ncurses 6.5 libtinfo.so.6 and infocmp, dpkg-deb, curl, python3, Go >= 1.24, Rust >= 1.88, Node >= 20):

    CARGO=cargo ./run_all.sh

Outputs in results/: cases.report.txt (summary and verdict matrix), cases.why.txt (every difference with values),
realworld.report.txt / realworld.why.txt (capability names only, no values), *.summary.json, realworld.stats.txt,
versions.txt. Two in-tree runs gave byte-identical results.
