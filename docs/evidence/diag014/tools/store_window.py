"""DIAG-014: one line per event of a repository's seldon event store inside a time window.

    /opt/anaconda3/bin/python docs/evidence/diag014/tools/store_window.py <repository> <from ISO> <to ISO> [--types a,b] [--width N]

Read-only. It reads `<repository>/.git/seldon/events.jsonl`, keeps the events whose timestamp lies in the window and,
with --types, whose type is named, and prints each as: store line number, timestamp, type, then the payload's scalar
fields (long values cut at --width). Unparseable lines are counted and reported, never skipped silently.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("lo")
    ap.add_argument("hi")
    ap.add_argument("--types", default="")
    ap.add_argument("--width", type=int, default=220)
    args = ap.parse_args()
    types = {t for t in args.types.split(",") if t}
    store = ROOT / args.repo / ".git/seldon/events.jsonl"
    bad = shown = 0
    counts: dict = {}
    for n, line in enumerate(store.open(), 1):
        try:
            ev = json.loads(line)
        except ValueError:
            bad += 1
            continue
        at = str(ev.get("timestamp") or "")
        # timestamps are ISO with an offset; compare on the first 19 characters (UTC in every store read here)
        if not (args.lo[:19] <= at[:19] <= args.hi[:19]):
            continue
        et = ev.get("event_type")
        counts[et] = counts.get(et, 0) + 1
        if types and et not in types:
            continue
        p = ev.get("payload") or {}
        flat = {k: (v if not isinstance(v, (list, dict)) else json.dumps(v)) for k, v in p.items()}
        text = " ".join(f"{k}={str(v)[:args.width]}" for k, v in flat.items() if v not in (None, "", "[]", "{}"))
        print(f"{n} {at[:19]}Z {et} {text}")
        shown += 1
    print(f"\n{shown} event(s) shown; by type in the window: {json.dumps(counts, sort_keys=True)}; "
          f"{bad} line(s) of the store did not parse")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
