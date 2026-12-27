"""SEL-350: what one candidate, one waiting task and one copy of the event store cost, for one seldon tree.

    GIT_OPTIONAL_LOCKS=0 PYTHONPATH=<seldon tree> python -P docs/evidence/pass_slower_since_1223/time_parts.py \
        <repository> [--store-lines N ...]

Read-only: it runs the parallel pass's `survey` (which writes nothing) with a clock around `dispatch.evaluate`, and
counts and times the store reads. With --store-lines it also times the parse and the copy of the store's first N lines,
the store as it stood when it had N lines. One JSON line is printed.
"""
import argparse
import json
import os
import statistics
import time
from pathlib import Path

import yaml


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repository", type=Path)
    ap.add_argument("--store-lines", type=int, nargs="*", default=[])
    a = ap.parse_args()
    if os.environ.get("GIT_OPTIONAL_LOCKS") != "0":
        raise SystemExit("set GIT_OPTIONAL_LOCKS=0: git status must not refresh another repository's index")
    from dotenv import load_dotenv
    root = a.repository.resolve()
    load_dotenv(root / ".env")
    import seldon
    from seldon.commands import dispatch as S
    from seldon.commands import dispatch_worktree as W
    from seldon.config import get_neo4j_driver
    from seldon.core import dispatch as D
    from seldon.core import events as E
    from seldon.core import workspace_port as WP
    config = yaml.safe_load((root / "seldon.yaml").read_text(encoding="utf-8"))
    driver, database = get_neo4j_driver(config), config["neo4j"]["database"]
    each: dict = {True: [], False: []}
    real, real_queue, queue = D.evaluate, S.evaluate_queue, []

    def evaluate(*args, **kw):
        t = time.perf_counter()
        row = real(*args, **kw)
        each[bool(row.get("candidate"))].append(time.perf_counter() - t)
        return row

    def evaluate_queue(*args, **kw):
        t = time.perf_counter()
        got = real_queue(*args, **kw)
        queue.append(time.perf_counter() - t)
        return got
    D.evaluate, S.evaluate_queue = evaluate, evaluate_queue
    out = {"tree": Path(seldon.__file__).resolve().parent.parent.name[:8], "load": round(os.getloadavg()[0], 1)}
    try:
        with WP.pass_scope(), E.pass_scope() as stats:
            E.read_events(root)
            cfg = D.load_dispatch_config(root, config)
            before = dict(stats)
            W.survey(root, cfg, driver, database, D.read_lease(D.config_path(root, cfg["lease_file"])))
            out["store_reads_in_survey"] = {k: stats[k] - before[k] for k in stats}
            copies = []
            for _ in range(3):
                t = time.perf_counter()
                E.read_events(root)
                copies.append(time.perf_counter() - t)
            out["one_store_copy_s"] = round(statistics.median(copies), 2)
    finally:
        driver.close()
    out["evaluate_queue_s"] = round(queue[0], 2)
    for kind, name in ((True, "candidate"), (False, "other")):
        if each[kind]:
            out[name] = {"rows": len(each[kind]), "sum_s": round(sum(each[kind]), 2),
                         "median_s": round(statistics.median(each[kind]), 2)}
    if a.store_lines:
        path = E._events_path(root)
        lines = path.read_bytes().splitlines(keepends=True)
        out["store"] = []
        for n in a.store_lines:
            t = time.perf_counter()
            events = E._parse(b"".join(lines[:n]), path, set(), 0, 0)[0]
            parse = time.perf_counter() - t
            t = time.perf_counter()
            E._copy(events)
            out["store"].append({"lines": min(n, len(lines)), "parse_s": round(parse, 2),
                                 "copy_s": round(time.perf_counter() - t, 2)})
    print(json.dumps(out))


if __name__ == "__main__":
    main()
