#!/usr/bin/env python3
"""Reference: what Linux execve (and, for env shebangs, GNU coreutils env 9.7) actually runs.
Usage: ref.py cases.json out.json
For each case a throwaway root is built: env (real, from tools/root-src), the loader and libc, merged-/usr symlinks
(/bin, /lib, /lib64), and copies of the static probe (.probe) at every absolute path and under /usr/bin for every
bare name that occurs in the first line (a superset; a copy of env is placed wherever the name is env). The case is
written to /s and executed by `.runner ROOT` (chroot, then a direct execve of /s, no shell fallback) inside an unprivileged user, mount and PID namespace with /proc
mounted, PATH=/usr/local/bin:/usr/bin:/bin. The kernel and env decide everything; the probe only reports what was
started: {status: ok, exe, program (basename of exe), args (argv without argv[0] and the trailing /s)}.
Otherwise status is the execve errno name (ENOEXEC, ENOENT, ELOOP, ...), env-error, env-printed-environment, or\n\"no exit in 10 s\" (env re-executing the script, which starts env again)."""
import base64, json, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, "tools", "root-src"); PROBE = os.path.join(HERE, ".probe")
sys.path.insert(0, HERE); from common import write_case
def first_line(b): return b.split(b"\n", 1)[0][:1024]
def put(root, path, src):
    dst = os.path.join(os.fsencode(root), path.lstrip(b"/"))
    if os.path.lexists(dst): return
    try:
        os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(src, dst); os.chmod(dst, 0o755)
    except OSError: pass  # a name the file system cannot hold is left out, as it would be on a real system
def build(root, body, files, noprov):
    for d in ("usr/bin", "usr/lib/x86_64-linux-gnu", "usr/lib64", "usr/local/bin", "proc", "tmp"): os.makedirs(os.path.join(root, d), exist_ok=True)
    for l, t in (("bin", "usr/bin"), ("lib", "usr/lib"), ("lib64", "usr/lib64"), ("sbin", "usr/bin")): os.symlink(t, os.path.join(root, l))
    for f in ("usr/lib/x86_64-linux-gnu/libc.so.6", "usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2"): shutil.copy(os.path.join(SRC, f), os.path.join(root, f))
    os.symlink("../lib/x86_64-linux-gnu/ld-linux-x86-64.so.2", os.path.join(root, "usr/lib64/ld-linux-x86-64.so.2"))
    env = os.path.join(SRC, "usr/bin/env"); shutil.copy(env, os.path.join(root, "usr/bin/env"))
    for p, b in (files or {}).items():
        dst = os.path.join(root, p.lstrip("/")); os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, "wb").write(base64.b64decode(b)); os.chmod(dst, 0o755)
    if noprov: return
    heads = [first_line(body)] + [first_line(base64.b64decode(b)) for b in (files or {}).values()]
    for h in heads:
        for tok in re.findall(rb"[^\s\"'=\\\x00$]+", h[2:] if h.startswith(b"#!") else h):
            tok = re.sub(rb"^-+[A-Za-z]*?S(?=.)", b"", tok)  # env -Sprog: provision prog as well
            name = tok.rsplit(b"/", 1)[-1]
            src = env if name == b"env" else PROBE
            if tok.startswith(b"/") and len(tok) > 1 and not tok.endswith(b"/"): put(root, tok, src)
            if name and not name.startswith(b"-") and name not in (b".", b".."): put(root, b"/usr/bin/" + name, src)
def run(body, files=None, noprov=False):
    root = tempfile.mkdtemp(prefix="sbroot-")
    try:
        build(root, body, files, noprov)
        open(os.path.join(root, "s"), "wb").write(body); os.chmod(os.path.join(root, "s"), 0o755)
        sh = 'mount -t proc proc "$1/proc" && exec "$2" "$1"'
        try: p = subprocess.run(["unshare", "-r", "-m", "-p", "-f", "sh", "-c", sh, "sh", root, os.path.join(HERE, ".runner")], capture_output=True, timeout=10,
                           env={"PATH": "/usr/local/bin:/usr/bin:/bin", "LC_ALL": "C"})
        except subprocess.TimeoutExpired: return dict(status="no exit in 10 s")
        out = p.stdout.decode("utf-8", "replace").strip().split("\n")[-1] if p.stdout.strip() else ""
        try:
            j = json.loads(out); argv = j["argv"]
            args = argv[1:-1] if argv and argv[-1] == "/s" else argv[1:]
            return dict(status="ok", exe=j["exe"], program=j["exe"].rsplit("/", 1)[-1], args=args, rc=p.returncode)
        except (ValueError, KeyError):
            pass
        err = p.stderr.decode("utf-8", "replace").replace(root, "<root>").strip()
        if err.startswith("execve: "): st = err.split("\n")[0].split(" ", 1)[1]
        elif err.startswith("env:") or "/env:" in err.split("\n")[0]: st = "env-error"
        elif p.returncode == 0 and "PATH=" in p.stdout.decode("latin-1"): st = "env-printed-environment"
        else: st = "other"
        return dict(status=st, message=err.split("\n")[0][:200], rc=p.returncode)
    finally:
        shutil.rmtree(root, ignore_errors=True)
def main():
    cases = json.load(open(sys.argv[1])); out = {}
    with tempfile.TemporaryDirectory() as d:
        for c in cases:
            p = write_case(d, c)
            print(c["id"], file=sys.stderr, end=" ", flush=True)
            out[c["id"]] = run(open(p, "rb").read(), c.get("files"), c.get("noprov", False))
    json.dump(out, open(sys.argv[2], "w"), indent=0, sort_keys=True, ensure_ascii=False)
if __name__ == "__main__": main()
