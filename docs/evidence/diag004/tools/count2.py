"""DIAG-004, read-only over factory: run its count with every output aimed at /tmp, then print the rows that name a
dirty tree or a refusal, by kind."""
import csv
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
OUT = Path("/tmp/diag004")
before = subprocess.run(["git", "-C", str(FACTORY), "status", "--porcelain"], capture_output=True, text=True).stdout
r = subprocess.run(["/opt/anaconda3/bin/python", "scripts/silent_intervals.py", "count", "--days", "14",
                    "--csv", str(OUT / "count.csv"), "--json", str(OUT / "count.json"), "--md", str(OUT / "count.md")],
                   cwd=FACTORY, capture_output=True, text=True, timeout=540)
after = subprocess.run(["git", "-C", str(FACTORY), "status", "--porcelain"], capture_output=True, text=True).stdout
print(f"exit {r.returncode}; stdout tail: {r.stdout[-600:]!r}; stderr tail: {r.stderr[-300:]!r}")
print(f"factory tree changed by the run: {before != after}")
rows = list(csv.DictReader(open(OUT / "count.csv", encoding="utf-8")))
print(f"rows: {len(rows)}; columns: {list(rows[0].keys()) if rows else []}")
kinds = Counter(x.get("kind", "") for x in rows)
print("kinds:", kinds.most_common(40))
hit = [x for x in rows if "dirty" in " ".join(str(v) for v in x.values())]
print(f"rows naming a dirty tree anywhere: {len(hit)}")
by = defaultdict(list)
for x in hit:
    by[x.get("kind", "")].append(x)
for k, xs in by.items():
    print(f"\n{k}: {len(xs)}")
    for x in xs[:14]:
        print("  ", {kk: (str(vv)[:90]) for kk, vv in x.items() if vv not in ("", None)})
