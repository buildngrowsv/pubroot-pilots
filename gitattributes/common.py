"""Shared helpers: build a case repository, collect attribute names, isolated environment for Git and adapters."""
import os, re, subprocess, tempfile
def build_repo(root, case):
    d = tempfile.mkdtemp(prefix=case["id"] + "-", dir=root)
    subprocess.run(["git", "init", "-q", d], check=True, env=iso_env(root))
    for rel, text in case["files"].items():
        p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f: f.write(text.encode("utf-8"))
    return d
def iso_env(root):
    """No system, global or XDG attribute or config files: Git reads only the repository's own files."""
    home = os.path.join(root, "_home"); os.makedirs(home, exist_ok=True)
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e.update(HOME=home, XDG_CONFIG_HOME=home, GIT_CONFIG_NOSYSTEM="1", GIT_ATTR_NOSYSTEM="1", LC_ALL="C.UTF-8")
    return e
def names_in(case):
    """Every attribute or macro name written in the case's files, plus the components of the built-in binary macro."""
    out = {"binary", "diff", "merge", "text"}
    for text in case["files"].values():
        for line in text.replace("\r", "").split("\n"):
            line = line.strip()
            if not line or line.startswith("#"): continue
            if line.startswith('"'):
                m = re.match(r'"(?:[^"\\]|\\.)*"', line); toks = line[m.end():].split() if m else line.split()[1:]
            else:
                toks = line.split()[1:]
                if line.startswith("[attr]"): out.add(line.split()[0][6:])
            for t in toks:
                n = t.lstrip("-!").split("=", 1)[0]
                if n: out.add(n)
    return sorted(out)
