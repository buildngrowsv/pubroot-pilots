#!/usr/bin/env python3
"""One-time collection (needs `gh` with read access to public repositories): for each repository in REPOS, pin the
default-branch commit, list its tree, keep repositories whose tree listing is complete (not truncated) and that have a
top-level .gitattributes, record every .gitattributes path with its blob id (sources.tsv), and write a deterministic
sample of file paths to paths/<owner>__<repo>.txt: up to 1500 paths chosen by SHA-1 of the path, plus up to 100 paths
under each directory that has its own .gitattributes. Reproduction does not rerun this script; it re-downloads the
attribute files at the pinned commits (fetch_sources.sh) and uses the committed path lists."""
import hashlib, json, os, subprocess, sys
REPOS = """git/git python/cpython golang/go rust-lang/rust nodejs/node django/django numpy/numpy kubernetes/kubernetes
microsoft/vscode pandas-dev/pandas prettier/prettier rails/rails git-lfs/git-lfs dotnet/runtime dotnet/roslyn
microsoft/TypeScript facebook/react electron/electron godotengine/godot bevyengine/bevy flutter/flutter apache/spark
elastic/elasticsearch home-assistant/core ansible/ansible php/php-src ruby/ruby curl/curl openssl/openssl
tensorflow/tensorflow pytorch/pytorch scikit-learn/scikit-learn matplotlib/matplotlib sympy/sympy Homebrew/brew
neovim/neovim vim/vim PowerShell/PowerShell microsoft/terminal denoland/deno vercel/next.js angular/angular
sveltejs/svelte laravel/laravel symfony/symfony gradle/gradle spring-projects/spring-boot apache/kafka grafana/grafana
hashicorp/terraform moby/moby ziglang/zig JuliaLang/julia swiftlang/swift microsoft/PowerToys dotnet/aspnetcore
github-linguist/linguist JetBrains/intellij-community mono/mono Unity-Technologies/UnityCsReference""".split()
def gh(path):
    p = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    return json.loads(p.stdout) if p.returncode == 0 else None
os.makedirs("paths", exist_ok=True)
rows = []
for r in REPOS:
    meta = gh(f"repos/{r}")
    if not meta: print("skip (no repo)", r, file=sys.stderr); continue
    br = meta["default_branch"]; c = gh(f"repos/{r}/commits/{br}")
    if not c: continue
    sha = c["sha"]; t = gh(f"repos/{r}/git/trees/{sha}?recursive=1")
    if not t or t.get("truncated"): print("skip (truncated tree)", r, file=sys.stderr); continue
    blobs = [e for e in t["tree"] if e["type"] == "blob"]
    attrs = [e for e in blobs if e["path"] == ".gitattributes" or e["path"].endswith("/.gitattributes")]
    if not any(e["path"] == ".gitattributes" for e in attrs): print("skip (no top-level file)", r, file=sys.stderr); continue
    files = sorted(e["path"] for e in blobs)
    pick = set(sorted(files, key=lambda p: hashlib.sha1(p.encode()).hexdigest())[:1500])
    for a in attrs:
        d = a["path"][: -len(".gitattributes")]
        if d: pick |= set(sorted((p for p in files if p.startswith(d)), key=lambda p: hashlib.sha1(p.encode()).hexdigest())[:100])
    open(f"paths/{r.replace('/', '__')}.txt", "w").write("".join(p + "\n" for p in sorted(pick)))
    for a in sorted(attrs, key=lambda e: e["path"]): rows.append((r, sha, a["path"], a["sha"]))
    print(r, sha[:10], len(files), "files,", len(attrs), "attribute files,", len(pick), "sampled", file=sys.stderr)
with open("sources.tsv", "w") as f:
    f.write("repo\tcommit\tattributes_path\tblob\n")
    for row in rows: f.write("\t".join(row) + "\n")
