#!/usr/bin/env python3
"""Build cases from the libraries' own ssh_config test fixtures (and OpenSSH's shipped ssh_config).
Usage: build_cases.py SRC_DIR out_cases.json out_files.tsv
Files with a `Match exec` criterion are skipped (ssh -G would run the command). Hosts queried per file: the literal
names on its Host and `Match host` lines (no wildcard or negation; at most 8) plus rw-probe.example.net. A file with an
Include line gets its sibling files under ~/.ssh/ so relative includes resolve. Files that turn on hostname canonicalisation or use `Match canonical` go in group <repo>+canon: with no network their
result depends on how each implementation handles a failed DNS lookup, so they are reported separately.
Writes the file list with sha256."""
import glob, hashlib, json, os, re, sys
SRC, OUT, TSV = sys.argv[1:4]
SETS = ["paramiko/tests/configs/*", "ssh_config/testdata/*", "ssh2-config/assets/ssh.config", "ssh-config/test/fixture/config",
        "jsch/src/test/resources/config", "jsch/src/test/resources/config_with_negations", "openssh-portable/ssh_config"]
cases, rows = [], []
for pat in SETS:
    for p in sorted(glob.glob(os.path.join(SRC, pat))):
        if not os.path.isfile(p): continue
        raw = open(p, "rb").read(); rel = os.path.relpath(p, SRC); h = hashlib.sha256(raw).hexdigest()
        text = raw.decode("utf-8", "replace")
        if re.search(r"(?im)^\s*match\b.*\bexec\b", text):
            rows.append((rel, h, "skipped: Match exec")); continue
        hosts = []
        for line in text.splitlines():
            m = re.match(r"(?i)\s*(host|match)\b\s*=?\s*(.*)", line)
            if not m: continue
            toks = m.group(2).split("#")[0].replace(",", " ").split()
            if m.group(1).lower() == "match":
                toks = [t for i, t in enumerate(toks) if i > 0 and toks[i - 1].lower() in ("host", "originalhost")]
                toks = [x for t in toks for x in t.split(",")]
            for t in toks:
                t = t.strip('"')
                if t and not re.search(r"[*?!\[\]\"]", t) and t not in hosts: hosts.append(t)
        hosts = hosts[:8] + ["rw-probe.example.net"]
        files = {}
        if re.search(r"(?im)^\s*include\b", text):
            for q in sorted(glob.glob(os.path.join(os.path.dirname(p), "*"))):
                if os.path.isfile(q) and q != p: files[".ssh/" + os.path.basename(q)] = open(q, encoding="utf-8", errors="replace").read()
        grp = rel.split("/")[0]
        if re.search(r"(?im)^\s*(canonicalizehostname\s+(yes|always)|match\b.*\bcanonical\b)", text): grp += "+canon"
        for i, host in enumerate(hosts):
            cases.append(dict(id=f"rw:{rel}#{i}", group=grp, host=host, config=text, files=files, note=rel))
        rows.append((rel, h, f"{len(hosts)} hosts"))
json.dump(cases, open(OUT, "w"))
with open(TSV, "w") as f:
    f.write("path\tsha256\tuse\n"); f.writelines(f"{a}\t{b}\t{c}\n" for a, b, c in rows)
print(f"realworld: {len(rows)} files, {len(cases)} lookups", file=sys.stderr)
