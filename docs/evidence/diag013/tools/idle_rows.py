"""DIAG-013: the rows of given kinds of one repository in a silent-interval count's CSV that ended at or after a
moment, oldest first. Read-only.

    /opt/anaconda3/bin/python docs/evidence/diag013/tools/idle_rows.py <silent_intervals.csv> <repository> <since ISO> <kind[,kind]>

Prints each row's span, hours, reason, who ended it, how many candidates the count says it held up and its detail
(the passes and the first holder), then how many rows each ender has.
"""
from __future__ import annotations

import csv
import sys
from collections import Counter

#: the longest field printed
WIDTH = 200


def main() -> int:
    if len(sys.argv) < 5:
        print(__doc__)
        return 2
    path, repo, since, kinds = sys.argv[1], sys.argv[2], sys.argv[3], set(sys.argv[4].split(","))
    with open(path, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh)
                if r["repo"] == repo and r["kind"] in kinds and (r["end"] or "9") >= since]
    for r in sorted(rows, key=lambda r: r["start"]):
        print(f"{r['kind']:<26} {r['start']} -> {r['end'] or 'open':<20} {float(r['hours']):7.3f} h | "
              f"reason={r['reason'][:WIDTH]} | ended_by={r['ended_by'] or '(open)'} | "
              f"holding_up={r['holding_up'][:WIDTH]} | detail={r['detail'][:WIDTH]}")
    print(f"\n{len(rows)} row(s); by who ended it:")
    for who, n in Counter(r["ended_by"] or "(open)" for r in rows).most_common():
        hours = sum(float(r["hours"]) for r in rows if (r["ended_by"] or "(open)") == who)
        print(f"  {who:<34} {n:>3} row(s) {hours:8.1f} h")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
