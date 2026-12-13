"""DIAG-011, read-only: the whole-pass refusal rows of factory's silent-interval count, by criterion and by who ended them.

Usage: python docs/evidence/diag011/tools/refused_rows.py docs/evidence/diag011/silent_intervals_14d.csv

Reads the CSV `scripts/silent_intervals.py count` wrote (factory, FAC-163). Prints one table: for each criterion of
`dispatcher_refused_every_pass`, the count, the hours, the median, the 80th percentile, the longest, and how many
rows each kind of ender closed. Then every row of the criterion named in KIND, whole.
"""
import csv
import statistics
import sys
from collections import Counter, defaultdict

KIND = "dispatcher_refused_every_pass"
#: The criterion this diagnosis is about; its rows are printed whole.
CRITERION = "api_key_present"


def percentile(values: list, share: float) -> float:
    """The nearest-rank percentile, as a plain reading of a small sample (no interpolation)."""
    ordered = sorted(values)
    rank = max(1, round(share * len(ordered) + 0.4999))
    return ordered[min(rank, len(ordered)) - 1]


def main(path: str) -> int:
    with open(path, encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r.get("kind") == KIND]
    if not rows:
        print(f"no {KIND} row in {path}", file=sys.stderr)
        return 1
    fields = list(rows[0])
    hours_key = next((k for k in ("hours", "duration_h", "h") if k in fields), None)
    cat_key = next((k for k in ("category", "reason", "criterion") if k in fields), None)
    ender_key = next((k for k in ("ended_by_class", "by", "ended_by") if k in fields), None)
    if not (hours_key and cat_key and ender_key):
        print(f"columns not found among {fields}", file=sys.stderr)
        return 1
    groups = defaultdict(list)
    for row in rows:
        groups[row[cat_key]].append(row)
    print(f"columns: {', '.join(fields)}")
    print()
    print("| criterion | n | hours | median h | p80 h | max h | ended by |")
    print("|---|---:|---:|---:|---:|---:|---|")
    for cat in sorted(groups, key=lambda c: -len(groups[c])):
        hours = [float(r[hours_key] or 0) for r in groups[cat]]
        enders = Counter(r[ender_key] or "(open)" for r in groups[cat])
        said = "; ".join(f"{k} {v}" for k, v in enders.most_common())
        print(f"| {cat} | {len(hours)} | {sum(hours):.2f} | {statistics.median(hours):.2f} | "
              f"{percentile(hours, 0.8):.2f} | {max(hours):.2f} | {said} |")
    print()
    for row in rows:
        if CRITERION in row[cat_key]:
            print("row:", {k: v for k, v in row.items() if v})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
