"""SEL-350: passes just before and just after a task began or ended its wait, with the release unchanged.

    python docs/evidence/pass_slower_since_1223/at_each_change.py <repository path> [--since 2026-12-18] [--around 6]
        [--list 2026-12-22T12 2026-12-23T14]

Read-only, standard library only. For each moment the number of waiting tasks changed, the median seconds of the
--around passes that launched nothing before it and after it, when no other change and no release move lies among them
and all of them ran within six hours of it. Such a pair differs in one waiting task and little else.
--list prints every launching pass between two hours with its release, waiting tasks, candidates and load.
"""
import argparse
import bisect
import json
import statistics
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from by_release import passes, ts  # noqa: E402
from queue_by_day import intervals  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repository", type=Path)
    ap.add_argument("--since", default="2026-12-18")
    ap.add_argument("--around", type=int, default=6)
    ap.add_argument("--list", nargs=2)
    a = ap.parse_args()
    cand, wait, launched = intervals(a.repository)
    rows, moves = passes(a.repository)

    def count(which, at):
        return sum(s <= at < e for s, e, _ in which)
    if a.list:
        lo, hi = (ts(x + ":00:00Z") for x in a.list)
        for p in rows:
            if lo <= p["start"] < hi:
                print(f"{p['start']:%m-%d %H:%M} {p['release']} {p['seconds']:7.1f} s; waiting {count(wait, p['start'])}; "
                      f"candidates {count(cand, p['start'])}; load {p['load']}")
        return
    idle = []
    with (a.repository / ".seldon/lock_journal.jsonl").open(encoding="utf-8") as fh:
        for text in fh:
            r = json.loads(text)
            if r["event"] != "released" or r["lock"] != "pass_lease" or not isinstance(r.get("held_s"), (int, float)):
                continue
            stop = ts(r["at"])
            start = stop - timedelta(seconds=r["held_s"])
            i = bisect.bisect_left(launched, start)
            if not (i < len(launched) and launched[i] <= stop):
                idle.append((start, r["held_s"]))
    idle.sort()
    changes = sorted({t for s, e, _ in wait for t in (s, e)})
    fences = sorted(changes + [m[0] for m in moves])
    n, got = a.around, []
    for at in changes:
        if at < ts(a.since + "T00:00:00Z"):
            continue
        i = bisect.bisect_left(idle, (at, 0))
        before, after = idle[max(0, i - n):i], idle[i + 1:i + 1 + n]          # the pass that saw the change is left out
        if len(before) < n or len(after) < n or before[0][0] < at - timedelta(hours=6) \
                or after[-1][0] > at + timedelta(hours=6) \
                or any(before[0][0] < f < after[-1][0] and abs(f - at) > timedelta(seconds=1) for f in fences):
            continue
        b, c = (statistics.median(x[1] for x in part) for part in (before, after))
        w = count(wait, before[-1][0]), count(wait, after[0][0])
        if w[0] != w[1]:
            got.append((c - b) / (w[1] - w[0]))
            print(f"{at:%m-%d %H:%M}: waiting {w[0]} to {w[1]}: {b:.1f} s to {c:.1f} s, {got[-1]:+.1f} s a waiting task")
    if got:
        print(f"{len(got)} change(s): median {statistics.median(got):+.1f} s a waiting task")


if __name__ == "__main__":
    main()
