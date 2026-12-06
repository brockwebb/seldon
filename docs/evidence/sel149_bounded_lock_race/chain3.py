"""SEL-154 step 3: the changed test on this task's worktree, under the step-2 conditions."""
import subprocess
import sys

R = "/tmp/sel154/repro.py"
OUT = "/tmp/sel154/step3.jsonl"
WT = "/Users/brock/GitHub/seldon/.claude/worktrees/functional-floating-knuth"
plan = [(WT, "fixed", "load", 50), (WT, "fixed", "alone", 50), (WT, "fixed", "file", 10)]
for tree, label, mode, n in plan:
    subprocess.run([sys.executable, R, tree, label, mode, str(n), OUT], check=False)
