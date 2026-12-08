"""SEL-187 step 4: SEL-183's five files and SEL-184's contract test file, each run alone and serially, once per tree.

"Before" is a `git archive` copy of this branch's base (SEL-184 merged, ADDENDUM 01 section 2); "after" is a `git
archive` copy of this branch's HEAD. Both are extracted under <out>/<label>/tree, so neither run reads the worktree and
the two run the same way. Each file's rc and wall seconds are printed as it ends, so a detached run can be polled; the
JUnit (`--durations=0` in the log) is the per-test record.

Usage: python before_after.py <worktree> <rev> <out dir> <label>
"""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

tree, rev, out, label = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), sys.argv[4]
FILES = ("tests/test_dispatch_launch.py", "tests/test_dispatch_parallel.py",
         "tests/test_sel054_identity_and_controls.py", "tests/test_sel098_kept_hold.py",
         "tests/test_sel024_gate_record.py",
         "tests/test_sel184_the_probes_stand_in_gives_the_real_probes_result.py")
dest = out / label
clone = dest / "tree"
if clone.exists():
    shutil.rmtree(clone)
clone.mkdir(parents=True)
subprocess.run(f"git -C {tree} archive {rev} | tar -x -C {clone}", shell=True, check=True)
shutil.copy(tree / ".env", clone / ".env")
env = dict(os.environ, PYTHONPATH=str(clone), SELDON_PRIMARY_CHECKOUT=str(clone))
base = [sys.executable, "-m", "dotenv", "-f", ".env", "run", "--", sys.executable, "-m", "pytest"]
flags = ["-p", "no:randomly", "-p", "no:cacheprovider", "-q", "--durations=0"]
print(f"{label}: {rev} -> {clone}", flush=True)
for tf in (sys.argv[5:] or FILES):
    stem = os.path.basename(tf)[:-3]
    t0 = time.time()
    rc = subprocess.call(base + [tf, *flags, f"--junitxml={dest}/{stem}.xml"], cwd=clone, env=env,
                         stdout=open(dest / f"{stem}.log", "w"), stderr=subprocess.STDOUT)
    print(f"{label} {stem} rc={rc} wall={time.time() - t0:.1f}s load={os.getloadavg()[0]:.1f}", flush=True)
print(f"{label} DONE", flush=True)
