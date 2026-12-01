"""SEL-083 (REVIEW-006 F-09): what one `read_events(project_dir)` costs on a live store, and what the reservation adds.

Usage: `python scripts/sel083_measure_read_events.py <project_dir> [repeats]`. Prints JSON: the store's bytes and lines,
the median and max wall seconds of `read_events` over `repeats` reads, and of `disk_reserved` over the events read.
Read-only: it opens the store and writes nothing.
"""
from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

from seldon.core import dispatch as D
from seldon.core.events import EVENTS_FILENAME, read_events


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    project = Path(argv[1])
    repeats = int(argv[2]) if len(argv) > 2 else 10
    # SEL-086 (REVIEW-007 F-07): the store's one name, as `seldon.core.events` reads it; SEL-081 pins
    # `event_store.path` to it at config load, so no project names another.
    store = project / EVENTS_FILENAME
    if not store.is_file():
        print(f"no event store at {store}", file=sys.stderr)
        return 2
    reads, reserves, events = [], [], []
    for _ in range(repeats):
        t = time.perf_counter()
        events = read_events(project)
        reads.append(time.perf_counter() - t)
        t = time.perf_counter()
        D.disk_reserved(events)
        reserves.append(time.perf_counter() - t)
    print(json.dumps({"store": str(store), "bytes": store.stat().st_size, "events": len(events), "repeats": repeats,
                      "read_events_s_median": round(statistics.median(reads), 4),
                      "read_events_s_max": round(max(reads), 4),
                      "disk_reserved_s_median": round(statistics.median(reserves), 5)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
