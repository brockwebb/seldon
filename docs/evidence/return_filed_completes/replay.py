"""SEL-328 replay: the pass's act over a copy of squiddy's store, and R41's new reading over every blocked task.

Run from the repository: `python -m dotenv -f .env run -- python docs/evidence/return_filed_completes/replay.py <empty directory>`

squiddy is cloned (`--shared`, no hooks run) and its store copied; the copy's graph is a database of this script's own,
filled from the held tasks and their filings, and dropped at the end. The real repositories and graphs are only read:
squiddy's and the consumers' sessions are opened READ, and git is told to take no optional lock.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

os.environ["GIT_OPTIONAL_LOCKS"] = "0"
sys.path.insert(0, os.getcwd())
from seldon.commands import dispatch_worktree as W  # noqa: E402
from seldon.config import get_neo4j_driver, load_project_config  # noqa: E402
from seldon.core import completion_gate as CG  # noqa: E402
from seldon.core.events import read_events  # noqa: E402
from seldon.domain.loader import load_domain_config  # noqa: E402
import seldon  # noqa: E402

GITHUB = Path(os.environ["SELDON_PRIMARY_CHECKOUT"]).parent
STORES = ("seldon", "squiddy", "factory", "critical-thinking-ai", "hazbrief-mcp", "aacps-ai-policy", "arnold",
          "ai-readiness-kg", "slosh-pipe")
DB = "seldontestsel328replay"
root = Path(sys.argv[1])
assert root.is_dir() and not list(root.iterdir()), "give an empty directory"


def git(p, *a):
    return subprocess.run(["git", "-C", str(p), *a], check=True, capture_output=True, text=True).stdout.strip()


# ------------------------------------------------------------------ 1. the act, on the copy
live, copy = GITHUB / "squiddy", root / "squiddy"
subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(live), str(copy)], check=True)
git(copy, "checkout", "-q", "main", "--", "cc_tasks", "seldon.yaml")
git(copy, "symbolic-ref", "HEAD", "refs/heads/main")
shutil.copy(live / "seldon_events.jsonl", copy / "seldon_events.jsonl")
(copy / ".venv").symlink_to(live / ".venv")   # the block names its interpreter; nothing is run with it
(root / "critical-thinking-ai").symlink_to(GITHUB / "critical-thinking-ai")
live_cfg = load_project_config(live)
cfg = yaml.safe_load((copy / "seldon.yaml").read_text())
cfg["neo4j"]["database"] = DB
(copy / "seldon.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
cfg = load_project_config(copy)
driver = get_neo4j_driver(live_cfg)
with driver.session(database=live_cfg["neo4j"]["database"], default_access_mode="READ") as s:
    rows = [(list(r["l"]), dict(r["p"])) for r in s.run(
        "MATCH (t:ResearchTask {state: 'blocked'}) WHERE t.block_reason CONTAINS 'return_unfiled' "
        "OPTIONAL MATCH (f:ResearchTask) WHERE any(a IN split(coalesce(t.answers_external, ''), ',') "
        "WHERE trim(a) = 'squiddy:' + f.artifact_id) "
        "UNWIND [t, f] AS n WITH DISTINCT n WHERE n IS NOT NULL RETURN labels(n) AS l, properties(n) AS p")]
with driver.session(database="system") as s:
    s.run(f"CREATE DATABASE {DB} IF NOT EXISTS WAIT").consume()
try:
    with driver.session(database=DB) as s:
        for labels, props in rows:
            s.run(f"CREATE (n:{':'.join(labels)}) SET n = $p", p=props).consume()
    before = len(read_events(copy))
    dc = load_domain_config(Path(seldon.__file__).parent / "domain" / "research.yaml")
    acted = W.complete_returned(copy, cfg, driver, DB, dc, None, {"branch": "main"})
    with driver.session(database=DB) as s:
        after = {r["id"]: dict(r) for r in s.run(
            "MATCH (t:ResearchTask) RETURN t.artifact_id AS id, t.name AS name, t.state AS state, "
            "t.completion_evidence AS evidence, t.completion_merge AS merge, t.closed_by_task AS closed_by")}
    print("## the act on the copy")
    print(json.dumps(acted, indent=1))
    for _labels, props in rows:
        a = after[props["artifact_id"]]
        print(f"- {props['artifact_id'][:8]} {str(a['name'])[:60]}: {props['state']} -> {a['state']}"
              f" evidence={a['evidence']} merge={str(a['merge'])[:12]} closed_by={a['closed_by']}")
    print(f"- lines the act wrote to the copied store: {len(read_events(copy)) - before}")
finally:
    with driver.session(database="system") as s:
        s.run(f"DROP DATABASE {DB} IF EXISTS").consume()

# ------------------------------------------------------------------ 2. every blocked task whose finish records a merge
print("\n## every task blocked now whose newest finish records a merge")
for name in STORES:
    p = GITHUB / name
    if not (p / "seldon.yaml").is_file():
        print(f"- {name}: no seldon.yaml")
        continue
    events = read_events(p)
    state = {}
    for e in events:
        q = e.get("payload") or {}
        if e.get("event_type") == "artifact_state_changed":
            state[q.get("artifact_id")] = q.get("to_state")
    main = ((load_project_config(p).get("dispatch") or {}).get("branch")) or "main"
    found = 0
    for tid in [t for t, st in state.items() if st == "blocked"]:
        props, why = CG.merged_finish(p, main, events, tid)
        if props or why:
            found += 1
            print(f"- {name} {tid[:8]}: {'admitted on ' + props['completion_evidence'] if props else 'refused: ' + why}")
    print(f"- {name}: {len(events)} events, {sum(s == 'blocked' for s in state.values())} blocked, {found} with a merge")
driver.close()
