#!/usr/bin/env python3
"""SEL-296: two tasks through the real wrapper and the machine's real launchd, on a scratch project with a stub session.

    python -m dotenv -f .env run -- env PYTHONPATH=. python docs/evidence/next_pass_at_a_finish/trial.py

The job is thrown away at the end, and so are the project and the test database. The first pass is started by hand; the
interval is 300 s, so a second launch inside it was not the tick's. No model call.
"""
import json
import os
import plistlib
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LABEL = "local.sel296-trial"
TARGET = f"gui/{os.getuid()}/{LABEL}"
LIMIT_S = 280


def main() -> None:
    import yaml
    from neo4j import GraphDatabase
    from seldon.core.events import read_events
    from seldon.domain.loader import load_domain_config
    from tests import dispatch_scaffold as F
    from tests.testdb import TEST_DATABASE, create_database, drop_database
    driver = GraphDatabase.driver(os.environ.get("NEO4J_URI", "bolt://localhost:7687"),
                                  auth=(os.environ.get("NEO4J_USERNAME") or os.environ.get("NEO4J_USER") or "neo4j",
                                        os.environ.get("NEO4J_PASSWORD") or os.environ["NEO4J_PASS"]))
    with tempfile.TemporaryDirectory() as tmp:
        create_database(driver, TEST_DATABASE)
        try:
            p = F.make_project(Path(tmp).resolve(), dispatch_extra={"launchd_label": LABEL})
            cfg = yaml.safe_load((p / "seldon.yaml").read_text())
            cfg["jobs"] = {"dispatch": {"log_max_line_chars": 2000, "log_max_run_bytes": 10_000_000,
                                        "log_retention_days": 30}}
            (p / "seldon.yaml").write_text(yaml.safe_dump(cfg))
            F.git(p, "commit", "-qam", "log caps")
            dc = load_domain_config(F.RESEARCH_YAML)
            for n, stem in enumerate(("first", "second"), 1):
                F.add_task(p, stem)
                F.register(p, driver, dc, stem, f"2026-12-24T00:00:0{n}Z")
            seldon = Path(tmp) / "seldon"
            seldon.write_text(f"#!/bin/bash\nexport PYTHONPATH={ROOT} SELDON_MODELS_HOME={os.environ['SELDON_MODELS_HOME']}\n"
                              f"exec {sys.executable} -P -m seldon \"$@\"\n")
            seldon.chmod(0o755)
            plist = Path(tmp) / "job.plist"
            plist.write_bytes(plistlib.dumps({
                "Label": LABEL, "StartInterval": 300, "RunAtLoad": False, "AbandonProcessGroup": True,
                "WorkingDirectory": str(p), "EnvironmentVariables": {"SELDON_DISPATCH_BIN": str(seldon)},
                "ProgramArguments": ["/bin/bash", str(ROOT / "scripts/jobs/seldon_dispatch.sh"), str(p), str(plist)]}))
            subprocess.run(["launchctl", "bootstrap", f"gui/{os.getuid()}", str(plist)], check=True)
            try:
                subprocess.run(["launchctl", "kickstart", TARGET], check=True)
                t0 = time.monotonic()

                def of(kind):
                    return [e for e in read_events(p) if e["event_type"] == kind]
                while len(of("dispatch_finished")) < 2 and time.monotonic() - t0 < LIMIT_S:
                    time.sleep(1)
                log = p / "logs" / "seldon_dispatch.log"
                while log.is_file() and "nothing eligible" not in log.read_text() and time.monotonic() - t0 < LIMIT_S:
                    time.sleep(1)
                time.sleep(15)      # an idle pass that asked for another would show here
            finally:
                subprocess.run(["launchctl", "bootout", TARGET])
            print(log.read_text())
            print((p / "logs/dispatch/next_pass.log").read_text())
            at = [(e["event_type"], e["payload"]["source_file"], e["timestamp"])
                  for e in read_events(p) if e["event_type"] in ("dispatch_launched", "dispatch_finished")]
            for row in at:
                print(json.dumps(row))
            t = [datetime.fromisoformat(x[2].replace("Z", "+00:00")) for x in at]
            print(f"finish to the next launch: {(t[2] - t[1]).total_seconds():.1f} s at load {os.getloadavg()[0]:.0f}")
        finally:
            drop_database(driver, TEST_DATABASE)
            driver.close()


if __name__ == "__main__":
    main()
