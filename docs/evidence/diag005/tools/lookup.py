"""DIAG-005, read-only. factory's register lookup (`scripts/failure_classes.py lookup`) for the class and for the
names a fix filed from this diagnosis would look up, run from factory's checkout as the task says. factory's tree is
compared before and after (`git status --porcelain`), so a lookup that wrote anything is seen.

usage: lookup.py <name>[@<repo>] ...
Writes stdout only.
"""
import subprocess
import sys

FACTORY = "/Users/brock/GitHub/factory"
PY = "/opt/anaconda3/bin/python"


def status():
    return subprocess.run(["git", "-C", FACTORY, "status", "--porcelain"], capture_output=True, text=True).stdout


before = status()
for arg in sys.argv[1:]:
    name, _, repo = arg.partition("@")
    cmd = [PY, "scripts/failure_classes.py", "lookup", name] + (["--repo", repo] if repo else [])
    r = subprocess.run(cmd, cwd=FACTORY, capture_output=True, text=True, timeout=300)
    print(f"$ {' '.join(cmd[1:])}   (exit {r.returncode})")
    for ln in (r.stdout + r.stderr).splitlines():
        print("   " + ln[:1500])
    print()
after = status()
print(f"factory tree changed by the lookups: {before != after}")
