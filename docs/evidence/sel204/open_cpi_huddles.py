"""SEL-204 Part C step 2: the cpi huddles open with no cause, read from the nine stores through DIAG-003's loader.

    python docs/evidence/sel204/open_cpi_huddles.py

Prints the count and one line per open huddle: repository, huddle id (first 8), task file and reading.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "diag003"))
from stores import load, REPOS  # noqa: E402  (DIAG-003's loader, unchanged)


def main() -> None:
    rows = []
    for repo in REPOS:
        evs, _bad, _path = load(repo)
        closed = {(e.get("payload") or {}).get("huddle_id") for e in evs if e.get("event_type") == "huddle_closed"}
        sources = {}
        for e in evs:
            p = e.get("payload") or {}
            if e.get("event_type") == "dispatch_launched":
                sources[p.get("task_id")] = p.get("source_file")
            if e.get("event_type") == "huddle" and p.get("opened_by") == "cpi" and p.get("huddle_id") not in closed \
                    and not p.get("cause"):
                rows.append((repo, str(p.get("huddle_id"))[:8], e.get("timestamp"), sources.get(p.get("task_id")),
                             p.get("reading")))
    print(f"cpi huddles open with no cause: {len(rows)}")
    for r in rows:
        print("  " + " | ".join(str(x) for x in r))


if __name__ == "__main__":
    main()
