"""SEL-194 read-only wrapper: run a command with cwd in a sibling repository.

Usage: python3 /tmp/sel194/run.py <repo-name> <out-file> -- <argv...>
"""
import subprocess
import sys

repo = sys.argv[1]
out = sys.argv[2]
argv = sys.argv[sys.argv.index("--") + 1:]
cwd = f"/Users/brock/GitHub/{repo}"
p = subprocess.run(argv, cwd=cwd, capture_output=True, text=True)
with open(out, "w") as f:
    f.write(p.stdout)
    if p.stderr:
        f.write("\n--- stderr ---\n" + p.stderr)
    f.write(f"\nEXIT={p.returncode}\n")
print(f"EXIT={p.returncode} lines={len(p.stdout.splitlines())}")
