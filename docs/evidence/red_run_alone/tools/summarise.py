#!/usr/bin/env python3
"""SEL-214 step 4: summarise `replay.jsonl` (written by `replay.py`) against DIAG-006's mechanisms and the prediction.

    python docs/evidence/red_run_alone/tools/summarise.py docs/evidence/red_run_alone/replay.jsonl \
        docs/evidence/diag006/mechanism.txt > docs/evidence/red_run_alone/replay_table.md

Reads only. Over whatever the checkpoint holds, and states its n (a ceiling may have stopped the replay early).
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

ROW = re.compile(r"^\| \d+ \| seldon (\S+) \| (\d+) \| [^|]+ \| ([A-Z]) \|")


def main() -> int:
    rows = [json.loads(x) for x in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines() if x.strip()]
    mech = {}
    for line in Path(sys.argv[2]).read_text(encoding="utf-8").splitlines():
        m = ROW.match(line)
        if m:
            mech[int(m.group(2))] = (m.group(1), m.group(3))
    rows.sort(key=lambda r: r["line"])
    print("| store line | task | DIAG-006 mechanism | failed files | records class | try 1 | try 2 | same? | "
          "pair s (1, 2) | red gate s | pair / gate |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    ran, same, pair_s, ratios, by_mech = [], 0, [], [], {}
    for r in rows:
        task, m = mech.get(r["line"], (Path(r["source_file"] or "").stem[11:25], "?"))
        tries = r.get("tries") or []
        cls = [t["class"] or "none" for t in tries]
        secs = [t["seconds"] for t in tries]
        gate = r.get("gate_seconds")
        agree = ""
        if tries:
            ran.append(r)
            agree = "yes" if len(set(cls)) == 1 else "no"
            same += agree == "yes"
            pair_s.extend(secs)
            if gate:
                ratios.extend(s / gate for s in secs)
            by_mech.setdefault(m, []).append(cls)
        print(f"| {r['line']} | {task} | {m} | {len(r['failed_files'])} | {r['records_class']} | "
              f"{cls[0] if cls else r.get('skipped', '')} | {cls[1] if len(cls) > 1 else ''} | {agree} | "
              f"{', '.join(f'{s:.0f}' for s in secs)} | {gate:.0f} | "
              f"{', '.join(f'{s / gate:.2f}' for s in secs) if gate and secs else ''} |")
    print()
    n = len(ran)
    print(f"blocks in the checkpoint: {len(rows)}; blocks whose files ran: {n}; "
          f"same class on both tries: {same} of {n}")
    if pair_s:
        print(f"pair seconds: median {statistics.median(pair_s):.0f}, max {max(pair_s):.0f} (n {len(pair_s)} pairs)")
        gates = [r["gate_seconds"] for r in ran if r.get("gate_seconds")]
        print(f"red gate seconds of the blocks run: median {statistics.median(gates):.0f}; a quarter "
              f"{statistics.median(gates) / 4:.0f}")
        print(f"pair / red gate: median {statistics.median(ratios):.3f}, max {max(ratios):.3f}")
    print("classes by DIAG-006 mechanism (each list one block's tries):")
    for m in sorted(by_mech):
        print(f"  {m}: {by_mech[m]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
