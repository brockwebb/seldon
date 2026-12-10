"""SEL-221 step 5: run the changed sel175 file N times in a row, optionally while `--burners` processes each spin one
core (`python -c "while True: pass"`, killed at the end). One line per run (exit, seconds, load1, pytest's summary),
then `EXIT <0 if every run passed>`.

Checkpoint plan (CLAUDE.md s15): each run's line is flushed as it ends, so a killed loop's log shows what ran; re-run
the same command for the runs still owed. No paid calls.

Usage (from the checkout's root, Neo4j not needed):
  python docs/evidence/sel166_landing/repeat.py --runs 20 --log /tmp/sel221_repeat20.log
  python docs/evidence/sel166_landing/repeat.py --runs 5 --burners 4 --log /tmp/sel221_repeat5_loaded.log
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TEST = "tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py"
BURN = "while True: pass"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, required=True)
    ap.add_argument("--burners", type=int, default=0)
    ap.add_argument("--log", type=Path, required=True)
    a = ap.parse_args()
    env = {k: v for k, v in os.environ.items() if k not in ("PYTEST_ADDOPTS", "PYTEST_XDIST_WORKER")}
    burners = [subprocess.Popen([sys.executable, "-c", BURN]) for _ in range(a.burners)]
    passed = 0
    try:
        with a.log.open("w") as log:
            log.write(f"{a.runs} runs of {TEST}, {a.burners} burners, cwd {ROOT}\n")
            log.flush()
            for i in range(1, a.runs + 1):
                t0 = time.monotonic()
                r = subprocess.run([sys.executable, "-m", "pytest", TEST, "-q", "-p", "no:cacheprovider"], cwd=ROOT,
                                   env=env, capture_output=True, text=True)
                tail = [ln for ln in r.stdout.splitlines() if ln.strip()][-1:]
                passed += r.returncode == 0
                log.write(f"run {i}: exit {r.returncode} {time.monotonic() - t0:.1f} s load1 "
                          f"{os.getloadavg()[0]:.2f} | {tail[0] if tail else ''}\n")
                if r.returncode != 0:
                    log.write(r.stdout[-4000:] + "\n")
                log.flush()
            log.write(f"passed {passed}/{a.runs}\nEXIT {0 if passed == a.runs else 1}\n")
    finally:
        for b in burners:
            b.kill()
            b.wait()
    return 0 if passed == a.runs else 1


if __name__ == "__main__":
    sys.exit(main())
