"""SEL-358: what one waiting task's review, one candidate and one whole evaluation cost, for one seldon tree.

    GIT_OPTIONAL_LOCKS=0 PYTHONPATH=<seldon tree> python -P docs/evidence/dated_wait_cost/time_review.py \
        <repository> [--rows FILE] [--profile]

It runs the parallel pass's `survey` (which writes nothing) and then the pass's own `_premise_review` for each task
that waits, with every function that writes, commits, pushes or files replaced by one that only counts its call. The
review file goes to a scratch folder. It takes no lock and launches nothing. One JSON line is printed: seconds (wall
and CPU), how often YAML was parsed, and how often the whole event store was copied. --rows writes the evaluated rows,
so two trees' rows can be compared.
"""
import argparse
import cProfile
import json
import os
import pstats
import statistics
import sys
import tempfile
import time
from pathlib import Path

import yaml


def cpu() -> float:
    return sum(os.times()[:4])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repository", type=Path)
    ap.add_argument("--rows", type=Path)
    ap.add_argument("--profile", action="store_true")
    a = ap.parse_args()
    if os.environ.get("GIT_OPTIONAL_LOCKS") != "0":
        raise SystemExit("set GIT_OPTIONAL_LOCKS=0: git status must not refresh another repository's index")
    from dotenv import load_dotenv
    root = a.repository.resolve()
    load_dotenv(root / ".env")
    import seldon
    from seldon.commands import dispatch as S
    from seldon.commands import dispatch_stations as ST
    from seldon.commands import dispatch_worktree as W
    from seldon.config import get_neo4j_driver
    from seldon.core import dispatch as D
    from seldon.core import events as E
    from seldon.core import workspace_port as WP
    config = yaml.safe_load((root / "seldon.yaml").read_text(encoding="utf-8"))
    driver, database = get_neo4j_driver(config), config["neo4j"]["database"]
    count = {"yaml": 0, "copies": 0, "writes": 0}

    def counting(module, name, key):
        real = getattr(module, name)

        def call(*args, **kw):
            count[key] += 1
            return real(*args, **kw)
        setattr(module, name, call)
    counting(yaml, "safe_load", "yaml")
    counting(E, "_copy", "copies")

    def no_write(*args, **kw):
        count["writes"] += 1
    for name in ("_emit", "_record_and_push", "_environment_cleared", "_environment_wait", "_file_premise_issue"):
        assert hasattr(S, name), name
        setattr(S, name, no_write)
    scratch = Path(tempfile.mkdtemp(prefix="sel358-"))
    ST._lease_dir = lambda *_: scratch
    sibling = ST._sibling_lease

    def not_held(repo):
        sibling(repo)                     # its cost is part of a review; a lease held at this moment is not
    ST._sibling_lease = not_held

    each, queue, real, real_queue = [], {}, D.evaluate, S.evaluate_queue

    def evaluate(*args, **kw):
        t = time.perf_counter()
        row = real(*args, **kw)
        if row.get("candidate"):
            each.append(time.perf_counter() - t)
        return row

    def evaluate_queue(*args, **kw):
        t, c, before = time.perf_counter(), cpu(), dict(count)
        got = real_queue(*args, **kw)
        queue.update(wall_s=time.perf_counter() - t, cpu_s=cpu() - c, yaml_parses=count["yaml"] - before["yaml"],
                     store_copies=count["copies"] - before["copies"])
        return got
    D.evaluate, S.evaluate_queue = evaluate, evaluate_queue
    out = {"tree": Path(seldon.__file__).resolve().parent.parent.name[:8], "repository": root.name,
           "load": round(os.getloadavg()[0], 1)}
    prof = cProfile.Profile() if a.profile else None
    try:
        with WP.pass_scope(), E.pass_scope():
            events = E.read_events(root)
            cfg = D.load_dispatch_config(root, config)
            if prof:
                prof.enable()
            rows = W.survey(root, cfg, driver, database, D.read_lease(D.config_path(root, cfg["lease_file"])))["rows"]
            waits = S.premise_waits(events)
            waiting = [r for r in rows if r.get("candidate") and r["task_id"] in waits]
            before, wall, used = dict(count), [], cpu()
            for r in waiting:
                t = time.perf_counter()
                S._premise_review(root, config, driver, database, None, "sel358", cfg, r, False)
                wall.append(time.perf_counter() - t)
            used = cpu() - used
            if prof:
                prof.disable()
    finally:
        driver.close()
    out["evaluation"] = {k: round(v, 2) for k, v in queue.items()}
    out["candidate"] = {"rows": len(each), "median_s": round(statistics.median(each), 3) if each else None}
    n = len(waiting)
    out["review"] = {"waiting": n, "each_s": [round(w, 2) for w in wall],
                     "median_s": round(statistics.median(wall), 3) if n else None,
                     "cpu_each_s": round(used / n, 3) if n else None,
                     "yaml_parses": count["yaml"] - before["yaml"], "store_copies": count["copies"] - before["copies"],
                     "writes_stubbed": count["writes"]}
    print(json.dumps(out))
    if a.rows:
        a.rows.write_text(json.dumps(rows, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    if prof:
        pstats.Stats(prof, stream=sys.stdout).sort_stats("cumulative").print_stats(70)


if __name__ == "__main__":
    main()
