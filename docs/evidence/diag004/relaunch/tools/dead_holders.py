"""DIAG-004 relaunch (2026-12-09), read-only. How often a supervisor has died under its task, per repository: the
finishes a dead holder leaves (`holder_gone`, `released_unfinished`), `supervisor_lost` records, and hand blocks whose
reason says the supervisor was lost. Beside each repository: whether its pass is serial with no lane (the form that
reaps no dead claim). Writes stdout only."""
import json
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path("/Users/brock/GitHub")
REPOS = ["seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory"]
print("repository | serial, no lane | dead-holder finishes (by outcome) | supervisor_lost | hand blocks naming a lost "
      "supervisor | first .. last")
total = Counter()
for repo in REPOS:
    store = next((c for c in (ROOT / repo / ".git" / "seldon" / "events.jsonl", ROOT / repo / "seldon_events.jsonl")
                  if c.exists()), None)
    try:
        d = (yaml.safe_load((ROOT / repo / "seldon.yaml").read_text()) or {}).get("dispatch") or {}
    except OSError:
        d = {}
    serial = (d.get("max_parallel") or 1) == 1 and not d.get("coordination_lane")
    if store is None:
        print(f"  {repo} | {serial} | no store")
        continue
    fin, lost, hand, times = Counter(), 0, 0, []
    with open(store, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if not ("holder_gone" in line or "released_unfinished" in line or "supervisor_lost" in line
                    or "supervisor lost" in line):
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            p = e.get("payload") or {}
            t = e.get("event_type")
            if t == "dispatch_finished" and p.get("outcome") in ("holder_gone", "released_unfinished"):
                fin[p["outcome"]] += 1
                times.append(e.get("timestamp", "")[:10])
            elif t == "supervisor_lost":
                lost += 1
                times.append(e.get("timestamp", "")[:10])
            elif t == "artifact_updated" and "supervisor lost" in str((p.get("properties") or p).get("block_reason")):
                hand += 1
                times.append(e.get("timestamp", "")[:10])
    total.update(fin)
    total["supervisor_lost"] += lost
    total["hand"] += hand
    span = f"{min(times)} .. {max(times)}" if times else "-"
    print(f"  {repo} | {serial} | {dict(fin)} | {lost} | {hand} | {span}")
print(f"all repositories: {dict(total)}")
