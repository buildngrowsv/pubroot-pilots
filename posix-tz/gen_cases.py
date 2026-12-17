#!/usr/bin/env python3
"""Write cases.json: synthetic TZ strings. 'posix' marks whether we read POSIX.1-2024 (XBD 8.3, TZ) as allowing the
string; it is an annotation for the reader and is not used to score anything."""
import json, os
C = [
 # basic standard-time-only strings
 ("UTC0", "UTC, zero offset", True), ("GMT0", "GMT, zero offset", True), ("EST5", "five hours west", True),
 ("JST-9", "nine hours east", True), ("IST-5:30", "half-hour offset", True), ("NPT-5:45", "45-minute offset", True),
 ("XAA-5:30:15", "offset with seconds", True), ("XAA+5", "explicit plus sign", True), ("XAA05", "leading zero in hours", True),
 ("XAA24", "offset 24 hours (POSIX maximum)", True), ("XAA-24", "offset -24 hours", True), ("XAA24:59:59", "offset 24:59:59", True),
 ("XAA25", "offset 25 hours (out of range)", False), ("XAA5:60", "minutes 60 (out of range)", False), ("XAA5:", "colon without minutes", False),
 ("XAA5:30:60", "seconds 60 (out of range)", False), ("<+0545>-5:45", "angle-bracket abbreviation with digits and sign", True),
 ("<-03>3", "angle-bracket negative-looking abbreviation", True), ("<A>0", "one-character angle-bracket abbreviation", False),
 ("<AB>0", "two-character angle-bracket abbreviation", False), ("AB0", "two-letter abbreviation", False),
 ("ABCDEFGHIJ-1", "ten-letter abbreviation", True), ("abc5", "lower-case abbreviation", True), ("<UTC>0", "UTC in angle brackets", True),
 ("EST", "abbreviation without offset", False), ("5", "offset without abbreviation", False), ("EST5x", "trailing garbage after offset", False),
 (":America/New_York", "colon form (implementation-defined)", True), ("<+05>-5<+06>", "DST name without offset or rule, angle brackets", True),
 # DST with default and explicit offsets/rules
 ("EST5EDT", "DST without a rule (implementation-defined default)", True), ("EST5EDT4", "explicit DST offset without a rule", True),
 ("EST5EDT,M3.2.0,M11.1.0", "US rules, default 02:00 times", True), ("EST5EDT,M3.2.0/2:00:00,M11.1.0/2:00:00", "US rules, explicit times", True),
 ("CET-1CEST,M3.5.0,M10.5.0/3", "EU rules", True), ("AEST-10AEDT,M10.1.0,M4.1.0/3", "southern hemisphere (start after end)", True),
 ("<+1030>-10:30<+11>-11,M10.1.0,M4.1.0", "Lord Howe: 30-minute DST", True), ("XAA0YBB-2,M3.5.0,M10.5.0", "two-hour DST", True),
 ("IST-1GMT0,M10.5.0,M3.5.0/1", "Europe/Dublin negative DST form", True), ("XAA5YBB5,M3.2.0,M11.1.0", "DST offset equal to standard", True),
 ("XAA5YBB6,M3.2.0,M11.1.0", "DST offset west of standard", True), ("NST3:30NDT,M3.2.0,M11.1.0", "Newfoundland half hours", True),
 ("EST5EDT,M3.2.0", "only a start rule", False), ("EST5EDT,", "comma without rules", False), ("EST5EDT,M3.2.0,M11.1.0x", "trailing garbage after rules", False),
 ("EST5EDT,M3.2.0,M11.1.0,", "trailing comma", False),
 # M rules
 ("XAA3YBB,M2.5.0,M10.5.0", "last Sunday of February (week 5)", True), ("XAA3YBB,M3.5.6,M10.5.6", "last Saturday (day 6)", True),
 ("XAA3YBB,M1.1.0,M12.5.6", "first Sunday of January to last Saturday of December", True), ("XAA3YBB,M12.5.0,M1.1.0", "December to January", True),
 ("XAA3YBB,M3.1.1,M3.4.1", "both rules in one month", True), ("XAA3YBB,M3.2.0,M3.2.0", "start equals end", True),
 ("XAA3YBB,M13.1.0,M11.1.0", "month 13", False), ("XAA3YBB,M0.1.0,M11.1.0", "month 0", False), ("XAA3YBB,M3.6.0,M11.1.0", "week 6", False),
 ("XAA3YBB,M3.0.0,M11.1.0", "week 0", False), ("XAA3YBB,M3.2.7,M11.1.0", "day 7", False), ("XAA3YBB,M03.02.00,M11.01.00", "leading zeros in M rule", True),
 # Julian rules
 ("XAA3YBB,J60,J300", "Jn: day 60 never counts Feb 29", True), ("XAA3YBB,59,299", "zero-based n: counts Feb 29", True),
 ("XAA3YBB,J1,J365", "J1 to J365", True), ("XAA3YBB,0,365", "0 to 365 (day 365 exists only in leap years)", True),
 ("XAA3YBB,J0,J365", "J0 (out of range)", False), ("XAA3YBB,J1,J366", "J366 (out of range)", False), ("XAA3YBB,0,366", "366 (out of range)", False),
 ("XAA3YBB,J59,J61", "around February 29", True), ("XAA3YBB,58,60", "zero-based around February 29", True),
 # transition times
 ("XAA3YBB,M3.2.0/0,M11.1.0/0", "times 0", True), ("XAA3YBB,M3.2.0/24,M11.1.0/24", "times 24", True),
 ("XAA3YBB,M3.2.0/26,M11.1.0/25", "times beyond 24 h (RFC 8536 extension)", True), ("XAA3YBB,M3.2.0/-1,M11.1.0/-2", "negative times (RFC 8536 extension)", True),
 ("XAA3YBB,M3.2.0/167,M11.1.0/-167", "times 167 and -167 (RFC 8536 limits)", True), ("XAA3YBB,M3.2.0/168,M11.1.0", "time 168 (beyond RFC 8536)", False),
 ("XAA3YBB,M3.2.0/2:30:45,M11.1.0/1:15:30", "times with seconds", True), ("XAA3YBB,M3.2.0/+2,M11.1.0/+1", "explicit plus sign in times", False),
 ("XAA3YBB,M3.2.0/2:60,M11.1.0", "time minutes 60", False), ("<-03>3<-02>,M3.5.0/-2,M10.5.0/-1", "America/Nuuk form", True),
 ("IST-2IDT,M3.4.4/26,M10.5.0", "Asia/Jerusalem form", True), ("<-04>4<-03>,M9.1.6/24,M4.1.6/24", "America/Santiago form", True),
 # permanent DST and edge idioms
 ("EST5EDT,0/0,J365/25", "permanent DST idiom (RFC 8536 example)", True), ("XAA-1YBB,0/0,J365/25", "permanent DST east", True),
 ("<+00>0<+01>,0/0,J365/25", "permanent DST with angle brackets", True), ("XAA3YBB,J1/0,J365/24", "DST from Jan 1 00:00 to Dec 31 24:00", True),
 ("XAA-14", "offset -14 (Line Islands)", True), ("XAA12", "offset 12 west", True), ("<+1245>-12:45<+1345>,M9.5.0/2:45,M4.1.0/3:45", "Chatham form", True),
 ("XAA3YBB,M3.2.0,M11.1.0/2,", "trailing comma after times", False), (" EST5", "leading space", False), ("EST 5", "space before offset", False),
 ("<EST5", "unterminated angle bracket", False), ("<>5", "empty angle brackets", False), ("<EST-5>5", "angle-bracket abbreviation containing '-5'", True),
 ("XAA3YBB2,M3.2.0,M11.1.0", "DST offset 2 hours east of a 3-hour-west standard", True), ("XAA-3YBB-2:30,M3.2.0,M11.1.0", "DST with minutes", True),
 ("XAA3EDT4,0/0,J365/23", "all-year DST with negative DST (RFC 9636 example)", True),
]
cases = [dict(id=f"c{i:03d}", tz=t, desc=d, posix=p) for i, (t, d, p) in enumerate(C, 1)]
json.dump(cases, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cases.json"), "w"), indent=1)
print(len(cases), "cases")
