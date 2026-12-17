import struct
def tzif(tz):
    """A TZif version-3 file (RFC 8536; version 3 permits the footer extensions of section 3.3.1) with no transitions, one placeholder type (UTC offset 0, abbreviation '-00')
    and the footer tz, so a library that reads it must use the footer for every instant."""
    counts = struct.pack(">6l", 0, 0, 0, 0, 1, 4)     # isutcnt isstdcnt leapcnt timecnt typecnt charcnt
    body = struct.pack(">lBB", 0, 0, 0) + b"-00\0"
    head = b"TZif3" + b"\0" * 15
    return head + counts + body + head + counts + body + b"\n" + tz.encode("latin-1") + b"\n"
