"""SEL-305: print the release trials, link moves and main's whole runs in consumers' event stores. Reads only.

    python docs/evidence/release_move/read_store.py 2026-12-25T01:00 factory critical-thinking-ai

Repositories are found beside seldon's primary checkout ($SELDON_PRIMARY_CHECKOUT). A store is `seldon_events.jsonl`,
or `.git/seldon/events.jsonl` after a cut-over (AD-040).
"""
import json
import os
import sys
from pathlib import Path

SHOWN = ("slot", "candidate", "from", "to", "by", "outcome", "step", "failed_files", "tests_run", "main", "seconds",
         "slot_wait_s", "last_line")


def main() -> None:
    home = Path(os.environ["SELDON_PRIMARY_CHECKOUT"]).parent
    since, names = sys.argv[1], sys.argv[2:]
    for name in names:
        print(f"== {name}")
        for rel in ("seldon_events.jsonl", ".git/seldon/events.jsonl"):
            path = home / name / rel
            if not path.is_file():
                continue
            with path.open(encoding="utf-8") as fh:
                for line in fh:
                    if "release_" not in line and "gate_run" not in line:
                        continue
                    ev = json.loads(line)
                    kind, body = ev.get("event_type", ""), ev.get("payload") or {}
                    if (ev.get("timestamp") or "") < since:
                        continue
                    whole = kind == "gate_run" and body.get("call_site") == "scheduled"
                    if whole or kind in ("release_trial", "release_pinned"):
                        print(ev["timestamp"], kind, {k: body[k] for k in SHOWN if k in body})


if __name__ == "__main__":
    main()
