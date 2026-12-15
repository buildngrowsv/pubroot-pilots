import base64, os
def write_case(d, c):
    if "path" in c: return c["path"]  # real-world case: the fetched file itself
    p = os.path.join(d, c["id"]); open(p, "wb").write(base64.b64decode(c["b64"])); os.chmod(p, 0o755); return p
