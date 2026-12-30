"""SEL-370, the number to watch: `Recall used:` records naming another repository's record, per project.

    PYTHONPATH=. python docs/evidence/recall_repositories/watch.py <from> [<to>]      (ISO dates; `to` excluded)
"""
import sys
from pathlib import Path

import yaml

from seldon.core import recall as R
from seldon.core import recall_audit as RA
from seldon.core.events import read_events

lo, hi = sys.argv[1], (sys.argv[2:] or ["9999"])[0]
print("| Project | `Recall used:` records | name any hit | name another repository's |\n|---|---|---|---|")
for name, root in RA.registered_repositories(Path.cwd(), yaml.safe_load(Path("seldon.yaml").read_text())).items():
    own = next(iter(R.repositories(root, yaml.safe_load((root / "seldon.yaml").read_text()) or {})))
    rows = [e["payload"].get("used") or [] for e in read_events(root)
            if e["event_type"] == "recall_used" and lo <= e["timestamp"] < hi]
    if rows:
        print(f"| {name} | {len(rows)} | {sum(bool(u) for u in rows)} | "
              f"{sum(any(not i.startswith(own + ':') for i in u) for u in rows)} |")
