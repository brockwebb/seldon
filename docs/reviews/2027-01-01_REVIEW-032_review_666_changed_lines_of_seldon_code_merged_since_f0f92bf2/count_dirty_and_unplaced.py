#!/usr/bin/env python3
"""SEL-396: how often the two gate readings it narrows were met in the record.

    PYTHONPATH=$(pwd -P) python \
        docs/reviews/2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2/count_dirty_and_unplaced.py <repos root>

Read only and zero tokens. Per event store it prints:

- the gates of changes, those on a dirty tree, and each dirty one that ran and passed a file its own branch was still red
  on (what Amendment 72.1 took as an answer and 72.2 does not), with the files of it the branch's next clean pass
  did not run;
- the red scheduled runs, and those whose commit is missing or is not on main (F-03).

It asks this branch's own `gate_plan.own_reds`, so a red left open by an earlier dirty pass is counted again."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from seldon.core import gate_plan as GP
from seldon.core.events import read_events

REPOS = ("seldon", "factory", "squiddy", "arnold", "critical-thinking-ai")
NOT_A_CHANGE = (GP.CALL_SITE_SCHEDULED, GP.CALL_SITE_RED_ALONE)


def on_main(root: Path, commit: str) -> bool:
    return subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", commit, "main"],
                          capture_output=True).returncode == 0


def ran(q: dict, files: set) -> set:
    return set(files) if q.get("tier") == GP.TIER_FULL else files & set(q.get("tests") or [])


def count(root: Path) -> None:
    gates = [e for e in read_events(root) if e.get("event_type") == GP.EVENT_GATE_RUN]
    changes = [(i, e) for i, e in enumerate(gates) if e["payload"].get("call_site") not in NOT_A_CHANGE]
    dirty = [(i, e) for i, e in changes if e["payload"].get("dirty")]
    rows = []
    for i, e in dirty:
        q = e["payload"]
        own = set(GP.own_reds(gates[:i], q.get("branch"), root))
        passed = q["outcome"] == GP.OUTCOME_PASS
        answered = ran(q, own) if passed else own & GP.files_passed(e, root)
        if not answered:
            continue
        clean = next((x["payload"] for j, x in changes if j > i and x["payload"].get("branch") == q.get("branch")
                      and x["payload"]["outcome"] == GP.OUTCOME_PASS and not x["payload"].get("dirty")), None)
        left = "no clean pass since" if clean is None else sorted(answered - ran(clean, answered)) or "none"
        rows.append(f"  {e['timestamp'][:19]} {q['call_site']} {e['event_id'][:8]} {q['outcome']}: answered "
                    f"{sorted(answered)}; not run by the next clean pass: {left}")
    red = [e for e in gates if GP._scheduled(e) and e["payload"]["outcome"] != GP.OUTCOME_PASS]
    lost = [e["event_id"][:8] for e in red if not e["payload"].get("commit") or not on_main(root, e["payload"]["commit"])]
    print(f"{root.name}: {len(changes)} gates of changes, {len(dirty)} dirty, {len(rows)} of them answered an own red; "
          f"{len(red)} red scheduled runs, {len(lost)} that cannot be placed on main {lost or ''}".rstrip())
    print("\n".join(rows) + ("\n" if rows else ""), end="")


if __name__ == "__main__":
    for name in REPOS:
        count(Path(sys.argv[1]) / name)
