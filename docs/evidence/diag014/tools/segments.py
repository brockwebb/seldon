"""DIAG-014: where the time goes between a build's finish and the next launch, per UTC day, from two records.

    /opt/anaconda3/bin/python docs/evidence/diag014/tools/segments.py <repository> [<from day YYYY-MM-DD>] [--rows <day>]

Read-only. Joined by time and holder:
- `<repository>/.seldon/lock_journal.jsonl`: each hold of `.seldon/dispatch.lock` as `merge_lock` (a supervisor
  finishing its task) or `pass_lease` (a pass that plans and launches), with its holder and its seconds;
- `<repository>/.git/seldon/events.jsonl`: `artifact_state_changed` (a task leaving in_progress; a task claimed),
  `dispatch_finished`, `worktree_removed`, `scratch_removed`, `dispatch_launched` (with `claimed_by`, the pass's
  holder, and `load1`, the machine's one-minute load when it launched).

A finish, inside the merge lock's hold that contains its `dispatch_finished`:
  lock taken -> the task leaves in_progress -> `dispatch_finished` -> worktree removed -> scratch removed -> released.
A launching pass, inside the pass lease's hold of the holder that claimed the task:
  lease taken -> the first task claimed (accepted -> in_progress) -> its `dispatch_launched` -> lease released.

Per day: the count, the median and the 80th percentile of each segment in seconds, and the median load at launch.
With --rows <day>, every finish and every launching pass of that day, one line each.
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
SLACK = timedelta(seconds=2)


def ts(s: str) -> datetime:
    return datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(timezone.utc)


def pct(values: list, p: float) -> float:
    v = sorted(values)
    return v[min(len(v) - 1, int(round(p * (len(v) - 1))))]


def cell(values: list) -> str:
    v = [x for x in values if x is not None]
    return f"{statistics.median(v):6.0f} / {pct(v, 0.8):6.0f}" if v else "     - /      -"


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    repo = sys.argv[1]
    rows_day = sys.argv[sys.argv.index("--rows") + 1] if "--rows" in sys.argv else ""
    since = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else "0000"
    holds = {"merge_lock": [], "pass_lease": []}
    bad = 0
    for line in (ROOT / repo / ".seldon/lock_journal.jsonl").open():
        try:
            d = json.loads(line)
        except ValueError:
            bad += 1
            continue
        if d.get("lock") in holds and d.get("event") == "released" and isinstance(d.get("held_s"), (int, float)):
            end = ts(d["at"])
            holds[d["lock"]].append((end - timedelta(seconds=float(d["held_s"])), end, d.get("holder")))
    left, claimed, removed, scratch, finishes, launches = {}, {}, {}, {}, [], []
    names: dict = {}
    for line in (ROOT / repo / ".git/seldon/events.jsonl").open():
        try:
            ev = json.loads(line)
        except ValueError:
            bad += 1
            continue
        et, p = ev.get("event_type"), ev.get("payload") or {}
        try:
            at = ts(ev["timestamp"])
        except (KeyError, ValueError):
            bad += 1
            continue
        if et == "artifact_created" and p.get("artifact_type") == "ResearchTask":
            names[p.get("artifact_id")] = str((p.get("properties") or {}).get("name") or "").split(" ")[0]
        elif et == "artifact_state_changed" and p.get("artifact_type") == "ResearchTask":
            if p.get("from_state") == "in_progress":
                left.setdefault(p["artifact_id"], []).append(at)
            if p.get("to_state") == "in_progress":
                claimed.setdefault(p["artifact_id"], []).append(at)
        elif et == "worktree_removed":
            removed.setdefault(p.get("task_id"), []).append(at)
        elif et == "scratch_removed":
            scratch.setdefault(p.get("task_id"), []).append(at)
        elif et == "dispatch_finished":
            finishes.append((at, p.get("task_id"), p.get("outcome"), p.get("load1_end")))
        elif et == "dispatch_launched":
            launches.append((at, p.get("task_id"), p.get("claimed_by"), p.get("load1")))

    def within(times, lo, hi, last=False):
        got = [t for t in times or [] if lo - SLACK <= t <= hi + SLACK]
        return (got[-1] if last else got[0]) if got else None

    def secs(a, b):
        return (b - a).total_seconds() if a is not None and b is not None else None

    fin_day, lau_day = defaultdict(list), defaultdict(list)
    for at, tid, outcome, load in finishes:
        hold = next((h for h in holds["merge_lock"] if h[0] - SLACK <= at <= h[1] + SLACK), None)
        if hold is None:
            continue
        a, b, holder = hold
        t_left = within(left.get(tid), a, at, last=True)
        t_wt = within(removed.get(tid), at, b)
        t_sc = within(scratch.get(tid), at, b)
        row = dict(at=at, code=names.get(tid, str(tid)[:8]), outcome=outcome, held=secs(a, b),
                   to_left=secs(a, t_left), left_to_fin=secs(t_left, at), fin_to_release=secs(at, b),
                   fin_to_wt=secs(at, t_wt), wt_to_scratch=secs(t_wt, t_sc), load=load)
        fin_day[f"{at:%Y-%m-%d}"].append(row)
    seen = set()
    for at, tid, holder, load in sorted(launches):
        hold = next((h for h in holds["pass_lease"] if h[2] == holder and h[0] - SLACK <= at <= h[1] + SLACK), None)
        if hold is None or (hold[0], holder) in seen:
            continue                       # the first launch of each pass only
        seen.add((hold[0], holder))
        a, b, _ = hold
        t_claim = within(claimed.get(tid), a, at, last=True)
        row = dict(at=at, code=names.get(tid, str(tid)[:8]), held=secs(a, b), to_claim=secs(a, t_claim),
                   claim_to_launch=secs(t_claim, at), to_launch=secs(a, at), launch_to_release=secs(at, b), load=load)
        lau_day[f"{a:%Y-%m-%d}"].append(row)

    if rows_day:
        print(f"{repo}, {rows_day}: every finish under the merge lock")
        print("finished  task          outcome              lock s | taken->left | left->finished | finished->released "
              "(-> worktree removed, -> scratch removed) | load")
        for r in fin_day.get(rows_day, []):
            f = lambda x: "    -" if x is None else f"{x:5.0f}"
            print(f"{r['at']:%H:%M:%S}  {r['code']:<12}  {str(r['outcome']):<20} {f(r['held'])} | {f(r['to_left'])} | "
                  f"{f(r['left_to_fin'])} | {f(r['fin_to_release'])} ({f(r['fin_to_wt'])}, {f(r['wt_to_scratch'])}) | "
                  f"{r['load']}")
        print(f"\n{repo}, {rows_day}: every pass that launched (its first launch)")
        print("launched  task          lease s | taken->claimed | claimed->launched | launched->released | load at launch")
        for r in lau_day.get(rows_day, []):
            f = lambda x: "    -" if x is None else f"{x:5.0f}"
            print(f"{r['at']:%H:%M:%S}  {r['code']:<12}  {f(r['held'])} | {f(r['to_claim'])} | {f(r['claim_to_launch'])} | "
                  f"{f(r['launch_to_release'])} | {r['load']}")
        return 0

    print(f"{repo}: seconds, median / 80th percentile per UTC day; {bad} line(s) did not parse")
    print("\nA finish under the merge lock")
    print("day        |   n | lock held       | taken -> task left | left -> finished | finished -> released | "
          "finished -> worktree removed | worktree -> scratch removed")
    for day in sorted(fin_day):
        if day < since:
            continue
        rs = fin_day[day]
        g = lambda k: cell([r[k] for r in rs])
        print(f"{day} | {len(rs):3d} | {g('held')} | {g('to_left')}    | {g('left_to_fin')}  | {g('fin_to_release')}      | "
              f"{g('fin_to_wt')}              | {g('wt_to_scratch')}")
    print("\nA pass that launched (its first launch)")
    print("day        |   n | lease taken -> claimed | claimed -> launched | lease taken -> launched | load at launch "
          "(median, highest)")
    for day in sorted(lau_day):
        if day < since:
            continue
        rs = lau_day[day]
        g = lambda k: cell([r[k] for r in rs])
        loads = [float(r["load"]) for r in rs if isinstance(r["load"], (int, float))]
        ld = f"{statistics.median(loads):6.1f}, {max(loads):6.1f}" if loads else "-"
        print(f"{day} | {len(rs):3d} | {g('to_claim')}        | {g('claim_to_launch')}     | {g('to_launch')}         | {ld}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
