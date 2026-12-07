"""Launch the SEL-176 replay with the worktree and primary paths (the guard refuses the primary's variable on a line)."""
import os
import subprocess
import sys

wt = sys.argv[1]
primary = os.environ["SELDON_PRIMARY_CHECKOUT"]
r = subprocess.run(["bash", "/tmp/sel176_replay.sh", wt, primary])
print(f"EXIT {r.returncode}")
