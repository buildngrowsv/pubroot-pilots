#!/bin/sh
# run ar-async once per archive so an uncaught exception only marks that archive as a crash
list=$1; out=$2; : > "$out.parts"
while read -r p; do
  [ -n "$p" ] || continue
  echo "$p" > "$out.one.list"
  if timeout 20 node "$(dirname "$0")/adapt.js" "$out.one.list" "$out.one.json" 2>/dev/null; then
    python3 -c "import json,sys;d=json.load(open(sys.argv[1]));print(json.dumps({sys.argv[2]: d[sys.argv[3]]}))" "$out.one.json" "$p" "$p" | sed 's/^{//; s/}$//' >> "$out.parts"
  else
    printf '"%s": {"status": "crash", "error": "uncaught exception or timeout", "entries": []}\n' "$p" >> "$out.parts"
  fi
done < "$list"
python3 -c "import json,sys;d=json.loads('{'+','.join(l.strip().rstrip(',') for l in open(sys.argv[1]) if l.strip())+'}');json.dump(d,open(sys.argv[2],'w'),indent=1,sort_keys=True)" "$out.parts" "$out"
