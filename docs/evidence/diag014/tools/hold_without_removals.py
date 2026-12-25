#!/usr/bin/env python3
"""What a finish's hold of the dispatch lock would have been with the two removals taken out of it.

    hold_without_removals.py <rows file from segments.py --rows <day>>...

Reads the per-finish rows `segments.py --rows` printed (this folder's `segments_<day>_rows.txt`) and, for each finish
whose tree and scratch folder were removed under the lock, subtracts the two removal segments from the seconds the lock
was held. Prints the median and 80th percentile of the hold as recorded and as it would have been. Arithmetic on the
record, nothing is run: it is the prediction a fix that moves the removals after the release is checked against.
"""
import re
import sys

ROW = re.compile(r"^\d\d:\d\d:\d\d\s+(\S+)\s+(\S+)\s+(\d+) \|\s*-?\d+ \|\s*-?\d+ \|\s*(\d+) \(\s*(\d+|-),\s*(\d+|-)\)")


def pct(values: list, p: float) -> float:
    s = sorted(values)
    return s[min(len(s) - 1, int(round(p * (len(s) - 1))))]


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    for path in sys.argv[1:]:
        held, without, after = [], [], []
        skipped = 0
        with open(path) as fh:
            head = fh.readline().strip()
            for line in fh:
                m = ROW.match(line)
                if not m:
                    continue
                _task, _outcome, lock, tail, tree, scratch = m.groups()
                if tree == "-":
                    skipped += 1                    # no tree was removed under this hold (a failed or stopped session)
                    continue
                removed = int(tree) + (int(scratch) if scratch != "-" else 0)
                held.append(int(lock))
                without.append(int(lock) - removed)
                after.append(int(tail) - removed)
        if not held:
            print(f"{head}: no finish with a removal under the lock")
            continue
        print(head)
        print(f"  finishes with a removal under the lock: {len(held)} ({skipped} without one, left out)")
        print(f"  lock held, as recorded:          median {pct(held, .5):.0f} s, 80th percentile {pct(held, .8):.0f} s, "
              f"longest {max(held)} s, {sum(held)} s in all")
        print(f"  lock held, removals taken out:   median {pct(without, .5):.0f} s, 80th percentile {pct(without, .8):.0f} s, "
              f"longest {max(without)} s, {sum(without)} s in all")
        print(f"  finish event -> release, removals taken out: median {pct(after, .5):.0f} s, "
              f"80th percentile {pct(after, .8):.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
