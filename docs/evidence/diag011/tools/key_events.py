"""DIAG-011, read-only: every dispatcher event of the api_key_present kind in every repository's event store.

Usage: python docs/evidence/diag011/tools/key_events.py <GitHub root>
Prints one line per event: store, line, type, timestamp and the payload fields that are not a value of the key.
"""
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
stores = sorted(list(root.glob("*/seldon_events.jsonl")) + list(root.glob("*/.git/seldon/events.jsonl")))
for store in stores:
    count = bad = 0
    with store.open(encoding="utf-8", errors="replace") as fh:
        for number, line in enumerate(fh, 1):
            if "api_key_present" not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                bad += 1
                continue
            kind = event.get("event_type")
            if kind not in ("dispatch_refused", "dispatch_stuck"):
                continue
            payload = event.get("payload") or {}
            if payload.get("reason") != "api_key_present" and payload.get("criterion") != "api_key_present":
                continue
            count += 1
            keep = {k: payload.get(k) for k in ("variable", "first_seen", "passes", "threshold") if k in payload}
            print(f"{store.relative_to(root)}:{number} {kind} {event.get('timestamp')} {json.dumps(keep, sort_keys=True)}")
    print(f"# {store.relative_to(root)}: {count} event(s) of the kind; {bad} matching line(s) did not parse")
