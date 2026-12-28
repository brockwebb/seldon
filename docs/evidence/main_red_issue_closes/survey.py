"""SEL-345: every registered repository's `main_red` Issues beside what its own store says of their red. Reads only.

    PYTHONPATH=. python -m dotenv -f .env run -- python docs/evidence/main_red_issue_closes/survey.py ~/GitHub

For each `<root>/*/seldon.yaml` it reads the project's event store and its Neo4j database, and prints one row for each
`main_red` Issue: its state, and what ended its red (`gate_plan.ended_reds`), `LIVE`, or `not in this store`. It ends
with a count of the closures that have ended, by how. A repository that cannot be read is named, never skipped.
"""
from __future__ import annotations

import logging
import sys
from collections import Counter
from pathlib import Path

import yaml

from seldon.commands.dispatch_gate import ISSUE_MAIN_RED
from seldon.config import get_neo4j_driver, load_project_config
from seldon.core import gate_plan as GP
from seldon.core.events import read_events


def main(root: Path) -> None:
    logging.getLogger("neo4j").setLevel(logging.ERROR)   # a database with no Issue warns once per property named
    ways, seen = Counter(), set()
    print("| Repository | Issue | State | Red run | What its red is now |\n|---|---|---|---|---|")
    for path in sorted(root.glob("*/seldon.yaml")):
        repo = path.parent
        database = ((yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("neo4j") or {}).get("database")
        if database in seen:                              # another checkout of a project already read
            continue
        try:
            events = read_events(repo)
            driver = get_neo4j_driver(load_project_config(repo))
            with driver.session(database=database) as s:
                rows = s.run("MATCH (i:Issue {issue_type: $k}) RETURN i.artifact_id AS id, i.state AS state, "
                             "i.gate_run AS red ORDER BY i.created_at", k=ISSUE_MAIN_RED).data()
            driver.close()
        except Exception as exc:  # noqa: BLE001 -- named in the output, and the others are still read
            print(f"| {repo.name} | could not be read: {type(exc).__name__}: {str(exc)[:120]} | | | |")
            continue
        seen.add(database)
        ended, live = GP.ended_reds(events), GP._closures(events)[0]
        for _reds, by in GP._closures(events)[1]:
            ways[(repo.name, "scheduled run" if by["event_type"] == GP.EVENT_GATE_RUN else "landing")] += 1
        for r in rows:
            by = ended.get(r["red"])
            now = (f"ended {by['timestamp'][:16]}Z by "
                   + (f"scheduled run `{by['event_id'][:8]}`" if by["event_type"] == GP.EVENT_GATE_RUN else
                      f"the landing of task `{by['payload']['task_id'][:8]}`") if by else
                   "LIVE" if any(e["event_id"] == r["red"] for e in live) else "not in this store")
            print(f"| {repo.name} | `{r['id'][:8]}` | {r['state']} | `{str(r['red'])[:8]}` | {now} |")
    print("\nClosures that have ended, by how:")
    for (repo, how), n in sorted(ways.items()):
        print(f"- {repo}: {n} by a {how}")
    print(f"- all: {sum(ways.values())}, of which {sum(n for (_, h), n in ways.items() if h == 'landing')} by a landing")


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser())
