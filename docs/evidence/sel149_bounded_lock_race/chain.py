"""SEL-154 step 2: every tree x condition, one after another (no two conditions load each other)."""
import subprocess
import sys

R = "/tmp/sel154/repro.py"
OUT = "/tmp/sel154/step2.jsonl"
plan = [("/tmp/sel154/main", "main", "alone", 50), ("/tmp/sel154/b145", "b145", "alone", 50),
        ("/tmp/sel154/main", "main", "load", 13), ("/tmp/sel154/b145", "b145", "load", 13),
        ("/tmp/sel154/main", "main", "file", 10), ("/tmp/sel154/b145", "b145", "file", 10)]
for tree, label, mode, n in plan:
    subprocess.run([sys.executable, R, tree, label, mode, str(n), OUT], check=False)
