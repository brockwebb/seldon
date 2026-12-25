"""SEL-298: which dispatched sessions since 2026-11-24 the new Stop-gate reading would have asked. Reads only.

    PYTHONPATH=. python docs/evidence/unrecorded_parts/replay.py <repo> [<repo> ...]

For each launch with a `stop_gate` record: the task file's `**Parts:**` header (the primary's), and `parts_in_merge`, the
finish's own reading, over the events written up to that Stop. The RESULT and the andon are read as the gate would where
the record allows: a RESULT "existed" when the launch's finish says `result_present` (what stood at the Stop itself is not
recorded), and any `session_stop` between the launch and the Stop silences the ask. "On main" for an earlier launch's
branch is read from its finish outcome, or from git as it stands today.
"""
import functools
import json
import subprocess
import sys
from pathlib import Path

from seldon.core import stations as Q
from seldon.core.completion_gate import branch_on_main
from seldon.core.events import store_path

SINCE = "2026-11-24"


def payload(e):
    return e.get("payload") or {}


def events_of(repo, kinds):
    """The store's records of `kinds`; only lines that can hold one are parsed."""
    marks = [f'"{k}"' for k in kinds]
    with store_path(repo).open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if any(m in line for m in marks):
                e = json.loads(line)
                if e.get("event_type") in kinds:
                    yield e


def contained(repo):
    """As `parts_reading`: an ancestor of main, or every commit's patch on main. Read as main stands today, which holds
    what the session's own HEAD carried when its branch merged."""
    @functools.lru_cache(maxsize=None)
    def f(branch):
        return subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", f"refs/heads/{branch}", "main"],
                              capture_output=True).returncode == 0 or branch_on_main(repo, "main", branch)[0]
    return f


for repo in map(Path, sys.argv[1:]):
    kinds = {"dispatch_launched", "dispatch_worktree_named", "dispatch_finished", Q.EVENT_STOP_GATE,
             Q.EVENT_PART_COMPLETE, Q.EVENT_SESSION_STOP}
    evs = sorted(events_of(repo, kinds), key=Q._ts)
    by_task, finishes = {}, {}
    for e in evs:
        by_task.setdefault(payload(e).get("task_id"), []).append(e)
        if e["event_type"] == "dispatch_finished" and payload(e).get("child_session_id"):
            finishes[payload(e)["child_session_id"]] = payload(e)
    n = {"sessions": 0, "with_parts_header": 0, "asked": 0}
    for launch in [e for e in evs if e["event_type"] == "dispatch_launched" and Q._ts(e) >= SINCE]:
        lp = payload(launch)
        child, mine = lp.get("child_session_id"), by_task[lp.get("task_id")]
        stops = [e for e in mine if e["event_type"] == Q.EVENT_STOP_GATE and payload(e).get("child_session_id") == child]
        task = repo / (lp.get("source_file") or "-")
        if not stops:
            continue
        n["sessions"] += 1
        parsed = Q.parse_parts(task.read_text(encoding="utf-8", errors="replace")) if task.is_file() else {}
        if not parsed.get("declared") or not parsed.get("parts"):
            continue
        n["with_parts_header"] += 1
        fin = finishes.get(child) or {}
        if not fin.get("result_present"):
            continue
        for stop in stops:
            upto = [e for e in mine if Q._ts(e) <= Q._ts(stop)]
            if any(e["event_type"] == Q.EVENT_SESSION_STOP and Q._ts(e) >= Q._ts(launch) for e in upto):
                break
            own = {payload(e).get("part") for e in upto
                   if e["event_type"] == Q.EVENT_PART_COMPLETE and Q._ts(e) >= Q._ts(launch)}
            if own >= {p["name"] for p in parsed["parts"]}:
                break                       # every Part recorded by this launch: nothing can be missing, no git read
            missing = Q.parts_in_merge(upto, lp["task_id"], child, parsed["parts"], contained(repo))["missing"]
            if missing and payload(stop).get("verdict") != "no_progress":
                n["asked"] += 1
                last = Q.parts_in_merge(mine, lp["task_id"], child, parsed["parts"], contained(repo))["missing"]
                print(json.dumps({"repo": repo.name, "stop": Q._ts(stop)[:16], "task": Path(lp["source_file"]).stem,
                                  "child": child[:8], "missing_at_stop": missing, "missing_at_end": last,
                                  "declared": [p["name"] for p in parsed["parts"]],
                                  "verdict": payload(stop).get("verdict"), "stops": len(stops),
                                  "outcome": fin.get("outcome")}))
                break
    print(json.dumps({"repo": repo.name, **n}))
