#!/usr/bin/env python3
"""SEL-401: what taking no proof from a whole pass on a tree with uncommitted files changes in past readings.

    PYTHONPATH=$(pwd -P) python <this file> <repos root>

Read only and zero tokens. For each such pass in each event store under the root it compares `gate_plan`'s readings as
they are now with the same readings when the pass is taken as proof (as before SEL-401: its `dirty` is set to false):

- the files main is red on (`main_reds`), whether a closure holds (`main_red`) and the blocked tasks due for their one
  re-gate (`r42_due`), at the pass and at every later gate and finish until the next clean whole gate;
- the schedule's anchor (the newer of `last_full_pass` and `last_scheduled`).

Per-test rows are runtime files that may be cleared, so a reading that needs them is given none."""
from __future__ import annotations

import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from seldon.core import gate_plan as GP
from seldon.core.events import read_events

FINISHED = "dispatch_finished"


def readings(events: list, main: str, is_ancestor) -> dict:
    kw = {"is_ancestor": is_ancestor, "main": main, "passed": lambda run: set()}
    blocked = sorted({e["payload"]["task_id"] for e in events if e.get("event_type") == FINISHED
                      and e["payload"].get("outcome") == "merge_blocked" and e["payload"].get("task_id")})
    return {"red_on": sorted(map(str, GP.main_reds(events, **kw))),
            "closure": (GP.main_red(events) or {}).get("event_id"),
            "due": [t for t in blocked if GP.r42_due(events, t, **kw)["due"]]}


def anchor(events: list) -> dict | None:
    return max((e for e in (GP.last_scheduled(events), GP.last_full_pass(events)) if e is not None), key=GP._ts,
               default=None)


def hours(a: dict, b: dict) -> float:
    return (GP._ts(b) - GP._ts(a)).total_seconds() / 3600


def count(root: Path) -> int:
    events = read_events(root)
    gates = [(i, e) for i, e in enumerate(events) if e.get("event_type") == GP.EVENT_GATE_RUN]
    whole = [(i, e) for i, e in gates if e["payload"].get("tier") == GP.TIER_FULL]
    found = [(i, e) for i, e in whole
             if e["payload"].get("outcome") == GP.OUTCOME_PASS and not GP.clean_pass(e["payload"])]
    print(f"{root.name}: {len(gates)} gates, {len(found)} whole passes on a tree with uncommitted files")
    if not found:
        return 0
    main = subprocess.run(["git", "-C", str(root), "rev-parse", "main"], capture_output=True, text=True,
                          check=True).stdout.strip()

    @lru_cache(maxsize=None)
    def is_ancestor(a: str, b: str) -> bool:
        code = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", a, b],
                              capture_output=True).returncode
        if code not in (0, 1):
            raise SystemExit(f"{root.name}: git could not compare {a} and {b}")
        return code == 0

    for i, e in found:
        as_proof = {**e, "payload": {**e["payload"], "dirty": False}}
        end = next((j for j, x in whole if j > i and (GP._scheduled(x) or GP.clean_pass(x["payload"]))), None)
        changed = []
        for j in range(i, len(events) if end is None else end):
            if events[j].get("event_type") not in (GP.EVENT_GATE_RUN, FINISHED):
                continue
            now = events[:j + 1]
            was = [as_proof if x is e else x for x in now]
            a, b = readings(was, main, is_ancestor), readings(now, main, is_ancestor)
            if a != b:
                changed.append(f"{events[j]['timestamp'][:19]} before {a}, now {b}")
        old = anchor(events[:i])
        print(f"  {e['timestamp'][:19]} {e['event_id'][:8]} {e['payload']['call_site']}; its commit is on main: "
              f"{is_ancestor(e['payload']['commit'], main)}; the anchor is now "
              + (f"{hours(old, e):.1f} h older ({old['event_id'][:8]})" if old else "none") + " until "
              + (f"the next clean whole gate {hours(e, events[end]):.1f} h on" if end is not None else "today")
              + f"; readings of main that differ: {len(changed)}")
        print("".join(f"    {c}\n" for c in changed), end="")
    return len(found)


if __name__ == "__main__":
    stores = sorted(p.parent for p in Path(sys.argv[1]).glob("*/.seldon"))
    print(f"total: {sum([count(r) for r in stores])} in {len(stores)} stores")
