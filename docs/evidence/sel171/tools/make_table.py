"""SEL-171 Part B: write the gate's reach table from a recorder checkpoint.

Usage: python make_table.py <checkpoint.jsonl> <out .json.gz> [--clone <recorded tree>]

The recorder is SEL-169's, unchanged: `docs/evidence/sel163/tools/reach_run.py` (one pytest process per test file,
coverage.py in every Python descendant, checkpointed per unit as CLAUDE.md section 15 requires, its SIGKILL-resume
check in `docs/evidence/sel163/data/check_resume.txt`), then `reads_rebuild.py` (reads and listed directories by kind;
stats are not reads). This tool only re-writes the rebuilt checkpoint in the format `seldon.core.gate_reach` reads
(`gate_reach.write_table`), so the planner has one reader and the recorder one output. It makes no call and runs no
test: it reads one file and writes one.

The table carries the commit the units ran on (every row must agree), the recorder's version, the `copies` list the
recorder mapped back (`reach.toml`, row format 2), the code roots coverage measured (`reach_run.CODE_DIRS`) and the
test roots its units came from. A row with an error, or a unit missing from the checkpoint, stops the tool: a table
with a hole would say a test reaches nothing.
"""
from __future__ import annotations

import argparse
import json
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RECORDER = ROOT / "docs" / "evidence" / "sel163" / "tools"
sys.path.insert(0, str(ROOT))
from seldon.core import gate_reach as GR  # noqa: E402

#: `reach_run.CODE_DIRS` and its unit glob (`tests/test_*.py`), restated here because importing reach_run reads its
#: settings file at import; `test_the_converter_names_the_recorders_roots` keeps the two in step.
CODE_ROOTS = ["scripts", "seldon", "tests"]
TEST_ROOTS = ["tests"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("ckpt", type=Path)
    ap.add_argument("out", type=Path)
    a = ap.parse_args()
    rows = {}
    for line in a.ckpt.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        rows[row["unit"]] = row   # the last row for a unit wins (a retried unit), as reach_index.load_table reads it
    bad = {u: r.get("error") for u, r in rows.items() if r.get("error") or r.get("hook_errors")}
    if bad:
        raise SystemExit(f"rows with errors, not written: {bad}")
    commits = {r["commit"] for r in rows.values()}
    recorders = {r["recorder"] for r in rows.values()}
    if len(commits) != 1 or len(recorders) != 1:
        raise SystemExit(f"rows disagree: commits {commits}, recorders {recorders}")
    if not all("lists" in r for r in rows.values()):
        raise SystemExit("the checkpoint has no `lists`: run reads_rebuild.py on it first")
    copies = tomllib.loads((RECORDER / "reach.toml").read_text(encoding="utf-8")).get("copies", {})
    units = {u: {"reach": {f: q for f, q in (r.get("reach") or {}).items() if f.endswith(".py")},
                 "reads": r.get("reads") or [], "lists": r.get("lists") or [], "seconds": r.get("seconds") or 0.0}
             for u, r in rows.items()}
    GR.write_table(a.out, commit=commits.pop(), recorder=recorders.pop(), copies=copies, code_roots=CODE_ROOTS,
                   test_roots=TEST_ROOTS, units=units,
                   source=f"SEL-169 recorder (docs/evidence/sel163/tools/reach_run.py, row format 2), {a.ckpt.name}")
    t = GR.read_table(a.out)
    print(f"{len(t.units)} units, {len(t.by_func)} (file, function) rows, commit {t.commit[:10]}, recorder "
          f"{t.recorder}, copies {t.copies}; written {a.out} ({a.out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
