"""What FAC-546 did not cover: every finish since its snapshot (2026-12-22T21:22:39Z) of a task that has an addendum.

Read only. Per finish: how many addenda the launch listed (`criteria.c3.addenda`), which ones the finish says its session was
not given (`addenda_not_given`, SEL-287, recorded from 2026-12-24), and whether the RESULT names an addendum at all.

Usage: PYTHONPATH=. python docs/evidence/addenda_chains/since_fac546.py <GitHub dir>
"""
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from count import REPOS
from seldon.core.events import read_events

SNAPSHOT = "2026-12-22T21:22:39"


def run(job):
    repo = Path(job[0]) / job[1]
    listed, rows = {}, []
    for e in read_events(repo):
        p, kind = e.get("payload") or {}, e.get("event_type")
        if kind == "dispatch_launched":
            listed[p.get("child_session_id")] = ((p.get("criteria") or {}).get("c3") or {}).get("addenda") or []
        elif kind == "dispatch_finished" and e["timestamp"] > SNAPSHOT and p.get("source_file"):
            stem = Path(p["source_file"]).stem
            on_disk = sorted(f.name for f in (repo / "cc_tasks").glob(f"{stem}_ADDENDUM*.md"))
            if not on_disk:
                continue
            result = repo / (p.get("result_path") or "none")
            said = len(re.findall(r"(?i)addend", result.read_text(errors="replace"))) if result.is_file() else None
            rows.append((job[1], e["timestamp"][:16], stem[:70], p.get("outcome"), len(on_disk),
                         len(listed.get(p.get("child_session_id"), [])), p.get("addenda_not_given"), said))
    return rows


def main():
    with ProcessPoolExecutor(8) as pool:
        rows = [r for got in pool.map(run, [(sys.argv[1], r) for r in REPOS]) for r in got]
    print("repo | finished | task | outcome | addenda on disk now | listed at launch | not given | times the RESULT says 'addend'")
    for r in rows:
        print(" | ".join(str(x) for x in r))
    print(len(rows), "finishes;", sum(bool(r[6]) for r in rows), "with an addendum not given;",
          sum(r[5] > 0 and r[3] == "merged" and not r[7] for r in rows), "merged with one listed and the RESULT silent")


if __name__ == "__main__":
    main()
