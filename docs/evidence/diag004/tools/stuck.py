"""DIAG-004, read-only. Every `dispatch_stuck` event with criterion `dirty_tree` in every registered repository's
event store since 2026-09-01: when, which task, which paths, and the path class factory's lessons give it.

Writes nothing but stdout (redirect to keep). Run from anywhere:
    /opt/anaconda3/bin/python stuck.py [--sample]
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
sys.path.insert(0, str(FACTORY / "scripts"))
import lessons  # noqa: E402  (factory's own classifier, imported read-only)
import plan_page  # noqa: E402

import yaml  # noqa: E402

cfg = yaml.safe_load((FACTORY / "scripts/lessons.yaml").read_text())
ROOT = Path("/Users/brock/GitHub")
REPOS = ["seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory"]

rows = []
sample_printed = False
for repo in REPOS:
    try:
        store = plan_page.event_log_of(ROOT / repo, "seldon_events.jsonl")
    except Exception as exc:  # said, not swallowed: the repo is listed as unread
        print(f"UNREAD {repo}: {type(exc).__name__}: {exc}")
        continue
    if not Path(store).exists():
        print(f"UNREAD {repo}: no store at {store}")
        continue
    bad = 0
    with open(store, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if '"dispatch_stuck"' not in line or "dirty_tree" not in line:
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                bad += 1
                continue
            p = e.get("payload") or {}
            if e.get("event_type") != "dispatch_stuck" or p.get("criterion") != "dirty_tree":
                continue
            if "--sample" in sys.argv and not sample_printed:
                print("SAMPLE", repo, n, json.dumps(e)[:1500])
                sample_printed = True
            paths = p.get("dirty_paths") or p.get("paths") or []
            if not paths:
                ev = p.get("evidence") or p.get("detail") or ""
                if isinstance(ev, dict):
                    paths = ev.get("dirty_paths") or []
            rows.append({"repo": repo, "line": n, "at": e.get("timestamp", ""), "task": p.get("task_id", "")[:8],
                         "name": (p.get("task_name") or p.get("source_file") or "")[:60],
                         "paths": paths, "keys": sorted(p.keys())})
    if bad:
        print(f"note {repo}: {bad} matching line(s) did not parse")

print(f"total dispatch_stuck dirty_tree events since the stores began: {len(rows)}")
if rows:
    print("payload keys seen:", Counter(k for r in rows for k in r["keys"]).most_common())


def pclass(r):
    paths = r["paths"]
    return lessons.path_class(paths[0] if paths else "", cfg)


by = defaultdict(Counter)
for r in rows:
    by[(r["repo"], r["at"][:10])][pclass(r)] += 1
print("\nrepo | day | events by path class")
for (repo, day), c in sorted(by.items(), key=lambda kv: (kv[0][1], kv[0][0])):
    if day >= "2026-11-25":
        print(f"{repo} | {day} | " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))

print("\nby path class, whole record and since 2026-11-25:")
allc, recent = Counter(), Counter()
for r in rows:
    allc[pclass(r)] += 1
    if r["at"] >= "2026-11-25":
        recent[pclass(r)] += 1
for k in sorted(allc):
    print(f"  {k}: {allc[k]} ({recent[k]} since 2026-11-25)")

if "--rows" in sys.argv:
    print("\nrows since 2026-11-30 (repo | store line | at | task | class | paths):")
    for r in rows:
        if r["at"] >= "2026-11-30":
            print(f"{r['repo']} | {r['line']} | {r['at'][:19]} | {r['task']} | {pclass(r)} | {', '.join(r['paths'][:4])}")
