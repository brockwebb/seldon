"""SEL-218 evidence tool: one day's holds of seldon's pass lease, split into the release stretch and the rest.

Read-only. Usage:

    python docs/evidence/pass_phase_holds/tools/holds_split.py <seldon checkout> <day YYYY-MM-DD>

Each `released` row of `lock_journal.jsonl` on that day is one hold, by lock kind (`pass_lease`: a pass's own take;
`merge_lock`: a merge round, re-gate or reconcile taking it waiting; `worktree_lease`: a supervisor's, not the pass
lease). For each `pass_lease` hold, the release stretch is from the acquisition to the last `release_*` record the
dispatcher wrote inside the hold (the release step is the first thing a pass does under its lease,
`dispatch._dispatch_once`), and the scheduled gate is the `gate_run` records of call site `scheduled` inside it (a
`gate` phase already, AD-037-R17). The rest is the pass's other work: the sweep, the reconcile, the OODA source, the
premise review, the prior-art verify, the launches, the supervisors' inspection, and any merge the pass made itself.
The journal does not mark phases, so a hold's split is only as fine as the records inside it.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

from seldon.core.events import read_events
from seldon.core.timestamps import parse_ts

RELEASE_TYPES = ("release_built", "release_promoted", "release_removed", "release_held", "release_pinned")


def main() -> int:
    seldon, day = Path(sys.argv[1]), sys.argv[2]
    rows = [json.loads(x) for x in (seldon / ".seldon" / "lock_journal.jsonl").read_text().splitlines() if x.strip()]
    acquired = {(r["holder"], r["request_id"]): r for r in rows if r.get("event") == "acquired"}
    holds = [(acquired.get((r["holder"], r["request_id"])), r) for r in rows
             if r.get("event") == "released" and r["at"].startswith(day)]
    ev = [e for e in read_events(seldon) if (e.get("timestamp") or "")[:10] in (day,)
          and e.get("actor") == "dispatcher"]
    by_kind = defaultdict(list)
    split = {"release": 0.0, "scheduled_gate": 0.0, "rest": 0.0}
    release_holds = []
    for acq, rel in holds:
        by_kind[rel["lock"]].append(rel["held_s"])
        if rel["lock"] != "pass_lease" or acq is None:
            continue
        a, b = acq["at"], rel["at"]
        inside = [e for e in ev if a <= e["timestamp"] <= b]
        rel_ts = [e["timestamp"] for e in inside if e["event_type"] in RELEASE_TYPES]
        sched = sum(float((e.get("payload") or {}).get("seconds") or 0) for e in inside
                    if e["event_type"] == "gate_run" and (e.get("payload") or {}).get("call_site") == "scheduled")
        r = (parse_ts(max(rel_ts)) - parse_ts(a)).total_seconds() if rel_ts else 0.0
        split["release"] += r
        split["scheduled_gate"] += sched
        split["rest"] += max(0.0, rel["held_s"] - r - sched)
        if r:
            release_holds.append((a[11:19], rel["held_s"], r))
    print(f"# seldon's lock journal, holds released on {day}\n")
    print("| lock | holds | held, total s | median s | over 60 s | over 300 s |")
    print("|---|---|---|---|---|---|")
    for k, v in sorted(by_kind.items()):
        print(f"| {k} | {len(v)} | {sum(v):.0f} | {median(v):.0f} | {sum(1 for x in v if x > 60)} | "
              f"{sum(1 for x in v if x > 300)} |")
    total = sum(split.values())
    print(f"\n## pass_lease holds split by what the pass was doing ({total:.0f} s)\n")
    print("| stretch | seconds | share | writes under the primary checkout |")
    print("|---|---|---|---|")
    notes = {"release": "nothing (the releases home, `current`, consumer links; records)",
             "scheduled_gate": "nothing (already the `gate` phase)",
             "rest": "task files, the store's ref, a cadence's seldon.yaml, OODA addenda, prior-art lines, worktrees"}
    for k, v in split.items():
        print(f"| {k} | {v:.0f} | {v / total:.0%} | {notes[k]} |")
    print("\n## the holds that ran a release step\n")
    print("| acquired | held s | release stretch s |")
    print("|---|---|---|")
    for a, h, r in release_holds:
        print(f"| {a}Z | {h:.0f} | {r:.0f} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
