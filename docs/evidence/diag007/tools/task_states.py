"""DIAG-007 evidence tool: the state history of tasks whose name matches a pattern, from a repository's event store.

Read-only. Usage:

    python docs/evidence/diag007/tools/task_states.py <repository checkout> <regex> [<regex> ...]

Prints, per matching ResearchTask: id8, name (first 90 characters), its state changes (time, to, actor), its
launches and its finishes (outcome). The store is `<checkout>/.git/seldon/events.jsonl` (AD-040).
"""
import json
import re
import sys
from pathlib import Path


def main() -> int:
    repo = Path(sys.argv[1])
    pats = [re.compile(p) for p in sys.argv[2:]]
    store = repo / ".git/seldon/events.jsonl"
    tasks = {}
    bad = 0
    with open(store) as fh:
        for line in fh:
            try:
                ev = json.loads(line)
            except ValueError:
                bad += 1
                continue
            t, p, when = ev.get("event_type"), ev.get("payload") or {}, (ev.get("timestamp") or "")[:19]
            if t == "artifact_created" and p.get("artifact_type") == "ResearchTask":
                pr = p.get("properties") or {}
                name = pr.get("name") or ""
                if any(x.search(name) or x.search(p["artifact_id"]) for x in pats):
                    tasks[p["artifact_id"]] = {"name": name, "rows": [(when, f"created {p.get('to_state') or 'proposed'}",
                                                                     ev.get("actor"))]}
            elif t == "artifact_state_changed" and p.get("artifact_id") in tasks:
                tasks[p["artifact_id"]]["rows"].append((when, f"-> {p.get('to_state')}", ev.get("actor")))
            elif t in ("dispatch_launched", "dispatch_finished", "dispatch_stuck", "dispatch_refused") \
                    and p.get("task_id") in tasks:
                extra = p.get("outcome") or p.get("criterion") or p.get("reason") or ""
                tasks[p["task_id"]]["rows"].append((when, f"{t} {extra}".strip(), ev.get("actor")))
    for tid, t in tasks.items():
        print(f"{tid[:8]} {t['name'][:90]}")
        for when, what, actor in t["rows"]:
            print(f"    {when}Z {what} ({actor})")
    if bad:
        print(f"({bad} line(s) of {store} did not parse)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
