"""SEL-183 Part B: attribute each test's wall time to what ran during it.

Inputs: /tmp/sel183/proc.jsonl (one row per git call and per Python process, wall t0/t1) and /tmp/sel183/tests.jsonl
(per-test window, phases, in-process Neo4j seconds). Within a test's window, each instant is attributed to the
innermost running child (the one started last); time with no child running is in-process (the pytest process: the
pass's own Python, Neo4j calls, fixture code). Prints a markdown table per test and totals; writes a JSON summary.
"""
import json
import re
import sys
from collections import Counter, defaultdict

procs = [json.loads(x) for x in open("/tmp/sel183/proc.jsonl")]
tests = [json.loads(x) for x in open("/tmp/sel183/tests.jsonl")]
first, last = min(t["t0"] for t in tests), max(t["t1"] for t in tests)
# The pytest process and its dotenv parent span the whole run: not children of a test.
procs = [p for p in procs if not (p["t0"] <= first and p["t1"] >= last)]


def kind(p):
    if p["kind"] == "git":
        sub = p["argv"].split()
        verb = next((s for s in sub if not s.startswith("-") and s not in ("-C",)), "?")
        if sub and sub[0] == "-C" and len(sub) > 2:
            verb = sub[2]
        return f"git"
    a = " ".join(p["argv"])
    if "hook" in a or ".githooks" in a:
        return "python: git hook"
    if a.startswith("-c"):
        return "python: -c (stub's graph walk etc.)"
    if "tool-gate" in a:
        return "python: seldon CLI child"
    return "python: other"


def git_verb(p):
    sub = p["argv"].split()
    i = 0
    while i < len(sub) and sub[i].startswith("-"):
        i += 2 if sub[i] in ("-C", "-c") else 1
    return sub[i] if i < len(sub) else "?"


out = []
tot = defaultdict(float)
tot_counts = Counter()
for t in tests:
    t0, t1 = t["t0"], t["t1"]
    inside = [p for p in procs if p["t0"] >= t0 - 0.01 and p["t1"] <= t1 + 0.01]
    bounds = sorted({t0, t1, *[p["t0"] for p in inside], *[p["t1"] for p in inside]})
    attr = defaultdict(float)
    for a, b in zip(bounds, bounds[1:]):
        mid = (a + b) / 2
        live = [p for p in inside if p["t0"] <= mid < p["t1"]]
        k = kind(max(live, key=lambda p: p["t0"])) if live else "in-process"
        attr[k] += b - a
    counts = Counter(kind(p) for p in inside)
    verbs = Counter(git_verb(p) for p in inside if p["kind"] == "git")
    wall = t1 - t0
    row = {"test": t["nodeid"].split("::")[-1], "wall": wall, "attr": dict(attr), "counts": dict(counts),
           "neo4j_s": t["neo4j_s"], "neo4j_calls": t["neo4j_calls"],
           "phases": {k: v["s"] for k, v in t["phases"].items()}, "git_verbs": dict(verbs.most_common(6))}
    out.append(row)
    for k, v in attr.items():
        tot[k] += v
    tot["neo4j (in-process, part of in-process)"] += t["neo4j_s"]
    tot["wall"] += wall
    tot_counts.update(counts)
json.dump({"tests": out, "totals": tot, "counts": tot_counts}, open("/tmp/sel183/attribution.json", "w"), indent=1)

K = ["in-process", "git", "python: git hook", "python: seldon CLI child", "python: -c (stub's graph walk etc.)",
     "python: other"]
print("| test | wall s | in-process s (of it Neo4j) | git s (n) | hook python s (n) | seldon child s (n) | "
      "-c python s (n) | other python s (n) |")
print("|---|---:|---:|---:|---:|---:|---:|---:|")
for r in sorted(out, key=lambda r: -r["wall"]):
    c, a = r["counts"], r["attr"]
    cells = [f"{a.get('in-process', 0):.1f} ({r['neo4j_s']:.2f})"]
    for k in K[1:]:
        cells.append(f"{a.get(k, 0):.1f} ({c.get(k, 0)})")
    print(f"| `{r['test']}` | {r['wall']:.1f} | " + " | ".join(cells) + " |")
w = tot["wall"]
print()
print(f"TOTAL wall {w:.1f} s over {len(out)} tests ({w/len(out):.2f} s a test)")
for k in K:
    print(f"- {k}: {tot.get(k, 0):.1f} s ({tot.get(k, 0)/w:.0%}); processes {tot_counts.get(k, 0)}")
print(f"- of in-process, Neo4j calls: {tot['neo4j (in-process, part of in-process)']:.1f} s")
allverbs = Counter()
for r in out:
    allverbs.update(r["git_verbs"])
print("git verbs (top, from per-test top-6):", dict(allverbs.most_common(10)))
