"""DIAG-011, read-only: print factory tick-log lines in a window, trimmed, for the icsp_notebook api_key_present episode.

Usage: python docs/evidence/diag011/tools/ticks.py <tick_log.jsonl> <from ISO> <to ISO>
"""
import json
import sys

path, lo, hi = sys.argv[1], sys.argv[2], sys.argv[3]


def trim(value, limit=700):
    text = json.dumps(value, sort_keys=True)
    return text if len(text) <= limit else text[:limit] + f"... (+{len(text) - limit} chars)"


with open(path, encoding="utf-8") as fh:
    for number, line in enumerate(fh, 1):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        at = row.get("at") or ""
        if not (lo <= at <= hi):
            continue
        print(f"--- line {number} at {at}")
        for key in sorted(row):
            if key == "at":
                continue
            value = row[key]
            if value in (None, "", [], {}, False):
                continue
            print(f"  {key}: {trim(value)}")
