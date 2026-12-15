#!/usr/bin/env python3
"""One-time selection of a second, targeted sample (already run; its output is sources_gh.tsv). GitHub code search
(REST, authenticated with the gh CLI) for the phrase "/usr/bin/env -S", up to 1,000 results; for each result the file
is fetched at the commit in its URL, kept if its first line starts with "#!" and names env, and one file per
repository is kept (the path whose sha1(repo/path) sorts lowest). Of those, the 200 with the lowest
sha1(repo/path) are listed with repository, commit, path and sha256. This sample is selected for env -S lines and is
reported separately from the Debian sample. File contents are not kept: scripts can carry author names."""
import hashlib, json, os, subprocess, sys, time, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); N = 200
def gh(page):
    for i in range(5):
        p = subprocess.run(["gh", "api", "-X", "GET", "search/code", "-f", 'q="/usr/bin/env -S"', "-f", "per_page=100", "-f", f"page={page}"], capture_output=True, text=True)
        if p.returncode == 0: return json.loads(p.stdout)
        time.sleep(15 * (i + 1))
    return {"items": []}
def raw(repo, commit, path):
    u = f"https://raw.githubusercontent.com/{repo}/{commit}/{urllib.parse.quote(path)}"
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "pubroot-pilots research"}), timeout=60) as r: return r.read()
        except Exception: time.sleep(2)
    return None
def main():
    items = []
    for page in range(1, 11):
        r = gh(page); items += r.get("items", []); time.sleep(7)
        if len(r.get("items", [])) < 100: break
    print(f"{len(items)} search results", file=sys.stderr)
    best = {}
    for it in items:
        repo = it["repository"]["full_name"]; path = it["path"]; commit = it["html_url"].split("/blob/", 1)[1].split("/", 1)[0]
        k = hashlib.sha1(f"{repo}/{path}".encode()).hexdigest()
        best.setdefault(repo, []).append((k, path, commit))
    rows = []
    for repo in sorted(best, key=lambda r: min(best[r])[0]):
        for k, path, commit in sorted(best[repo]):
            b = raw(repo, commit, path)
            if b and b.startswith(b"#!") and b"env" in b.split(b"\n", 1)[0]:
                rows.append((k, repo, commit, path, hashlib.sha256(b).hexdigest())); break
    rows = sorted(rows)[:N]
    with open(os.path.join(HERE, "sources_gh.tsv"), "w") as f:
        f.write(f"# GitHub code search \"/usr/bin/env -S\" ({len(items)} results, {len(best)} repositories), one script per repository, fetched {time.strftime('%Y-%m-%d')}\n")
        f.write("# repo\tcommit\tpath\tsha256\n")
        for _, repo, commit, path, sha in rows: f.write(f"{repo}\t{commit}\t{path}\t{sha}\n")
    print(f"{len(rows)} files", file=sys.stderr)
if __name__ == "__main__": main()
