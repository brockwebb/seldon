#!/usr/bin/env python3
"""SEL-313 step 4: how long three finishes hold the dispatch lock when each tree takes SLOW_S to remove.

    python -m dotenv -f .env run -- env PYTHONPATH=. python docs/evidence/lock_back_before_removal/trial.py

A scratch project with two lanes, real passes and supervisors, a stub session, and a `git` first on PATH that sleeps
SLOW_S before `git worktree remove`. No model call. Run on the code before the change and on the code after it.
"""
import json
import os
import shutil
import statistics
import tempfile
import time
from datetime import datetime
from pathlib import Path

SLOW_S = 20
LIMIT_S = 1200


def at(stamp: str) -> datetime:
    return datetime.fromisoformat(stamp.replace("Z", "+00:00"))


def main() -> None:
    from neo4j import GraphDatabase
    from seldon.commands.dispatch import dispatch_group
    from seldon.core import dispatch as D
    from seldon.core import qc
    from seldon.core.events import read_events
    from seldon.domain.loader import load_domain_config
    from tests import dispatch_scaffold as F
    from tests.testdb import TEST_DATABASE, create_database, drop_database
    qc.parallel_opted_in = lambda project_dir, config: True
    driver = GraphDatabase.driver(os.environ.get("NEO4J_URI", "bolt://localhost:7687"),
                                  auth=(os.environ.get("NEO4J_USERNAME") or os.environ.get("NEO4J_USER") or "neo4j",
                                        os.environ.get("NEO4J_PASSWORD") or os.environ["NEO4J_PASS"]))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp).resolve()
        os.environ[D.SCRATCH_HOME_ENV] = str(tmp / "scratch_home")
        shim = tmp / "bin" / "git"
        shim.parent.mkdir()
        shim.write_text(f'#!/bin/sh\ncase "$1 $2" in "worktree remove") sleep {SLOW_S};; esac\n'
                        f'exec "{shutil.which("git")}" "$@"\n')
        shim.chmod(0o755)
        os.environ["PATH"] = f"{shim.parent}{os.pathsep}{os.environ['PATH']}"
        create_database(driver, TEST_DATABASE)
        try:
            p = F.make_project(tmp, placement="common_dir",
                               dispatch_extra={"max_parallel": 2, "merge_lock_timeout_s": 600, "gate_timeout_s": 60})
            dc = load_domain_config(F.RESEARCH_YAML)
            names = ("a", "b", "c")
            for n, stem in enumerate(names, 1):
                F.add_task(p, stem, f"**Exclusive:** no\n**Touches:** out/{stem}/\n")
                F.register(p, driver, dc, stem, f"2026-12-25T00:00:0{n}Z")
            F.write_stub(p, {s: {"write": {f"out/{s}/x.txt": "x\n"}} for s in names})

            def of(kind):
                return {e["payload"]["task_id"]: e for e in read_events(p) if e["event_type"] == kind}
            t0 = time.monotonic()
            while len(of(D.EVENT_SCRATCH_REMOVED)) < 3:
                if time.monotonic() - t0 > LIMIT_S:
                    raise SystemExit(f"gave up after {LIMIT_S} s")
                res = F.run_cli(p, dispatch_group, ["once"])
                assert res.exit_code == 0, res.output
                time.sleep(1)
            rows = [json.loads(line) for line in (p / ".seldon" / D.LOCK_JOURNAL_FILE).read_text().splitlines()]
            released = {r["pid"]: r for r in rows if r["lock"] == D.LOCK_MERGE and r["event"] == "released"}
            finished, trees = of(D.EVENT_FINISHED), of(D.EVENT_WORKTREE_REMOVED)
            held = []
            print(f"each tree takes {SLOW_S} s or more to remove; load {os.getloadavg()[0]:.0f}")
            for tid, fin in sorted(finished.items(), key=lambda kv: kv[1]["timestamp"]):
                # A finish's own release is the first one after its record.
                rel = min((r for r in released.values() if at(r["at"]) > at(fin["timestamp"])), key=lambda r: at(r["at"]))
                held.append(rel["held_s"])
                gap = (at(trees[tid]["timestamp"]) - at(rel["at"])).total_seconds()
                print(f"{fin['payload']['source_file']}: {fin['payload']['outcome']}, lock held {rel['held_s']:.1f} s, "
                      f"finish record to release {(at(rel['at']) - at(fin['timestamp'])).total_seconds():.1f} s, "
                      f"tree removed {abs(gap):.1f} s {'after' if gap > 0 else 'before'} the release")
            print(f"lock held: median {statistics.median(held):.1f} s, longest {max(held):.1f} s")
        finally:
            drop_database(driver, TEST_DATABASE)
            driver.close()


if __name__ == "__main__":
    main()
