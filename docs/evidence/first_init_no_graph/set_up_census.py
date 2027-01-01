"""SEL-397: is any project in use read as never set up? Reads only.

`python -m dotenv -f <seldon>/.env run -- env PYTHONPATH=. python docs/evidence/first_init_no_graph/set_up_census.py <directory of repositories>`
"""
import sys
from pathlib import Path

import yaml

from seldon.commands.init import _database_is_set_up
from seldon.config import get_neo4j_driver

for path in sorted(Path(sys.argv[1]).glob("*/seldon.yaml")):
    neo4j = (yaml.safe_load(path.read_text()) or {}).get("neo4j") or {}
    if not neo4j.get("uri") or not neo4j.get("database"):
        print(f"{path.parent.name}: names no address or database")
        continue
    driver = get_neo4j_driver({"neo4j": neo4j})
    try:
        said = "set up" if _database_is_set_up(driver, neo4j["database"]) else "NEVER SET UP"
    except Exception as exc:
        said = f"cannot be read: {type(exc).__name__}"
    finally:
        driver.close()
    print(f"{path.parent.name}: {said}")
