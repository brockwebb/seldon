"""DIAG-014: how long a repository's dispatch lock was held, per UTC day, from seldon's own lock journal.

    /opt/anaconda3/bin/python docs/evidence/diag014/tools/lease_holds.py <repository> [<from day YYYY-MM-DD>]
    /opt/anaconda3/bin/python docs/evidence/diag014/tools/lease_holds.py <repository> --list <from ISO> <to ISO>

Read-only. `<repository>/.seldon/lock_journal.jsonl` holds one line per request, acquisition, refusal and release of
each lock seldon takes. Two of its locks are one file, `.seldon/dispatch.lock`: `pass_lease` (a pass that plans and
launches) and `merge_lock` (a supervisor finishing its task: the merge, its gate, the completion and what follows).
While either is held no pass of the repository plans or launches; a pass that fires meanwhile prints "lease held by
...; exiting". A `released` line carries `held_s`; an `acquired` line carries `waited_s`.

Per day and per lock: the number of holds, their median, 80th and 95th percentile and longest, and the share of the
day held; then the share of the day the file was held by either, and the passes refused for it. With --list, every
hold that overlaps the window, with its lock, its holder and how long its holder waited for it.
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
LOCKS = ("pass_lease", "merge_lock")


def ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def pct(values: list, p: float) -> float:
    v = sorted(values)
    return v[min(len(v) - 1, int(round(p * (len(v) - 1))))]


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    repo = sys.argv[1]
    listing = None
    if "--list" in sys.argv:
        i = sys.argv.index("--list")
        listing = (ts(sys.argv[i + 1]), ts(sys.argv[i + 2]))
    since = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else "0000"
    path = ROOT / repo / ".seldon/lock_journal.jsonl"
    holds = {k: defaultdict(list) for k in LOCKS}
    refused, waited, bad = defaultdict(int), {}, 0
    rows = []
    for line in path.open():
        try:
            d = json.loads(line)
        except ValueError:
            bad += 1
            continue
        lock = d.get("lock")
        if lock not in LOCKS:
            continue
        day = str(d.get("at") or "")[:10]
        if d.get("event") == "acquired":
            waited[d.get("request_id")] = float(d.get("waited_s") or 0)
        elif d.get("event") == "refused":
            refused[day] += 1
        elif d.get("event") == "released" and isinstance(d.get("held_s"), (int, float)):
            holds[lock][day].append(float(d["held_s"]))
            end = ts(d["at"])
            rows.append((end - timedelta(seconds=float(d["held_s"])), end, float(d["held_s"]), lock, d.get("holder"),
                         waited.get(d.get("request_id"), 0.0)))
    if listing:
        lo, hi = listing
        print(f"{repo}: every hold of .seldon/dispatch.lock that overlaps {lo:%Y-%m-%dT%H:%M:%SZ} to "
              f"{hi:%Y-%m-%dT%H:%M:%SZ}")
        for a, b, held, lock, holder, w in sorted(rows):
            if b >= lo and a <= hi:
                print(f"  {a:%H:%M:%S} -> {b:%H:%M:%S}  {held:7.1f} s  {lock:<10}  {holder}  "
                      f"(waited {w:.0f} s for it)")
        return 0
    print(f"{repo}: holds of .seldon/dispatch.lock per UTC day ({path}); {bad} line(s) did not parse")
    print("day        | lock       |    n | median s |  p80 s |  p95 s |  max s | share of day")
    days = sorted(set(holds["pass_lease"]) | set(holds["merge_lock"]))
    for day in days:
        if day < since:
            continue
        both = 0.0
        for lock in LOCKS:
            v = holds[lock].get(day)
            if not v:
                continue
            both += sum(v)
            print(f"{day} | {lock:<10} | {len(v):4d} | {statistics.median(v):8.1f} | {pct(v, 0.8):6.1f} | "
                  f"{pct(v, 0.95):6.1f} | {max(v):6.1f} | {sum(v) / 86400:6.1%}")
        print(f"{day} | either     |      |          |        |        |        | {both / 86400:6.1%}"
              f"   passes refused for it on record: {refused.get(day, 0)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
