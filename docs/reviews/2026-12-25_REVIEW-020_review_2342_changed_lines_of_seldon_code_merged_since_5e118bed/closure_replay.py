"""SEL-315: the landed merges, in every project's event store beside this repository, whose gate evidence does not stand
under the red main (AD-034-R39) in force when they landed. The number to watch after SEL-315: no new line.

    PYTHONPATH=. python <this file> [<folder of repositories>]      (default: the primary checkout's parent)

Reads only."""
import os
import sys
from pathlib import Path

from seldon.commands.dispatch_worktree import evidence_stands
from seldon.core import gate_plan as GP
from seldon.core.events import read_events

home = Path(sys.argv[1] if len(sys.argv) > 1 else Path(os.environ["SELDON_PRIMARY_CHECKOUT"]).parent)
total = 0
for conf in sorted(home.glob("*/seldon.yaml")):
    events, merges, hits = read_events(conf.parent), 0, []
    for i, e in enumerate(events):
        p = e.get("payload") or {}
        evidence = (p.get("merge") or {}).get("gate_evidence")
        if e.get("event_type") != "dispatch_finished" or p.get("outcome") != "merged" or not evidence:
            continue
        merges += 1
        red = GP.main_red(events[:i])
        if red is not None and not evidence_stands(evidence, red):
            hits.append(f"  landed {e['timestamp']} on a {evidence['source']} without red {red['event_id'][:8]} "
                        f"(recorded {red['timestamp']}): {p.get('source_file')}")
    total += merges
    if merges:
        print(f"{conf.parent.name}: {merges} merges with evidence, {len(hits)} on evidence that does not stand")
        print("\n".join(hits), end="\n" if hits else "")
print(f"total {total}")
