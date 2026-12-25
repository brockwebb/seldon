"""DIAG-014: what each recorded raise of a repository's queue started at, and what moved around the tick that made it.

    /opt/anaconda3/bin/python docs/evidence/diag014/tools/raise_starts.py <repository>

Read-only. For every raise of `queue_not_moving` the watch has on record for the repository (factory `state/tick.json`
`age_watch.raised`): whether its start is the time of a `dispatch_launched` or of a `dispatch_finished` in the
repository's store (within two seconds), and the task move nearest the tick's clock reading: a task leaving
in_progress and its `dispatch_finished`, with their seconds from the clock reading. A wait that starts at a launch
while a task left in_progress within seconds of the tick is the gap this diagnosis reads (the board shows the slot
free before the finish event is written).
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
FACTORY = ROOT / "factory"


def ts(s: str) -> datetime:
    return datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(timezone.utc)


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    repo = sys.argv[1]
    raised = (json.loads((FACTORY / "state/tick.json").read_text()).get("age_watch") or {}).get("raised") or {}
    entries = sorted((x for x in raised.get("queue_not_moving") or [] if isinstance(x, dict) and x.get("repo") == repo),
                     key=lambda x: x["at"])
    launched, finished, left, names = [], [], [], {}
    for line in (ROOT / repo / ".git/seldon/events.jsonl").open():
        try:
            ev = json.loads(line)
            at = ts(ev["timestamp"])
        except (ValueError, KeyError):
            continue
        et, p = ev.get("event_type"), ev.get("payload") or {}
        if et == "artifact_created" and p.get("artifact_type") == "ResearchTask":
            names[p.get("artifact_id")] = str((p.get("properties") or {}).get("name") or "").split(" ")[0]
        elif et == "dispatch_launched":
            launched.append((at, p.get("task_id")))
        elif et == "dispatch_finished":
            finished.append((at, p.get("task_id")))
        elif et == "artifact_state_changed" and p.get("artifact_type") == "ResearchTask" \
                and p.get("from_state") == "in_progress":
            left.append((at, p.get("artifact_id")))

    def near(rows, when, tol):
        got = [(abs((a - when).total_seconds()), a, t) for a, t in rows if abs((a - when).total_seconds()) <= tol]
        return min(got) if got else None

    print(f"{repo}: {len(entries)} raise(s) of queue_not_moving on record")
    print("raised at (the tick's clock) | wait from | the start is | nearest task leaving in_progress to the clock "
          "reading, and its finish event")
    for x in entries:
        at, start = ts(x["at"]), ts(x["start"])
        la, fi = near(launched, start, 2), near(finished, start, 2)
        what = (f"the launch of {names.get(la[2], str(la[2])[:8])}" if la else
                f"the finish event of {names.get(fi[2], str(fi[2])[:8])}" if fi else "neither a launch nor a finish")
        lv = near(left, at, 180)
        if lv:
            f = next((a for a, t in finished if t == lv[2] and a >= lv[1]), None)
            gap = f"{names.get(lv[2], str(lv[2])[:8])} left {(lv[1] - at).total_seconds():+.0f} s"
            gap += f", finish event {(f - at).total_seconds():+.0f} s" if f else ", no finish event after it"
        else:
            gap = "none within 180 s"
        print(f"{x['at']} | {x['start']} | {what} | {gap}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
