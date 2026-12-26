"""SEL-329 steps 3 and 4: which recorded run to charge, and what to charge a test file with none.

`python estimators.py <primary checkout>...`, with PYTHONPATH naming a seldon. Read-only.

Part 1 walks each checkout's scoped gates forward in time: before each gate, each estimator says what every file it ran
would take from that file's own earlier gates; then the gate's own time is the answer. Printed: the median of
|estimate - actual|, how often the estimate was at least the actual, and the sum of estimates over the sum of actuals.
Part 2 takes the first recorded time of each file that no reach table held then, beside the mean and the median of the
table's unit seconds. Part 3 compares the two clocks: a tabled file's median gate time beside its unit seconds.
"""
import json
import statistics as st
import sys
from pathlib import Path

import yaml

from seldon.core import gate_reach as GR

sys.path.insert(0, str(Path(__file__).parent))
from read_times import file_times  # noqa: E402

ESTIMATORS = {
    "newest": lambda xs: xs[-1],
    "mean of last 2": lambda xs: st.mean(xs[-2:]),
    "median of last 3": lambda xs: st.median(xs[-3:]),
    "median of last 5": lambda xs: st.median(xs[-5:]),
    "median of last 10": lambda xs: st.median(xs[-10:]),
    "median of all": st.median,
    "largest of last 5": lambda xs: max(xs[-5:]),
    "largest of all": max,
}


def runs_of(root: Path) -> list:
    out, seen = [], set()
    for store in (root / ".git/seldon/events.jsonl", root / "seldon_events.jsonl"):
        if not store.is_file():
            continue
        with store.open(encoding="utf-8") as fh:
            for line in fh:
                if '"gate_run"' not in line:
                    continue
                e = json.loads(line)
                if e.get("event_type") == "gate_run" and e["event_id"] not in seen:
                    seen.add(e["event_id"])
                    out.append(e)
    return sorted(out, key=lambda e: e["timestamp"])


for arg in sys.argv[1:]:
    root = Path(arg)
    past, rows, first, scoped = {}, {k: [] for k in ESTIMATORS}, {}, 0
    by_others = []      # (the median newest time of the new files timed before, the first time of this one)
    for e in runs_of(root):
        q = e["payload"]
        got = file_times(root, q)
        if not got:
            continue
        new = set((q.get("always") or {}).get("not_in_table") or [])
        timed = [past[f][-1] for f in new if past.get(f)]
        for f, s in got.items():
            if f not in past and f in new:
                first[f] = s
                if timed:
                    by_others.append((st.median(timed), s))
            if q.get("tier") == "scoped" and past.get(f):
                for k, fn in ESTIMATORS.items():
                    rows[k].append((fn(past[f]), s))
        if q.get("tier") == "scoped":
            scoped += 1
            for f, s in got.items():
                past.setdefault(f, []).append(s)
        else:
            for f in got:
                past.setdefault(f, [])
    print(f"## {root.name}: {scoped} scoped gates read, {len(past)} files timed\n")
    if rows["newest"]:
        print(f"| estimate ({len(rows['newest'])} forecasts) | median error, s | at or above the actual | total / actual |")
        print("|---|---|---|---|")
        for k, xs in rows.items():
            print(f"| {k} | {st.median(abs(a - b) for a, b in xs):.2f} | {sum(a >= b for a, b in xs) / len(xs):.0%} | "
                  f"{sum(a for a, _ in xs) / sum(b for _, b in xs):.2f} |")
    cmap = ((yaml.safe_load((root / "seldon.yaml").read_text())["dispatch"].get("gate") or {}).get("coverage_map"))
    table = GR.read_table(root / cmap["table"]) if isinstance(cmap, dict) else None
    if first:
        xs = sorted(first.values())
        print(f"\nFirst recorded time of {len(xs)} new files: median {st.median(xs):.1f} s, mean {st.mean(xs):.1f} s, "
              f"quartiles {xs[len(xs) // 4]:.1f} and {xs[3 * len(xs) // 4]:.1f} s, largest {xs[-1]:.1f} s.")
        if table is not None:
            vals = list(table.seconds.values())
            for name, c in (("mean", st.mean(vals)), ("median", st.median(vals))):
                print(f"- charged the table's {name}, {c:.1f} s: median error {st.median(abs(c - x) for x in xs):.1f} s, "
                      f"at or above the actual {sum(c >= x for x in xs) / len(xs):.0%}, total / actual {c * len(xs) / sum(xs):.2f}")
        if by_others:
            print(f"- charged the median of the other new files' newest times ({len(by_others)} forecasts): median error "
                  f"{st.median(abs(a - b) for a, b in by_others):.1f} s, at or above the actual "
                  f"{sum(a >= b for a, b in by_others) / len(by_others):.0%}, total / actual "
                  f"{sum(a for a, _ in by_others) / sum(b for _, b in by_others):.2f}")
    if table is not None:
        both = [(st.median(past[f]), table.seconds[f]) for f in past if past[f] and f in table.seconds and table.seconds[f]]
        if both:
            print(f"\nThe two clocks, {len(both)} tabled files: gate time / unit seconds, median "
                  f"{st.median(a / b for a, b in both):.2f}; totals {sum(a for a, _ in both) / sum(b for _, b in both):.2f}.")
    print()
