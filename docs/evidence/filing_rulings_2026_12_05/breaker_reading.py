"""SEL-152 filing 4 (`dc4c5ad8`): where the breaker text sits in seldon's dispatch logs, and which finishes were
recorded `classifier_breaker`. Read-only.

Usage: python breaker_reading.py <logs/dispatch dir> <events.jsonl>
"""
import collections
import glob
import json
import os
import sys

BREAKER = "too many classifier denials"  # the stable part of stations.CLASSIFIER_BREAKER_TEXT

logs_dir, store = sys.argv[1], sys.argv[2]
per_file = collections.Counter()
for path in glob.glob(os.path.join(logs_dir, "*.log")):
    kinds = set()
    with open(path, errors="replace") as fh:
        for line in fh:
            if BREAKER not in line:
                continue
            try:
                rec = json.loads(line)
                kinds.add(str((rec.get("type"), rec.get("subtype"))))
            except ValueError:
                kinds.add("plain (non-JSON) line")
    for k in kinds:
        per_file[k] += 1
print("logs holding the breaker text, by the record type it sits in:", dict(per_file))

with open(store, errors="replace") as fh:
    for line in fh:
        if "classifier_breaker" not in line:
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        p = ev.get("payload") or {}
        if ev.get("event_type") == "dispatch_finished" and p.get("outcome") == "classifier_breaker":
            print("dispatch_finished classifier_breaker:", str(ev.get("timestamp"))[:19], str(p.get("task_id"))[:8])
