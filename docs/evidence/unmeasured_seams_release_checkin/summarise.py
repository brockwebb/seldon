"""SEL-242 Part A step 4: summarise measure_plugin.py's JSON lines per file: call-seconds, and each group's inclusive
seconds and share of the call phase; with --per-test, one row per test; with --top N, the N functions each group was
entered by, by seconds.

Usage: python summarise.py <measure.jsonl> [--per-test] [--top N]
"""
import collections
import json
import sys

path = sys.argv[1]
per_test = "--per-test" in sys.argv
top = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else 0
GROUPS = ("pass", "checkin", "release", "ensure_installed", "git", "py_child")
rows = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
by_file = collections.defaultdict(list)
for r in rows:
    by_file[r["file"]].append(r)


def line(label, rs):
    call = sum(r["call_s"] for r in rs)
    cells = []
    for g in GROUPS:
        s = sum(r["stats"].get(g, {}).get("s", 0.0) for r in rs)
        n = sum(r["stats"].get(g, {}).get("n", 0) for r in rs)
        cells.append(f"{s:.2f} ({100 * s / call if call else 0:.0f} %, n={n})")
    return f"| {label} | {len(rs)} | {call:.2f} | " + " | ".join(cells) + " |"


print("| File / test | Tests | Call s | " + " | ".join(GROUPS) + " |")
print("|---|---|---|" + "---|" * len(GROUPS))
for f, rs in sorted(by_file.items(), key=lambda kv: -sum(r["call_s"] for r in kv[1])):
    print(line(f, rs))
    if per_test:
        for r in sorted(rs, key=lambda r: -r["call_s"]):
            print(line("&nbsp;&nbsp;" + r["test"], [r]))
print(line("**all**", rows))
if top:
    agg = collections.defaultdict(lambda: [0, 0.0])
    for r in rows:
        for k, v in r["stats"].items():
            if ":" in k:
                agg[k][0] += v["n"]
                agg[k][1] += v["s"]
    for g in ("checkin", "release", "ensure_installed"):
        print(f"\n{g}, entered by (outermost calls):")
        for k, (n, s) in sorted(((k, v) for k, v in agg.items() if k.startswith(g + ":")), key=lambda kv: -kv[1][1])[:top]:
            print(f"- {k.split(':', 1)[1]}: {s:.2f} s, {n} calls")
