"""SEL-189 step 1: read one repository's gate records (read-only) and print, as JSON:

- every gate JUnit's meta (when, which tests it was given, tests recorded), and which is the newest whole-suite one
  (its pytest arguments name the tests directory itself, not a list of files);
- the last 20 `gate_run` events from the repository's own event store (tier, outcome, seconds, task), with the median
  and the range of their seconds.

Usage: python gate_records.py <repo_dir> [n]
Reads only; writes nothing in the repository. Needs seldon importable (the event store reader).
"""
import glob
import json
import os
import statistics
import sys
from pathlib import Path

from seldon.core.events import read_events
from seldon.core.gate_plan import runs

repo = Path(sys.argv[1]).resolve()
n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
out = {"repo": repo.name, "junits": [], "whole_suite_junit": None}
for m in sorted(glob.glob(str(repo / "logs/dispatch/*.meta.json")), key=os.path.getmtime):
    meta = json.loads(Path(m).read_text())
    files = [a for a in meta.get("args", []) if a.endswith(".py")]
    whole = not files and any(a.rstrip("/") == "tests" for a in meta.get("args", []))
    j = (meta.get("junit") or {}).get("path")
    row = {"meta": os.path.basename(m), "whole_suite": whole, "files_given": len(files),
           "tests_recorded": meta.get("tests_recorded"), "exitstatus": meta.get("exitstatus"),
           "workers": meta.get("workers"), "junit": j, "mtime": os.path.getmtime(m)}
    out["junits"].append(row)
    if whole and j and Path(j).exists():
        out["whole_suite_junit"] = row
try:
    ev = runs(read_events(repo))
    out["gate_runs_total"] = len(ev)
    last = []
    for e in ev[-n:]:
        q = e.get("payload") or {}
        last.append({"at": e.get("timestamp"), "tier": q.get("tier"), "outcome": q.get("outcome"),
                     "seconds": q.get("seconds"), "task": q.get("task_id"), "call_site": q.get("call_site"),
                     "reason": q.get("reason")})
    out["last_gate_runs"] = last
    secs = [float(r["seconds"]) for r in last if r["seconds"] is not None]
    if secs:
        out["last_gate_seconds"] = {"n": len(secs), "median": statistics.median(secs), "min": min(secs),
                                    "max": max(secs),
                                    "by_tier": {t: statistics.median([float(r["seconds"]) for r in last
                                                                      if r["tier"] == t and r["seconds"] is not None])
                                                for t in {r["tier"] for r in last if r["seconds"] is not None}}}
except Exception as exc:  # reported, not swallowed: the repository's store may not be readable
    out["gate_runs_error"] = f"{type(exc).__name__}: {exc}"
out["junits"] = out["junits"][-5:]
print(json.dumps(out, indent=1, default=str))
