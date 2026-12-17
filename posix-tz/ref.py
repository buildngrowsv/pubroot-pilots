#!/usr/bin/env python3
"""Run the glibc reference (ref.c). Usage: ref.py cases.json out.json"""
import json, os, subprocess, sys, tempfile, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
def main():
    cases = json.load(open(sys.argv[1])); d = tempfile.mkdtemp(prefix="tzref-")
    exe = os.path.join(HERE, ".ref")
    subprocess.run(["gcc", "-O2", "-o", exe, os.path.join(HERE, "ref.c")], check=True)
    inp = os.path.join(d, "in.txt"); open(inp, "w", encoding="latin-1").write("".join(c["tz"] + "\n" for c in cases))
    empty = os.path.join(d, "zoneinfo"); os.makedirs(empty)
    env = {"PATH": os.environ.get("PATH", ""), "TZDIR": empty, "LC_ALL": "C"}
    p = subprocess.run([exe, inp], capture_output=True, text=True, env=env, check=True)
    outs = [json.loads(l) for l in p.stdout.splitlines()]
    assert len(outs) == len(cases)
    shutil.rmtree(d)
    json.dump({c["id"]: o for c, o in zip(cases, outs)}, open(sys.argv[2], "w"), separators=(",", ":"))
if __name__ == "__main__": main()
