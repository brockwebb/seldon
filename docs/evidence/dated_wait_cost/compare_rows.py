"""SEL-358: do two trees' evaluated rows (`time_review.py --rows`) say the same? Prints each field that differs.

    python docs/evidence/dated_wait_cost/compare_rows.py <old rows> <new rows>
"""
import json
import sys
from pathlib import Path


def differ(a, b, at=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            yield from differ(a.get(k), b.get(k), f"{at}.{k}")
    elif a != b:
        yield at, a, b


old, new = ({r["task_id"]: r for r in json.loads(Path(p).read_text(encoding="utf-8"))} for p in sys.argv[1:3])
notes = sum(len(r.get("governing_unverified") or []) for r in new.values())
same = all(old[t].get("governing_unverified") == new[t].get("governing_unverified") for t in set(old) & set(new))
print(f"rows: {len(old)} and {len(new)}, only in one: {sorted(set(old) ^ set(new))}")
print(f"unverified notes on the rows: {notes}; the same in both: {same}")
fields = {}
for t in sorted(set(old) & set(new)):
    for at, a, b in differ(old[t], new[t]):
        fields.setdefault(at, []).append((t[:8], a, b))
for at, rows in fields.items():
    print(f"differs: {at} on {len(rows)} row(s), e.g. {rows[0]}"[:300])
