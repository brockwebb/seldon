import gzip, json, random, sys
doc = json.loads(gzip.open("state/reach_table.json.gz").read())
units = doc["units"]
print(doc.get("commit"), len(units), file=sys.stderr)
fast = sorted(u for u, r in units.items() if r.get("seconds", 99) < 12)
rng = random.Random(267)
pick = sorted(rng.sample(fast, 12))
# plus two that start Python children (reach in more than the test's own files, and a git/seldon child)
print(" ".join(pick))
