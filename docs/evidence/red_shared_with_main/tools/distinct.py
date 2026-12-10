#!/usr/bin/env python3
"""SEL-163: counts over the union of the two windows, each block once (the windows overlap 2026-12-01 to 12-02).

    python docs/evidence/red_shared_with_main/tools/distinct.py <replay.json>
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict

OPERATOR_STOP = "2026-12-06T02:42:00Z"   # his stop of the four lines (SEL-157 lib.py); no pass ran after it


def main(argv) -> int:
    res = json.loads(open(argv[1], encoding="utf-8").read())
    rows = [dict(x, repo=r) for r, v in res["repos"].items() for x in v.get("blocks") or []]
    print(f"distinct regate_red blocks in either window: {len(rows)}")
    by = defaultdict(list)
    for x in rows:
        by[x["class"]].append(x)
    for cls, xs in sorted(by.items()):
        print(f"- {cls}: {len(xs)}; next round: "
              + ", ".join(f"{k} {n}" for k, n in sorted(Counter(str(x.get('next_finish')) for x in xs).items())))
    r42 = [x for x in rows if x["class"] in ("main", "unshared")]
    green = [x for x in r42 if x.get("green")]
    saved = sum(x.get("saved_h") or 0 for x in green)
    after_stop = [x for x in green if x["green"]["at"] >= OPERATOR_STOP and (x.get("saved_h") or 0) > 0]
    early = [x for x in green if (x.get("saved_h") or 0) == 0]
    print(f"R42 re-gates (main or unshared): {len(r42)}; with a green reading: {len(green)}; hours after the green "
          f"reading to the next act: {saved:.1f}; of them after the operator's stop {OPERATOR_STOP} (no pass ran): "
          f"{sum(x['saved_h'] for x in after_stop):.1f} h in {len(after_stop)} ({', '.join(x['task'][:10] for x in after_stop)})")
    print(f"R42 blocks whose next act came before the green reading (a hand redrove first): {len(early)}")
    hand = Counter((x.get("next_act") or {}).get("what", "none").split(" by ")[-1] for x in r42)
    print("who acted next on the R42 blocks: " + ", ".join(f"{k} {n}" for k, n in sorted(hand.items())))
    via = Counter(v["by"] for x in rows if x["class"] == "main" for v in (x.get("evidence") or {}).values())
    print("evidence kind for the main-classed blocks' files: " + ", ".join(f"{k} {n}" for k, n in sorted(via.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
