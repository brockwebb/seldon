"""SEL-232 (AD-034-R67): the number that shows the notice worked. For each event store given, every `dispatch_finished`
whose merge reason is `ungated`, and whether the task's registration (`artifact_created`) recorded the notice
(`merge_gate_notice`). Expected after the change lands: zero `ungated` finishes without a recorded notice.

Read-only. Prints one JSON line per `ungated` finish, then one summary line per store.

    PYTHONPATH=. python docs/evidence/no_merge_gate_notice/tools/monitor.py <store.jsonl> [<store.jsonl> ...]

A project's store is `seldon_events.jsonl` in its primary checkout, or `.git/seldon/events.jsonl` under `common_dir`
(factory). Finishes before SEL-232 lands have no notice to record and are the baseline, not a miss.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from seldon.core import dispatch as D


def read(store: Path) -> dict:
    notices, finishes = {}, []
    with store.open(encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if '"artifact_created"' not in line and '"dispatch_finished"' not in line:
                continue
            e = json.loads(line)
            p = e.get("payload") or {}
            if e.get("event_type") == "artifact_created":
                props = p.get("properties") or {}
                tid = p.get("artifact_id") or props.get("artifact_id")
                if tid and props.get(D.MERGE_GATE_NOTICE_PROPERTY):
                    notices[tid] = e.get("timestamp")
            elif e.get("event_type") == D.EVENT_FINISHED and (p.get("merge") or {}).get("reason") == \
                    D.MERGE_REASON_UNGATED:
                finishes.append({"store_line": n, "at": e.get("timestamp"), "task_id": p.get("task_id"),
                                 "source_file": p.get("source_file")})
    for f in finishes:
        f["notice_recorded"] = f["task_id"] in notices
    return {"finishes": finishes, "without_notice": sum(not f["notice_recorded"] for f in finishes)}


def main(argv: list) -> int:
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    for arg in argv[1:]:
        store = Path(arg)
        if not store.is_file():
            print(json.dumps({"store": arg, "error": "no such file"}))
            continue
        got = read(store)
        for f in got["finishes"]:
            print(json.dumps({"store": arg, **f}))
        print(json.dumps({"store": arg, "ungated": len(got["finishes"]), "without_notice": got["without_notice"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
