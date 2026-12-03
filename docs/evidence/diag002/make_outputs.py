#!/usr/bin/env python3
"""DIAG-002 evidence: run each probe of this directory and keep its output beside it (reads only; zero tokens).

    python docs/evidence/diag002/make_outputs.py <factory checkout> <now, ISO-8601>
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    factory, now = sys.argv[1], sys.argv[2]
    runs = {
        "breakdown.txt": ["breakdown.py", str(HERE / "silent_intervals_rows.csv")],
        "probe_running.txt": ["probe_running.py", "--factory", factory, "--now", now, "--repo", "squiddy"],
        "replay_dated_back.txt": ["replay_dated_back.py", "--factory", factory],
        "probe_no_candidate.txt": ["probe_no_candidate.py", "--factory", factory, "--now", now, "--episodes",
                                   str(HERE / "episodes_attributed.csv"), "--show", "40"],
    }
    for out, argv in runs.items():
        r = subprocess.run([sys.executable, str(HERE / argv[0])] + argv[1:], capture_output=True, text=True)
        (HERE / out).write_text(r.stdout + (("\n[stderr]\n" + r.stderr) if r.stderr.strip() else ""))
        print(f"{out}: exit {r.returncode}, {len(r.stdout.splitlines())} lines")
        if r.returncode != 0:
            sys.exit(f"{argv[0]} failed: {r.stderr[-400:]}")


if __name__ == "__main__":
    main()
