"""Step 5, one episode: the stale MCP server that refused every call.

The four repositories hold no record of it in the window (seldon's `.seldon/mcp_stale.jsonl` was last written on
2026-10-20). The Desktop application keeps its own log of the seldon MCP server. This reads that one log for lines
that say stale or not current, and prints only a count by UTC day and the first 200 characters of the first and
last such line, so the episode can be dated if the log holds it. Read only.
"""
import collections
import re
from pathlib import Path

LOG = Path.home() / "Library/Logs/Claude/mcp-server-seldon-mcp.log"
days = collections.Counter()
first = last = None
n = 0
with open(LOG, errors="replace") as f:
    for line in f:
        if not re.search(r"stale|not current|refus", line, flags=re.I):
            continue
        m = re.match(r"(\d{4}-\d\d-\d\d)T", line)
        if not m or m.group(1) < "2026-12-01":
            continue
        if not re.search(r"stale|not current", line, flags=re.I):
            continue
        n += 1
        days[m.group(1)] += 1
        s = re.sub(r"\s+", " ", line)[:200]
        first = first or s
        last = s
print(f"log: {LOG} ({LOG.stat().st_size} bytes)")
print(f"lines from 2026-12-01 on that say stale or not current: {n}; by day: {dict(sorted(days.items()))}")
print("first:", first)
print("last :", last)
