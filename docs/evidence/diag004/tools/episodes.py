"""DIAG-004, read-only. The dirty-tree episodes since 2026-12-01 (a run of `dispatch_stuck` events, criterion
`dirty_tree`, in one repository naming one path set within 10 minutes), each with: its tasks, passes, the reconciler's
`why`, and the first commit on main that touched the dirty path after the episode began (its subject says who ended
it: factory scripts/age_watch.yaml `readings.ender`, machine_commit / hand_commit).

Writes stdout only.
"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
sys.path.insert(0, str(FACTORY / "scripts"))
import plan_page  # noqa: E402

ROOT = Path("/Users/brock/GitHub")
REPOS = ["seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory"]
SINCE = "2026-12-01"
MACHINE = [r"^record:", r"^reconcile:", r"^register:", r"^cc:", r"^for_operator:"]
HAND = [r"^desktop:"]


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def git(repo, *a):
    r = subprocess.run(["git", "-C", str(ROOT / repo), *a], capture_output=True, text=True, timeout=60)
    return r.stdout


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
            if p.get("criterion") != "dirty_tree" or e["timestamp"] < SINCE:
                continue
            key = (repo, tuple(p.get("dirty_paths") or []))
            at = ts(e["timestamp"])
            ep = next((x for x in episodes if x["key"] == key and at - x["last"] < timedelta(minutes=10)), None)
            if ep is None:
                ep = {"key": key, "repo": repo, "paths": list(key[1]), "first": at, "last": at, "lines": [],
                      "tasks": set(), "passes": set(), "why": set(), "first_seen": set(), "threshold": set()}
                episodes.append(ep)
            ep["last"] = at
            ep["lines"].append(n)
            ep["tasks"].add(p.get("task_id", "")[:8])
            ep["passes"].add(p.get("passes"))
            ep["threshold"].add(p.get("threshold"))
            ep["first_seen"].add(p.get("first_seen", "")[:19])
            for u in p.get("unreconciled") or []:
                ep["why"].add(json.dumps(u)[:260] if not isinstance(u, str) else u[:260])

episodes.sort(key=lambda x: x["first"])
for i, ep in enumerate(episodes, 1):
    began = min(ep["first_seen"]) if ep["first_seen"] else ep["first"].isoformat()
    print(f"\nE{i} {ep['repo']} | events {len(ep['lines'])} (store lines {ep['lines'][0]}-{ep['lines'][-1]}) | "
          f"tasks {len(ep['tasks'])} | notices {ep['first'].isoformat()[:19]}Z to {ep['last'].isoformat()[:19]}Z")
    print(f"   first_seen {sorted(ep['first_seen'])[:3]} | passes {sorted(x for x in ep['passes'] if x is not None)} "
          f"| threshold {sorted(x for x in ep['threshold'] if x is not None)}")
    print(f"   dirty paths: {ep['paths'][:4]}")
    for w in sorted(ep["why"])[:3]:
        print(f"   unreconciled: {w}")
    for path in ep["paths"][:2]:
        out = git(ep["repo"], "log", "main", "--reverse", f"--since={began}Z", "--format=%cI%x09%h%x09%s", "--",
                  path)
        rows = out.splitlines()
        if not rows:
            tracked = git(ep["repo"], "ls-files", "--", path).strip()
            ign = subprocess.run(["git", "-C", str(ROOT / ep["repo"]), "check-ignore", "-v", path],
                                 capture_output=True, text=True).stdout.strip()
            print(f"   {path}: no commit on main touched it since {began}Z; tracked now: {bool(tracked)}; "
                  f"ignored now: {ign or 'no'}")
            continue
        when, h, subj = rows[0].split("\t", 2)
        who = ("machine" if any(re.search(x, subj) for x in MACHINE)
               else "hand (a Desktop thread's governed commit)" if any(re.search(x, subj) for x in HAND)
               else "unknown by subject")
        wait = ts(when) - ts(began + "+00:00")
        print(f"   {path}: first commit after it began {ts(when).astimezone(ts('2026-01-01T00:00:00+00:00').tzinfo).isoformat()[:19]}Z "
              f"{h} `{subj[:110]}` -> {who}; {wait.total_seconds():.0f} s after first_seen")
