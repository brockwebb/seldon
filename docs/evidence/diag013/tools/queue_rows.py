"""DIAG-013: the `queue_not_moving` rows of one repository in a silent-interval count's CSV, longest first, and how
the rows that ended with no person compare with those a person, a Desktop thread or the watch ended. Read-only.

    /opt/anaconda3/bin/python docs/evidence/diag013/tools/queue_rows.py <silent_intervals.csv> <repository> [rows]

The CSV is the one `scripts/silent_intervals.py count --csv` writes in factory. `rows` is how many of the longest rows
to print (default below). The column names are read from the file's own header, and a missing one stops the script.
"""
from __future__ import annotations

import csv
import statistics
import sys

KIND = "queue_not_moving"
#: how many of the longest rows are printed when the caller names no number
ROWS_DEFAULT = 25
#: the longest reason printed
WIDTH = 230


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    path, repo = sys.argv[1], sys.argv[2]
    top = int(sys.argv[3]) if len(sys.argv) > 3 else ROWS_DEFAULT
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        cols = reader.fieldnames or []
        rows = [r for r in reader if r.get("kind") == KIND and r.get("repo") == repo]
    print(f"columns: {', '.join(cols)}")
    for need in ("kind", "repo", "start", "end", "hours", "ended_by"):
        if need not in cols:
            print(f"the CSV has no column `{need}`: not read")
            return 2
    print(f"{len(rows)} `{KIND}` row(s) of {repo}")
    by: dict = {}
    for r in rows:
        by.setdefault(r["ended_by"] or "(still open)", []).append(float(r["hours"] or 0))
    print("\nby who ended the row:")
    for who, hours in sorted(by.items(), key=lambda kv: -len(kv[1])):
        hours.sort()
        p80 = hours[min(len(hours) - 1, int(0.8 * len(hours)))]
        print(f"  {who:<50} n={len(hours):<4} median {statistics.median(hours):.3f} h  p80 {p80:.3f} h  "
              f"max {hours[-1]:.3f} h  sum {sum(hours):.1f} h")
    print(f"\nthe {top} longest:")
    for r in sorted(rows, key=lambda r: -float(r["hours"] or 0))[:top]:
        extra = " | ".join(f"{k}={(r.get(k) or '')[:WIDTH]}" for k in cols
                           if k not in ("kind", "repo", "start", "end", "hours", "ended_by") and r.get(k))
        print(f"  {r['start']} -> {r['end'] or 'open':<20} {float(r['hours'] or 0):7.3f} h  ended_by={r['ended_by']}  "
              f"{extra}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
