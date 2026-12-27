"""SEL-335 step 5, read-only: the reading the Stop gate now makes, over sections whose outcome is on the record.

Run from the seldon checkout that holds the code under test:
  python -m dotenv -f .env run -- python docs/evidence/return_judged_before_stop/replay.py [--repos-root ~/GitHub]

It reads each repository's event store, its RESULTs from `main` (SQ-267's two versions from their commits), the
consumers' graphs and their seldon.yaml as they stand now. It writes nothing but stdout. `seldon.core.returns.
judge_return` is called directly: every one of these returns is filed, and the gate does not judge a filed one again.
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
#: seldon SEL-124's merge, the first moment the Stop gate read the section (factory docs/evidence/diag048/since_sel124.txt).
SINCE = "2026-12-04T02:48:47"
SQ267 = "36da6f1a"
SQ267_VERSIONS = {"07636562": "refused", "43749e09": "passes"}
WORKERS = 5


def finishes(root: str) -> list:
    out = []
    for p in sorted(glob.glob(f"{root}/*/seldon_events.jsonl") + glob.glob(f"{root}/*/.git/seldon/events.jsonl")):
        repo = os.path.relpath(p, root).split(os.sep)[0]
        for line in open(p, encoding="utf-8", errors="replace"):
            if '"dispatch_finished"' not in line:
                continue
            e = json.loads(line)
            pl = e.get("payload") or {}
            ret = pl.get("return") or (pl.get("merge") or {}).get("return")
            if e.get("event_type") == "dispatch_finished" and ret and e["timestamp"][:19] >= SINCE:
                out.append({"repo": repo, "at": e["timestamp"][:19], "id": pl["task_id"], "task": pl["source_file"],
                            "status": "refused" if ret.get("refusal") else ret.get("status")})
    return out


def read(job: tuple) -> dict:
    root, f, ref, predicted = job
    from seldon.config import load_project_config
    from seldon.core import returns as RT
    p = Path(root) / f["repo"]
    rel = Path(f["task"])
    result = rel.with_name(f"{rel.stem}_RESULT.md").as_posix()
    row = {**f, "ref": ref, "predicted": predicted}
    try:
        shown = subprocess.run(["git", "show", f"{ref}:{result}"], cwd=p, capture_output=True, text=True, check=True)
        text, config = (p / rel).read_text(encoding="utf-8"), load_project_config(p)
        every = RT.resolve_all(text, p, config)
        section = RT.consumer_section(shown.stdout, RT.consumer_names(every[0]))
        out = RT.judge_return(p, config, every, section, task_text=text, task_rel=f["task"], task_id=f["id"],
                              result_rel=result)
        return {**row, "consumer": every[0].project, "actual": "refused" if out["refusal"] else "passes",
                "words": out["refusal"] or "", "sets": sorted(section["headers"]) if section else []}
    except Exception as exc:                                        # noqa: BLE001 - a row of the table, never lost
        return {**row, "consumer": "?", "actual": "unreadable", "words": f"{type(exc).__name__}: {exc}", "sets": []}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos-root", default=os.path.expanduser("~/GitHub"))
    root = ap.parse_args().repos_root
    every = finishes(root)
    jobs = [(root, f, ref, want) for f in every if f["id"].startswith(SQ267) and f["status"] == "refused"
            for ref, want in SQ267_VERSIONS.items()]
    jobs += [(root, f, "main", "passes") for f in every if f["status"] in ("written", "filed_by_session")]
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = list(pool.map(read, jobs))
    print("| How the return was filed | Predicted | Actual | Sections |\n|---|---|---|---|")
    for (status, want, got), n in sorted(collections.Counter(
            (r["status"], r["predicted"], r["actual"]) for r in rows).items()):
        print(f"| {status} | {want} | {got} | {n} |")
    print("\nHeaders the sections set:", dict(collections.Counter(h for r in rows for h in r["sets"]).most_common()))
    print("\nEvery row whose actual is not `passes`:")
    for r in rows:
        if r["actual"] != "passes":
            print(f"\n- {r['repo']} {r['id'][:8]} at {r['ref']} ({r['task']}), {r['status']}, predicted "
                  f"{r['predicted']}, {r['actual']}: {r['words'][:900]}")


if __name__ == "__main__":
    main()
