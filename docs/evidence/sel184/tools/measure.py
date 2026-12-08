"""SEL-184 step 4: SEL-183's measurement, repeated after the seam, with SEL-183's own instruments.

1. `tests/test_dispatch_launch.py` alone, serially, three plain runs with `--durations=0` and JUnit (as
   `docs/evidence/sel183/tools/profile_runs.py`).
2. Each of SEL-183's five files alone, serially, once, instrumented (as `instrumented_files.py`): the
   `sitecustomize.py` process log, the `git` shim, the `sel183_prof` pytest plugin. The instruments are SEL-183's files,
   copied to `<out>/prof` with the shim named `git`, as SEL-183 laid them out under /tmp/sel183/prof.

Usage: python measure.py <worktree> <out dir> [plain|instrumented|both]
Each finished file's rc and wall seconds are printed as it ends, so a detached run can be polled.
"""
import os
import shutil
import subprocess
import sys
import time

tree, out = sys.argv[1], sys.argv[2]
which = sys.argv[3] if len(sys.argv) > 3 else "both"
FIVE = ("tests/test_dispatch_launch.py", "tests/test_dispatch_parallel.py",
        "tests/test_sel054_identity_and_controls.py", "tests/test_sel098_kept_hold.py",
        "tests/test_sel024_gate_record.py")
os.makedirs(out, exist_ok=True)
src = os.path.join(tree, "docs/evidence/sel183/tools/prof")
prof = os.path.join(out, "prof")
if not os.path.isdir(prof):
    os.makedirs(os.path.join(prof, "shim"))
    for f in ("sitecustomize.py", "sel183_prof.py"):
        shutil.copy(os.path.join(src, f), prof)
    shutil.copy(os.path.join(src, "shim/git_shim.pl"), os.path.join(prof, "shim/git"))
    os.chmod(os.path.join(prof, "shim/git"), 0o755)
base = [sys.executable, "-m", "dotenv", "-f", ".env", "run", "--", sys.executable, "-m", "pytest"]
flags = ["-p", "no:randomly", "-p", "no:cacheprovider", "-q"]

if which in ("plain", "both"):
    env = dict(os.environ, PYTHONPATH=tree)
    for n in (1, 2, 3):
        t0 = time.time()
        rc = subprocess.call(base + [FIVE[0], *flags, "--durations=0", f"--junitxml={out}/run{n}.xml"], cwd=tree,
                             env=env, stdout=open(f"{out}/run{n}.log", "w"), stderr=subprocess.STDOUT)
        print(f"plain run{n} rc={rc} wall={time.time()-t0:.1f}s", flush=True)

if which in ("instrumented", "both"):
    for tf in FIVE:
        stem = os.path.basename(tf)[:-3]
        env = dict(os.environ, PYTHONPATH=f"{prof}:{tree}", PATH=f"{prof}/shim:" + os.environ["PATH"],
                   SEL183_PROC_LOG=f"{out}/{stem}.proc.jsonl", SEL183_TEST_LOG=f"{out}/{stem}.tests.jsonl")
        for k in ("SEL183_PROC_LOG", "SEL183_TEST_LOG"):
            if os.path.exists(env[k]):
                os.remove(env[k])
        t0 = time.time()
        rc = subprocess.call(base + [tf, *flags, "-p", "sel183_prof", f"--junitxml={out}/{stem}.instr.xml"],
                             cwd=tree, env=env, stdout=open(f"{out}/{stem}.log", "w"), stderr=subprocess.STDOUT)
        print(f"instrumented {stem} rc={rc} wall={time.time()-t0:.1f}s", flush=True)
print("MEASURE DONE", flush=True)
