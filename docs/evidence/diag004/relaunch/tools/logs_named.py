"""DIAG-004 relaunch, read-only. Which pass-log files each registered repository has (their names differ), and for
squiddy a sample: the first and last pass that printed a dirty_tree refusal on 2026-12-09. Writes stdout only."""
import re
import sys
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
REPOS = ["seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory"]
for repo in REPOS:
    top = sorted(p.name for p in (ROOT / repo / "logs").glob("*dispatch*.log"))
    rot = sorted(p.name for p in (ROOT / repo / "logs" / "dispatch").glob("*_dispatch.*.log"))
    print(f"{repo}: logs/ {top}; logs/dispatch rotations {len(rot)} {rot[:2]}{' ...' if len(rot) > 2 else ''}")

if "--sample" in sys.argv:
    log = ROOT / "squiddy" / "logs" / "squiddy_dispatch.log"
    lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
    idx = [i for i, l in enumerate(lines) if re.match(r"^\s+[0-9a-f?]{1,8} dirty_tree: ", l)]
    print(f"\nsquiddy_dispatch.log: {len(lines)} lines, {len(idx)} dirty_tree refusal lines")
    if idx:
        for at in (idx[0], idx[-1]):
            start = at
            while start > 0 and not lines[start].startswith("==="):
                start -= 1
            end = at
            while end + 1 < len(lines) and not lines[end + 1].startswith("==="):
                end += 1
            print(f"\n--- lines {start + 1} to {end + 1}")
            for l in lines[start:end + 1]:
                print(l[:260])
