"""DIAG-004, read-only. Which registered repositories still track their event store in the working tree, beside each
one's `dispatch_stuck` dirty_tree events whose first dirty path is the event store (whole record)."""
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
sys.path.insert(0, str(FACTORY / "scripts"))
import plan_page  # noqa: E402

ROOT = Path("/Users/brock/GitHub")
REPOS = ["seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory"]
print("repo | store tracked in the tree now | store read at | event-store dirty_tree notices (whole record) | last one")
for repo in REPOS:
    tracked = subprocess.run(["git", "-C", str(ROOT / repo), "ls-files", "--", "seldon_events.jsonl"],
                             capture_output=True, text=True).stdout.strip()
    store = Path(plan_page.event_log_of(ROOT / repo, "seldon_events.jsonl"))
    n, last = 0, "-"
    if store.exists():
        with open(store, encoding="utf-8") as fh:
            for line in fh:
                if '"dispatch_stuck"' not in line or "dirty_tree" not in line:
                    continue
                try:
                    e = json.loads(line)
                except json.JSONDecodeError:
                    continue
                p = e.get("payload") or {}
                paths = p.get("dirty_paths") or []
                if p.get("criterion") == "dirty_tree" and paths and paths[0].endswith("seldon_events.jsonl"):
                    n += 1
                    last = e["timestamp"][:19] + "Z"
    rel = str(store).replace(str(ROOT) + "/", "")
    print(f"{repo} | {'yes' if tracked else 'no'} | {rel} | {n} | {last}")
