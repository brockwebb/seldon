import gzip, json, random
doc = json.loads(gzip.open("state/reach_table.json.gz").read())
kids = sorted(u for u, r in doc["units"].items() if r.get("seconds", 999) < 40
              and any(f.startswith("scripts/") for f in r.get("reach", {})))
rng = random.Random(267)
print(" ".join(sorted(rng.sample(kids, 4))))
