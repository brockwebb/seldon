"""DIAG-005, read-only. Every episode of the class `kind:stuck:dirty_tree:other`: a run of `dispatch_stuck` events
(criterion `dirty_tree`, first dirty path classed `other` by factory's lessons) in one repository naming one path set
within 15 minutes. For each: its tasks, the reconciler's reason, and for every dirty path (1) whether it is tracked and
ignored now, (2) the last commit on main that touched it BEFORE the episode began and (3) the first one AFTER, with
the subject, so the writer and the ender can be read.

Adapted from docs/evidence/diag004/tools/episodes.py (which read every path class since 2026-12-01).
Writes stdout only.
"""
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
sys.path.insert(0, str(FACTORY / "scripts"))
import lessons  # noqa: E402
import plan_page  # noqa: E402

import yaml  # noqa: E402

cfg = yaml.safe_load((FACTORY / "scripts/lessons.yaml").read_text())
ROOT = Path("/Users/brock/GitHub")
REPOS = ["seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory"]


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def git(repo, *a):
    r = subprocess.run(["git", "-C", str(ROOT / repo), *a], capture_output=True, text=True, timeout=120)
    return r.stdout


def z(iso):
    return ts(iso).astimezone(timezone.utc).isoformat()[:19] + "Z"


episodes = []
for repo in REPOS:
    store = plan_page.event_log_of(ROOT / repo, "seldon_events.jsonl")
    if not Path(store).exists():
        continue
    with open(store, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if '"dispatch_stuck"' not in line or "dirty_tree" not in line:
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            p = e.get("payload") or {}
            paths = p.get("dirty_paths") or []
            if p.get("criterion") != "dirty_tree" or lessons.path_class(paths[0] if paths else "", cfg) != "other":
                continue
            key = (repo, tuple(paths))
            at = ts(e["timestamp"])
            ep = next((x for x in episodes if x["key"] == key and at - x["last"] < timedelta(minutes=15)), None)
            if ep is None:
                ep = {"key": key, "repo": repo, "paths": list(paths), "first": at, "last": at, "lines": [],
                      "tasks": [], "passes": set(), "why": set(), "first_seen": set(), "threshold": set(),
                      "count": p.get("dirty_count")}
                episodes.append(ep)
            ep["last"] = at
            ep["lines"].append(n)
            code = (p.get("name") or "").split(" ")[0]
            if code not in ep["tasks"]:
                ep["tasks"].append(code)
            ep["passes"].add(p.get("passes"))
            ep["threshold"].add(p.get("threshold"))
            ep["first_seen"].add(p.get("first_seen", "")[:19])
            for u in p.get("unreconciled") or []:
                ep["why"].add(u.get("why", "") if isinstance(u, dict) else str(u))

episodes.sort(key=lambda x: x["first"])
print(f"episodes of the class: {len(episodes)}; events: {sum(len(e['lines']) for e in episodes)}; "
      f"distinct path sets: {len({tuple(e['paths']) for e in episodes})}")
for i, ep in enumerate(episodes, 1):
    began = min(ep["first_seen"]) if ep["first_seen"] else ep["first"].isoformat()[:19]
    print(f"\nP{i} {ep['repo']} | events {len(ep['lines'])} (store lines {ep['lines'][0]}-{ep['lines'][-1]}) | "
          f"notices {ep['first'].isoformat()[:19]}Z to {ep['last'].isoformat()[:19]}Z | first_seen {began}Z")
    print(f"   tasks ({len(ep['tasks'])}): {', '.join(ep['tasks'])}")
    print(f"   refused passes counted {sorted(x for x in ep['passes'] if x is not None)} | threshold "
          f"{sorted(x for x in ep['threshold'] if x is not None)} | dirty_count {ep['count']}")
    for w in sorted(ep["why"]):
        print(f"   reconciler: {w}")
    if not ep["why"]:
        print("   reconciler: no reason in the event (written before the reconciler kept one)")
    for path in ep["paths"][:6]:
        tracked = bool(git(ep["repo"], "ls-files", "--", path).strip())
        ign = subprocess.run(["git", "-C", str(ROOT / ep["repo"]), "check-ignore", "-v", path],
                             capture_output=True, text=True).stdout.strip()
        before = git(ep["repo"], "log", "main", "-1", f"--until={began}Z", "--format=%cI%x09%h%x09%an%x09%s", "--",
                     path).strip()
        after = git(ep["repo"], "log", "main", "--reverse", f"--since={began}Z", "--format=%cI%x09%h%x09%an%x09%s",
                    "--", path).splitlines()
        print(f"   path {path} | tracked now: {tracked} | ignored now: {ign or 'no'}")
        if before:
            w, h, an, s = before.split("\t", 3)
            print(f"      last commit before: {z(w)} {h} `{s[:100]}`")
        else:
            print("      last commit before: none (the path was not in main's history)")
        if after:
            w, h, an, s = after[0].split("\t", 3)
            wait = ts(w) - ts(began + "+00:00")
            print(f"      first commit after:  {z(w)} {h} `{s[:100]}` ({wait.total_seconds():.0f} s after first_seen)")
        else:
            print("      first commit after:  none")
