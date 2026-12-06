"""SEL-169: CLAUDE.md s15.8 for reach_run.py. Kill the driver with SIGKILL once its first unit has landed, restart the
same command, and assert: every unit has exactly one completed row, no unit that had landed before the kill ran again,
and the reach of each unit equals an uninterrupted run's.

Usage: python check_resume.py <clone> <scratch dir> <unit> <unit> <unit>
"""
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
clone, scratch, units = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
cmd = lambda out: [sys.executable, str(HERE / "reach_run.py"), str(clone), str(out), "--only", *units,  # noqa: E731
                   "--workers", "1"]


def rows(out: Path) -> list:
    p = out / "checkpoint.jsonl"
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


killed = scratch / "killed"
ref = scratch / "reference"
proc = subprocess.Popen(cmd(killed), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
while not rows(killed):
    time.sleep(1)
    if proc.poll() is not None:
        sys.exit("the driver ended before its first unit landed: nothing was killed")
os.killpg(proc.pid, signal.SIGKILL)   # the driver only: its unit runs in its own session and is left orphaned,
# as a real kill leaves it; the restarted driver must stop it (the unit's `pgid` file) before reusing its directory.
proc.wait()
before = {r["unit"] for r in rows(killed)}
subprocess.run(cmd(killed), check=True, stdout=subprocess.DEVNULL)
after = rows(killed)
subprocess.run(cmd(ref), check=True, stdout=subprocess.DEVNULL)
reference = {r["unit"]: r for r in rows(ref)}
per_unit = {}
for r in after:
    per_unit.setdefault(r["unit"], []).append(r)
ok = True
for u in units:
    got = per_unit.get(u, [])
    if len(got) != 1:
        print(f"FAIL {u}: {len(got)} rows")
        ok = False
        continue
    if got[0]["reach"] != reference[u]["reach"]:
        print(f"FAIL {u}: reach differs from the uninterrupted run")
        ok = False
print(f"landed before the kill: {sorted(before)}; rows after resume: {len(after)}; units {len(units)}")
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
