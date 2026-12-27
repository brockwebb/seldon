"""SEL-342 item 4: every filing left open although a finished or superseded task answered it. Read-only.

    python -m dotenv -f .env run -- python docs/evidence/filing_closes_every_way/survey.py <directory of checkouts>

Reads each repository beside this one that holds a seldon.yaml (one graph is read once), and prints JSON: per
repository, how many tasks answer a filing, and each `(answering task, filing)` pair whose filing is still open while
the task is `completed`, `verified` or `superseded`. What a task answers is `answers_external` and what its file's
`**Answers:**` header resolves to. It also counts the open filings that name nobody to return to.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from seldon.config import get_neo4j_driver, load_project_config
from seldon.core import cross_project as X
from seldon.core import returns as RT

ENDED = ("completed", "verified", "superseded")
OPEN = ("proposed", "accepted", "in_progress", "blocked")
TASKS = ("MATCH (t:Artifact:ResearchTask) OPTIONAL MATCH (t)-[:SUPERSEDED_BY]->(x) "
         "RETURN t.artifact_id AS id, t.state AS state, t.source_file AS file, t.answers_external AS answers, "
         "t.task_kind AS kind, t.filed_by AS filed_by, t.description AS what, "
         "collect(x.artifact_id + ' ' + coalesce(x.state, '')) AS by")


def named_by_header(root: Path, config: dict, row: dict) -> tuple:
    """The qualified ids the task file's header resolves to, and why it does not when it does not."""
    path = root / (row["file"] or "")
    if not row["file"] or not path.is_file():
        return [], None
    try:
        return [a.qualified for a in RT.resolve_all(path.read_text(encoding="utf-8", errors="replace"), root, config)], None
    except Exception as exc:                                        # noqa: BLE001  (printed in the row)
        return [], f"{type(exc).__name__}: {exc}"


def survey(root: Path) -> dict:
    config = load_project_config(root)
    driver = get_neo4j_driver(config)
    try:
        with driver.session(database=config["neo4j"]["database"]) as s:
            rows = s.run(TASKS).data()
    finally:
        driver.close()
    out = {"tasks": len(rows), "answering": 0, "left_open": [], "unresolved_headers": [],
           "open_filings": [], "open_filings_with_no_filed_by": []}
    for r in rows:
        if r["kind"] == "filing" and r["state"] in OPEN:
            out["open_filings"].append(r["id"][:8])
            if not r["filed_by"]:
                out["open_filings_with_no_filed_by"].append(r["id"][:8])
    for r in rows:
        recorded = [q.strip() for q in (r["answers"] or "").split(",") if q.strip()]
        header, why = named_by_header(root, config, r)
        if why and r["state"] in ENDED:
            out["unresolved_headers"].append({"task": r["id"][:8], "state": r["state"], "why": why[:300]})
        named = list(dict.fromkeys(recorded + header))
        if not named:
            continue
        out["answering"] += 1
        if r["state"] not in ENDED:
            continue
        for q, target in X.read_targets(named, root, config).items():
            if target.state in OPEN or target.state is None:
                out["left_open"].append({
                    "task": r["id"][:8], "task_state": r["state"], "file": r["file"], "superseded_by": r["by"],
                    "filing": q, "filing_state": target.state or target.error or "missing",
                    "recorded": q in recorded, "in_header": q in header})
    return out


def main(parent: Path) -> None:
    seen, out = set(), {}
    for path in sorted(parent.glob("*/seldon.yaml")):
        root = path.parent
        try:
            database = load_project_config(root)["neo4j"]["database"]
            if database in seen:
                continue
            seen.add(database)
            out[root.name] = survey(root)
        except Exception as exc:                                    # noqa: BLE001  (an unreadable graph is a row)
            out[root.name] = {"unreadable": f"{type(exc).__name__}: {str(exc)[:300]}"}
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
