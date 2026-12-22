"""DIAG-013: a repository's event store between two moments, one line per event. Read-only.

    /opt/anaconda3/bin/python docs/evidence/diag013/tools/timeline.py <repository checkout> <from ISO> <to ISO> [word]

Prints the time, the event type, the actor, the task the event names (its code where the name starts with one) and the
payload fields that say what happened (state change, reason, outcome). A fourth argument keeps only lines that hold it.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

#: payload fields that say what happened, in the order printed
FIELDS = ("from_state", "to_state", "status", "reason", "criterion", "outcome", "outcome_detail", "detail", "failed",
          "kind", "merged_at", "commit", "issue_id", "blocked_at", "undeclared", "paths", "premise", "until", "note")
CODE_RE = re.compile(r"\b([A-Z]{2,5}-\d+[A-Z]?\d*)\b")
#: the longest value printed for one field
WIDTH = 260


def code_of(payload: dict) -> str:
    """The task code an event names, from its name, its source file or its properties."""
    props = payload.get("properties") or {}
    for text in (payload.get("name"), payload.get("source_file"), props.get("name"), props.get("source_file")):
        m = CODE_RE.search(text or "")
        if m:
            return m.group(1)
    return (payload.get("task_id") or payload.get("artifact_id") or "")[:8]


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    repo, start, end = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    word = sys.argv[4] if len(sys.argv) > 4 else ""
    store = repo / ".git/seldon/events.jsonl"
    if not store.is_file():
        print(f"no event store at {store}")
        return 2
    unread = 0
    for line in store.open():
        try:
            ev = json.loads(line)
        except ValueError:
            unread += 1
            continue
        when = ev.get("timestamp") or ""
        if not (start <= when <= end):
            continue
        payload = ev.get("payload") or {}
        props = payload.get("properties") or {}
        shown = []
        for key in FIELDS:
            val = payload.get(key, props.get(key))
            if val not in (None, "", [], {}):
                shown.append(f"{key}={str(val)[:WIDTH]}")
        out = (f"{when[:19]}Z {ev.get('event_type', '?'):<22} {ev.get('actor', '?'):<11} "
               f"{code_of(payload):<10} {' | '.join(shown)}")
        if word and word not in out and word not in line:
            continue
        print(out)
    if unread:
        print(f"({unread} line(s) of {store} did not parse and are not shown)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
