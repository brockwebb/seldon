"""SEL-221: the two sel175 assertions made red on purpose (factory DIAG-021's mechanism), against the test file as it
stood before SEL-221 (`--old`, a git revision) and as it stands in this tree, under each perturbation of
`perturb_plugin.py`. Writes nothing but stdout; red.txt is its output.

Checkpoint plan (CLAUDE.md s15): not a loop of paid calls; four pytest runs of under a minute each, nothing resumed.

Usage (from the checkout's root):
  python docs/evidence/sel166_landing/red.py --old 84c7fc21 > docs/evidence/sel166_landing/red.txt
"""
import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TEST = "tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py"
CASES = (("delay", "test_the_wall_ceiling_starts_no_new_unit_and_keeps_the_rows"),
         ("slow", "test_a_unit_that_errors_is_a_row_retried_in_the_same_call_a_bounded_number_of_times_and_blocks_"
                  "the_table"))


def run(label: str, path: Path, mode: str, test: str) -> int:
    env = {**os.environ, "SEL221_PERTURB": mode,
           "PYTHONPATH": os.pathsep.join(p for p in (str(HERE), str(ROOT), os.environ.get("PYTHONPATH", "")) if p)}
    for k in ("PYTEST_ADDOPTS", "PYTEST_XDIST_WORKER"):
        env.pop(k, None)
    cmd = [sys.executable, "-m", "pytest", f"{path}::{test}", "-q", "-p", "no:cacheprovider", "-p", "no:randomly",
           "-p", "perturb_plugin", "--rootdir", str(path.parent), "-o", "addopts=", "--tb=line"]
    r = subprocess.run(cmd, cwd=path.parent, env=env, capture_output=True, text=True)
    print(f"=== {label}: SEL221_PERTURB={mode} {test}: exit {r.returncode}")
    keep = [ln for ln in r.stdout.splitlines() if ln.strip()]
    print("\n".join(keep[-8:]))
    print()
    return r.returncode


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", required=True, help="git revision holding the test file before SEL-221")
    a = ap.parse_args()
    old_src = subprocess.run(["git", "show", f"{a.old}:{TEST}"], cwd=ROOT, capture_output=True, text=True, check=True)
    with tempfile.TemporaryDirectory(prefix="sel221-old-") as d:
        old = Path(d) / "test_sel175_old.py"
        old.write_text(old_src.stdout)
        print(f"old: {TEST} at {a.old}; new: {TEST} in this tree; load1 {os.getloadavg()[0]:.2f}\n")
        got = {}
        for mode, test in CASES:
            got[("old", mode)] = run("old", old, mode, test)
            got[("new", mode)] = run("new", ROOT / TEST, mode, test)
    for mode, _ in CASES:
        print(f"{mode}: old exit {got[('old', mode)]} (expect 1, red), new exit {got[('new', mode)]} (expect 0)")
    return 0 if all(got[("old", m)] == 1 and got[("new", m)] == 0 for m, _ in CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
