"""SEL-195: the test files that reach a function in the recorded reach table, optionally narrowed to those whose text
matches a regex. Usage: python reach_files.py <reach_table.json.gz> <path> <func> [regex]"""
import gzip
import json
import re
import sys
from pathlib import Path

table = json.load(gzip.open(sys.argv[1]))
path, func = sys.argv[2], sys.argv[3]
rx = re.compile(sys.argv[4]) if len(sys.argv) > 4 else None
units = sorted(u for u, row in table["units"].items() if func in (row.get("reach") or {}).get(path, []))
for u in units:
    if rx is None or (Path(u).exists() and rx.search(Path(u).read_text())):
        print(u)
