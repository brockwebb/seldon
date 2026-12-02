"""SEL-101 F-13 evidence: duplicate (from, rel, to) edges in the live seldon graph, and whether their properties differ."""
import os
import sys

from dotenv import load_dotenv
from neo4j import GraphDatabase
import yaml

root = sys.argv[1]
load_dotenv(os.path.join(root, ".env"))
cfg = yaml.safe_load(open(os.path.join(root, "seldon.yaml")))
uri = cfg["neo4j"]["uri"]
db = cfg["neo4j"]["database"]
user = os.environ.get("NEO4J_USER") or os.environ.get("NEO4J_USERNAME") or "neo4j"
drv = GraphDatabase.driver(uri, auth=(user, os.environ["NEO4J_PASSWORD"]))
with drv.session(database=db) as s:
    rows = s.run(
        "MATCH (a:Artifact)-[r]->(b:Artifact) WITH a, type(r) AS rel, b, collect(properties(r)) AS ps "
        "WHERE size(ps) > 1 RETURN rel, count(*) AS pairs, sum(size(ps)) AS edges, "
        "collect(ps)[0..2] AS sample ORDER BY pairs DESC").data()
for r in rows:
    print(r["rel"], r["pairs"], r["edges"])
    for ps in r["sample"]:
        keys = [sorted(k for k in p if k != "created_at") for p in ps]
        same = all({k: v for k, v in p.items() if k != "created_at"} ==
                   {k: v for k, v in ps[0].items() if k != "created_at"} for p in ps)
        print("   keys", keys[0], "same-props-besides-created_at:", same)
drv.close()
