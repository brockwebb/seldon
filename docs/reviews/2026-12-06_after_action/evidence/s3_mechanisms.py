"""Step 3: how often each mechanism for moving a task forward or holding one was used in the window.

Counts from the event stores: ordering links created (by relationship type and actor), tasks moved to `blocked` (by
actor), redrives (by who), session stops (by kind and reason, the andon among them), tasks whose file says
`**Exclusive:** yes`, `**After:**` or `**Lands:**`, launches whose `first` rule applied is not recorded (said so),
and the settings that fix the order (`max_parallel`, the coordination lane, `parallel`).
"""
import collections
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import lib  # noqa: E402

for n in lib.REPOS:
    r = lib.Repo(n)
    print(f"== {n}")
    links = collections.Counter()
    for e in r.by_type.get("link_created", []):
        if lib.in_window(e["timestamp"]):
            p = e["payload"]
            rel = p.get("relationship_type") or p.get("rel_type") or p.get("type")
            if rel and rel.lower() in ("precedes", "lands", "waits_on", "writes", "supersedes", "answers", "blocks"):
                links[(rel.lower(), e.get("actor"))] += 1
    print(f"ordering links created: {dict(sorted(links.items()))}")
    blocked = collections.Counter(e.get("actor") for e in r.by_type.get("artifact_state_changed", [])
                                  if lib.in_window(e["timestamp"]) and e["payload"].get("to_state") == "blocked")
    print(f"moves to blocked, by actor: {dict(blocked)}")
    red = collections.Counter((e["payload"].get("by"), bool(e["payload"].get("automatic"))) for e in r.by_type.get("dispatch_redrive", [])
                              if lib.in_window(e["timestamp"]))
    print(f"redrives (by, automatic): {dict(red)}")
    stops = collections.Counter((e["payload"].get("kind"), e["payload"].get("reason"), e["payload"].get("by"))
                                for e in r.by_type.get("session_stop", []) if lib.in_window(e["timestamp"]))
    print(f"session stops (kind, reason, by): {dict(stops)}")
    heads = collections.Counter()
    for tk in r.tasks.values():
        if not lib.in_window(tk["created"]):
            continue
        text = r.task_text(tk) or ""
        m = re.search(r"^\*\*Exclusive:\*\*\s*(\w+)", text, flags=re.M)
        heads["Exclusive: " + (m.group(1).lower() if m else "no header")] += 1
        for h in ("After", "Lands"):
            if re.search(rf"^\*\*{h}:\*\*", text, flags=re.M):
                heads[h] += 1
    print(f"task files filed in the window: {dict(heads)}")
    cfg = (r.root / "seldon.yaml").read_text()
    for key in ("max_parallel", "name_pattern", "slots", "parallel"):
        m = re.findall(rf"^\s+{key}:\s*(.+)$", cfg, flags=re.M)
        print(f"   seldon.yaml {key}: {m[:3]}")
    defer = collections.Counter()
    for e in r.launches:
        if lib.in_window(e["timestamp"]):
            c = (e["payload"].get("criteria") or {})
            defer["launch with predecessors satisfied (c2)"] += 1 if (c.get("c2") or {}).get("predecessors") else 0
    print(f"   launches that had a declared predecessor: {defer['launch with predecessors satisfied (c2)']} of "
          f"{sum(1 for e in r.launches if lib.in_window(e['timestamp']))}")
