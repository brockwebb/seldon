"""SEL-084 Part B step 1: every governing_unverified refusal in every registered repository's event store, and every
design note or addendum on main with no passing verdict for its current bytes. Read only: nothing is written to any
repository. Prints JSON to stdout."""
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

from seldon.core import prior_art as pa

GITHUB = Path(sys.argv[1])           # the directory holding the primary checkouts
REPOS = ["seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory"]
GOV_RE = re.compile(r"^\*\*Governing:\*\*(.*?)(?=^\*\*[A-Z][^*]*:\*\*|^#|\Z)", re.M | re.S)
PATH_RE = re.compile(r"((?:[\w.\-]+/)*docs/design/[\w.\-/]+\.md)")


def git(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    return r.stdout.strip()


def events(repo):
    p = repo / "seldon_events.jsonl"
    if not p.is_file():
        return []
    out = []
    for ln in p.open(encoding="utf-8", errors="replace"):
        try:
            out.append(json.loads(ln))
        except json.JSONDecodeError:
            continue
    return out


def ledger_rows(repo, config):
    """Every prior_art_verdict row: (ts, note, sha, verdict, addenda shas)."""
    path = pa.verdict_ledger(repo, config)
    rows = []
    if not path.is_file():
        return rows
    for ln in path.open(encoding="utf-8", errors="replace"):
        if pa.VERDICT_EVENT not in ln:
            continue
        e = json.loads(ln)
        p = e.get("payload") or {}
        rows.append({"ts": e.get("ts") or e.get("timestamp") or e.get("created_at"), "note": p.get("note"),
                     "sha": p.get("sha256"), "verdict": p.get("verdict"),
                     "addenda": {a["path"]: a["sha256"] for a in p.get("addenda", [])}})
    return rows


report = {"refusals": [], "unverified": {}, "no_gate": []}
for name in REPOS:
    repo = (GITHUB / name).resolve()
    cfg_path = repo / "seldon.yaml"
    config = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) if cfg_path.is_file() else {}
    gated = isinstance((config or {}).get("prior_art"), dict)
    evs = events(repo)
    ledger = ledger_rows(repo, config) if gated else []
    # Refusals: dispatch_stuck rows (three passes) and held tasks whose terminal reason names the criterion.
    stuck = [e for e in evs if e.get("event_type") == "dispatch_stuck"
             and (e.get("payload") or {}).get("criterion") == "governing_unverified"]
    held = [e for e in evs if e.get("event_type") == "artifact_updated"
            and "governing_unverified" in json.dumps((e.get("payload") or {}).get("properties", {}))]
    seen = {}
    for e in stuck:
        p = e["payload"]
        seen.setdefault(p["task_id"], {"repo": name, "task_id": p["task_id"], "source_file": p.get("source_file"),
                                       "first_seen": p.get("first_seen"), "stuck_at": e["timestamp"]})
    for e in held:
        tid = e["payload"].get("artifact_id")
        r = seen.setdefault(tid, {"repo": name, "task_id": tid, "source_file": None, "first_seen": None,
                                  "stuck_at": None})
        r["terminal_reason"] = (e["payload"].get("properties") or {}).get("terminal_reason")
        r["held_at"] = e["timestamp"]
    for tid, r in seen.items():
        if r["source_file"] is None:
            for e in evs:
                if e.get("event_type") == "artifact_created" and (e.get("payload") or {}).get("artifact_id") == tid:
                    r["source_file"] = (e["payload"].get("properties") or {}).get("source_file")
                    break
        since = r["first_seen"] or r.get("held_at") or ""
        launches = sorted(e["timestamp"] for e in evs if e.get("event_type") == "dispatch_launched"
                          and (e.get("payload") or {}).get("task_id") == tid and e["timestamp"] > since)
        r["launched_after"] = launches[0] if launches else None
        states = [(e["timestamp"], (e.get("payload") or {}).get("to_state") or (e.get("payload") or {}).get("new_state"))
                  for e in evs if e.get("event_type") == "artifact_state_changed"
                  and (e.get("payload") or {}).get("artifact_id") == tid]
        r["states"] = states[-4:]
        notes = []
        sf = r["source_file"]
        if sf and (repo / sf).is_file():
            text = (repo / sf).read_text(encoding="utf-8", errors="replace")
            for block in GOV_RE.findall(text):
                notes += [m for m in PATH_RE.findall(block) if (repo / m[m.find("docs/design/"):]).is_file()]
        r["governing_paths"] = sorted({n[n.find("docs/design/"):] for n in notes})
        r["notes"] = []
        for n in r["governing_paths"]:
            added = git(repo, "log", "--diff-filter=A", "--format=%H %aI %s", "--", n).splitlines()
            vs = [x for x in ledger if x["note"] == n or n in x["addenda"]]
            r["notes"].append({"note": n, "added": added[-1] if added else None,
                               "verdicts": [{"ts": x["ts"], "as": "own" if x["note"] == n else "addendum of " + x["note"],
                                             "sha": (x["sha"] if x["note"] == n else x["addenda"][n])[:12],
                                             "verdict": x["verdict"]} for x in vs]})
        report["refusals"].append(r)
    # Today's census: every file under the design dir, base notes and addenda, outside the baseline, judged as c14
    # would judge it if a task named it.
    if not gated:
        report["no_gate"].append(name)
        continue
    s = pa.settings(repo, config)
    base = pa.baseline(s)
    have = pa.verdicts(repo, config)
    rows = []
    for p in sorted((repo / s.design_dir).rglob("*.md")):
        rel = p.relative_to(repo).as_posix()
        if rel in base:
            continue
        if not git(repo, "ls-files", rel):
            continue
        j = pa.judge(rel, pa._sha(p.read_bytes()), have)
        if not j["ok"]:
            exempt = not pa.is_gated(s, rel)
            ever = rel in have
            added = git(repo, "log", "--diff-filter=A", "--format=%aI %s", "--", rel).splitlines()
            rows.append({"note": rel, "exempt_at_commit": exempt, "ever_verdict": ever,
                         "why": j["why"][:160], "added": added[-1][:140] if added else None})
    report["unverified"][name] = {"count": len(rows), "baseline": len(base), "rows": rows}
json.dump(report, sys.stdout, indent=1)
