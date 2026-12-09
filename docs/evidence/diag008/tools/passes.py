"""DIAG-008: how many of the dispatcher's passes could have started the scheduled run.

Read-only. R38's scheduled run starts only on a pass with no session in flight (`dispatch_worktree._pass`: `not
running`), and before `full_overdue_s` only when nothing is eligible either. This reads the pass log (one block per
launchd fire, opened by `=== <time> | seldon-dispatch fire`) and counts, per block, the summary line the parallel pass
prints: `nothing launched (N open, C candidate(s), R running)`, `launching ...`, or `nothing eligible (...)`.

    python passes.py <pass log> [<older pass log> ...]
"""
import re
import sys
from collections import Counter

FIRE = re.compile(r"^=== (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ) \| seldon-dispatch fire")
NOTHING = re.compile(r"^nothing launched \((\d+) open, (\d+) candidate\(s\), (\d+) running\)")


def main() -> int:
    blocks = []
    for path in sys.argv[1:]:
        cur = None
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                m = FIRE.match(line)
                if m:
                    cur = {"at": m.group(1), "kind": "other", "running": None, "lines": 0}
                    blocks.append(cur)
                    continue
                if cur is None:
                    continue
                cur["lines"] += 1
                m = NOTHING.match(line)
                if m:
                    cur.update(kind="nothing_launched", running=int(m.group(3)))
                elif line.startswith("launching ") or " launching " in line[:40]:
                    cur["kind"] = "launched"
                elif line.startswith("nothing eligible"):
                    cur.update(kind="nothing_eligible", running=0)
                elif line.startswith("scheduled gate:"):
                    cur["scheduled"] = line.strip()[:200]
                elif "lease" in line and ("held" in line or "could not take" in line) and cur["kind"] == "other":
                    cur["kind"] = "lease_held"
    blocks.sort(key=lambda b: b["at"])
    if not blocks:
        print("no pass block found")
        return 1
    print(f"{len(blocks)} pass(es) from {blocks[0]['at']} to {blocks[-1]['at']}")
    by_day = {}
    for b in blocks:
        by_day.setdefault(b["at"][:10], Counter())[
            "no session in flight" if b["running"] == 0 else
            (f"{b['kind']}" if b["running"] is None else "a session in flight")] += 1
    for day, c in sorted(by_day.items()):
        print(f"  {day}: {dict(c)}")
    idle = [b for b in blocks if b["running"] == 0]
    print(f"\npasses with no session in flight: {len(idle)} of {len(blocks)}")
    for b in idle:
        print(f"  {b['at']} {b['kind']}")
    sched = [b for b in blocks if b.get("scheduled")]
    print(f"\npasses that printed a `scheduled gate:` line: {len(sched)}")
    for b in sched:
        print(f"  {b['at']} {b['scheduled']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
