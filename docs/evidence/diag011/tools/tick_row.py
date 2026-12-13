"""DIAG-011, read-only: print one tick-log row's keys, leaving out the long repeated ones.

Usage: python docs/evidence/diag011/tools/tick_row.py <tick_log.jsonl> <line number> [<key to print whole> ...]
"""
import json
import sys

path, wanted = sys.argv[1], int(sys.argv[2])
whole = set(sys.argv[3:])
SKIP = {"read_errors"}

with open(path, encoding="utf-8") as fh:
    for number, line in enumerate(fh, 1):
        if number != wanted:
            continue
        row = json.loads(line)
        for key in sorted(row):
            if key in SKIP:
                continue
            text = json.dumps(row[key], sort_keys=True, indent=1 if key in whole else None)
            if key not in whole and len(text) > 300:
                text = text[:300] + f"... (+{len(text) - 300} chars)"
            print(f"{key}: {text}")
