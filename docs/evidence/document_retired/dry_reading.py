"""SEL-357: what `seldon governed sync` would retire in a real graph. Read-only.

    python docs/evidence/document_retired/dry_reading.py arnold [seldon squiddy ...]

Runs the sync's own dry run through sessions opened for reading, which the server refuses to write in, and
compares the graph before and after.
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(os.environ["SELDON_PRIMARY_CHECKOUT"]) / ".env")

from seldon.commands.governed import _domain_config
from seldon.config import get_neo4j_driver, load_project_config
from seldon.core import governed


class ReadOnly:
    """A driver whose every session is a reading one."""

    def __init__(self, driver):
        self.driver = driver

    def session(self, **kwargs):
        return self.driver.session(**{**kwargs, "default_access_mode": "READ"})


STATES = "MATCH (d:Document) RETURN d.state AS s, d.governed_id IS NOT NULL AS governed, count(d) AS n ORDER BY s, governed"

for name in sys.argv[1:]:
    root = Path(os.environ["SELDON_PRIMARY_CHECKOUT"]).parent / name
    config = load_project_config(root)
    driver = ReadOnly(get_neo4j_driver(config))
    database = config["neo4j"]["database"]

    def states():
        with driver.session(database=database) as session:
            return [(r["s"], "governed" if r["governed"] else "made by hand", r["n"]) for r in session.run(STATES)]

    before = states()
    report = governed.sync(project_dir=root, config=config, driver=driver, database=database,
                           domain_config=_domain_config(config), dry_run=True)
    print(f"== {name} ({database}): {report.documents_seen} documents in the ledger")
    print(f"   graph: {before}; the same after the reading: {before == states()}")
    print(f"   would be retired: {len(report.documents_retired)}")
    for path in report.documents_retired:
        print(f"     {path}  file there: {(root / path).exists()}")
    print(f"   dropped, file still there, kept: {report.documents_kept}")
    print(f"   would be restored: {report.documents_restored}")
