"""SEL-307: the kept finishes on record whose session registered tasks, with what each such task declares. Reads only.

For every `worktree_kept` of the registered repositories, the ResearchTasks the kept session created (the lines carrying
its launch's `child_session_id`), when each file first reached main, and whether the file's `After:` names the parent.
"""
import json
import subprocess
from datetime import datetime
from pathlib import Path

from seldon.config import load_project_config
from seldon.core import dispatch as D
from seldon.core.events import read_events

HOME = Path.home() / "GitHub"
REPOS = ("seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "red-green-button", "factory")


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def main():
    total = 0
    for name in REPOS:
        repo = HOME / name
        load_project_config(repo)
        events = read_events(repo)
        launched, created, ended, finished = {}, {}, {}, {}
        for e in events:
            p = e.get("payload") or {}
            if e.get("event_type") == "dispatch_launched":
                launched.setdefault(p.get("task_id"), []).append((e["timestamp"], p.get("child_session_id")))
            elif e.get("event_type") == "artifact_created" and p.get("artifact_type") == "ResearchTask":
                created.setdefault(e.get("session_id"), []).append((e["timestamp"], p))
            elif e.get("event_type") == "artifact_state_changed":
                ended[p.get("artifact_id")] = p.get("to_state")
        for e in events:
            if e.get("event_type") != "worktree_kept":
                continue
            p, at = e["payload"], e["timestamp"]
            sids = [s for t, s in launched.get(p.get("task_id"), []) if t <= at]
            for made, c in created.get(sids[-1] if sids else None, []):
                props = c.get("properties") or {}
                f = props.get("source_file")
                if not f or ts(made) > ts(at):
                    continue
                first = subprocess.run(["git", "log", "--first-parent", "--diff-filter=A", "--format=%cI", "main", "--", f],
                                       cwd=repo, capture_output=True, text=True).stdout.split()
                landed = ts(first[-1]) if first else None
                path = repo / f
                text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
                total += 1
                print(json.dumps({
                    "repo": name, "kept_at": at, "outcome": p.get("outcome"), "parent": p["task_id"][:8],
                    "task": c["artifact_id"][:8], "kind": props.get("task_kind"), "file": Path(f).name[:70],
                    "hours_without_file": None if landed is None else round((landed - ts(at)).total_seconds() / 3600, 1),
                    "after": (D._header_value(text, D.HEADER_AFTER) or "")[:80], "state_now": ended.get(c["artifact_id"])}))
    print(f"# {total} registrations by kept sessions")


main()
