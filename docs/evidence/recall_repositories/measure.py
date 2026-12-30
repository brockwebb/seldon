"""SEL-370 step 1: which repositories each registered repository's search reads today, and what one search costs.

Reads only: no store, log or ledger is written. Run from a seldon checkout:
    PYTHONPATH=. python docs/evidence/recall_repositories/measure.py > docs/evidence/recall_repositories/measure.json
Seconds are given twice, wall and CPU (own plus children), because the machine runs other sessions; CPU is the one to
compare.
"""
import json
import os
import time
from pathlib import Path

import yaml

from seldon.core import recall as R
from seldon.core import recall_audit as RA


def clock():
    t = os.times()
    return time.monotonic(), t.user + t.system + t.children_user + t.children_system


def timed(fn):
    w, c = clock()
    out = fn()
    w2, c2 = clock()
    return out, round(w2 - w, 2), round(c2 - c, 2)


def main():
    here = Path.cwd()
    known = RA.registered_repositories(here, yaml.safe_load((here / "seldon.yaml").read_text()))
    base = R.settings(yaml.safe_load((here / "seldon.yaml").read_text()), here)
    read = {}
    for name, root in known.items():
        notes = []
        c, wall, cpu = timed(lambda: R.candidates({name: root}, base, notes))
        read[name] = {"candidates": len(c), "chars": sum(len(x.text) for x in c), "wall_s": wall, "cpu_s": cpu,
                      "notes": notes}
    search = {}
    for name, root in known.items():
        cfg = yaml.safe_load((root / "seldon.yaml").read_text()) or {}
        row = {"reads": None, "selection": None}
        if cfg.get("recall"):
            s = R.settings(cfg, root)
            row["reads"] = list(R.repositories(root, cfg))
            row["selection"] = (s.selection or {"mode": "lexical"})["mode"]
            tasks = sorted(p for p in (root / "cc_tasks").glob("2026-*.md")
                           if R.task_code(p.stem) and "_RESULT" not in p.name and "ADDENDUM" not in p.name)
            if tasks:
                p = tasks[-1]
                r, wall, cpu = timed(lambda: R.recall(root, cfg, p.read_text(), task_stem=p.stem, use_served=False))
                row.update(task=p.stem[:40], hits=len(r.hits), wall_s=wall, cpu_s=cpu)
        search[name] = row
    print(json.dumps({"load": os.getloadavg(), "read_alone": read, "one_search": search}, indent=1))


main()
