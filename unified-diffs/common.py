import base64, json, os, tempfile
def case_bytes(c): return open(c["path"], "rb").read() if "path" in c else base64.b64decode(c["b64"])
def write_tmp(c):
    fd, p = tempfile.mkstemp(prefix="udiff-", suffix=".patch"); os.write(fd, case_bytes(c)); os.close(fd); return p
