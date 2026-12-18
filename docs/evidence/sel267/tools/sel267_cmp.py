"""SEL-267 step 3: compare the rows of two reach tables unit by unit (reach, reads, lists; seconds are timing)."""
import gzip
import json
import sys

a = json.loads(gzip.open(sys.argv[1]).read())
b = json.loads(gzip.open(sys.argv[2]).read())
ua, ub = a["units"], b["units"]
print(f"before: {sys.argv[1]} commit {a['commit'][:10]} recorder {a['recorder']}, {len(ua)} units")
print(f"after:  {sys.argv[2]} commit {b['commit'][:10]} recorder {b['recorder']}, {len(ub)} units")
assert sorted(ua) == sorted(ub), "unit sets differ"
same = 0
rows = []
for u in sorted(ua):
    ra, rb = ua[u], ub[u]
    eq = {k: ra.get(k) == rb.get(k) for k in ("reach", "reads", "lists")}
    nfun = sum(len(v) for v in (ra.get("reach") or {}).values())
    rows.append((u, nfun, len(ra.get("reads") or []), len(ra.get("lists") or []), all(eq.values()),
                 [k for k, v in eq.items() if not v]))
    same += all(eq.values())
print()
print("| unit | (file, function) pairs | reads | lists | rows equal | differing fields |")
print("|---|---:|---:|---:|---|---|")
for u, n, r, l, ok, diff in rows:
    print(f"| `{u}` | {n} | {r} | {l} | {'yes' if ok else 'NO'} | {', '.join(diff) or '-'} |")
print()
print(f"{same} of {len(rows)} units' rows equal")
sys.exit(0 if same == len(rows) else 1)
