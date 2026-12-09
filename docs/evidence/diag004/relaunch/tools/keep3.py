"""DIAG-004 relaunch: the outputs written after `keep2.py` ran (it is not run again, so the counts the RESULT quotes
stay the ones in the files), and the scripts used to lint and file the third fix."""
import shutil
import subprocess
import sys
from pathlib import Path

SRC = Path("/tmp/diag004r")
DST = Path(sys.argv[1]) / "docs" / "evidence" / "diag004" / "relaunch"
PY = "/opt/anaconda3/bin/python"
RUNS = [
    ("exclude_stat.py", [], "exclude_files.txt"),
    ("station.py", ["seldon", "6289801f"], "sel211_as_registered.txt"),
]
for script, args, out in RUNS:
    shutil.copy(SRC / script, DST / "tools" / script)
    r = subprocess.run([PY, str(SRC / script), *args], capture_output=True, text=True, timeout=540)
    head = f"$ python tools/{script} {' '.join(args)}".rstrip() + f"\n(exit {r.returncode})\n\n"
    body = "\n".join(line[:400] for line in r.stdout.splitlines()) + "\n"
    (DST / out).write_text(head + body + (("\n[stderr]\n" + r.stderr[-2000:]) if r.stderr.strip() else ""))
    print(out, r.returncode, len(r.stdout.splitlines()), "lines")
for script in ("prefile3.py", "file3.py", "keep3.py", "logs_named.py"):
    shutil.copy(SRC / script, DST / "tools" / script)
