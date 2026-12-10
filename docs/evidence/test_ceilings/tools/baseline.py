"""SEL-215, zero tokens: two readings for the decision and the RESULT.

1. Of the tests that carry a ceiling (`ceilings_by_test.json`), how many SEL-188R says move under AD-041 (`moves`:
   no claim needs a pass or a real adapter) and how many stay, by class.
2. The number to watch, as a baseline from the gate records' JUnit: per ISO week, the red gates (a gate with at
   least one failed test and no more than MASS_RED) in which every failed test passed in some later gate with the
   same test file (git blob equal at the two gates' commits). That is "a red gate whose failed test passed again on
   an unchanged test", the closest the record comes today to "passed alone on the same tree"; SEL-214's alone runs,
   once built, give the exact reading.

    python docs/evidence/test_ceilings/tools/baseline.py <runs.jsonl> <ceilings_by_test.json> <sel188 all.json>
"""
import datetime as dt
import json
import subprocess
import sys
from collections import Counter, defaultdict

MASS_RED = 10
runs_path, ceil_path, sel188 = sys.argv[1:4]

carriers = json.load(open(ceil_path))
cls = {}
for row in json.load(open(sel188)):
    cls[f"{row['file']}::{row['function'].split('[')[0]}"] = (row["cls"], row["moves"])
c = Counter()
for k in carriers:
    k2 = k.split("[")[0]
    if k2 in cls:
        c[(cls[k2][0], "moves" if cls[k2][1] else "stays")] += 1
    else:
        c[("not a scaffold test", "-")] += 1
print("## Tests carrying a ceiling, by SEL-188R class and whether AD-041's migration moves them\n")
print("| class | moves / stays | tests |")
print("|---|---|---|")
for (a, b), n in sorted(c.items()):
    print(f"| {a} | {b} | {n} |")
print(f"| all | | {sum(c.values())} |\n")

_blob = {}


def blob(commit, path):
    if (commit, path) not in _blob:
        r = subprocess.run(["git", "rev-parse", "--verify", "-q", f"{commit}:tests/{path}"],
                           capture_output=True, text=True, timeout=30)
        _blob[(commit, path)] = r.stdout.strip() or None
    return _blob[(commit, path)]


gates = {}
fails = defaultdict(list)
passes = defaultdict(list)  # key -> [(ts, commit)]
for line in open(runs_path, encoding="utf-8"):
    r = json.loads(line)
    gates.setdefault(r["run_id"], (r["ts"], r["tier"]))
    key = f"{r['file']}::{r['test']}"
    if r["outcome"] in ("failure", "error"):
        fails[r["run_id"]].append((key, r["file"], r["commit"]))
    elif r["outcome"] == "pass":
        passes[key].append((r["ts"], r["commit"], r["file"]))

week = Counter()
week_red = Counter()
week_all = Counter()
for run_id, (ts, tier) in gates.items():
    w = dt.date.fromisoformat(ts[:10]).isocalendar()
    wk = f"{w[0]}-W{w[1]:02d}"
    week_all[wk] += 1
    fl = fails.get(run_id)
    if not fl or len(fl) > MASS_RED:
        continue
    week_red[wk] += 1
    ok = True
    for key, f, commit in fl:
        b = blob(commit, f)
        if not any(t > ts and blob(cm, ff) == b for t, cm, ff in passes.get(key, [])):
            ok = False
            break
    week[wk] += ok
print("## Baseline of the number to watch\n")
print("| ISO week | gates with a JUnit | red gates (1 to 10 failed tests) | of those, every failed test passed again later on an unchanged test file |")
print("|---|---|---|---|")
for wk in sorted(week_all):
    print(f"| {wk} | {week_all[wk]} | {week_red[wk]} | {week[wk]} |")
