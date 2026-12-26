#!/usr/bin/env python3
"""SEL-314 step 4: real passes and supervisors over a scratch project, for the first reading of the step times.

    python -m dotenv -f .env run -- env PYTHONPATH=. python docs/evidence/pass_step_times/scaffold_pass.py <out.jsonl>

Two lanes, the store outside the tree (as factory's), two tasks on separate files and a third that waits for the first, a
stub session, the real clock. No model call. Copies the project's lock journal to <out.jsonl>.
"""
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

LIMIT_S = 600


def main() -> None:
    from neo4j import GraphDatabase
    from seldon.commands.dispatch import dispatch_group
    from seldon.core import dispatch as D
    from seldon.core import qc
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
        create_database(driver, TEST_DATABASE)
        try:
            p = F.make_project(tmp, placement="common_dir",
                               dispatch_extra={"max_parallel": 2, "merge_lock_timeout_s": 600, "gate_timeout_s": 60})
            dc = load_domain_config(F.RESEARCH_YAML)
            for n, (stem, out) in enumerate((("a", "one"), ("b", "two"), ("c", "one")), 1):
                F.add_task(p, stem, f"**Exclusive:** no\n**Touches:** out/{out}/\n")
                F.register(p, driver, dc, stem, f"2026-12-25T00:00:0{n}Z")
            F.write_stub(p, {s: {"write": {f"out/{o}/{s}.txt": "x\n"}} for s, o in (("a", "one"), ("b", "two"),
                                                                                    ("c", "one"))})
            journal, t0 = p / ".seldon" / D.LOCK_JOURNAL_FILE, time.monotonic()

            def removed() -> int:
                rows = [json.loads(x) for x in journal.read_text().splitlines()] if journal.exists() else []
                return sum(r.get("step") == "removals" for r in rows)
            while removed() < 3:
                if time.monotonic() - t0 > LIMIT_S:
                    raise SystemExit(f"gave up after {LIMIT_S} s")
                res = F.run_cli(p, dispatch_group, ["once"])
                assert res.exit_code == 0, res.output
                time.sleep(1)
            shutil.copyfile(journal, sys.argv[1])
            print(f"load {os.getloadavg()[0]:.0f} on {os.cpu_count()} cores")
        finally:
            drop_database(driver, TEST_DATABASE)
            driver.close()


if __name__ == "__main__":
    main()
