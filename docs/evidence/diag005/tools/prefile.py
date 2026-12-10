"""DIAG-005, read-only. Facts the two fix drafts state that no other output holds yet, and what is already filed.

1. Every task file in the nine repositories (not a RESULT) that names `dirty_tree:other`, a residual or catch-all
   class, or an ignore rule for `.DS_Store`, with its state in that repository's store when it is registered.
2. seldon: the tests that exercise `project_new.ignore_step`, and what `seldon project new` says of a re-run.
3. factory: where `path_class` and the `other` key are read (scripts and tests), the per-task ceiling, and the
   `stuck:dirty_tree:other` disposition as lessons.yaml holds it.
4. The highest SEL and FAC task numbers on the primaries.

Writes stdout only.
"""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
REPOS = ["seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory"]
PAT = re.compile(r"dirty_tree:other|residual (class|bucket|bin)|catch-all|catch all class|DS_Store", re.I)


def store_of(repo):
    for c in (ROOT / repo / ".git" / "seldon" / "events.jsonl", ROOT / repo / "seldon_events.jsonl"):
        if c.exists():
            return c


def states(repo):
    """source_file -> last state, from artifact_created / artifact_state_changed lines."""
    ids, state = {}, {}
    store = store_of(repo)
    if store is None:
        return {}
    with open(store, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"artifact_created"' not in line and '"artifact_state_changed"' not in line:
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            p = e.get("payload") or {}
            props = p.get("properties") or {}
            aid = p.get("artifact_id") or p.get("id") or ""
            if e["event_type"] == "artifact_created" and props.get("source_file"):
                ids[aid] = props["source_file"]
                state[aid] = props.get("state", "proposed")
            elif e["event_type"] == "artifact_state_changed" and aid in ids:
                state[aid] = p.get("to_state") or p.get("new_state") or state[aid]
    return {ids[a]: state[a] for a in ids}


print("1. task files (not RESULTs) naming the residual class or a .DS_Store rule")
for repo in REPOS:
    d = ROOT / repo / "cc_tasks"
    if not d.is_dir():
        continue
    st = None
    for p in sorted(d.glob("*.md")):
        if "_RESULT" in p.name:
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        hits = [ln.strip()[:170] for ln in text.splitlines() if PAT.search(ln)]
        if not hits:
            continue
        if st is None:
            st = states(repo)
        base = re.sub(r"_ADDENDUM_.*$", "", p.stem) + ".md"
        print(f" {repo}: {p.name[:110]} | state {st.get('cc_tasks/' + base, 'not registered or not found')} | "
              f"{len(hits)} line(s)")
        print(f"      {hits[0]}")

print("\n2. seldon: tests naming ignore_step or SESSION_STATE_LINE; project new on a re-run")
seldon = ROOT / "seldon"
r = subprocess.run(["grep", "-rln", "-E", "ignore_step|SESSION_STATE_LINE|_tracked_ignore_rule", "tests", "seldon"],
                   cwd=seldon, capture_output=True, text=True)
print("   " + "\n   ".join(r.stdout.split()))
src = (seldon / "seldon/core/project_new.py").read_text()
m = re.search(r'^"""(.*?)"""', src, re.S)
if m:
    for ln in m.group(1).splitlines():
        if re.search(r"re-?run|idempot|again|already", ln, re.I):
            print("   module docstring: " + ln.strip()[:200])
for n, ln in enumerate(src.splitlines(), 1):
    if "ignore_step(" in ln or "def run(" in ln or "def project_new(" in ln:
        print(f"   project_new.py:{n}: {ln.strip()[:160]}")

print("\n3. factory: readers of path_class and of the `other` key; the ceiling; the disposition")
factory = ROOT / "factory"
r = subprocess.run(["grep", "-rn", "-E", r"path_class\(|dirty_tree:other|dirty_path_classes", "scripts", "tests",
                    "--include=*.py", "--include=*.yaml"], cwd=factory, capture_output=True, text=True)
for ln in r.stdout.splitlines()[:40]:
    print("   " + ln[:210])
for n, ln in enumerate((factory / "scripts/coordinator_tick.yaml").read_text().splitlines(), 1):
    if re.search(r"filed_task_max_tokens|per_task", ln):
        print(f"   scripts/coordinator_tick.yaml:{n}: {ln.strip()[:170]}")

print("\n4. highest task numbers on the primaries")
for repo, code in (("seldon", "SEL"), ("factory", "FAC")):
    nums = sorted({int(m.group(1)) for p in (ROOT / repo / "cc_tasks").glob("*.md")
                   for m in [re.search(rf"_{code}-(\d+)[A-Z]?\d*_", p.name)] if m})
    print(f"   {repo}: highest {code}-{nums[-1]}")
