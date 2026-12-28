#!/usr/bin/env python3
import base64, json, os, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
CASES_DIR = os.path.join(OUT, "cases")
os.makedirs(CASES_DIR, exist_ok=True)
CASES = json.loads(r'''[
  {
    "id": "S001",
    "cat": "line_endings",
    "desc": "standard LF single cue",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjA0LDUwMApIZWxsbyB3b3JsZAoK"
  },
  {
    "id": "S002",
    "cat": "line_endings",
    "desc": "CRLF line endings (two cues)",
    "b64": "MQ0KMDA6MDA6MDEsMDAwIC0tPiAwMDowMDowMiwwMDANCkZpcnN0DQoNCjINCjAwOjAwOjAzLDAwMCAtLT4gMDA6MDA6MDQsMDAwDQpTZWNvbmQNCg0K"
  },
  {
    "id": "S003",
    "cat": "line_endings",
    "desc": "CR-only line endings",
    "b64": "MQ0wMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMA1GaXJzdA0NMg0wMDowMDowMywwMDAgLS0+IDAwOjAwOjA0LDAwMA1TZWNvbmQN"
  },
  {
    "id": "S004",
    "cat": "line_endings",
    "desc": "missing trailing newline",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApObyBuZXdsaW5l"
  },
  {
    "id": "S005",
    "cat": "line_endings",
    "desc": "leading blank lines before cue 1",
    "b64": "CgoKMQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApBZnRlciBibGFua3MK"
  },
  {
    "id": "S006",
    "cat": "line_endings",
    "desc": "three blank lines between cues",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApPbmUKCgoKMgowMDowMDowMywwMDAgLS0+IDAwOjAwOjA0LDAwMApUd28K"
  },
  {
    "id": "S007",
    "cat": "line_endings",
    "desc": "empty file",
    "b64": ""
  },
  {
    "id": "S008",
    "cat": "line_endings",
    "desc": "whitespace-only file",
    "b64": "ICAgCgkKCg=="
  },
  {
    "id": "S009",
    "cat": "line_endings",
    "desc": "UTF-8 BOM before cue 1",
    "b64": "77u/MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApCT00gY3VlCg=="
  },
  {
    "id": "S010",
    "cat": "numbering",
    "desc": "sequence starting at 0",
    "b64": "MAowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApaZXJvIGluZGV4Cg=="
  },
  {
    "id": "S011",
    "cat": "numbering",
    "desc": "sequence starting at 5",
    "b64": "NQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApTdGFydHMgYXQgZml2ZQo="
  },
  {
    "id": "S012",
    "cat": "numbering",
    "desc": "non-sequential indices (1, 3, 2)",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApBCgozCjAwOjAwOjAzLDAwMCAtLT4gMDA6MDA6MDQsMDAwCkIKCjIKMDA6MDA6MDUsMDAwIC0tPiAwMDowMDowNiwwMDAKQwo="
  },
  {
    "id": "S013",
    "cat": "numbering",
    "desc": "duplicate sequence numbers (1, 1)",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApBCgoxCjAwOjAwOjAzLDAwMCAtLT4gMDA6MDA6MDQsMDAwCkIK"
  },
  {
    "id": "S014",
    "cat": "numbering",
    "desc": "missing sequence number before timestamp",
    "b64": "MDA6MDA6MDEsMDAwIC0tPiAwMDowMDowMiwwMDAKTm8gaW5kZXgK"
  },
  {
    "id": "S015",
    "cat": "numbering",
    "desc": "negative sequence number -1",
    "b64": "LTEKMDA6MDA6MDEsMDAwIC0tPiAwMDowMDowMiwwMDAKTmVnIGluZGV4Cg=="
  },
  {
    "id": "S016",
    "cat": "numbering",
    "desc": "leading zeros in index 001",
    "b64": "MDAxCjAwOjAwOjAxLDAwMCAtLT4gMDA6MDA6MDIsMDAwClBhZGRlZCBpbmRleAo="
  },
  {
    "id": "S017",
    "cat": "numbering",
    "desc": "trailing spaces after index",
    "b64": "MSAgIAowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApTcGFjZWQgaW5kZXgK"
  },
  {
    "id": "S018",
    "cat": "numbering",
    "desc": "large sequence number 999999",
    "b64": "OTk5OTk5CjAwOjAwOjAxLDAwMCAtLT4gMDA6MDA6MDIsMDAwCkJpZyBpbmRleAo="
  },
  {
    "id": "S019",
    "cat": "timestamps",
    "desc": "dot millisecond separator",
    "b64": "MQowMDowMDowMS4wMDAgLS0+IDAwOjAwOjA0LjUwMApEb3QgbXMK"
  },
  {
    "id": "S020",
    "cat": "timestamps",
    "desc": "mixed comma start and dot end",
    "b64": "MQowMDowMDowMSwyNTAgLS0+IDAwOjAwOjA0Ljc1MApNaXhlZAo="
  },
  {
    "id": "S021",
    "cat": "timestamps",
    "desc": "1-digit milliseconds (,5)",
    "b64": "MQowMDowMDowMSw1IC0tPiAwMDowMDowNCw1Ck9uZSBkaWdpdCBtcwo="
  },
  {
    "id": "S022",
    "cat": "timestamps",
    "desc": "2-digit milliseconds (,50)",
    "b64": "MQowMDowMDowMSw1MCAtLT4gMDA6MDA6MDQsNTAKVHdvIGRpZ2l0IG1zCg=="
  },
  {
    "id": "S023",
    "cat": "timestamps",
    "desc": "1-digit hour (0:00:01,000)",
    "b64": "MQowOjAwOjAxLDAwMCAtLT4gMDowMDowNCwwMDAKT25lIGRpZ2l0IGhvdXIK"
  },
  {
    "id": "S024",
    "cat": "timestamps",
    "desc": "3-digit hour (100:00:01,000)",
    "b64": "MQoxMDA6MDA6MDEsMDAwIC0tPiAxMDA6MDA6MDQsMDAwClRocmVlIGRpZ2l0IGhvdXIK"
  },
  {
    "id": "S025",
    "cat": "timestamps",
    "desc": "extra spaces around arrow",
    "b64": "MQowMDowMDowMSwwMDAgICAtLT4gICAwMDowMDowNCwwMDAKRXh0cmEgc3BhY2VzCg=="
  },
  {
    "id": "S026",
    "cat": "timestamps",
    "desc": "no spaces around arrow",
    "b64": "MQowMDowMDowMSwwMDAtLT4wMDowMDowNCwwMDAKTm8gc3BhY2VzCg=="
  },
  {
    "id": "S027",
    "cat": "timestamps",
    "desc": "tab around arrow",
    "b64": "MQowMDowMDowMSwwMDAJLS0+CTAwOjAwOjA0LDAwMApUYWJiZWQgYXJyb3cK"
  },
  {
    "id": "S028",
    "cat": "timestamps",
    "desc": "trailing spaces after end timestamp",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjA0LDAwMCAgIApUcmFpbGluZyB3cwo="
  },
  {
    "id": "S029",
    "cat": "timing",
    "desc": "zero duration (start == end)",
    "b64": "MQowMDowMDowMiwwMDAgLS0+IDAwOjAwOjAyLDAwMApaZXJvIGR1cgo="
  },
  {
    "id": "S030",
    "cat": "timing",
    "desc": "reversed timestamp (start > end)",
    "b64": "MQowMDowMDowNSwwMDAgLS0+IDAwOjAwOjAyLDAwMApSZXZlcnNlZAo="
  },
  {
    "id": "S031",
    "cat": "timing",
    "desc": "overlapping cues",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjA1LDAwMApGaXJzdAoKMgowMDowMDowMywwMDAgLS0+IDAwOjAwOjA3LDAwMApTZWNvbmQK"
  },
  {
    "id": "S032",
    "cat": "timing",
    "desc": "out-of-order cues (cue 2 earlier than cue 1)",
    "b64": "MQowMDowMDoxMCwwMDAgLS0+IDAwOjAwOjEyLDAwMApMYXRlcgoKMgowMDowMDowMiwwMDAgLS0+IDAwOjAwOjA0LDAwMApFYXJsaWVyCg=="
  },
  {
    "id": "S033",
    "cat": "timing",
    "desc": "minute >= 60 (00:65:00,000)",
    "b64": "MQowMDo2NTowMCwwMDAgLS0+IDAwOjY1OjA1LDAwMApNaW4gNjUK"
  },
  {
    "id": "S034",
    "cat": "timing",
    "desc": "second >= 60 (00:00:75,000)",
    "b64": "MQowMDowMDo3NSwwMDAgLS0+IDAwOjAwOjgwLDAwMApTZWMgNzUK"
  },
  {
    "id": "S035",
    "cat": "timing",
    "desc": "negative start timestamp",
    "b64": "MQotMDA6MDA6MDEsMDAwIC0tPiAwMDowMDowMiwwMDAKTmVnIHRpbWUK"
  },
  {
    "id": "S036",
    "cat": "timing",
    "desc": "4-digit milliseconds (,1234)",
    "b64": "MQowMDowMDowMSwxMjM0IC0tPiAwMDowMDowNCw1Njc4CkZvdXIgZGlnaXQgbXMK"
  },
  {
    "id": "S037",
    "cat": "timing",
    "desc": "missing milliseconds (00:00:01 --> 00:00:04)",
    "b64": "MQowMDowMDowMSAtLT4gMDA6MDA6MDQKTm8gbXMK"
  },
  {
    "id": "S038",
    "cat": "positioning",
    "desc": "SubRip X1/X2/Y1/Y2 coordinates",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjA0LDAwMCAgWDE6MTAwIFgyOjUwMCBZMTo0MDAgWTI6NDUwClBvc2l0aW9uZWQK"
  },
  {
    "id": "S039",
    "cat": "positioning",
    "desc": "lowercase x1/x2/y1/y2 coordinates",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjA0LDAwMCB4MToxMCB4MjoyMDAgeTE6MTAgeTI6NTAKTG93ZXIgcG9zCg=="
  },
  {
    "id": "S040",
    "cat": "positioning",
    "desc": "trailing comment text after end timestamp",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjA0LDAwMCBzcGVha2VyOkFsaWNlCkNvbW1lbnRlZAo="
  },
  {
    "id": "S041",
    "cat": "positioning",
    "desc": "WebVTT-style align:middle after timestamp",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjA0LDAwMCBhbGlnbjptaWRkbGUKQWxpZ25lZAo="
  },
  {
    "id": "S042",
    "cat": "positioning",
    "desc": "WebVTT-style position:50% line:90%",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjA0LDAwMCBwb3NpdGlvbjo1MCUgbGluZTo5MCUKVlRUIHBvcwo="
  },
  {
    "id": "S043",
    "cat": "positioning",
    "desc": "single-dash arrow (->)",
    "b64": "MQowMDowMDowMSwwMDAgLT4gMDA6MDA6MDQsMDAwClNob3J0IGFycm93Cg=="
  },
  {
    "id": "S044",
    "cat": "positioning",
    "desc": "triple-dash arrow (--->)",
    "b64": "MQowMDowMDowMSwwMDAgLS0tPiAwMDowMDowNCwwMDAKTG9uZyBhcnJvdwo="
  },
  {
    "id": "S045",
    "cat": "positioning",
    "desc": "zero start time 00:00:00,000",
    "b64": "MQowMDowMDowMCwwMDAgLS0+IDAwOjAwOjAxLDAwMApBdCB6ZXJvCg=="
  },
  {
    "id": "S046",
    "cat": "text",
    "desc": "two-line cue text",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjA0LDAwMApMaW5lIG9uZQpMaW5lIHR3bwo="
  },
  {
    "id": "S047",
    "cat": "text",
    "desc": "three-line cue text",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjA0LDAwMApMMQpMMgpMMwo="
  },
  {
    "id": "S048",
    "cat": "text",
    "desc": "empty cue text before second cue",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMAoKMgowMDowMDowMywwMDAgLS0+IDAwOjAwOjA0LDAwMApTZWNvbmQK"
  },
  {
    "id": "S049",
    "cat": "text",
    "desc": "whitespace-only cue text line",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMAogICAKCjIKMDA6MDA6MDMsMDAwIC0tPiAwMDowMDowNCwwMDAKU2Vjb25kCg=="
  },
  {
    "id": "S050",
    "cat": "text",
    "desc": "cue text is a bare integer (42)",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMAo0MgoKMgowMDowMDowMywwMDAgLS0+IDAwOjAwOjA0LDAwMApOZXh0Cg=="
  },
  {
    "id": "S051",
    "cat": "text",
    "desc": "cue text contains arrow -->",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApBIC0tPiBCCg=="
  },
  {
    "id": "S052",
    "cat": "text",
    "desc": "cue text contains fake timestamp line",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApTZWUgMDA6MDA6MDUsMDAwIC0tPiAwMDowMDowNiwwMDAK"
  },
  {
    "id": "S053",
    "cat": "text",
    "desc": "leading and trailing spaces in cue text",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMAogIHBhZGRlZCB0ZXh0ICAK"
  },
  {
    "id": "S054",
    "cat": "text",
    "desc": "spaces on separator line between cues",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApGaXJzdAogICAKMgowMDowMDowMywwMDAgLS0+IDAwOjAwOjA0LDAwMApTZWNvbmQK"
  },
  {
    "id": "S055",
    "cat": "text",
    "desc": "missing blank line between two cues",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApGaXJzdAoyCjAwOjAwOjAzLDAwMCAtLT4gMDA6MDA6MDQsMDAwClNlY29uZAo="
  },
  {
    "id": "S056",
    "cat": "markup",
    "desc": "italic tag <i>...</i>",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMAo8aT5JdGFsaWM8L2k+Cg=="
  },
  {
    "id": "S057",
    "cat": "markup",
    "desc": "bold tag <b>...</b>",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMAo8Yj5Cb2xkPC9iPgo="
  },
  {
    "id": "S058",
    "cat": "markup",
    "desc": "underline tag <u>...</u>",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMAo8dT5VbmRlcjwvdT4K"
  },
  {
    "id": "S059",
    "cat": "markup",
    "desc": "font color tag",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMAo8Zm9udCBjb2xvcj0iI2ZmMDAwMCI+UmVkPC9mb250Pgo="
  },
  {
    "id": "S060",
    "cat": "markup",
    "desc": "nested bold and italic tags",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMAo8Yj48aT5Cb3RoPC9pPjwvYj4K"
  },
  {
    "id": "S061",
    "cat": "markup",
    "desc": "unclosed italic tag",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMAo8aT5VbmNsb3NlZAo="
  },
  {
    "id": "S062",
    "cat": "markup",
    "desc": "ASS alignment override {\\an8}",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMAp7XGFuOH1Ub3AgdGV4dAo="
  },
  {
    "id": "S063",
    "cat": "markup",
    "desc": "ASS bold override {\\b1}...{\\b0}",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMAp7XGIxfUFTUyBCb2xke1xiMH0K"
  },
  {
    "id": "S064",
    "cat": "markup",
    "desc": "angle brackets math a < b > c",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMAphIDwgYiA+IGMK"
  },
  {
    "id": "S065",
    "cat": "markup",
    "desc": "HTML entities &amp; &lt; &gt;",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApUb20gJmFtcDsgSmVycnkgJmx0OzMmZ3Q7Cg=="
  },
  {
    "id": "S066",
    "cat": "unicode",
    "desc": "UTF-8 accented Latin café",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApjYWbDqSBuYcOvdmUK"
  },
  {
    "id": "S067",
    "cat": "unicode",
    "desc": "UTF-8 CJK Japanese",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMArml6XmnKzoqp7lrZfluZUK"
  },
  {
    "id": "S068",
    "cat": "unicode",
    "desc": "UTF-8 Arabic RTL",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMArZhdix2K3YqNinINio2KfZhNi52KfZhNmFCg=="
  },
  {
    "id": "S069",
    "cat": "unicode",
    "desc": "UTF-8 4-byte emoji",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApBY3Rpb24g8J+OrAo="
  },
  {
    "id": "S070",
    "cat": "unicode",
    "desc": "zero-width space U+200B in text",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApoZWxsb+KAi3dvcmxkCg=="
  },
  {
    "id": "S071",
    "cat": "unicode",
    "desc": "NBSP U+00A0 in text",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApoZWxsb8Kgd29ybGQK"
  },
  {
    "id": "S072",
    "cat": "unicode",
    "desc": "raw Latin-1 byte 0xe9 in text",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApjYWbpCg=="
  },
  {
    "id": "S073",
    "cat": "unicode",
    "desc": "invalid UTF-8 byte 0xff in text",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApiYWT/Cg=="
  },
  {
    "id": "S074",
    "cat": "unicode",
    "desc": "embedded NUL byte 0x00 in text",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMAphAGIK"
  },
  {
    "id": "S075",
    "cat": "malformed",
    "desc": "garbage text before cue 1",
    "b64": "Z2FyYmFnZSBoZWFkZXIKCjEKMDA6MDA6MDEsMDAwIC0tPiAwMDowMDowMiwwMDAKVmFsaWQK"
  },
  {
    "id": "S076",
    "cat": "malformed",
    "desc": "malformed cue between two valid cues",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApHb29kMQoKMgpub3QgYSB0aW1lc3RhbXAKQmFkCgozCjAwOjAwOjA1LDAwMCAtLT4gMDA6MDA6MDYsMDAwCkdvb2QyCg=="
  },
  {
    "id": "S077",
    "cat": "malformed",
    "desc": "missing end timestamp",
    "b64": "MQowMDowMDowMSwwMDAgLS0+Ck5vIGVuZAo="
  },
  {
    "id": "S078",
    "cat": "malformed",
    "desc": "missing arrow between timestamps",
    "b64": "MQowMDowMDowMSwwMDAgMDA6MDA6MDIsMDAwCk5vIGFycm93Cg=="
  },
  {
    "id": "S079",
    "cat": "malformed",
    "desc": "dangling index only at EOF",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApHb29kCgoyCg=="
  },
  {
    "id": "S080",
    "cat": "malformed",
    "desc": "dangling timestamp only at EOF",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjAyLDAwMApHb29kCgoyCjAwOjAwOjAzLDAwMCAtLT4gMDA6MDA6MDQsMDAwCg=="
  },
  {
    "id": "S081",
    "cat": "malformed",
    "desc": "long cue text (1500 chars)",
    "b64": "MQowMDowMDowMSwwMDAgLS0+IDAwOjAwOjA1LDAwMAp3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZCB3b3JkIHdvcmQgd29yZAo="
  },
  {
    "id": "S082",
    "cat": "malformed",
    "desc": "WEBVTT header before SRT cues",
    "b64": "V0VCVlRUCgoxCjAwOjAwOjAxLDAwMCAtLT4gMDA6MDA6MDIsMDAwCkFmdGVyIFZUVAo="
  },
  {
    "id": "S083",
    "cat": "malformed",
    "desc": "non-numeric sequence index (abc)",
    "b64": "YWJjCjAwOjAwOjAxLDAwMCAtLT4gMDA6MDA6MDIsMDAwCkFscGhhIGlkeAo="
  },
  {
    "id": "S084",
    "cat": "malformed",
    "desc": "only random prose (not SRT)",
    "b64": "VGhpcyBpcyBub3QgYSBzdWJ0aXRsZSBmaWxlIGF0IGFsbC4KSnVzdCB0d28gbGluZXMgb2YgdGV4dC4K"
  }
]''')
meta = []
for c in CASES:
    raw = base64.b64decode(c["b64"])
    open(os.path.join(CASES_DIR, f"{c['id']}.srt"), "wb").write(raw)
    meta.append({"id": c["id"], "cat": c["cat"], "desc": c["desc"], "size": len(raw)})
json.dump(meta, open(os.path.join(OUT, "cases.json"), "w"), indent=2)
print(f"Generated {len(meta)} SRT cases")
