"""SEL-350: time the read-only work of a pass's three large steps, for one seldon tree, against a real repository.

    GIT_OPTIONAL_LOCKS=0 PYTHONPATH=<seldon tree> python -P docs/evidence/pass_slower_since_1223/time_reads.py \
        <repository> [--profile] [--gate]

It calls what `seldon dispatch status` calls (the parallel pass's `survey`, documented as writing nothing), the readings of station (a)
for the tasks whose premises wait (`environment_premise`, `review_premises`, without the review file that
`premise_review` writes) and, with --gate, the project's own premise command (`review_project_premises`).
It takes no lock, launches nothing and files nothing. One JSON line is printed. --profile adds where the time went.
"""
import argparse
import cProfile
import json
import os
import pstats
import sys
import time
from pathlib import Path

import yaml


def cpu() -> float:
    """CPU seconds of this process and the children it has waited for: far less moved by the machine's load."""
    return sum(os.times()[:4])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repository", type=Path)
    ap.add_argument("--profile", action="store_true")
    ap.add_argument("--gate", action="store_true")
    ap.add_argument("--tasks", type=int, default=3, help="how many waiting tasks to review")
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
    from seldon.core import lane as LN
    from seldon.core import stations as Q
    from seldon.core import workspace_port as WP
    from seldon.core.events import pass_scope, read_events
    config = yaml.safe_load((root / "seldon.yaml").read_text(encoding="utf-8"))
    driver, database = get_neo4j_driver(config), config["neo4j"]["database"]
    out = {"tree": Path(seldon.__file__).resolve().parent.parent.name[:8], "load": round(os.getloadavg()[0], 1)}
    spent = {}
    real = S.evaluate_queue

    def timed(*args, **kw):
        t, c = time.perf_counter(), cpu()
        try:
            return real(*args, **kw)
        finally:
            spent["evaluate_queue"], spent["evaluate_queue_cpu"] = time.perf_counter() - t, cpu() - c
    S.evaluate_queue = timed
    prof = cProfile.Profile() if a.profile else None
    try:
        with WP.pass_scope(), pass_scope():                      # the two memories a real pass opens
            t = time.perf_counter()
            read_events(root)
            spent["first_store_read"] = time.perf_counter() - t
            if prof:
                prof.enable()
            cfg = D.load_dispatch_config(root, config)
            lease = D.read_lease(D.config_path(root, cfg["lease_file"]))
            rows = W.survey(root, cfg, driver, database, lease)["rows"]
            scfg = Q.load_stations_config(cfg)
            waiting = [r for r in rows if r.get("candidate") and "at: launch" in
                       (root / r["source_file"]).read_text(encoding="utf-8", errors="surrogateescape")]
            out["open"], out["candidates"], out["waiting"] = len(rows), sum(bool(r.get("candidate")) for r in rows), len(waiting)
            env, own, c = [], [], cpu()
            for r in waiting[:a.tasks]:
                t = time.perf_counter()
                Q.environment_premise(root, config, scfg, ST._sibling_lease)
                env.append(time.perf_counter() - t)
                t = time.perf_counter()
                Q.review_premises(root, (root / r["source_file"]).read_text(encoding="utf-8", errors="surrogateescape"), scfg)
                own.append(time.perf_counter() - t)
            if env:
                spent["review_cpu_per_task"] = (cpu() - c) / len(env)
                spent["environment_premise_per_task"] = sum(env) / len(env)
                spent["own_premises_per_task"] = sum(own) / len(own)
            if prof:
                prof.disable()
            if a.gate:
                t = time.perf_counter()
                got = LN.review_project_premises(cfg.get(LN.PREMISES_KEY) or [], Q.run_check, root,
                                                 scfg["check_timeout_s"], **Q.interpreter_kw(scfg))
                spent["project_premise"], out["project_premise"] = time.perf_counter() - t, got["outcome"]
                t = time.perf_counter()
                spec, _ = S._limits_spec(root, cfg)
                spent["limits_spec"] = time.perf_counter() - t
    finally:
        driver.close()
    print(json.dumps({**out, **{k: round(v, 2) for k, v in spent.items()}}))
    if prof:
        pstats.Stats(prof, stream=sys.stdout).sort_stats("cumulative").print_stats(40)


if __name__ == "__main__":
    main()
