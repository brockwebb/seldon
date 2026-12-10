"""DIAG-006, read-only. Whole-suite gates that recorded the machine's load (`load1_start`, `load1_end`, since
seldon SEL-094's records of 2026-12-01), red against green by the higher of the two readings divided by the
record's `cpu_count`. One hypothesis, one reading: if load is a condition of the reds, the red share rises with it.

A gate that named no failed file (a timeout, a kill, a gate that ran no test) is counted apart: its red is not a
test's verdict. Writes stdout only.
    python load.py <since ISO>
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
REPOS = ["seldon", "hazbrief-mcp", "critical-thinking-ai", "factory", "aacps-ai-policy", "squiddy"]
since = sys.argv[1]
BANDS = [(0.0, 1.0, "at or under 1.0 per core"), (1.0, 2.0, "1.0 to 2.0 per core"), (2.0, 1e9, "over 2.0 per core")]


def store(root):
    for p in (root / ".git" / "seldon" / "events.jsonl", root / "seldon_events.jsonl"):
        if p.is_file():
            return p


def band(x):
    for lo, hi, name in BANDS:
        if lo <= x < hi or (x == hi == 1.0):
            return name
    return BANDS[-1][2]


tot = Counter()
for repo in REPOS:
    p = store(ROOT / repo)
    if p is None:
        continue
    c = Counter()
    for line in p.open(encoding="utf-8", errors="replace"):
        if '"gate_run"' not in line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        pl = e.get("payload") or {}
        if (e.get("timestamp") or "") < since or e.get("event_type") != "gate_run" or pl.get("tier") != "full":
            continue
        a, b, n = pl.get("load1_start"), pl.get("load1_end"), pl.get("cpu_count")
        if a is None or b is None or not n:
            c[("no load on record", "all")] += 1
            continue
        per = max(float(a), float(b)) / float(n)
        k = band(per)
        red = pl.get("outcome") != "pass"
        named = bool(pl.get("failed_files"))
        c[(k, "all")] += 1
        if red and named:
            c[(k, "red")] += 1
        elif red:
            c[(k, "red, no failed file named")] += 1
    if not c:
        continue
    print(f"\n{repo}: whole-suite gates since {since}")
    for _lo, _hi, k in BANDS:
        n, r, u = c[(k, "all")], c[(k, "red")], c[(k, "red, no failed file named")]
        if n:
            print(f"   {k:<26} gates {n:>4}  red on a named test file {r:>3} ({100 * r / n:.0f}%)  red with none named {u}")
        for kind in ("all", "red", "red, no failed file named"):
            tot[(k, kind)] += c[(k, kind)]
    if c[("no load on record", "all")]:
        print(f"   no load on record: {c[('no load on record', 'all')]}")
print("\nall repositories together:")
for _lo, _hi, k in BANDS:
    n, r, u = tot[(k, "all")], tot[(k, "red")], tot[(k, "red, no failed file named")]
    if n:
        print(f"   {k:<26} gates {n:>4}  red on a named test file {r:>3} ({100 * r / n:.0f}%)  red with none named {u}")
