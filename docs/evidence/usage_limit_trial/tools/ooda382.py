"""SEL-237 step 2: OODA-382's (d0733a11) records in factory's store, read-only."""
import json
from pathlib import Path

from seldon.core.events import read_events

rows = []
for e in read_events(Path("/Users/brock/GitHub/factory")):
    p = e.get("payload") or {}
    if str(p.get("task_id") or p.get("artifact_id") or "").startswith("d0733a11"):
        spend = p.get("spend") if isinstance(p.get("spend"), dict) else {}
        rows.append({"ts": e.get("timestamp"), "type": e.get("event_type"), "id": (e.get("event_id") or "")[:8],
                     "outcome": p.get("outcome"), "to_state": p.get("to_state"),
                     "wall_clock_s": p.get("wall_clock_s"), "actual_tokens": spend.get("actual_tokens"),
                     "spend": spend or None, "served": (p.get("model_receipt") or {}).get("served")})
print(json.dumps(rows, indent=1, default=str))
