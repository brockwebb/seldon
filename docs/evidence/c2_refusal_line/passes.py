import re, sys, json
L = sys.argv[1]; since = sys.argv[2]
blocks = []; cur = None
for line in open(L, encoding="utf-8", errors="replace"):
    m = re.match(r"=== (\S+Z) \| seldon-dispatch fire", line)
    if m:
        cur = {"at": m.group(1), "lines": []}; blocks.append(cur); continue
    if cur is not None: cur["lines"].append(line.rstrip("\n"))
out = []
for b in blocks:
    if b["at"] < since: continue
    for i, l in enumerate(b["lines"]):
        m = re.match(r"nothing launched \((\d+) open, (\d+) candidate\(s\), (\d+) running\)", l)
        if not m: continue
        k = int(m.group(2))
        if k == 0: continue
        named = [x for x in b["lines"] if re.match(r"\s+[0-9a-f]{8} (?!not_a_candidate)", x) or " waits " in x or x.startswith("waits")]
        out.append({"at": b["at"], "open": int(m.group(1)), "cand": k, "running": int(m.group(3)), "named": named})
print(json.dumps(out, indent=0))
