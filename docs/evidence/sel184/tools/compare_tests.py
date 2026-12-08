"""SEL-184: one test's attribution before and after, side by side (from report.py's attr JSON files).
Usage: python compare_tests.py <after dir> <stem> <test name>..."""
import json
import sys

d, stem, names = sys.argv[1], sys.argv[2], sys.argv[3:]
sides = {s: {t["test"]: t for t in json.load(open(f"{d}/{stem}.{s}.attr.json"))["tests"]} for s in ("before", "after")}
for k in names:
    for s in ("before", "after"):
        t = sides[s][k]
        print(f"{s:6} {k[:70]:70} wall {t['wall']:.1f}", {x: round(y, 1) for x, y in t["attr"].items()},
              f"neo4j {t['neo4j_s']:.1f}", {p: round(v, 1) for p, v in t["phases"].items()})
