#!/usr/bin/env python3
"""SEL-163 step 4: print the replay's counts and rows as markdown.

    python docs/evidence/red_shared_with_main/tools/summarise.py <replay.json>

Reads only the JSON `replay.py` wrote. Each count is per window (a row in both windows counts in both).
"""
from __future__ import annotations

import json
import sys
from collections import Counter


def main(argv) -> int:
    res = json.loads(open(argv[1], encoding="utf-8").read())
    for w, (a, b) in res["windows"].items():
        print(f"\n## Window {w}: {a} to {b}\n")
        blocks = [(r, x) for r, v in res["repos"].items() for x in v.get("blocks") or [] if w in x["windows"]]
        gates = [(r, x) for r, v in res["repos"].items() for x in v.get("gates") or [] if w in x["windows"]]
        full = sum((v.get("full_gates") or {}).get(w, 0) for v in res["repos"].values())
        cls = Counter(x["class"] for _r, x in blocks)
        print(f"- `regate_red` blocks: {len(blocks)}; classed: " + ", ".join(f"{k} {n}" for k, n in sorted(cls.items())))
        for label, kinds in (("main's", ("main",)), ("unshared", ("unshared",)),
                             ("R42 re-gates (main's or unshared)", ("main", "unshared"))):
            mains = [(r, x) for r, x in blocks if x["class"] in kinds]
            green = [(r, x) for r, x in mains if x.get("green")]
            saved = sum(x.get("saved_h") or 0 for _r, x in green)
            waited = sum(x.get("waited_h") or 0 for _r, x in green)
            print(f"- classed {label}: {len(mains)}; with a green reading after the block: {len(green)}; hours "
                  f"those waited from the block to the next act: {waited:.1f}; hours after the green reading (what a "
                  f"re-gate at the green reading would have cut, if green): {saved:.1f}; next round: "
                  + ", ".join(f"{k} {n}" for k, n in
                              sorted(Counter(str(x.get('next_finish')) for _r, x in mains).items())))
        print(f"- writes unknown (git could not diff the gated tree) among blocks: "
              f"{sum(1 for _r, x in blocks if x.get('writes_known') is False)}")
        n4 = sum(1 for _r, x in gates if x["n4_shared"])
        new = sum(1 for _r, x in gates if x["class"] == "main")
        both = sum(1 for _r, x in gates if x["class"] == "main" and x["n4_shared"])
        print(f"- red whole-suite gates: {len(gates)} of {full} whole-suite gates; N4 (shares a failed file with "
              f"another task's red within 24 h, either side): {n4}; classed main's by the new reading at their own "
              f"time: {new} (of them N4-shared: {both}); classed the branch's: "
              f"{sum(1 for _r, x in gates if x['class'] == 'branch')}")
        print("\n| repo | task | blocked at | failed | class | green reading | next act | waited h | saved h | next round |")
        print("|---|---|---|---|---|---|---|---|---|---|")
        for r, x in sorted(blocks, key=lambda rx: rx[1]["at"]):
            act = x.get("next_act") or {}
            print(f"| {r} | {str(x.get('task'))[:40]} | {x['at'][:16]} | {', '.join(x.get('failed') or []) or '-'} | "
                  f"{x['class']} | {((x.get('green') or {}).get('at') or '-')[:16]} | "
                  f"{(act.get('at') or '-')[:16]} {act.get('what') or ''} | {x.get('waited_h', '-')} | "
                  f"{x.get('saved_h', '-')} | {x.get('next_finish')} |")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
