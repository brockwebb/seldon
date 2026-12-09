"""DIAG-004, read-only. Dirty-tree refusal lines in dispatchers' pass logs (current log and rotations): per repository,
each run of passes that printed `<id> dirty_tree: ...`, its first and last pass time, passes, and the dirty paths.

A pass header is read as the nearest earlier line carrying an ISO timestamp. Writes stdout only.
"""
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
REPOS = sys.argv[1:] or ["seldon", "critical-thinking-ai", "factory"]
TS = re.compile(r"(20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d)")
REFUSAL = re.compile(r"^\s+[0-9a-f?]{1,8} dirty_tree: ")
DIRTY = re.compile(r"^\s+dirty: (.*)$")
SINCE = "2026-12-06T00:00:00"

for repo in REPOS:
    logs = sorted((ROOT / repo / "logs" / "dispatch").glob("seldon_dispatch.*.log")) + [ROOT / repo / "logs" / "seldon_dispatch.log"]
    passes = []  # (timestamp, n refusals, paths)
    for log in logs:
        if not log.exists():
            continue
        last_ts, cur = None, None
        with open(log, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                m = TS.search(line)
                if m and not REFUSAL.match(line) and not line.startswith("  "):
                    if cur and cur[1]:
                        passes.append(tuple(cur))
                    last_ts = m.group(1)
                    cur = [last_ts, 0, Counter(), log.name]
                if REFUSAL.match(line) and cur is not None:
                    cur[1] += 1
                d = DIRTY.match(line)
                if d and cur is not None:
                    cur[2][d.group(1).strip()[:120]] += 1
        if cur and cur[1]:
            passes.append(tuple(cur))
    passes = [p for p in passes if p[0] >= SINCE]
    print(f"\n{repo}: passes since {SINCE}Z that refused a task dirty_tree: {len(passes)} (logs read: {len(logs)})")
    for ts_, n, paths, name in passes[:60]:
        print(f"  {ts_}Z refused {n} | {dict(paths)} | {name}")
