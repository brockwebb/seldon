"""SEL-167 Part A step 4: read-only count of the OPEN task files a leading `!` would now have refused at registration.

Usage: python docs/evidence/sel167/scan_open_bang.py <project_dir> [<project_dir> ...] > out.json

It follows SEL-146's scan (`docs/evidence/sel146/scan_open_checks.py`): "open" is `seldon task list`'s default set,
ResearchTask nodes in the domain's open states read from the project's own graph, and each node's `source_file` is
read from that project's checkout. Each open base task file (not a RESULT, SUBRESULT or ADDENDUM) is read with the
same functions registration uses: `stations.file_checks` for its checks, `stations.parse_premises` for its check
premises, and `stations.check_shell_refusal` for the refusal. A row is reported when some command in it now carries
a `bang` word. A project whose graph cannot be read is reported with its error, not skipped.

Nothing is written: no graph write, no file write, no event. Nothing found is refused or edited (AD-038-R48).
"""
import json
import sys
from pathlib import Path

from seldon.config import get_neo4j_driver, load_project_config
from seldon.core import stations as S
from seldon.core.artifacts import open_states
from seldon.domain.loader import load_domain_config

SKIP = ("_RESULT", "_SUBRESULT", "_ADDENDUM")


def _bang(command: str) -> bool:
    return any(h["kind"] == "bang" for h in S.shell_syntax(command))


def scan(root: Path) -> dict:
    config = load_project_config(root)
    domain = load_domain_config(Path(S.__file__).parent.parent / "domain"
                                / f"{config['project'].get('domain', 'research')}.yaml")
    driver = get_neo4j_driver(config)
    try:
        with driver.session(database=config["neo4j"]["database"]) as session:
            rows = session.run("MATCH (t:ResearchTask) WHERE t.state IN $states "
                               "RETURN t.id AS id, t.state AS state, t.source_file AS source_file",
                               states=open_states(domain, "ResearchTask")).data()
    finally:
        driver.close()
    out_rows, missing, no_file, read = [], [], 0, 0
    for r in rows:
        rel = r.get("source_file")
        if not rel:
            no_file += 1
            continue
        if any(s in Path(rel).stem for s in SKIP):
            continue
        path = root / rel
        if not path.is_file():
            missing.append(rel)
            continue
        read += 1
        text = path.read_text(encoding="utf-8", errors="replace")
        checks = [c for c in S.file_checks(text) if _bang(c)]
        premises = [p["command"] for p in S.parse_premises(text)["premises"]
                    if p["kind"] == "check" and _bang(p["command"])]
        if not checks and not premises:
            continue
        out_rows.append({"file": rel, "task": r["id"], "state": r["state"], "bang_checks": checks,
                         "bang_premises": premises,
                         "refusal": S.check_shell_refusal(checks) if checks else None})
    return {"project": root.name, "open_tasks": len(rows), "open_tasks_without_source_file": no_file,
            "open_source_files_missing": missing, "open_base_task_files_read": read,
            "would_be_refused": len(out_rows), "rows": out_rows}


def scan_or_error(root: Path) -> dict:
    try:
        return scan(root)
    except Exception as exc:                                        # noqa: BLE001 - reported per project, not lost
        return {"project": root.name, "error": f"{type(exc).__name__}: {str(exc).splitlines()[0][:300] if str(exc) else ''}"}


if __name__ == "__main__":
    print(json.dumps([scan_or_error(Path(p).resolve()) for p in sys.argv[1:]], indent=1))
