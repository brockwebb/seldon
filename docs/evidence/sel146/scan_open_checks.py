"""SEL-146 Part A step 2: read-only count of the OPEN task files in a project the wider rule would refuse.

Usage: python docs/evidence/sel146/scan_open_checks.py <project_dir> [<project_dir> ...] > out.json

"Open" is `seldon task list`'s default set: ResearchTask nodes in the domain's open states (`open_states`), read from
the project's own graph (its seldon.yaml and .env), each node's `source_file` read from that project's checkout.
Nothing is written: no graph write, no file write, no event.

For each open base task file (not a RESULT, SUBRESULT or ADDENDUM) it reports:
* `refused_now`: `stations.checks_registration_refusal` (SEL-146: every project, the extended reader) refuses it;
* `refused_before`: SEL-110's rule would have: the project names `qc.parts_baseline`, the file is not listed in it,
  its Parts parse, and a check has a hit of SEL-110's kinds (operator, expansion, substitution, pattern);
* the premises, counted apart: SEL-110 already refused a shell premise in every project, so only the three new forms
  are new there.
Only checks are counted for `refused_*`; none of these files is re-read by the dispatcher (AD-038-R48).
"""
import json
import sys
from collections import Counter
from pathlib import Path

from seldon.config import get_neo4j_driver, load_project_config
from seldon.core import stations as S
from seldon.core.artifacts import open_states
from seldon.domain.loader import load_domain_config

NEW_KINDS = {"tilde", "comment", "assignment"}
SKIP = ("_RESULT", "_SUBRESULT", "_ADDENDUM")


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
    named_baseline = bool((config.get("qc") or {}).get("parts_baseline"))
    baseline = S.parts_baseline(root, config) if named_baseline else set()
    out_rows, kinds, missing, no_file = [], Counter(), [], 0
    open_files = 0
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
        open_files += 1
        text = path.read_text(encoding="utf-8", errors="replace")
        hits = {c: S.shell_syntax(c) for c in S.file_checks(text)}
        hits = {c: h for c, h in hits.items() if h}
        parsed = S.parse_parts(text)
        old_hits = {c: [h for h in hs if h["kind"] not in NEW_KINDS] for c, hs in hits.items()}
        refused_before = (named_baseline and rel not in baseline and parsed["declared"] and not parsed["error"]
                          and any(old_hits.values()))
        prem_new = [p["command"] for p in S.parse_premises(text)["premises"] if p["kind"] == "check"
                    and any(h["kind"] in NEW_KINDS for h in S.shell_syntax(p["command"]))]
        if not hits and not prem_new:
            continue
        for hs in hits.values():
            for h in hs:
                kinds[h["kind"]] += 1
        out_rows.append({"file": rel, "task": r["id"], "state": r["state"], "refused_now": bool(hits),
                         "refused_before": refused_before,
                         "checks": {c: [f"{h['word']} ({h['kind']})" for h in hs] for c, hs in hits.items()},
                         "premises_newly_named": prem_new})
    now = [x for x in out_rows if x["refused_now"]]
    return {"project": root.name, "names_parts_baseline": named_baseline, "open_tasks": len(rows),
            "open_tasks_without_source_file": no_file, "open_source_files_missing": missing,
            "open_base_task_files_read": open_files,
            "refused_now": len(now), "refused_before": sum(1 for x in now if x["refused_before"]),
            "newly_refused": sum(1 for x in now if not x["refused_before"]),
            "newly_refused_by_new_kinds_only": sum(
                1 for x in now if all(k.endswith(tuple(f"({n})" for n in NEW_KINDS))
                                      for ws in x["checks"].values() for k in ws)),
            "premise_files_newly_named": sum(1 for x in out_rows if x["premises_newly_named"]),
            "check_word_kinds": dict(kinds), "rows": out_rows}


if __name__ == "__main__":
    print(json.dumps([scan(Path(p).resolve()) for p in sys.argv[1:]], indent=1))
