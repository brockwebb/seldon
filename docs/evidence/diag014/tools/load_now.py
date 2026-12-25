"""DIAG-014: what the machine is running at this moment, grouped: one reading of `ps`, nothing written or signalled.

    /opt/anaconda3/bin/python docs/evidence/diag014/tools/load_now.py

Prints the load averages and the core count, then every process using CPU grouped by what it is (a dispatched
session's CLI, a pytest run, a git command, a dispatcher pass, the tick's pages build, ...) with the count, the summed
%CPU and the number in a runnable state, and under each group the repositories its command lines name.
"""
from __future__ import annotations

import os
import re
import subprocess
from collections import defaultdict

GROUPS = [
    ("a session's CLI (claude -p)", re.compile(r"claude-cli/.*/claude |/claude -p ")),
    ("pytest", re.compile(r"pytest|py\.test")),
    ("git", re.compile(r"(^|/)git( |$)|git-core/")),
    ("a dispatcher pass or supervisor (seldon dispatch)", re.compile(r"seldon(\.cli)? dispatch|-m seldon dispatch")),
    ("other seldon command", re.compile(r"-m seldon |/seldon ")),
    ("the tick's pages build (factory_pages.py)", re.compile(r"factory_pages\.py")),
    ("squiddy", re.compile(r"squiddy")),
    ("gitleaks", re.compile(r"gitleaks")),
    ("other python", re.compile(r"python")),
    ("neo4j or java", re.compile(r"neo4j|java")),
]
REPO_RE = re.compile(r"/Users/brock/GitHub/([A-Za-z0-9_.-]+)")
TASK_RE = re.compile(r"\.seldon/tmp/([A-Z]+-[0-9A-Z]+)-")


def main() -> int:
    out = subprocess.run(["ps", "-Ao", "pid=,pcpu=,state=,command="], capture_output=True, text=True, check=True).stdout
    groups = defaultdict(lambda: {"n": 0, "cpu": 0.0, "run": 0, "where": defaultdict(int)})
    total = 0.0
    for line in out.splitlines():
        parts = line.split(None, 3)
        if len(parts) < 4:
            continue
        _, cpu, state, cmd = parts
        try:
            cpu = float(cpu)
        except ValueError:
            continue
        total += cpu
        name = next((g for g, rx in GROUPS if rx.search(cmd)), "everything else")
        g = groups[name]
        g["n"] += 1
        g["cpu"] += cpu
        g["run"] += 1 if state.startswith("R") else 0
        for key in set(TASK_RE.findall(cmd)) or set(REPO_RE.findall(cmd)):
            g["where"][key] += 1
    print(f"load averages (1, 5, 15 min): {', '.join(f'{x:.1f}' for x in os.getloadavg())}; cores: {os.cpu_count()}; "
          f"summed %CPU of all processes: {total:.0f}")
    print("\ngroup | processes | summed %CPU | runnable now | what their command lines name")
    for name, g in sorted(groups.items(), key=lambda kv: -kv[1]["cpu"]):
        where = ", ".join(f"{k} {v}" for k, v in sorted(g["where"].items(), key=lambda kv: -kv[1])[:8])
        print(f"{name} | {g['n']} | {g['cpu']:.0f} | {g['run']} | {where}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
