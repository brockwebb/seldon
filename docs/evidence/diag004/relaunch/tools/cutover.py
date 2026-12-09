"""DIAG-004 relaunch (2026-12-09), read-only. Which registered repositories still track their event store in the
working tree, and which open task (any repository) names the cut-over for them. Writes stdout only."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
REPOS = ["seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory"]
print("repository | seldon_events.jsonl tracked by git | sealed store at .git/seldon/events.jsonl | max_parallel | lane")
import yaml  # noqa: E402
for repo in REPOS:
    r = subprocess.run(["git", "-C", str(ROOT / repo), "ls-files", "--error-unmatch", "seldon_events.jsonl"],
                       capture_output=True, text=True)
    sealed = (ROOT / repo / ".git" / "seldon" / "events.jsonl").exists()
    try:
        d = (yaml.safe_load((ROOT / repo / "seldon.yaml").read_text()) or {}).get("dispatch") or {}
    except OSError as exc:
        d = {"max_parallel": f"unread: {exc}"}
    print(f"  {repo} | {r.returncode == 0} | {sealed} | {d.get('max_parallel')!r} | {d.get('coordination_lane')!r}")

print("\nopen tasks whose file name or first 40 lines name the event store's cut-over (repository | state | file):")
PAT = re.compile(r"cut.over", re.I)
for repo in REPOS:
    store = next((c for c in (ROOT / repo / ".git" / "seldon" / "events.jsonl", ROOT / repo / "seldon_events.jsonl")
                  if c.exists()), None)
    if store is None:
        continue
    src, state = {}, {}
    with open(store, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"ResearchTask"' not in line:
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            p = e.get("payload") or {}
            if e.get("event_type") == "artifact_created":
                src[p.get("artifact_id")] = (p.get("properties") or {}).get("source_file") or ""
                state[p.get("artifact_id")] = "proposed"
            elif e.get("event_type") == "artifact_state_changed":
                state[p.get("artifact_id")] = p.get("to_state")
    for aid, f in sorted(src.items(), key=lambda kv: kv[1]):
        if state.get(aid) in ("completed", "withdrawn", "superseded", "rejected", "archived") or not f:
            continue
        path = ROOT / repo / f
        head = ""
        if path.exists():
            head = "\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[:40])
        if PAT.search(f) or (PAT.search(head) and re.search(r"event.store|seldon_events", head, re.I)):
            print(f"  {repo} | {state.get(aid)} | {aid[:8]} | {f[:150]}")
