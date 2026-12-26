"""SEL-320: how long one folder's 32 planted requests take, one child process at a time and two at a time.

    PYTHONPATH=$PWD python docs/evidence/shared_secrets_folder/plants.py

The folder is one that does not exist. Prints the machine's load beside each time, since the time follows it."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from seldon.core import controls as C

FOLDER = "/nonexistent/seldon-guarded"
with tempfile.TemporaryDirectory() as d:
    cwd = Path(d).resolve()
    hook = f"{sys.executable} -P -m seldon dispatch tool-gate --project {cwd} --network-held --deny-path {FOLDER}"
    for label, run in (("one at a time", subprocess.run), (f"{C.PLANTS_AT_ONCE} at a time", None)):
        t = time.time()
        rows = C.guard_controls(hook, [FOLDER], cwd, run=run)
        held = sum(bool(r["refused"]) for r in rows)
        gaps = sum(r["refused"] is False and bool(r.get("known_gap")) for r in rows)
        print(f"{label}: {time.time() - t:.1f} s for {len(rows)} plants ({held} held, {gaps} known gaps); "
              f"load {os.getloadavg()[0]:.0f} on {os.cpu_count()} cores")
