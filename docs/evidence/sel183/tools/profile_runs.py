"""SEL-183 Part B step 1: run tests/test_dispatch_launch.py alone, serially, three times with --durations=0 and JUnit.

Also counts child processes per test by wrapping: each run writes JUnit to /tmp/sel183/runN.xml.
Usage: python profile_runs.py <worktree>
"""
import os
import subprocess
import sys
import time

tree = sys.argv[1]
env = dict(os.environ)
env["PYTHONPATH"] = tree
for n in (1, 2, 3):
    t0 = time.time()
    rc = subprocess.call(
        [sys.executable, "-m", "dotenv", "-f", ".env", "run", "--", sys.executable, "-m", "pytest",
         "tests/test_dispatch_launch.py", "-p", "no:randomly", "-p", "no:cacheprovider", "-q",
         "--durations=0", f"--junitxml=/tmp/sel183/run{n}.xml"],
        cwd=tree, env=env, stdout=open(f"/tmp/sel183/run{n}.log", "w"), stderr=subprocess.STDOUT)
    print(f"run{n} rc={rc} wall={time.time()-t0:.1f}s", flush=True)
