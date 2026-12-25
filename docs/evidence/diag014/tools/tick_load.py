"""DIAG-014: the machine's one-minute load as factory's tick has kept it, pass by pass (FAC-605's series).

    /opt/anaconda3/bin/python docs/evidence/diag014/tools/tick_load.py [<cores, default the machine's>]

Read-only. factory `state/disk_where/series.jsonl` holds one line per pass of the pages' job with `load1`. Per UTC
day: the readings, their median, 20th and 80th percentile and highest, and the share of readings above the core count
(more runnable work than cores) and above twice and five times it. Then the same per hour of the last day read.
"""
from __future__ import annotations

import json
import os
import statistics
import sys
from collections import defaultdict
from pathlib import Path

SERIES = Path("/Users/brock/GitHub/factory/state/disk_where/series.jsonl")


def pct(values: list, p: float) -> float:
    v = sorted(values)
    return v[min(len(v) - 1, int(round(p * (len(v) - 1))))]


def line(key: str, v: list, cores: int) -> str:
    over = lambda k: sum(1 for x in v if x > k * cores) / len(v)
    return (f"{key} | {len(v):4d} | {statistics.median(v):6.1f} | {pct(v, 0.2):6.1f} | {pct(v, 0.8):6.1f} | "
            f"{max(v):6.1f} | {over(1):5.0%} | {over(2):5.0%} | {over(5):5.0%}")


def main() -> int:
    cores = int(sys.argv[1]) if len(sys.argv) > 1 else (os.cpu_count() or 1)
    days, hours, bad, first, last = defaultdict(list), defaultdict(list), 0, "", ""
    for raw in SERIES.open():
        try:
            d = json.loads(raw)
        except ValueError:
            bad += 1
            continue
        at, load = str(d.get("at") or ""), d.get("load1")
        if not at or not isinstance(load, (int, float)):
            bad += 1
            continue
        first, last = first or at, at
        days[at[:10]].append(float(load))
        hours[at[:13]].append(float(load))
    print(f"{SERIES}: readings from {first} to {last}; {cores} cores; {bad} line(s) with no load reading")
    head = "| readings | median | p20 | p80 | highest | above cores | above 2x | above 5x"
    print(f"day        {head}")
    for day in sorted(days):
        print(line(day, days[day], cores))
    last_day = sorted(days)[-1]
    print(f"\nhour (UTC) of {last_day} {head}")
    for h in sorted(k for k in hours if k.startswith(last_day)):
        print(line(h[11:] + ":00", hours[h], cores))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
