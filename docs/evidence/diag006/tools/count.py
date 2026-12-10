"""DIAG-006, read-only. Re-run factory's `scripts/silent_intervals.py count` for 14 days with its outputs aimed
at a scratch directory (factory's tree is compared before and after), then print the rows whose reason is
`regate_red` and a tally of who ended them. Writes the scratch files and stdout only.
    python count.py <scratch dir>
"""
import csv
import subprocess
import sys
from collections import Counter
from pathlib import Path

FACTORY = "/Users/brock/GitHub/factory"
PY = "/opt/anaconda3/bin/python"
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)


def status():
    return subprocess.run(["git", "-C", FACTORY, "status", "--porcelain"], capture_output=True, text=True).stdout


before = status()
cmd = [PY, "scripts/silent_intervals.py", "count", "--days", "14", "--csv", str(out / "count.csv"),
       "--json", str(out / "count.json"), "--md", str(out / "count.md")]
r = subprocess.run(cmd, cwd=FACTORY, capture_output=True, text=True, timeout=900)
print(f"$ {' '.join(cmd[1:])}   (exit {r.returncode})")
for ln in (r.stdout + r.stderr).splitlines()[-8:]:
    print("   " + ln[:300])
print(f"factory tree changed by the count: {before != status()}")
rows = list(csv.DictReader(open(out / "count.csv", encoding="utf-8")))
print(f"rows: {len(rows)}; columns: {list(rows[0].keys()) if rows else []}")
mine = [x for x in rows if "regate_red" in (x.get("reason") or "")]
print(f"rows whose reason names regate_red: {len(mine)}")
print("by kind:", dict(Counter(x.get("kind") for x in mine)))
for col in ("ended_by", "ender", "ended_how", "class"):
    if mine and col in mine[0]:
        print(f"by {col}:", dict(Counter(x.get(col) for x in mine)))
for x in mine:
    print("   " + " | ".join(f"{k}={str(v)[:60]}" for k, v in x.items() if v not in ("", None))[:420])
