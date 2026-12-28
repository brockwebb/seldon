"""SEL-355: does the changed ancestry reading agree with the old one on the commits the record holds? Reads only.

    PYTHONPATH=. python docs/evidence/sel355_readings/replay.py

Asks whether main holds each commit R42's readings name: the base of every `regate_red` block and the commit of the
newest `MOST` passing gate runs. Before SEL-355 any non-zero exit was no; `_ancestry` answers from main's history when
git errs. `gone` counts the commits git no longer has: under a rule that only raised, each would stop its task's
judgement on every pass."""
import collections
import time
from pathlib import Path

from seldon.commands.dispatch_worktree import _ancestry
from seldon.core import gate_plan as GP
from seldon.core import worktree as WT
from seldon.core.events import read_events

MOST = 300      # two minutes of git calls with the machine at load 70; a few seconds idle
root = Path.cwd()
events, main = read_events(root), WT.rev(root, "main")
bases = {(e["payload"].get("merge") or {}).get("base") for e in events if e.get("event_type") == "dispatch_finished"
         and (e["payload"].get("merge") or {}).get("reason") == "regate_red"} - {None}
gated = [e["payload"].get("commit") for e in events
         if e.get("event_type") == GP.EVENT_GATE_RUN and e["payload"].get("outcome") == GP.OUTCOME_PASS]
gated = list(dict.fromkeys(c for c in reversed(gated) if c))[:MOST]
now, seconds = _ancestry(root), collections.Counter()
for name, commits in (("block bases", sorted(bases)), ("gated commits", gated)):
    exits, differ = collections.Counter(), []
    for c in commits:
        t0 = time.monotonic()
        code = WT.git(root, "merge-base", "--is-ancestor", c, main).returncode
        t1 = time.monotonic()
        answer = now(c, main)
        seconds["before"] += t1 - t0
        seconds["after"] += time.monotonic() - t1
        exits[code] += 1
        if answer != (code == 0):
            differ.append(c)
    print(f"{name}: {len(commits)}; git's exits {dict(exits)} (128 is gone or unread); answers that differ: {differ}")
print(f"seconds: before {seconds['before']:.1f}, after {seconds['after']:.1f}")
