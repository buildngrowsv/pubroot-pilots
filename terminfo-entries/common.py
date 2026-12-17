import base64, os
def write_tree(d, cases):
    """Write every case to d/<first char>/<id>; return {id: path}."""
    out = {}
    for c in cases:
        p = os.path.join(d, c["id"][0], c["id"]); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(base64.b64decode(c["b64"])); out[c["id"]] = p
    return out
