"""SEL-061: the tables of part_a.md and part_b.md, from split.json (`split_by_selection.py`'s output).

A session is the new selection's when any of its hits carries a `why` (AD-031-R5); `lexical` when it was handed hits
with none (a repository still on a copied RECALL-001 block); `empty` when it was handed nothing.

Usage: python docs/evidence/sel061/summarize.py docs/evidence/sel061/split.json
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict

#: SEL-060 Part A's baseline (docs/evidence/sel060/part_a.md), printed beside each share for the comparison Part A asks.
BASELINE = {"all": (2264, 14.5, 16.6), "uncited result": (1518, 2.2, 3.8), "cited result": (354, 43.8, 52.0),
            "cited decision": (38, 63.2, 68.4), "uncited decision": (150, 10.0, 16.0), "issue": (184, 53.8, 44.6)}


def pct(n, d):
    return f"{100.0 * n / d:.1f}%" if d else "n/a"


def table(title, groups, key_name):
    print(f"\n### {title}\n")
    print(f"| {key_name} | sessions | handed | opened | opened share | used | used share |")
    print("|---|---|---|---|---|---|---|")
    for k in sorted(groups):
        g = groups[k]
        print(f"| {k} | {len(g['sessions'])} | {g['handed']} | {g['opened']} | {pct(g['opened'], g['handed'])} | "
              f"{g['used']} | {pct(g['used'], g['handed'])} |")


def blank():
    return {"sessions": set(), "handed": 0, "opened": 0, "used": 0}


def add(g, row, h):
    g["sessions"].add((row["repo"], row["stem"]))
    g["handed"] += 1
    g["opened"] += h["opened"]
    g["used"] += h["used"]


def main(path):
    rows = json.load(open(path, encoding="utf-8"))
    by_sel = defaultdict(lambda: defaultdict(blank))
    for r in rows:
        for h in r["hits"]:
            arm = "+".join(sorted(h["arms"])) or "unknown"
            cited = "cited" if h["cited"] else "not cited"
            for dim, key in (("repo", r["repo"]), ("arm", arm), ("repo x arm", f"{r['repo']} / {arm}"),
                             ("arm x kind", f"{arm} / {h['kind']}"), ("cited x kind", f"{cited} {h['kind']}"),
                             ("all", "all")):
                add(by_sel[(r["selection"], dim)][key], r, h)
    for sel in ("touch", "lexical"):
        n = sum(1 for r in rows if r["selection"] == sel)
        print(f"\n## Selection: {sel} ({n} sessions)")
        for dim in ("all", "repo", "arm", "repo x arm", "arm x kind", "cited x kind"):
            table(f"{sel}: by {dim}", by_sel[(sel, dim)], dim)
    print(f"\n(empty: {sum(1 for r in rows if r['selection'] == 'empty')} sessions handed nothing)")

    # The touch selection's first registration per repository: the start of its window.
    first = {}
    for r in rows:
        if r["selection"] == "touch":
            first[r["repo"]] = min(first.get(r["repo"], r["launched"]), r["launched"])
    print("\n### First session launched with a touch-selected list, per repository\n")
    for k in sorted(first):
        print(f"- {k}: {first[k]}")

    print("\n## Part B.2: the previous task's RESULT (sessions with a task file and such a predecessor)\n")
    print("| selection | definition | repo | sessions with one | handed | opened when handed | not handed |"
          " opened when not handed |")
    print("|---|---|---|---|---|---|---|---|")
    agg = defaultdict(lambda: [0, 0, 0, 0, 0])
    for r in rows:
        for mode, p in r["predecessor"].items():
            for repo in (r["repo"], "all"):
                a = agg[(r["selection"], mode, repo)]
                a[0] += 1
                if p["handed"]:
                    a[1] += 1
                    a[2] += p["opened"]
                else:
                    a[3] += 1
                    a[4] += p["opened"]
    for (sel, mode, repo), a in sorted(agg.items()):
        print(f"| {sel} | {mode} | {repo} | {a[0]} | {a[1]} | {a[2]} ({pct(a[2], a[1])}) | {a[3]} | "
              f"{a[4]} ({pct(a[4], a[3])}) |")


if __name__ == "__main__":
    main(sys.argv[1])
