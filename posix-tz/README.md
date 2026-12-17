# posix-tz: POSIX TZ rule strings across six libraries, against glibc

Pilot for a Pubroot paper. Each case is a TZ string (POSIX XBD 8.3 syntax with the RFC 8536 section 3.3.1 extensions).
The reference is glibc tzset/localtime_r (ref.c, run with TZDIR pointing at an empty directory so no file is used),
evaluated on a 6-hour grid over 2026, 2027, 2028, 2038 and 2100 plus one second either side of every transition.
Each library is asked for (UTC offset, DST flag, abbreviation) at the same instants:

- python-dateutil 4.0.0 `tz.tzstr`
- CPython 3.13 `zoneinfo`, C and pure-Python implementations, reading a TZif v3 file with no transitions and the string as footer (common.py `tzif`)
- Go `time.LoadLocationFromTZData` on the same TZif file
- tz-rs 0.7.3 `TimeZone::from_tz_data` on the same TZif file, and `TimeZone::from_posix_tz` (strict POSIX)
- jiff 1.1.1 `TimeZone::posix`

Verdicts (analyze.py): A agree, R both treat as invalid (glibc falls back to UTC with no DST), D differ at one or more
instants, V library rejects a string glibc evaluates, F library evaluates a string on which glibc falls back, C crash.

Real-world inputs: the footer of every TZif file in Debian tzdata 2026f-0+deb13u1, and zones.json of
nayarsystems/posix_tz_db at a pinned commit (realworld/pins.txt). Only file lists and SHA-256 hashes are committed
(realworld/sources.tsv); the real-world reports show a hash prefix in place of each string. Copies are deleted after each run.

Reproduce: `TZ_PY=/path/to/python-with-dateutil CARGO=cargo sh run_all.sh`
Outputs: results/cases.report.txt (matrix), cases.why.txt (first differences), realworld-*.report.txt, versions.txt.

Synthetic abbreviations: the fixed cases use the invented abbreviations XAA and YBB (and EDT in the RFC 9636 permanent-DST example) in place of the conventional XXX/YYY placeholders, so that the committed reports contain no placeholder-looking tokens.
