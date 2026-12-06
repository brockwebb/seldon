"""Run every step script in this folder and save each one's output beside it as `<script>.out.txt`.

    python docs/reviews/2026-12-06_after_action/evidence/run_all.py [script.py ...]

Read only against the four repositories; writes only into this folder. Each output file starts with the UTC time of
the run, because the stores keep growing: a later run reads a later record and can differ outside the fixed window.
"""
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

here = Path(__file__).parent
names = sys.argv[1:] or sorted(p.name for p in here.glob("s[0-9]*_*.py"))
for n in names:
    r = subprocess.run([sys.executable, str(here / n)], capture_output=True, text=True)
    head = f"# {n} run at {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}; exit {r.returncode}\n"
    (here / (Path(n).stem + ".out.txt")).write_text(head + r.stdout + (("\n# stderr\n" + r.stderr) if r.stderr.strip() else ""))
    print(n, "exit", r.returncode, "lines", len(r.stdout.splitlines()))
