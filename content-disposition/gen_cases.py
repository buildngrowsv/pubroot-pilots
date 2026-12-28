#!/usr/bin/env python3
"""Write the 90 canonical synthetic Content-Disposition edge cases to cases.json."""
import json, os, sys

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
CASES = json.loads(r'''[
  {
    "id": "C001",
    "cat": "disposition",
    "desc": "bare attachment",
    "header": "attachment"
  },
  {
    "id": "C002",
    "cat": "disposition",
    "desc": "bare inline",
    "header": "inline"
  },
  {
    "id": "C003",
    "cat": "disposition",
    "desc": "uppercase INLINE",
    "header": "INLINE; filename=\"a.txt\""
  },
  {
    "id": "C004",
    "cat": "disposition",
    "desc": "mixed-case Attachment",
    "header": "Attachment; filename=\"a.txt\""
  },
  {
    "id": "C005",
    "cat": "disposition",
    "desc": "form-data with name and filename",
    "header": "form-data; name=\"upload\"; filename=\"a.txt\""
  },
  {
    "id": "C006",
    "cat": "disposition",
    "desc": "extension disposition token",
    "header": "custom-disp; filename=\"a.txt\""
  },
  {
    "id": "C007",
    "cat": "disposition",
    "desc": "empty header",
    "header": ""
  },
  {
    "id": "C008",
    "cat": "disposition",
    "desc": "missing disposition type (filename only)",
    "header": "filename=\"a.txt\""
  },
  {
    "id": "C009",
    "cat": "disposition",
    "desc": "trailing semicolon after filename",
    "header": "attachment; filename=\"a.txt\";"
  },
  {
    "id": "C010",
    "cat": "disposition",
    "desc": "double semicolon before filename",
    "header": "attachment;; filename=\"a.txt\""
  },
  {
    "id": "C011",
    "cat": "quoting",
    "desc": "standard quoted filename",
    "header": "attachment; filename=\"report.pdf\""
  },
  {
    "id": "C012",
    "cat": "quoting",
    "desc": "unquoted token filename",
    "header": "attachment; filename=report.pdf"
  },
  {
    "id": "C013",
    "cat": "quoting",
    "desc": "single-quoted filename (literal quotes per RFC 6266)",
    "header": "attachment; filename='report.pdf'"
  },
  {
    "id": "C014",
    "cat": "quoting",
    "desc": "quoted filename with spaces",
    "header": "attachment; filename=\"my report 2026.pdf\""
  },
  {
    "id": "C015",
    "cat": "quoting",
    "desc": "unquoted filename with space",
    "header": "attachment; filename=my report.pdf"
  },
  {
    "id": "C016",
    "cat": "quoting",
    "desc": "empty quoted filename",
    "header": "attachment; filename=\"\""
  },
  {
    "id": "C017",
    "cat": "quoting",
    "desc": "spaces around equals sign",
    "header": "attachment; filename = \"a.txt\""
  },
  {
    "id": "C018",
    "cat": "quoting",
    "desc": "uppercase FILENAME parameter",
    "header": "attachment; FILENAME=\"a.txt\""
  },
  {
    "id": "C019",
    "cat": "quoting",
    "desc": "mixed-case FileName parameter",
    "header": "attachment; FileName=\"a.txt\""
  },
  {
    "id": "C020",
    "cat": "quoting",
    "desc": "missing filename value (filename=)",
    "header": "attachment; filename="
  },
  {
    "id": "C021",
    "cat": "escapes",
    "desc": "escaped double quote inside quotes",
    "header": "attachment; filename=\"a\\\"b.txt\""
  },
  {
    "id": "C022",
    "cat": "escapes",
    "desc": "escaped backslash inside quotes",
    "header": "attachment; filename=\"a\\\\b.txt\""
  },
  {
    "id": "C023",
    "cat": "escapes",
    "desc": "escaped ordinary letter inside quotes",
    "header": "attachment; filename=\"\\a\\b.txt\""
  },
  {
    "id": "C024",
    "cat": "escapes",
    "desc": "semicolon inside quoted filename",
    "header": "attachment; filename=\"a;b.txt\""
  },
  {
    "id": "C025",
    "cat": "escapes",
    "desc": "equals sign inside quoted filename",
    "header": "attachment; filename=\"a=b.txt\""
  },
  {
    "id": "C026",
    "cat": "escapes",
    "desc": "comma inside quoted filename",
    "header": "attachment; filename=\"a,b.txt\""
  },
  {
    "id": "C027",
    "cat": "escapes",
    "desc": "percent sign in filename (must not decode)",
    "header": "attachment; filename=\"foo%20bar.txt\""
  },
  {
    "id": "C028",
    "cat": "escapes",
    "desc": "plus sign in filename (must not become space)",
    "header": "attachment; filename=\"foo+bar.txt\""
  },
  {
    "id": "C029",
    "cat": "escapes",
    "desc": "RFC 2047 encoded-word in filename (must stay literal)",
    "header": "attachment; filename=\"=?UTF-8?Q?hello_world.txt?=\""
  },
  {
    "id": "C030",
    "cat": "escapes",
    "desc": "unclosed double quote",
    "header": "attachment; filename=\"unclosed.txt"
  },
  {
    "id": "C031",
    "cat": "ext_param",
    "desc": "UTF-8 filename* with euro and space",
    "header": "attachment; filename*=UTF-8''%E2%82%AC%20rates.pdf"
  },
  {
    "id": "C032",
    "cat": "ext_param",
    "desc": "lowercase utf-8 charset",
    "header": "attachment; filename*=utf-8''%E2%82%AC%20rates.pdf"
  },
  {
    "id": "C033",
    "cat": "ext_param",
    "desc": "UTF-8 filename* with language tag en",
    "header": "attachment; filename*=UTF-8'en'hello%20world.txt"
  },
  {
    "id": "C034",
    "cat": "ext_param",
    "desc": "ISO-8859-1 filename* with pound sign",
    "header": "attachment; filename*=ISO-8859-1''%A3%20rates.pdf"
  },
  {
    "id": "C035",
    "cat": "ext_param",
    "desc": "lowercase hex percent encoding",
    "header": "attachment; filename*=UTF-8''%e2%82%ac.txt"
  },
  {
    "id": "C036",
    "cat": "ext_param",
    "desc": "plain ASCII unencoded filename*",
    "header": "attachment; filename*=UTF-8''plain-file_1.txt"
  },
  {
    "id": "C037",
    "cat": "ext_param",
    "desc": "invalid percent sequence %ZZ",
    "header": "attachment; filename*=UTF-8''bad%ZZ.txt"
  },
  {
    "id": "C038",
    "cat": "ext_param",
    "desc": "truncated percent sequence %2",
    "header": "attachment; filename*=UTF-8''bad%2"
  },
  {
    "id": "C039",
    "cat": "ext_param",
    "desc": "missing second single-quote in filename*",
    "header": "attachment; filename*=UTF-8'onlyone.txt"
  },
  {
    "id": "C040",
    "cat": "ext_param",
    "desc": "unknown charset SHIFT_JIS in filename*",
    "header": "attachment; filename*=SHIFT_JIS''%82%A0.txt"
  },
  {
    "id": "C041",
    "cat": "ext_param",
    "desc": "quoted filename* value (invalid per RFC 5987)",
    "header": "attachment; filename*=\"UTF-8''quoted.txt\""
  },
  {
    "id": "C042",
    "cat": "ext_param",
    "desc": "empty filename* value",
    "header": "attachment; filename*=UTF-8''"
  },
  {
    "id": "C043",
    "cat": "precedence",
    "desc": "filename then filename* (filename* wins)",
    "header": "attachment; filename=\"fallback.txt\"; filename*=UTF-8''preferred.txt"
  },
  {
    "id": "C044",
    "cat": "precedence",
    "desc": "filename* then filename (filename* wins)",
    "header": "attachment; filename*=UTF-8''preferred.txt; filename=\"fallback.txt\""
  },
  {
    "id": "C045",
    "cat": "precedence",
    "desc": "duplicate filename parameters",
    "header": "attachment; filename=\"first.txt\"; filename=\"second.txt\""
  },
  {
    "id": "C046",
    "cat": "precedence",
    "desc": "duplicate filename* parameters",
    "header": "attachment; filename*=UTF-8''first.txt; filename*=UTF-8''second.txt"
  },
  {
    "id": "C047",
    "cat": "precedence",
    "desc": "valid filename + malformed filename* (fallback)",
    "header": "attachment; filename=\"fallback.txt\"; filename*=UTF-8''bad%ZZ.txt"
  },
  {
    "id": "C048",
    "cat": "precedence",
    "desc": "empty filename + valid filename*",
    "header": "attachment; filename=\"\"; filename*=UTF-8''real.txt"
  },
  {
    "id": "C049",
    "cat": "precedence",
    "desc": "valid filename + empty filename*",
    "header": "attachment; filename=\"fallback.txt\"; filename*=UTF-8''"
  },
  {
    "id": "C050",
    "cat": "precedence",
    "desc": "extra parameters around filename",
    "header": "attachment; size=1024; filename=\"a.txt\"; creation-date=\"Wed, 12 Feb 1997 16:29:51 -0500\""
  },
  {
    "id": "C051",
    "cat": "precedence",
    "desc": "uppercase FILENAME* with lowercase filename",
    "header": "attachment; filename=\"low.txt\"; FILENAME*=UTF-8''HIGH.txt"
  },
  {
    "id": "C052",
    "cat": "precedence",
    "desc": "filename* with spaces around equals",
    "header": "attachment; filename* = UTF-8''spaced.txt"
  },
  {
    "id": "C053",
    "cat": "rfc2231",
    "desc": "two-part unencoded continuation",
    "header": "attachment; filename*0=\"hello \"; filename*1=\"world.txt\""
  },
  {
    "id": "C054",
    "cat": "rfc2231",
    "desc": "two-part UTF-8 encoded continuation",
    "header": "attachment; filename*0*=UTF-8''%E2%82%AC%20; filename*1*=rates.pdf"
  },
  {
    "id": "C055",
    "cat": "rfc2231",
    "desc": "out-of-order continuation (1 then 0)",
    "header": "attachment; filename*1=\"world.txt\"; filename*0=\"hello \""
  },
  {
    "id": "C056",
    "cat": "rfc2231",
    "desc": "gap in continuation index (0 and 2)",
    "header": "attachment; filename*0=\"a\"; filename*2=\"c.txt\""
  },
  {
    "id": "C057",
    "cat": "rfc2231",
    "desc": "mixed encoded *0* and plain *1",
    "header": "attachment; filename*0*=UTF-8''%E2%82%AC%20; filename*1=\"rates.pdf\""
  },
  {
    "id": "C058",
    "cat": "rfc2231",
    "desc": "single-section filename*0",
    "header": "attachment; filename*0=\"only.txt\""
  },
  {
    "id": "C059",
    "cat": "rfc2231",
    "desc": "continuation alongside plain filename",
    "header": "attachment; filename=\"plain.txt\"; filename*0=\"cont.txt\""
  },
  {
    "id": "C060",
    "cat": "rfc2231",
    "desc": "continuation with leading zero filename*00",
    "header": "attachment; filename*00=\"zero.txt\""
  },
  {
    "id": "C061",
    "cat": "security",
    "desc": "Unix parent traversal ../etc/passwd",
    "header": "attachment; filename=\"../etc/passwd\""
  },
  {
    "id": "C062",
    "cat": "security",
    "desc": "Unix absolute path /etc/passwd",
    "header": "attachment; filename=\"/etc/passwd\""
  },
  {
    "id": "C063",
    "cat": "security",
    "desc": "Windows parent traversal ..\\\\..\\\\win.ini",
    "header": "attachment; filename=\"..\\..\\win.ini\""
  },
  {
    "id": "C064",
    "cat": "security",
    "desc": "nested Unix path dir/sub/file.txt",
    "header": "attachment; filename=\"dir/sub/file.txt\""
  },
  {
    "id": "C065",
    "cat": "security",
    "desc": "Windows drive path C:\\\\temp\\\\a.txt",
    "header": "attachment; filename=\"C:\\temp\\a.txt\""
  },
  {
    "id": "C066",
    "cat": "security",
    "desc": "filename* with percent-encoded slash %2F",
    "header": "attachment; filename*=UTF-8''..%2Fsecret.txt"
  },
  {
    "id": "C067",
    "cat": "security",
    "desc": "filename* with percent-encoded backslash %5C",
    "header": "attachment; filename*=UTF-8''..%5Csecret.txt"
  },
  {
    "id": "C068",
    "cat": "security",
    "desc": "filename* with percent-encoded NUL %00",
    "header": "attachment; filename*=UTF-8''a%00.txt"
  },
  {
    "id": "C069",
    "cat": "security",
    "desc": "filename with embedded tab",
    "header": "attachment; filename=\"a\tb.txt\""
  },
  {
    "id": "C070",
    "cat": "security",
    "desc": "filename with dot-only ..",
    "header": "attachment; filename=\"..\""
  },
  {
    "id": "C071",
    "cat": "unicode",
    "desc": "raw UTF-8 accented char in quoted filename",
    "header": "attachment; filename=\"café.txt\""
  },
  {
    "id": "C072",
    "cat": "unicode",
    "desc": "raw UTF-8 CJK in quoted filename",
    "header": "attachment; filename=\"日本語.txt\""
  },
  {
    "id": "C073",
    "cat": "unicode",
    "desc": "4-byte UTF-8 emoji in filename*",
    "header": "attachment; filename*=UTF-8''%F0%9F%93%84.pdf"
  },
  {
    "id": "C074",
    "cat": "unicode",
    "desc": "combining acute accent in filename*",
    "header": "attachment; filename*=UTF-8''cafe%CC%81.txt"
  },
  {
    "id": "C075",
    "cat": "unicode",
    "desc": "RTL override U+202E in filename*",
    "header": "attachment; filename*=UTF-8''%E2%80%AEfdp.exe"
  },
  {
    "id": "C076",
    "cat": "unicode",
    "desc": "CJK percent-encoded in filename*",
    "header": "attachment; filename*=UTF-8''%E6%97%A5%E6%9C%AC%E8%AA%9E.pdf"
  },
  {
    "id": "C077",
    "cat": "unicode",
    "desc": "invalid UTF-8 byte %FF in UTF-8 filename*",
    "header": "attachment; filename*=UTF-8''bad%FF.txt"
  },
  {
    "id": "C078",
    "cat": "unicode",
    "desc": "overlong/invalid UTF-8 %C0%AF in filename*",
    "header": "attachment; filename*=UTF-8''%C0%AF.txt"
  },
  {
    "id": "C079",
    "cat": "unicode",
    "desc": "ISO-8859-1 raw Latin-1 char via filename*",
    "header": "attachment; filename*=iso-8859-1'en'caf%E9.txt"
  },
  {
    "id": "C080",
    "cat": "unicode",
    "desc": "spaces and tabs around semicolons",
    "header": "attachment \t ; \t filename=\"tabbed.txt\""
  },
  {
    "id": "C081",
    "cat": "malformed",
    "desc": "missing semicolon between disposition and param",
    "header": "attachment filename=\"a.txt\""
  },
  {
    "id": "C082",
    "cat": "malformed",
    "desc": "comma-separated dispositions",
    "header": "attachment, inline; filename=\"a.txt\""
  },
  {
    "id": "C083",
    "cat": "malformed",
    "desc": "leading semicolon before filename",
    "header": "; filename=\"a.txt\""
  },
  {
    "id": "C084",
    "cat": "malformed",
    "desc": "parameter without equals sign",
    "header": "attachment; bogus; filename=\"a.txt\""
  },
  {
    "id": "C085",
    "cat": "malformed",
    "desc": "duplicate disposition tokens",
    "header": "attachment; inline; filename=\"a.txt\""
  },
  {
    "id": "C086",
    "cat": "malformed",
    "desc": "unquoted filename with semicolon",
    "header": "attachment; filename=a;b.txt"
  },
  {
    "id": "C087",
    "cat": "malformed",
    "desc": "unquoted filename with slash",
    "header": "attachment; filename=a/b.txt"
  },
  {
    "id": "C088",
    "cat": "malformed",
    "desc": "very long filename (300 chars)",
    "header": "attachment; filename=\"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.txt\""
  },
  {
    "id": "C089",
    "cat": "malformed",
    "desc": "whitespace-only header",
    "header": "   \t  "
  },
  {
    "id": "C090",
    "cat": "malformed",
    "desc": "extra quote inside unquoted value",
    "header": "attachment; filename=a\"b.txt"
  }
]''')
with open(os.path.join(OUT, "cases.json"), "w") as f:
    json.dump(CASES, f, indent=2)
print(f"Generated {len(CASES)} cases")
