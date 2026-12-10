"""One line per event-store record naming a needle: line, time, type, and the payload's short fields.

Usage: python task_timeline.py <needle> [<needle> ...]
Read-only. Link records (link_created) are counted, not printed.
"""
import json
import pathlib
import subprocess
import sys

SKIP = {"link_created"}
VALUE_WIDTH = 260  # characters of each payload value printed


def short(payload: dict) -> str:
    parts = []
    for key in sorted(payload):
        val = payload[key]
        text = val if isinstance(val, str) else json.dumps(val, sort_keys=True)
        parts.append(f"{key}={text[:VALUE_WIDTH]}")
    return " | ".join(parts)


def main() -> int:
    needles = sys.argv[1:]
    if not needles:
        print("usage: task_timeline.py <needle> [<needle> ...]", file=sys.stderr)
        return 2
    common = subprocess.run(
        ["git", "rev-parse", "--git-common-dir"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    store = pathlib.Path(common).resolve() / "seldon" / "events.jsonl"
    if not store.exists():
        print(f"no event store at {store}", file=sys.stderr)
        return 1
    skipped = 0
    with store.open() as fh:
        for i, line in enumerate(fh, 1):
            if not any(k in line for k in needles):
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError as exc:
                print(i, "UNPARSEABLE", exc)
                continue
            if ev.get("event_type") in SKIP:
                skipped += 1
                continue
            print(i, ev.get("timestamp", "")[:19], ev.get("event_type"), "::", short(ev.get("payload", {})))
    print("link records not printed:", skipped)
    return 0


if __name__ == "__main__":
    sys.exit(main())
