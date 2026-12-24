"""Print `open_without.md`: every open filing with no recorded `filed_by`, per repository of factory's portfolio.

Read only. Run from seldon's checkout, factory's as the argument:
    python -m dotenv -f .env run -- env PYTHONPATH=. python docs/evidence/filed_by/open_without.py ../factory
"""
from __future__ import annotations

import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from seldon.config import get_neo4j_driver, load_project_config

ENDED = ("completed", "verified", "superseded", "withdrawn", "rejected")
QUERY = ("MATCH (t:ResearchTask) WHERE coalesce(t.task_kind, 'task') {op} 'filing' "
         "RETURN t.artifact_id AS id, t.source_file AS f, t.state AS st, t.filed_by AS by ORDER BY t.created_at")


def rows(root: Path, op: str) -> list:
    config = load_project_config(root)
    driver = get_neo4j_driver(config)
    try:
        with driver.session(database=config["neo4j"]["database"]) as s:
            return s.run(QUERY.format(op=op)).data()
    finally:
        driver.close()


def main(factory: Path) -> None:
    repos = load_project_config(factory)["portfolio"]["repositories"]
    table, lists = [], []
    for name, rel in repos.items():
        root = (factory / rel).resolve()
        filings = rows(root, "=")
        still_open = [r for r in filings if r["st"] not in ENDED]
        lack = [r for r in still_open if not r["by"]]
        table.append(f"| {name} | {len(filings)} | {sum(not r['by'] for r in filings)} | {len(still_open)} | {len(lack)} |")
        if not lack:
            continue
        # A task whose text names a filing's id is the likeliest one to answer it.
        texts = {(r["f"], r["st"]): (root / r["f"]).read_text(encoding="utf-8", errors="replace")
                 for r in rows(root, "<>") if r["f"] and (root / r["f"]).is_file()}
        lists += [f"\n## {name}\n", "| Filing | From, by its own text | Tasks naming it | File |", "|---|---|---|---|"]
        for r in lack:
            text = (root / r["f"]).read_text(encoding="utf-8", errors="replace")
            # Its title, or the `From` or `Author` line these filings carry instead.
            said = next((n for n in repos if re.search(rf"^(?:# (?:filing from )?|\*\*(?:From|Author):\*\* ){re.escape(n)}", text,
                                                       re.M | re.I)), "?")
            naming = [f"{Path(f).stem.split('_')[1]} ({st})" for (f, st), t in texts.items() if r["id"][:8] in t]
            lists.append(f"| `{r['id'][:8]}` | {said} | {', '.join(naming) or 'none'} | `{r['f']}` |")
    print(f"Read at {datetime.now(timezone.utc):%Y-%m-%dT%H:%MZ} by `open_without.py`, live from each graph.\n")
    print("| Repository | Filings | Without the line | Open | Open without the line |\n|---|---|---|---|---|")
    print("\n".join(table + lists))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
