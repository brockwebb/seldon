"""SEL-329 step 1: what the new test files of factory's budgeted gates were charged, and what they took.

`python read_times.py <primary checkout> <from, ISO> <to, ISO>`. Read-only. Prints markdown. "New" is the plan's own
`not_in_table`. A file's time in one run is the sum of its tests' durations in the gate's order files. A run is read when
it did not time out, its per-test record is whole, and every pytest process ended by itself (exit 0 or 1).
"""
import json
import statistics
import sys
from pathlib import Path


def gate_runs(root: Path) -> list:
    out = []
    with (root / ".git/seldon/events.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            if '"gate_run"' in line:
                e = json.loads(line)
                if e.get("event_type") == "gate_run":
                    out.append(e)
    return sorted(out, key=lambda e: e["timestamp"])


def file_times(root: Path, q: dict) -> dict:
    """`{test file: seconds}` of one gate; `{}` for one that was cut short or whose files are gone."""
    pt = q.get("per_test") or {}
    procs = pt.get("processes") or []
    if q.get("outcome") == "timeout" or pt.get("status") != "recorded" or any(
            p.get("exitstatus") not in (0, 1) for p in procs):
        return {}
    out = {}
    for p in procs:
        path = root / ((p.get("order") or {}).get("path") or "absent")
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            f = row["nodeid"].split("::")[0]
            out[f] = out.get(f, 0.0) + float(row["duration"])
    return out


def main() -> None:
    root, lo, hi = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    runs = gate_runs(root)
    window = [e for e in runs if lo <= e["timestamp"] < hi and (e["payload"].get("budget") or {}).get("always")]
    new, left, charged = set(), {}, []
    for e in window:
        b = e["payload"]["budget"]
        here = {f for f, why in b["always"].items() if "not_in_table" in why}
        new |= here
        for f in here & set(b["left_out"]):
            left[f] = left.get(f, 0) + 1
        # The mean each gate charged a file it knew nothing of, where one new file alone separates two sums is not
        # recorded; OODA-610 read 37.8 s, and `charged` below recomputes it as the gate did.
    times: dict = {}
    for e in runs:
        if e["timestamp"] < hi and e["payload"].get("tier") == "scoped":
            for f, s in file_times(root, e["payload"]).items():
                times.setdefault(f, []).append(s)
    print(f"Gates read: {len(window)}. New files in them: {len(new)}. "
          f"With no recorded run at all: {sum(1 for f in new if f not in times)}.\n")
    print("| new test file | gates that left it out | scoped runs on record | first s | newest s | median s | largest s |")
    print("|---|---|---|---|---|---|---|")
    for f in sorted(new):
        xs = times.get(f)
        cells = [f"{x:.1f}" for x in (xs[0], xs[-1], statistics.median(xs), max(xs))] if xs else ["none"] * 4
        print(f"| `{f}` | {left.get(f, 0)} | {len(xs or [])} | " + " | ".join(cells) + " |")
    known = [statistics.median(times[f]) for f in new if f in times]
    print(f"\nMedian of the medians: {statistics.median(known):.1f} s; their mean: {statistics.mean(known):.1f} s; "
          f"largest: {max(known):.1f} s.")


if __name__ == "__main__":
    main()
