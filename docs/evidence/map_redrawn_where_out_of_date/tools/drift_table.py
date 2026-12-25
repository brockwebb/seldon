"""The lines of `drift.py` (files named on the command line) by the old table's age, in days."""
import json
import sys

ROWS = [json.loads(line) for f in sys.argv[1:] for line in open(f, encoding="utf-8")]
EDGES = [0, 1, 2, 3, 4, 5, 7, 14]
print(f"{'repo':9} {'age, days':>9} {'commits':>8} {'with a loss':>11} {'chosen':>7} {'lost':>5} {'share':>6}")
for repo in ("seldon", "factory", "squiddy", "all"):
    for lo, hi in zip(EDGES, EDGES[1:]):
        rs = [r for r in ROWS if repo in (r["repo"], "all") and lo <= r["age_h"] / 24 < hi and r["held"]]
        if rs:
            held, lost = sum(r["held"] for r in rs), sum(r["lost"] for r in rs)
            print(f"{repo:9} {lo:>4} to {hi:<2} {len(rs):>7} {sum(r['lost'] > 0 for r in rs):>11} {held:>7} {lost:>5} "
                  f"{lost / held:>6.3f}")
