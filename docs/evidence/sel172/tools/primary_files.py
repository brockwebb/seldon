"""SEL-172 Part A step 3 (ADDENDUM 02 item 1): from the packaged recorder's checkpoint, the test files whose row has a
non-empty `primary_files` (code a child executed from the primary checkout, not the clone under test).

Usage: python primary_files.py <recorder out dir> [<out.json>]
Reads `<out>/checkpoint.jsonl` (the last row per unit wins, as `seldon.core.gate_reach.read_checkpoint` reads it) and
prints the count and the list; with <out.json>, writes them with every row's unit, exit, error and primary_files.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from seldon.core import gate_reach as GR


def main(out_dir: Path, dest: Path | None) -> int:
    rows = {r["unit"]: r for r in GR.read_checkpoint(out_dir / GR.CHECKPOINT).values()}
    units = sorted(rows)
    flagged = {u: rows[u].get("primary_files") for u in units if rows[u].get("primary_files")}
    failing = sorted(u for u in units if rows[u].get("exit") != 0 or rows[u].get("error"))
    doc = {"units_recorded": len(units), "with_primary_files": len(flagged), "primary_files": flagged,
           "units_not_passing": failing,
           "rows": {u: {k: rows[u].get(k) for k in ("exit", "error", "n_proc", "summary", "primary_files",
                                                  "drift_files", "commit")}
                    for u in units}}
    print(f"units recorded {len(units)}; with non-empty primary_files {len(flagged)}; not passing {len(failing)}")
    for u, files in flagged.items():
        print(f"  {u}: {len(files)} files, e.g. {files[:3]}")
    if failing:
        print(f"  not passing: {failing}")
    if dest:
        dest.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None))
