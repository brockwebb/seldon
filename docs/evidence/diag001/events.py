"""DIAG-001 (read-only): print one repository's event-store lines in a time window, one short line each.

usage: events.py <repo path> <since ISO prefix> <until ISO prefix> [--skip link_created,...] [--grep TEXT] [--width N]
"""
import json
import sys
from pathlib import Path


def main():
    a = sys.argv[1:]
    repo, since, until = Path(a[0]), a[1], a[2]
    skip = set((a[a.index("--skip") + 1]).split(",")) if "--skip" in a else {"link_created"}
    grep = a[a.index("--grep") + 1] if "--grep" in a else ""
    width = int(a[a.index("--width") + 1]) if "--width" in a else 260
    with open(repo / "seldon_events.jsonl", encoding="utf-8", errors="replace") as fh:
        for n, line in enumerate(fh, 1):
            if grep and grep not in line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            at = str(e.get("timestamp") or "")
            if not (since <= at <= until + "~"):
                continue
            kind = e.get("event_type") or ""
            if kind in skip:
                continue
            p = e.get("payload") or {}
            tid = str(p.get("task_id") or p.get("artifact_id") or "")[:8]
            rest = {k: v for k, v in p.items() if k not in ("task_id", "artifact_id")}
            print(f"{n} {at[:19]}Z {kind} [{e.get('actor')}] {tid} {json.dumps(rest)[:width]}")


if __name__ == "__main__":
    main()
