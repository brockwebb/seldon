"""SEL-189 ADDENDUM 01 items A and B: join the readers' two ownership tables (tests/ and scripts/) into one, and total
files, lines and test-seconds by class and by directory, with each class's share of the gate's test-seconds.

Usage: python ownership_totals.py <tests.csv> <scripts.csv> <out.csv> <suite_test_seconds> <gate_median_wall_s>
Prints a markdown table. A class name outside the four the addendum defines is refused, not counted.
"""
import collections
import csv
import sys

CLASSES = ("machinery", "inspection", "product", "residue")
tests_csv, scripts_csv, out_csv = sys.argv[1:4]
suite_s, gate_wall = float(sys.argv[4]), float(sys.argv[5])
rows = []
for src in (tests_csv, scripts_csv):
    with open(src, newline="") as fh:
        for r in csv.DictReader(fh):
            if r["class"] not in CLASSES:
                sys.exit(f"{src}: {r['file']}: class {r['class']!r} is not one of {CLASSES}")
            rows.append(r)
with open(out_csv, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
tot = collections.defaultdict(lambda: [0, 0, 0.0])
for r in rows:
    d = r["file"].split("/", 1)[0]
    for key in ((d, r["class"]), ("all", r["class"])):
        t = tot[key]
        t[0] += 1
        t[1] += int(r["lines"] or 0)
        t[2] += float(r["test_seconds"] or 0)
print("| where | class | files | lines | test-seconds | share of suite test-seconds | share of gate median wall |")
print("|---|---|---:|---:|---:|---:|---:|")
for d in ("tests", "scripts", "all"):
    for c in CLASSES:
        n, ln, s = tot[(d, c)]
        print(f"| {d} | {c} | {n} | {ln:,} | {s:,.1f} | {s / suite_s:.1%} | {s / gate_wall:.1%} |")
print(f"\nrows: {len(rows)}; suite test-seconds {suite_s:,.1f}; gate median wall {gate_wall:,.1f} s (last 20 gates)")
