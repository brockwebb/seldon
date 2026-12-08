"""SEL-192: what the logging shim adds to one git call, so the seconds Part A attributes to repeats can be corrected.
Times N calls of `git rev-parse --path-format=absolute --git-common-dir` (the most repeated question) and of
`git --no-optional-locks status --porcelain`, interleaved, through /usr/bin/git and through the shim.
Usage: python shim_overhead.py <repo> [N]
"""
import os
import statistics
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SHIM = os.path.join(HERE, "prof", "shim", "git")
repo, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 200
log = tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False).name
env = {**os.environ, "SEL192_GIT_LOG": log}
questions = (["rev-parse", "--path-format=absolute", "--git-common-dir"],
             ["--no-optional-locks", "status", "--porcelain"])
for q in questions:
    times = {"git": [], "shim": []}
    for _ in range(n):
        for name, prog in (("git", "/usr/bin/git"), ("shim", SHIM)):
            t = time.perf_counter()
            subprocess.run([prog, *q], cwd=repo, env=env, capture_output=True, check=True)
            times[name].append(time.perf_counter() - t)
    g, s = statistics.median(times["git"]), statistics.median(times["shim"])
    print(f"{' '.join(q)}: n={n} median git {g * 1000:.1f} ms, shim {s * 1000:.1f} ms, "
          f"overhead {(s - g) * 1000:.1f} ms; load {os.getloadavg()[0]:.1f}")
os.remove(log)
