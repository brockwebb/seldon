"""Step 0: what the record holds in the window, per repository, and which task-file headers exist.

Counts tasks filed, launches and finishes by outcome, gate runs by tier, refusals, holds and stuck notices by reason,
and the header lines task files in the window carry (to decide what "names a failure class, a Lands header or a
filing it answers" can be read from).
"""
import collections
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import lib  # noqa: E402

for name in lib.REPOS:
    r = lib.Repo(name)
    print(f"== {name}: store {lib.store_path(name)}; events {len(r.events)}; unparsed lines {r.unparsed}")
    filed = [t for t in r.tasks.values() if lib.in_window(t["created"])]
    print(f"tasks filed in window: {len(filed)}; by kind: {dict(collections.Counter(t['kind'] for t in filed))}")
    print(f"  by actor: {dict(collections.Counter(t['actor'] for t in filed))}")
    la = [e for e in r.launches if lib.in_window(e["timestamp"])]
    fi = [e for e in r.finishes if lib.in_window(e["timestamp"])]
    print(f"launches: {len(la)}; finishes: {len(fi)}")
    print(f"  outcomes: {dict(collections.Counter(e['payload'].get('outcome') for e in fi))}")
    reasons = collections.Counter()
    for e in fi:
        m = e["payload"].get("merge") or {}
        if e["payload"].get("outcome") not in ("merged",):
            reasons[(e["payload"].get("outcome"), m.get("reason") or e["payload"].get("reason"))] += 1
    print(f"  not-merged reasons: {dict(reasons)}")
    for typ, key in (("gate_run", "tier"), ("gate_recorded", "tier"), ("dispatch_refused", "reason"),
                     ("dispatch_stuck", "criterion"), ("session_stop", "reason"), ("worktree_kept", "reason"),
                     ("dispatch_regated", "outcome")):
        ev = [e for e in r.by_type.get(typ, []) if lib.in_window(e["timestamp"])]
        if ev:
            c = collections.Counter(str(e["payload"].get(key)) for e in ev)
            print(f"{typ} ({len(ev)}): {dict(c.most_common(12))}")
    held = [e for e in r.by_type.get("dispatch_held", []) if lib.in_window(e["timestamp"])]
    print(f"dispatch_held: {len(held)} on {len({e['payload'].get('task_id') for e in held})} tasks")
    heads = collections.Counter()
    nfile = 0
    for t in filed:
        text = r.task_text(t)
        if text is None:
            continue
        nfile += 1
        for h in set(re.findall(r"^\*\*([A-Za-z][A-Za-z ]{1,28}):\*\*", text, flags=re.M)):
            heads[h] += 1
    print(f"task files read: {nfile} of {len(filed)}; headers: {dict(heads.most_common(40))}")
    print()
