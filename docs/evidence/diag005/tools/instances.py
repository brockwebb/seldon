"""DIAG-005, read-only. The class `kind:stuck:dirty_tree:other` as factory's register holds it, and every
`dispatch_stuck` event with criterion `dirty_tree` whose first dirty path factory's lessons class as `other`,
read from each registered repository's event store.

For each event: store line, time, task, the dirty paths, the checks that failed and the reconciler's reason.
Writes nothing but stdout. Run from anywhere:
    /opt/anaconda3/bin/python instances.py [--register] [--since YYYY-MM-DD]
"""
import json
import sys
from collections import Counter
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
sys.path.insert(0, str(FACTORY / "scripts"))
import lessons  # noqa: E402  (factory's own classifier, imported read-only)
import plan_page  # noqa: E402

import yaml  # noqa: E402

KEY = "kind:stuck:dirty_tree:other"
cfg = yaml.safe_load((FACTORY / "scripts/lessons.yaml").read_text())
ROOT = Path("/Users/brock/GitHub")
REPOS = ["seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory"]
since = sys.argv[sys.argv.index("--since") + 1] if "--since" in sys.argv else "2026-01-01"

if "--register" in sys.argv:
    reg = json.loads((FACTORY / "state/failure_classes.json").read_text())
    print("register top-level keys:", sorted(reg.keys()))
    classes = reg.get("classes") or []
    if isinstance(classes, dict):
        classes = list(classes.values())
    for c in classes:
        keys = c.get("keys") or [c.get("key")]
        if KEY not in keys:
            continue
        print("class keys:", keys)
        for k, v in c.items():
            if k in ("instance_list", "fix_list", "fixes", "instances_list"):
                continue
            print(f"  {k}: {json.dumps(v)[:600]}")
        for inst in c.get("instance_list") or []:
            print("  instance:", json.dumps(inst, sort_keys=True)[:400])
        for fx in c.get("fix_list") or c.get("fixes") or []:
            print("  fix:", json.dumps(fx, sort_keys=True)[:600])
    print()

rows = []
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
            paths = p.get("dirty_paths") or p.get("paths") or []
            cls = lessons.path_class(paths[0] if paths else "", cfg)
            rows.append((repo, n, e.get("timestamp", "")[:19], cls, p))
    if bad:
        print(f"note {repo}: {bad} matching line(s) did not parse")

print(f"dispatch_stuck dirty_tree events in all stores: {len(rows)}; by path class of the first dirty path:",
      dict(Counter(r[3] for r in rows)))
other = [r for r in rows if r[3] == "other" and r[2] >= since]
print(f"class `other` since {since}: {len(other)}")
print("payload keys:", Counter(k for r in other for k in r[4].keys()).most_common())
print()
for repo, n, at, cls, p in other:
    name = (p.get("source_file") or p.get("task_name") or "")
    name = name.split("/")[-1][:44]
    paths = p.get("dirty_paths") or p.get("paths") or []
    rest = {k: v for k, v in p.items() if k not in ("dirty_paths", "paths", "source_file", "task_name", "criterion",
                                                     "task_id", "remedy")}
    print(f"{repo} | line {n} | {at} | {(p.get('task_id') or '')[:8]} {name}")
    print(f"    paths ({len(paths)}): {paths[:8]}")
    print(f"    {json.dumps(rest, sort_keys=True)[:900]}")
