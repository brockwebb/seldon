"""SEL-164: read a task's state and closure properties from a named Seldon graph.

Usage: python docs/evidence/sel164/tools/filing_state.py <database> <artifact-id prefix> [<prefix> ...]
Credentials: seldon's `.env` in $SELDON_PRIMARY_CHECKOUT (the primary checkout), else in the current directory.
"""
import os
import pathlib
import sys

from dotenv import load_dotenv
from neo4j import GraphDatabase

KEYS = ("artifact_id", "state", "name", "closed_by_return", "closed_by_task", "answers_external")


def main(argv):
    if len(argv) < 3:
        sys.exit(__doc__)
    primary = os.environ.get("SELDON_PRIMARY_CHECKOUT")
    load_dotenv(pathlib.Path(primary, ".env") if primary else pathlib.Path(".env"))
    for var in ("NEO4J_URI", "NEO4J_PASSWORD"):
        if not os.environ.get(var):
            sys.exit(f"{var} is not set; put seldon's .env where $SELDON_PRIMARY_CHECKOUT or the cwd points")
    driver = GraphDatabase.driver(os.environ["NEO4J_URI"],
                                  auth=(os.environ.get("NEO4J_USER", "neo4j"), os.environ["NEO4J_PASSWORD"]))
    try:
        with driver.session(database=argv[1]) as s:
            for prefix in argv[2:]:
                for r in s.run("MATCH (n:Artifact:ResearchTask) WHERE n.artifact_id STARTS WITH $p "
                               "RETURN properties(n) AS p", p=prefix):
                    print(argv[1], {k: r["p"].get(k) for k in KEYS})
    finally:
        driver.close()


if __name__ == "__main__":
    main(sys.argv)
