"""SEL-350: what factory's launch premise (`cost_manager.py status`) read at past moments, and how long that takes now.

    python -P docs/evidence/pass_slower_since_1223/gate_input.py <folder of cost_manager.py> <scratch folder> [--rounds 2]

The premise reads every Claude Code transcript written to since the allowance week opened (`read_transcripts`), every
dispatch log of that week and, to find the week's reset, every dispatch log of the last seven days
(`read_dispatch_logs`, twice). For each moment this links the files last written between the floor and that moment into
<scratch folder> (links only; no file is opened for writing) and times the same functions of the same code on them.
A file written again after a moment is missed there, so the earlier moments are read a little too small.
Only counts, sizes and seconds are printed, never content.
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

#: The moments compared: (name, moment, the opening of its allowance week). The weeks reset on Saturdays at 02:00Z.
MOMENTS = [("12-20 12Z", "2026-12-20T12:00:00+00:00", "2026-12-19T02:00:00+00:00"),
           ("12-22 12Z", "2026-12-22T12:00:00+00:00", "2026-12-19T02:00:00+00:00"),
           ("12-23 12Z", "2026-12-23T12:00:00+00:00", "2026-12-19T02:00:00+00:00"),
           ("12-25 18Z", "2026-12-25T18:00:00+00:00", "2026-12-19T02:00:00+00:00"),
           ("12-26 12Z", "2026-12-26T12:00:00+00:00", "2026-12-26T02:00:00+00:00"),
           ("12-27 12Z", "2026-12-27T12:00:00+00:00", "2026-12-26T02:00:00+00:00")]
GLOB = "logs/dispatch/*.log"


def link(files: list, base: Path, floor: datetime, moment: datetime) -> tuple:
    """Link the files last written in [floor, moment] under `base`; (count, megabytes)."""
    n = size = 0
    for rel, path, st in files:
        if floor.timestamp() <= st.st_mtime <= moment.timestamp():
            to = base / rel
            to.parent.mkdir(parents=True, exist_ok=True)
            if not to.is_symlink():
                to.symlink_to(path)
            n, size = n + 1, size + st.st_size
    return n, round(size / 1e6)


def listing(root: Path, paths) -> list:
    return [(p.relative_to(root), p, p.stat()) for p in paths if p.is_file()]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scripts", type=Path)
    ap.add_argument("scratch", type=Path)
    ap.add_argument("--rounds", type=int, default=2)
    a = ap.parse_args()
    sys.path.insert(0, str(a.scripts.resolve()))
    import bank_statement as bs
    projects, repos = Path.home() / ".claude/projects", Path.home() / "GitHub"
    transcripts = listing(projects, projects.rglob("*.jsonl"))
    logs = listing(repos, repos.glob("*/" + GLOB))
    rows = []
    for i, (name, moment, opened) in enumerate(MOMENTS):
        at, start = datetime.fromisoformat(moment), datetime.fromisoformat(opened)
        t, d = a.scratch / f"t{i}", a.scratch / f"d{i}"
        t.mkdir(parents=True, exist_ok=True)
        d.mkdir(parents=True, exist_ok=True)
        rows.append(dict(moment=name, start=start, week=at - timedelta(days=7), t=t, d=d,
                         transcripts=link(transcripts, t, start, at), logs=link(logs, d, at - timedelta(days=7), at),
                         seconds=[]))
    for _ in range(a.rounds):
        for r in rows:
            began = time.perf_counter()
            bs.read_transcripts(r["t"], r["start"])
            middle = time.perf_counter()
            for floor in (r["week"], r["start"]):
                bs.read_dispatch_logs("all", [r["d"]], "*/" + GLOB, floor)
            r["seconds"].append((round(middle - began, 1), round(time.perf_counter() - middle, 1), round(os.getloadavg()[0])))
    for r in rows:
        print(json.dumps({"moment": r["moment"], "transcripts (files, MB)": r["transcripts"],
                          "7 days of logs (files, MB)": r["logs"], "(transcripts s, logs s, load)": r["seconds"]}))


if __name__ == "__main__":
    main()
