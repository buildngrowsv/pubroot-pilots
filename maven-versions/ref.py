#!/usr/bin/env python3
"""Reference relations from maven-artifact ComparableVersion. Usage: ref.py cases.json out.json
Runs java/Ref.java once per jar (3.9.16 = reference 'rel'; 3.8.5 and 4.0.0-rc-7 recorded as 'm385' and 'm4rc7')."""
import json, os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__))
JARS = {"rel": "3.9.16", "m385": "3.8.5", "m4rc7": "4.0.0-rc-7"}
def main():
    cases = json.load(open(sys.argv[1])); tsv = "".join(f"{c['id']}\t{c['a']}\t{c['b']}\n" for c in cases)
    assert not any("\t" in c["a"] + c["b"] or "\n" in c["a"] + c["b"] for c in cases)
    os.makedirs(os.path.join(H, "java", "build"), exist_ok=True)
    res = {c["id"]: {} for c in cases}
    for key, v in JARS.items():
        jar = os.path.join(H, "java", "lib", f"maven-artifact-{v}.jar"); bd = os.path.join(H, "java", "build", v)
        subprocess.run(["javac", "-d", bd, "-cp", jar, os.path.join(H, "java", "Ref.java")], check=True)
        p = subprocess.run(["java", "-cp", f"{bd}:{jar}", "Ref"], input=tsv, capture_output=True, text=True, check=True)
        for line in p.stdout.splitlines():
            i, r = line.split("\t", 1); res[i][key] = r
    json.dump(res, open(sys.argv[2], "w"), indent=0, sort_keys=True)
    print(f"ref: {len(res)} relations", file=sys.stderr)
if __name__ == "__main__": main()
