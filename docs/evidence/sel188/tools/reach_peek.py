"""SEL-188R: print the reach table's header fields and one unit, to read its shape.

Usage: python reach_peek.py <reach_table.json.gz>
"""
import gzip
import json
import sys

t = json.load(gzip.open(sys.argv[1]))
print({k: v for k, v in t.items() if k != "units" and not isinstance(v, (dict, list))})
print("keys", list(t))
print("units", len(t["units"]))
name, row = next(iter(t["units"].items()))
print(name, list(row))
print(list(row["reach"].items())[:2])
