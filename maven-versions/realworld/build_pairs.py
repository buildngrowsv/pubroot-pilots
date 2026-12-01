#!/usr/bin/env python3
"""Build real-world pairs from versions.json: for each artifact, every pair of distinct versions among its 80 most
recent (metadata order). Writes rw_cases.json, and osv_cases.json from osv_pairs.tsv.gz (neither committed; rebuilt by run_all.sh)."""
import json, itertools
v = json.load(open("versions.json")); out = []
for ga, vs in v.items():
    seen = list(dict.fromkeys(vs))[-80:]
    for a, b in itertools.combinations(seen, 2): out.append(dict(id=f"rw-{len(out):06d}", fam="mvn", art=ga, a=a, b=b))
json.dump(out, open("rw_cases.json", "w")); print(len(out))
# OSV scanner-style pairs (osv_pairs.tsv.gz, from build_osv_pairs.py)
import gzip
osv = [l.split("\t") for l in gzip.open("osv_pairs.tsv.gz", "rt").read().splitlines()]
json.dump([dict(id=f"osv-{k:06d}", fam="mvn", art=n, a=a, b=b) for k, (n, a, b) in enumerate(osv)], open("osv_cases.json", "w")); print(len(osv))
