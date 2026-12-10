"""DIAG-007 evidence tool: how long a repository's pass lease was held, per day, from its lock journal.

Read-only. Usage: python docs/evidence/diag007/tools/lease_holds.py <checkout> [<since YYYY-MM-DD>]

Reads `<checkout>/.seldon/lock_journal.jsonl` (rows `event: released, lock: pass_lease, held_s`). Per day: the
releases, the median and 80th percentile of `held_s`, how many were over 60 s and over 300 s, and the seconds held
in all. A hold includes whatever ran on that lease (a pass, and a session, gate or merge that kept it), so it is an
upper bound on the pass phase; the journal's rows do not split a hold by phase.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path


def main() -> int:
    path = Path(sys.argv[1]) / ".seldon/lock_journal.jsonl"
    since = sys.argv[2] if len(sys.argv) > 2 else ""
    days = defaultdict(list)
    keys = set()
    with open(path) as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            keys |= set(r)
            if r.get("event") != "released" or r.get("lock") != "pass_lease" or r.get("held_s") is None:
                continue
            day = str(r.get("at") or r.get("timestamp") or r.get("time") or "")[:10]
            if day >= since:
                days[day].append(float(r["held_s"]))
    print(f"journal: {path}; row keys seen: {sorted(keys)}\n")
    print("| day | releases | median s | p80 s | over 60 s | over 300 s | held in all, h |")
    print("|---|---|---|---|---|---|---|")
    for d in sorted(days):
        v = sorted(days[d])
        print(f"| {d} | {len(v)} | {v[len(v) // 2]:.0f} | {v[int(0.8 * (len(v) - 1))]:.0f} | "
              f"{sum(1 for x in v if x > 60)} | {sum(1 for x in v if x > 300)} | {sum(v) / 3600:.1f} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
