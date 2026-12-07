"""SEL-175 step 2: the wall time of R38's scheduled full gate on main, from the event store's gate_run records."""
import json
import os
import statistics
import sys
from pathlib import Path

from seldon.core.events import read_events

primary = Path(os.environ["SELDON_PRIMARY_CHECKOUT"])
rows = []
full = []
for e in read_events(primary):
    if e.get("event_type") != "gate_run":
        continue
    p = e.get("payload") or {}
    if p.get("tier") != "full":
        continue
    s = p.get("wall_seconds") or p.get("seconds")
    item = {"at": e.get("timestamp"), "site": p.get("call_site"), "outcome": p.get("outcome"),
            "seconds": p.get("seconds"), "wall_seconds": p.get("wall_seconds"), "commit": (p.get("commit") or "")[:10]}
    full.append(item)
    if p.get("call_site") == "scheduled":
        rows.append(item)
out = {"scheduled": rows, "full_any_site_last20": full[-20:]}
for name, xs in (("scheduled", rows), ("full_any_site", full)):
    vals = [float(r["wall_seconds"] or r["seconds"]) for r in xs if (r["wall_seconds"] or r["seconds"])]
    passes = [float(r["wall_seconds"] or r["seconds"]) for r in xs if r["outcome"] == "pass" and (r["wall_seconds"] or r["seconds"])]
    out[f"{name}_n"] = len(vals)
    out[f"{name}_median_s"] = statistics.median(vals) if vals else None
    out[f"{name}_pass_n"] = len(passes)
    out[f"{name}_pass_median_s"] = statistics.median(passes) if passes else None
    out[f"{name}_last10_pass_median_s"] = statistics.median(passes[-10:]) if passes else None
json.dump(out, sys.stdout, indent=1, default=str)
