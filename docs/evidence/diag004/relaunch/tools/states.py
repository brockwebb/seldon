"""DIAG-004 relaunch (2026-12-09), read-only. The present state of every task the RESULT names as a fix or a
diagnosis, read from each repository's event store (last `artifact_state_changed`), and whether a RESULT file is on
the primary checkout. Then factory's class lookup as it answers now. Writes stdout only."""
import json
import subprocess
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
WANT = {
    "seldon": ["SEL-149", "SEL-153", "SEL-206", "DIAG-004", "DIAG-005",
               "filing_from_factory_a_serial_projects_dead_supervisor"],
    "factory": ["FAC-321", "FAC-330", "FAC-339", "FAC-341", "DIAG-018",
                "cut_over_in_every_repository", "000205ed"],
}


def store_of(repo):
    for c in (ROOT / repo / ".git" / "seldon" / "events.jsonl", ROOT / repo / "seldon_events.jsonl"):
        if c.exists():
            return c


for repo, wants in WANT.items():
    store = store_of(repo)
    tasks, state, when, extra = {}, {}, {}, {}
    with open(store, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            p = e.get("payload") or {}
            t = e.get("event_type")
            if t == "artifact_created" and p.get("artifact_type") == "ResearchTask":
                props = p.get("properties") or {}
                src = props.get("source_file") or ""
                aid = p.get("artifact_id", "")
                if any(w in src or aid.startswith(w) for w in wants):
                    tasks[aid] = src
                    state[aid] = p.get("to_state") or "proposed"
                    when[aid] = e.get("timestamp", "")[:19]
            elif t == "artifact_state_changed" and p.get("artifact_id") in tasks:
                state[p["artifact_id"]] = p.get("to_state")
                when[p["artifact_id"]] = e.get("timestamp", "")[:19]
            elif t == "dispatch_finished" and p.get("task_id") in tasks:
                m = p.get("merge") or {}
                extra[p["task_id"]] = f"last finish: {p.get('outcome')}" + (f" ({m.get('reason')})" if m.get("reason") else "")
    print(f"\n{repo} ({store.name}):")
    for aid, src in sorted(tasks.items(), key=lambda kv: kv[1]):
        stem = Path(src).stem
        result = (ROOT / repo / "cc_tasks" / f"{stem}_RESULT.md").exists()
        print(f"  {aid[:8]} | {state[aid]} since {when[aid]}Z | RESULT on primary: {result} | {extra.get(aid, '')} | {stem[:100]}")

print("\nfactory `failure_classes.py lookup` now:")
for key in ("kind:refused:dirty_tree", "dirty_tree", "kind:stuck:dirty_tree:other"):
    r = subprocess.run(["/opt/anaconda3/bin/python", "scripts/failure_classes.py", "lookup", key, "--repo", "seldon"],
                       cwd=ROOT / "factory", capture_output=True, text=True, timeout=300)
    print(f"$ failure_classes.py lookup {key} --repo seldon (exit {r.returncode})")
    for line in (r.stdout + r.stderr).splitlines()[:9]:
        print("  " + line[:420])
