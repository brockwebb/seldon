"""Station record of one task: every non-link event naming it, compact (read only).

usage: station.py <repo> <task id prefix>
"""
import json
import sys
from pathlib import Path

repo, needle = sys.argv[1], sys.argv[2]
root = Path.home() / "GitHub" / repo
store = next(c for c in [root / ".git" / "seldon" / "events.jsonl", root / "seldon_events.jsonl"] if c.exists())
for i, line in enumerate(store.read_text().splitlines(), 1):
    if needle not in line:
        continue
    try:
        e = json.loads(line)
    except ValueError:
        continue
    if e.get("event_type") == "link_created":
        continue
    p = e.get("payload", {})
    props = p.get("properties", p)
    short = {k: v for k, v in props.items() if k not in ("description", "file_hash", "name", "matched_terms")}
    print(i, e.get("timestamp", "")[:19], e.get("event_type"), e.get("actor"), json.dumps(short, sort_keys=True)[:1100])
