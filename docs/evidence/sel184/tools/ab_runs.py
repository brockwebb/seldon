"""SEL-184: the tests that do not reach the probe, A/B, interleaved, to tell the seam's effect from machine load.

A = a `git archive` copy of the commit before the code change (the prediction commit), B = this branch's HEAD. Each
round runs the named tests once in A then once in B (serial, `-p no:randomly`), so load drifts over both alike.
Usage: python ab_runs.py <worktree> <commit A> <out dir> <rounds> <test node id>...
"""
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

tree, commit_a, out, rounds, nodes = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5:]
os.makedirs(out, exist_ok=True)
copies = {}
for side, ref in (("A", commit_a), ("B", "HEAD")):
    d = os.path.join(out, side)
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(d)
    subprocess.run(f"git -C {tree} archive {ref} | tar -x -C {d}", shell=True, check=True)
    shutil.copy(os.path.join(tree, ".env"), os.path.join(d, ".env"))
    copies[side] = d
for r in range(1, rounds + 1):
    for side, d in copies.items():
        junit = os.path.join(out, f"{side}{r}.xml")
        env = dict(os.environ, PYTHONPATH=d, SELDON_PRIMARY_CHECKOUT=d)
        rc = subprocess.call([sys.executable, "-m", "dotenv", "-f", ".env", "run", "--", sys.executable, "-m", "pytest",
                              *nodes, "-q", "-p", "no:randomly", "-p", "no:cacheprovider", f"--junitxml={junit}"],
                             cwd=d, env=env, stdout=open(os.path.join(out, f"{side}{r}.log"), "w"),
                             stderr=subprocess.STDOUT)
        times = {tc.get("name"): float(tc.get("time")) for tc in ET.parse(junit).getroot().iter("testcase")}
        print(f"round {r} {side} rc={rc} " + " ".join(f"{k}={v:.1f}" for k, v in times.items()), flush=True)
print("AB DONE", flush=True)
