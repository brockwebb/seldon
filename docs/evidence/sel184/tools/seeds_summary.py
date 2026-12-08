"""SEL-184 step 5: summarise seeds_rerun.py's report: per seed, failing tests by file, and whether each names the seed.
Usage: python seeds_summary.py <seeds_report.json>"""
import json
import sys
from collections import defaultdict

rep = json.load(open(sys.argv[1]))
for sid, r in rep.items():
    print(f"## {sid}: rc {r['rc']}, {len(r['failing'])} failing tests, targets: {', '.join(r['targets'])}\n")
    by_file = defaultdict(list)
    for node, named in r["failing"].items():
        by_file[node.split("::")[0]].append((node.split("::")[1], named))
    for f in sorted(by_file):
        rows = by_file[f]
        named = sum(1 for _, n in rows if n == f"SEL169_SEED_{sid}")
        print(f"- `{f}`: {len(rows)} failing, {named} naming SEL169_SEED_{sid}; first: `{rows[0][0]}` ({rows[0][1]})")
    print()
