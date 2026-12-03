#!/usr/bin/env python3
"""DIAG-002 evidence: the count's `queue_not_moving` rows broken down (zero tokens, reads one CSV).

    python docs/evidence/diag002/breakdown.py docs/evidence/diag002/silent_intervals_rows.csv

The CSV is `scripts/silent_intervals.py count --now 2026-12-03T04:22:00Z --csv ...` run in factory. The two finder
patterns are factory `scripts/silent_intervals.yaml` `finder_classes` as read on 2026-12-03 (copied, so this file reads
nothing outside the CSV); the point to look is the one the task file quotes.
"""
import csv
import re
import sys
from collections import Counter, defaultdict

FIRST = re.compile(r"dispatcher|the tick|check-in|task session|review session|by factory:OODA|by coordinator$")
PERSON = re.compile(r"Desktop|human|not dispatched")
LOOK_H = 0.633          # the task file's point to look (p80 of 841 self-cleared episodes at 2026-12-03T01:04Z)
PARALLEL_SINCE = "2026-12-01T11:51:13Z"   # factory silent_intervals.yaml `parallel_since`


def cls(r):
    if r["open"] == "True":
        return "open"
    e = r["ended_by"]
    if FIRST.search(e):
        return "no_person"
    if PERSON.search(e):
        return "person"
    return "other"


def pct(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(p * len(v)))] if v else float("nan")


def main(path):
    rows = [r for r in csv.DictReader(open(path)) if r["kind"] == "queue_not_moving"]
    for r in rows:
        r["h"] = float(r["hours"])
        r["cls"] = cls(r)
    print(f"rows: {len(rows)}; hours summed: {sum(r['h'] for r in rows):.1f}")
    print("\n## by who the count says ended it")
    for c, n in Counter(r["cls"] for r in rows).most_common():
        v = [r["h"] for r in rows if r["cls"] == c]
        print(f"  {c:10} n={n:4} hours={sum(v):7.1f} p50={pct(v, .5):.3f} p80={pct(v, .8):.3f} max={max(v):.2f}")
    print("\n## ended_by strings")
    for c, n in Counter(r["ended_by"] for r in rows).most_common():
        print(f"  {n:4}  {c}")
    print("\n## by repository: n, n person, n over the point to look, of those n person")
    by = defaultdict(list)
    for r in rows:
        by[r["repo"]].append(r)
    for repo, rs in sorted(by.items(), key=lambda x: -len(x[1])):
        over = [r for r in rs if r["h"] > LOOK_H]
        print(f"  {repo:22} n={len(rs):4} hours={sum(r['h'] for r in rs):7.1f} person={sum(r['cls'] == 'person' for r in rs):3}"
              f" over_look={len(over):3} over_look_person={sum(r['cls'] == 'person' for r in over):3}"
              f" over_look_no_person={sum(r['cls'] == 'no_person' for r in over):3}")
    print("\n## how each ended (the row's reason) by class")
    for c in ("no_person", "person", "other", "open"):
        print(f"  {c}: " + ", ".join(f"{k}={n}" for k, n in Counter(r["reason"] for r in rows if r["cls"] == c).most_common()))
    print("\n## the slots the row was read with (detail), by class")
    for c in ("no_person", "person"):
        print(f"  {c}: " + ", ".join(f"{k}={n}" for k, n in Counter(r["detail"].split(";")[0] for r in rows if r["cls"] == c).most_common()))
    print("\n## factory rows that started before parallel_since and were read as `1 of 2 slot(s) running`")
    f = [r for r in rows if r["repo"] == "factory"]
    early = [r for r in f if r["start"] < PARALLEL_SINCE and r["detail"].startswith("1 of 2")]
    print(f"  factory rows: {len(f)}; of them before {PARALLEL_SINCE} read with one of two slots running: {len(early)}"
          f" ({sum(r['h'] for r in early):.1f} h; person {sum(r['cls'] == 'person' for r in early)},"
          f" no_person {sum(r['cls'] == 'no_person' for r in early)})")
    late = [r for r in f if r["start"] >= PARALLEL_SINCE]
    print(f"  factory rows since: {len(late)} ({sum(r['h'] for r in late):.1f} h); "
          + ", ".join(f"{k}={n}" for k, n in Counter(r["detail"].split(";")[0] for r in late).most_common()))
    print("\n## the person rows: duration bands")
    p = [r for r in rows if r["cls"] == "person"]
    bands = [(0, 0.1), (0.1, LOOK_H), (LOOK_H, 2), (2, 6), (6, 24), (24, 1e9)]
    for lo, hi in bands:
        v = [r for r in p if lo <= r["h"] < hi]
        print(f"  {lo:6.3f} to {hi:8.3f} h: n={len(v):3} hours={sum(r['h'] for r in v):7.1f}")
    print("\n## the no_person rows: duration bands")
    q = [r for r in rows if r["cls"] == "no_person"]
    for lo, hi in bands:
        v = [r for r in q if lo <= r["h"] < hi]
        print(f"  {lo:6.3f} to {hi:8.3f} h: n={len(v):3} hours={sum(r['h'] for r in v):7.1f}")
    print("\n## per UTC day: rows, person rows, rows over the point to look")
    days = defaultdict(lambda: [0, 0, 0])
    for r in rows:
        d = r["end"][:10]
        days[d][0] += 1
        days[d][1] += r["cls"] == "person"
        days[d][2] += r["h"] > LOOK_H
    for d in sorted(days):
        print(f"  {d}: {days[d][0]:3} {days[d][1]:3} {days[d][2]:3}")


if __name__ == "__main__":
    main(sys.argv[1])
