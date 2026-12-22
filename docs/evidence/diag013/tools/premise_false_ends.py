"""DIAG-013: every task a dispatcher refused `premise_false`, in every repository under one directory, and how that
refusal ended. Read-only.

    /opt/anaconda3/bin/python docs/evidence/diag013/tools/premise_false_ends.py <directory of repositories> [since ISO]

For each task: its first `premise_false` refusal, whether an Issue was filed, how many passes refused it, and the
first event after the refusal that ended the hold: a launch, or a move of the task to another state, with the actor
that wrote it. A launch by the `dispatcher` with no hand's event on the task between the refusal and the launch is
"by itself"; anything else names the actor. A task still refused is "open". Only the task's own events are read, so
a hand that resolved the Issue (an event on the Issue, not the task) shows as a launch with the Issue's close
beside it when the store holds one.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REASON = "premise_false"
CODE_RE = re.compile(r"\b([A-Z]{2,5}-\d+[A-Z]?\d*)\b")
#: actors that are the machine's own passes, not a hand
MACHINE = {"dispatcher"}
#: event types that are a refusal's own bookkeeping, not an end
BOOKKEEPING = {"dispatch_refused", "dispatch_stuck", "dispatch_held", "recall_listed", "filing_look_listed",
               "link_created", "artifact_updated"}


def events_of(store: Path):
    for line in store.open(errors="replace"):
        try:
            yield json.loads(line)
        except ValueError:
            continue


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    root = Path(sys.argv[1])
    since = sys.argv[2] if len(sys.argv) > 2 else ""
    total = {"by itself": 0, "a hand": 0, "open": 0}
    for store in sorted(root.glob("*/.git/seldon/events.jsonl")):
        repo = store.parent.parent.parent.name
        evs = list(events_of(store))
        first: dict = {}
        count: dict = {}
        names: dict = {}
        issues: dict = {}
        for e in evs:
            p = e.get("payload") or {}
            props = p.get("properties") or {}
            aid = p.get("artifact_id")
            if e.get("event_type") == "artifact_created" and aid:
                names[aid] = props.get("name") or ""
            tid = p.get("task_id")
            if e.get("event_type") == "dispatch_refused" and p.get("reason") == REASON and tid:
                count[tid] = count.get(tid, 0) + 1
                if tid not in first:
                    first[tid] = e
                if p.get("issue_id"):
                    issues.setdefault(tid, []).append(p["issue_id"])
        rows = []
        for tid, e0 in first.items():
            t0 = e0.get("timestamp") or ""
            if since and t0 < since:
                continue
            end, hands = None, []
            for e in evs:
                when = e.get("timestamp") or ""
                if when <= t0:
                    continue
                p = e.get("payload") or {}
                mine = p.get("task_id") == tid or p.get("artifact_id") == tid
                on_issue = p.get("artifact_id") in (issues.get(tid) or [])
                if not (mine or on_issue):
                    continue
                kind = e.get("event_type")
                if on_issue and kind == "artifact_state_changed":
                    hands.append(f"its Issue {p.get('from_state')}->{p.get('to_state')} by {e.get('actor')} "
                                 f"at {when[:19]}Z")
                    continue
                if kind in BOOKKEEPING or not mine:
                    continue
                if kind == "dispatch_launched":
                    end = (when, "launched", e.get("actor"))
                    break
                if kind == "artifact_state_changed":
                    end = (when, f"{p.get('from_state')}->{p.get('to_state')}", e.get("actor"))
                    if p.get("to_state") not in ("accepted",):
                        break
                    end = None
                    continue
                if e.get("actor") not in MACHINE:
                    hands.append(f"{kind} by {e.get('actor')} at {when[:19]}Z")
            m = CODE_RE.search(names.get(tid) or (e0.get("payload") or {}).get("source_file") or "")
            code = m.group(1) if m else tid[:8]
            if end is None:
                how, cls = "open: still refused", "open"
            elif end[2] in MACHINE and not hands:
                how, cls = f"{end[1]} at {end[0][:19]}Z by {end[2]}, nothing by a hand between", "by itself"
            else:
                how, cls = f"{end[1]} at {end[0][:19]}Z by {end[2]}", "a hand"
            total[cls] += 1
            rows.append(f"  {repo:<22} {code:<11} first refused {t0[:19]}Z  refusals {count[tid]:<4} "
                        f"Issue {'yes' if issues.get(tid) else 'no '}  {cls:<9} {how}"
                        + (f"  [{'; '.join(hands[:3])}]" if hands else ""))
        for r in sorted(rows, key=lambda r: r.split('first refused ')[1]):
            print(r)
    print(f"\ntotals: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
