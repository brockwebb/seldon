"""DIAG-014: a repository's task moves in a window, one short line each, with each task's code.

    /opt/anaconda3/bin/python docs/evidence/diag014/tools/moves.py <repository> <from ISO> <to ISO>

Read-only. From `<repository>/.git/seldon/events.jsonl`: every launch, finish, task state change, task creation,
whole-pass or task refusal, hold and block inside the window. A task is named by the code at the start of its name
(read from its creation event anywhere in the store). The gap this diagnosis reads is between a task's
`artifact_state_changed` out of in_progress and its `dispatch_finished`.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
KEEP = {"dispatch_launched", "dispatch_finished", "artifact_state_changed", "artifact_created", "dispatch_refused",
        "dispatch_held", "dispatch_stuck", "dispatch_blocked", "release_trial", "gate_run"}
CODE_RE = re.compile(r"^([A-Z]+-\d+[A-Z0-9-]*)")


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    repo, lo, hi = sys.argv[1], sys.argv[2][:19], sys.argv[3][:19]
    store = ROOT / repo / ".git/seldon/events.jsonl"
    names: dict = {}
    rows = []
    bad = 0
    for n, line in enumerate(store.open(), 1):
        try:
            ev = json.loads(line)
        except ValueError:
            bad += 1
            continue
        et, p, at = ev.get("event_type"), ev.get("payload") or {}, str(ev.get("timestamp") or "")[:19]
        if et == "artifact_created" and p.get("artifact_type") == "ResearchTask":
            m = CODE_RE.match(str((p.get("properties") or {}).get("name") or ""))
            names[p.get("artifact_id")] = m.group(1) if m else str(p.get("artifact_id"))[:8]
        if et in KEEP and lo <= at <= hi:
            rows.append((n, at, et, p))
    for n, at, et, p in rows:
        tid = p.get("task_id") or p.get("artifact_id") or ""
        who = names.get(tid, str(tid)[:8])
        if et == "artifact_state_changed":
            if p.get("artifact_type") != "ResearchTask":
                continue
            what = f"{p.get('from_state')} -> {p.get('to_state')}"
        elif et == "artifact_created":
            if p.get("artifact_type") != "ResearchTask":
                continue
            what = "filed"
        elif et == "dispatch_finished":
            m = p.get("merge") or {}
            what = (f"outcome={p.get('outcome')} exit={p.get('exit_code')} wall={p.get('wall_clock_s')} "
                    f"merge={m.get('status') or m.get('outcome') or ''} observed={p.get('graph_state_observed')}")
        elif et == "dispatch_refused":
            what = f"reason={p.get('reason')} holder={p.get('holder') or ''} in_flight={str(p.get('task_in_flight') or '')[:8]}"
        elif et == "gate_run":
            what = (f"call_site={p.get('call_site')} tier={p.get('tier')} passed={p.get('passed')} "
                    f"seconds={p.get('seconds') or p.get('wall_s') or ''} branch={p.get('branch')}")
        elif et == "release_trial":
            what = json.dumps({k: p.get(k) for k in ("outcome", "seconds", "from", "to")})
        else:
            what = f"reason={str(p.get('reason') or '')[:120]}"
        print(f"{n} {at}Z {et:<24} {who:<12} {what}")
    print(f"\n{bad} line(s) of the store did not parse")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
