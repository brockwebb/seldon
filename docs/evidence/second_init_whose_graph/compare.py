"""SEL-402: what the artifacts in each project's graph and the ones in its log have in common. Reads only.

`python -m dotenv -f <seldon>/.env run -- env PYTHONPATH=. python docs/evidence/second_init_whose_graph/compare.py <directory of repositories>`

Written apart from `seldon/commands/init.py`, so that it can be run before the change and check the change after it.
The last column is what the code says: its answer before SEL-402 was `_database_is_set_up` alone.
"""
import sys
from pathlib import Path

import yaml

from seldon.commands import init as I
from seldon.config import get_neo4j_driver
from seldon.core.events import read_events

total = {}
for path in sorted(Path(sys.argv[1]).glob("*/seldon.yaml")):
    name, config = path.parent.name, yaml.safe_load(path.read_text()) or {}
    neo4j = config.get("neo4j") or {}
    if not neo4j.get("uri") or not neo4j.get("database"):
        print(f"{name}: names no address or database")
        continue
    driver = get_neo4j_driver(config)
    try:
        with driver.session(database=neo4j["database"], default_access_mode="READ") as s:
            rows = s.run("MATCH (n:Artifact) RETURN n.artifact_id AS id, n:OntologyTerm AS term").data()
        graph = {r["id"] for r in rows if not r["term"]}
        terms = sum(r["term"] for r in rows)
        log = {e["payload"]["artifact_id"] for e in read_events(path.parent) if e["event_type"] == "artifact_created"}
        if hasattr(I, "_already_there"):
            step = I._already_there(path.parent, config, force=False)
            said = step.status if step else "never set up"
        else:
            said = "present" if I._database_is_set_up(driver, neo4j["database"]) else "never set up"
        print(f"{name}: terms {terms}, graph {len(graph)}, log {len(log)}, both {len(graph & log)}, "
              f"graph not in log {len(graph - log)}, log not in graph {len(log - graph)} -> {said}")
    except Exception as exc:
        said = f"cannot be read: {type(exc).__name__}: {exc}"
        print(f"{name}: {said}")
    finally:
        driver.close()
    total[said.split(":")[0]] = total.get(said.split(":")[0], 0) + 1
print("total", total)
