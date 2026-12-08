"""SEL-192: base against branch, per file, interleaved, then the branch instrumented.

A = a `git archive` copy of commit A (Part A's commit, no code change), B = a copy of commit B (Part B). For each file
the two sides run back to back, plain and serial (`run_files.py plain`), alternating which side goes first, so load
drifts over both alike (SEL-184's method; side-by-side runs are invalid, SEL-187). Then B's five files run
instrumented (`run_files.py instr`), so the calls removed can be counted against Part A's run of the base.
Writes `<out>/EXIT` when everything has finished.
Usage: python ab_files.py <worktree> <commit A> <commit B> <out> <instr files (comma list), or -> <file>... [--detach]
A file named twice runs twice (rounds); each round alternates which side goes first.
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if a != "--detach"]
if "--detach" in sys.argv[1:]:
    subprocess.Popen([sys.executable, os.path.abspath(__file__), *args], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    print("detached")
    sys.exit(0)
tree, ca, cb, out, instr, files = args[0], args[1], args[2], os.path.abspath(args[3]), args[4].split(","), args[5:]
os.makedirs(out, exist_ok=True)
if os.path.exists(f"{out}/EXIT"):
    os.remove(f"{out}/EXIT")
copies = {}
for side, ref in (("A", ca), ("B", cb)):
    d = os.path.join(out, side)
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(d)
    subprocess.run(f"git -C {tree} archive {ref} | tar -x -C {d}", shell=True, check=True)
    shutil.copy(os.path.realpath(os.path.join(tree, ".env")), os.path.join(d, ".env"))
    copies[side] = d
runner = os.path.join(HERE, "run_files.py")
codes = []
for i, tf in enumerate(files):
    order = ("A", "B") if i % 2 == 0 else ("B", "A")
    for side in order:
        codes.append(subprocess.call([sys.executable, runner, copies[side], f"{out}/plain_{side}", "plain", tf]))
if instr != ["-"]:  # "-": the plain rounds only
    codes.append(subprocess.call([sys.executable, runner, copies["B"], f"{out}/instr_B", "instr", *instr]))
with open(f"{out}/EXIT", "w") as f:
    f.write(f"EXIT={max(codes)} codes={codes}\n")
