"""Swap used, from factory's five-minute machine readings, inside a UTC window (DIAG-015 ADDENDUM 01 item 2).

    python docs/evidence/diag015/tools/swap_readings.py --start 2026-12-25T09:00:00 --end 2026-12-25T10:30:00

Read-only over factory `state/machine_reading.jsonl` (FAC-403). One line per reading: time, swap used in GB, and the
largest process by memory.
"""
import argparse
import json
import pathlib


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--file", default="/Users/brock/GitHub/factory/state/machine_reading.jsonl")
    args = parser.parse_args()
    path = pathlib.Path(args.file)
    if not path.is_file():
        raise SystemExit(f"no machine readings at {path}")
    shown = unparsed = 0
    with path.open(encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                unparsed += 1
                continue
            at = (row.get("at") or "")[:19]
            if not (args.start <= at <= args.end):
                continue
            swap = row.get("swap") or {}
            top = (row.get("top") or [{}])[0]
            used = swap.get("used_bytes")
            total = swap.get("total_bytes")
            print(f"{at}Z swap used {used / 1e9:.1f} of {total / 1e9:.1f} GB; largest: {top.get('command')} "
                  f"{(top.get('mem_bytes') or 0) / 1e9:.1f} GB" if used is not None and total
                  else f"{at}Z no swap reading; errors: {row.get('errors')}")
            shown += 1
    print(f"# {shown} reading(s) from {args.start}Z to {args.end}Z; {unparsed} line(s) did not parse")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
