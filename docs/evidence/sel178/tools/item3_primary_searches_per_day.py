"""SEL-180 item 3: distinct prior-art search queries run from a primary checkout (not a worktree), per day.

A query is one (query text, arm group) run; the library arm writes one line per graph origin, so lines are
grouped by (project, query, ts to the minute). Read-only over the logs named on the command line.
Usage: python3 sel180_coord_queries.py <since YYYY-MM-DD> <log> [<log> ...]
"""
import collections
import json
import sys

since = sys.argv[1]
PRIMARY = {"factory", "seldon", "squiddy", "critical-thinking-ai", "hazbrief-mcp", "aacps-ai-policy",
           "ai-readiness-kg", "arnold", "icsp_notebook"}
by_day = collections.defaultdict(set)
all_by_day = collections.defaultdict(set)
queries = collections.defaultdict(set)
for log in sys.argv[2:]:
    for line in open(log):
        d = json.loads(line)
        if d.get("purpose") != "search" or d["ts"][:10] < since:
            continue
        key = (d["project"], d["query"], d["ts"][:16])
        all_by_day[d["ts"][:10]].add(key)
        if d["project"] in PRIMARY:
            by_day[d["ts"][:10]].add(key)
            queries[d["ts"][:10]].add((d["ts"][:16], d["project"], d["query"]))
for day in sorted(all_by_day):
    print(f"{day}  all-search-runs {len(all_by_day[day]):3d}  from-a-primary-checkout {len(by_day[day]):3d}")
print()
for day in sorted(queries):
    for ts, proj, q in sorted(queries[day]):
        print(f"  {ts}Z  {proj:10s}  {q}")
