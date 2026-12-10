"""DIAG-005, read-only over factory: run its count (`scripts/silent_intervals.py count --days 14`) with every output
aimed at /tmp, then print the rows whose reason is `dirty_tree`, grouped by repository, start time and who the count
says ended it. Adapted from docs/evidence/diag004/tools/count2.py. factory's tree is compared before and after.
"""
import csv
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
OUT = Path("/tmp/diag005")
OUT.mkdir(exist_ok=True)
before = subprocess.run(["git", "-C", str(FACTORY), "status", "--porcelain"], capture_output=True, text=True).stdout
r = subprocess.run(["/opt/anaconda3/bin/python", "scripts/silent_intervals.py", "count", "--days", "14",
                    "--csv", str(OUT / "count.csv"), "--json", str(OUT / "count.json"), "--md", str(OUT / "count.md")],
                   cwd=FACTORY, capture_output=True, text=True, timeout=540)
after = subprocess.run(["git", "-C", str(FACTORY), "status", "--porcelain"], capture_output=True, text=True).stdout
print(f"exit {r.returncode}; stdout tail: {r.stdout[-300:]!r}; stderr tail: {r.stderr[-300:]!r}")
print(f"factory tree changed by the run: {before != after}")
rows = list(csv.DictReader(open(OUT / "count.csv", encoding="utf-8")))
cols = list(rows[0].keys()) if rows else []
print(f"rows: {len(rows)}; columns: {cols}")
print("kinds:", Counter(x.get("kind", "") for x in rows).most_common(12))
hit = [x for x in rows if x.get("reason") == "dirty_tree"]
print(f"rows whose reason is dirty_tree: {len(hit)}; by kind: {dict(Counter(x['kind'] for x in hit))}")


def col(x, *names):
    for n in names:
        if x.get(n):
            return str(x[n])
    return ""


groups = defaultdict(list)
for x in hit:
    start = col(x, "start")[:13]
    groups[(col(x, "repo"), start)].append(x)
for (repo, start), xs in sorted(groups.items(), key=lambda kv: kv[0][1]):
    enders = Counter(col(x, "ended_by", "ender", "ended by") for x in xs)
    hours = [float(col(x, "hours") or 0) for x in xs]
    print(f"  {repo} | {start}h | rows {len(xs)} | longest {max(hours):.2f} h | ended by: {dict(enders)}")
if hit:
    print("\nfirst row, every column:", {k: str(v)[:120] for k, v in hit[0].items() if v not in ("", None)})
