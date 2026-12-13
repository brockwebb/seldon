"""DIAG-011, read-only: what factory's tick state and age-watch state hold about dispatcher-level kinds.

Usage: python docs/evidence/diag011/tools/watch_state.py <factory root>
"""
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
tick = json.loads((root / "state" / "tick.json").read_text(encoding="utf-8"))
watch = tick.get("age_watch") or {}
print("tick.json age_watch keys:", sorted(watch))
NEEDLES = ("api_key_present", "icsp_notebook|dispatcher", "DIAG-011")


def walk(value, trail):
    if isinstance(value, dict):
        for key, inner in value.items():
            here = trail + [str(key)]
            if any(n in str(key) for n in NEEDLES):
                print("/".join(here), "=>", json.dumps(inner, sort_keys=True)[:1500])
            else:
                walk(inner, here)
    elif isinstance(value, list):
        for index, inner in enumerate(value):
            walk(inner, trail + [str(index)])
    elif isinstance(value, str) and any(n in value for n in NEEDLES):
        print("/".join(trail), "=>", value[:1500])


walk(watch, ["age_watch"])

points = json.loads((root / "state" / "age_watch.json").read_text(encoding="utf-8"))
print("\nage_watch.json keys:", sorted(points))
for key, value in points.items():
    if isinstance(value, dict):
        for inner_key, inner in value.items():
            if "dispatcher" in str(inner_key):
                print(f"{key}/{inner_key} =>", json.dumps(inner, sort_keys=True)[:900])
    else:
        print(f"{key} =>", json.dumps(value)[:300])
