"""DIAG-006, read-only. Every `dispatch_finished` / `merge_blocked` / `regate_red` in the nine registered
repositories' event stores, each laid beside:

- the `gate_run` record its block names (tier, every plan reason, tests run, seconds, failed files, the machine's
  load at start and end, base, call site);
- the gate's log in the repository's `logs/dispatch/` where it still exists: pytest's counts line and each
  `FAILED` / `ERROR` line of the short summary (the test id and the first words of its message);
- `seldon.core.gate_plan.red_class` over the records before the block (main's / the branch's / unshared /
  unclassed), with what the branch changed read by `git diff --name-only <base>...<commit>`;
- what was recorded next for the task (a redrive, a launch, a finish, a state change) and who wrote it, the
  outcome of the task's next round, and the task's state at the end of the store.

Writes only the JSON path given. Run from the worktree root so `seldon` is this branch's:
    PYTHONPATH=$(pwd -P) /opt/anaconda3/bin/python docs/evidence/diag006/tools/blocks.py <out.json>
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from seldon.core import gate_plan as GP

ROOT = Path("/Users/brock/GitHub")
REPOS = ["seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory"]
WINDOW_S = 86400
TABLE_WORDS = ("coverage_map_stale", "coverage_map_missing", "coverage_map_unreadable")
CODE = re.compile(r"\d{4}-\d{2}-\d{2}_([A-Z]+-[0-9A-Za-z]+(?:-F\d+)?)_")


def _ts(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


def store(root: Path):
    for p in (root / ".git" / "seldon" / "events.jsonl", root / "seldon_events.jsonl"):
        if p.is_file():
            return p
    return None


def read(path: Path):
    out, bad = [], 0
    for n, line in enumerate(path.open(encoding="utf-8", errors="replace"), 1):
        if not line.strip():
            continue
        try:
            e = json.loads(line)
        except ValueError:
            bad += 1
            continue
        if isinstance(e, dict):
            e["timestamp"] = e.get("timestamp") or ""
            e["_line"] = n
            out.append(e)
    out.sort(key=lambda e: e["timestamp"])
    return out, bad


def git(root: Path, *a):
    return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)


def changed(root: Path, rp: dict):
    for a, b, three in ((rp.get("base"), rp.get("commit"), True), (rp.get("fork"), rp.get("commit"), False)):
        if a and b:
            r = git(root, "diff", "--name-only", f"{a}...{b}") if three else git(root, "diff", "--name-only", a, b)
            if r.returncode == 0:
                return [x for x in r.stdout.splitlines() if x]
    return None


def log_summary(root: Path, log_path: str | None):
    """pytest's last counts line and the short summary's FAILED/ERROR lines, from the gate's own log."""
    if not log_path:
        return {"log": None}
    p = root / log_path
    if not p.is_file():
        return {"log": log_path, "exists": False}
    text = p.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    failed = [ln.strip()[:400] for ln in lines if re.match(r"^(FAILED|ERROR) \S", ln.strip())]
    counts = [ln.strip("= ").strip()[:200] for ln in lines
              if re.search(r"\b\d+ (passed|failed|error|errors)\b.* in [\d.]+s", ln)]
    return {"log": log_path, "exists": True, "bytes": len(text), "failed_lines": failed[:60],
            "failed_line_count": len(failed), "counts": counts[-1] if counts else None,
            "tail": [ln[:300] for ln in lines[-6:]] if not failed else None}


def names(events):
    out = {}
    for e in events:
        p = e.get("payload") or {}
        if e.get("event_type") == "artifact_created" and p.get("artifact_type") == "ResearchTask":
            out[p.get("artifact_id")] = (p.get("properties") or {}).get("name") or p.get("name")
    return out


def later(events, i, task_id):
    """Everything recorded for the task after the block, shortened."""
    acts = []
    for e in events[i + 1:]:
        p = e.get("payload") or {}
        et = e.get("event_type")
        if p.get("task_id") == task_id and et in ("dispatch_redrive", "dispatch_launched", "dispatch_finished",
                                                  GP.EVENT_MAIN_RED_REGATED, "dispatch_stuck", "worktree_kept"):
            m = p.get("merge") or {}
            acts.append({"at": e["timestamp"], "what": et, "actor": e.get("actor"), "by": p.get("by"),
                         "outcome": p.get("outcome"), "merge_reason": m.get("reason"),
                         "reason": p.get("reason") or p.get("criterion")})
        elif et == "artifact_state_changed" and p.get("artifact_id") == task_id:
            acts.append({"at": e["timestamp"], "what": f"state {p.get('from_state')} -> {p.get('to_state')}",
                         "actor": e.get("actor"), "authority": e.get("authority")})
    return acts


def replay(repo: str):
    root = ROOT / repo
    path = store(root)
    if path is None:
        return {"store": None, "blocks": []}
    events, bad = read(path)
    nm = names(events)
    runs = {e.get("event_id"): e for e in events if e.get("event_type") == GP.EVENT_GATE_RUN}
    rows = []
    for i, e in enumerate(events):
        p = e.get("payload") or {}
        merge = p.get("merge") or {}
        if not (e.get("event_type") == "dispatch_finished" and p.get("outcome") == "merge_blocked"
                and merge.get("reason") == "regate_red"):
            continue
        t = e["timestamp"]
        gate = merge.get("gate") or {}
        src = p.get("source_file") or ""
        m = CODE.search(src)
        row = {"repo": repo, "line": e["_line"], "at": t, "task_id": p.get("task_id"),
               "code": m.group(1) if m else None, "name": nm.get(p.get("task_id")), "source_file": src,
               "attempt": merge.get("attempt"), "evidence_gate": bool(merge.get("evidence_gate")),
               "overlap_files": merge.get("files"), "block_red_class": merge.get("red_class"),
               "block_main_red": merge.get("main_red"), "block_base": merge.get("base"),
               "gate": {k: gate.get(k) for k in ("tier", "reason", "seconds", "exit_code", "timed_out", "log_path",
                                                 "gate_run")}}
        row["log"] = log_summary(root, gate.get("log_path"))
        run = runs.get(gate.get("gate_run"))
        if run is None:
            row["run"] = None
            row["class"] = "no_gate_record"
        else:
            rp = run["payload"]
            reasons = rp.get("reasons") or [rp.get("reason")]
            row["run"] = {"line": run["_line"], "tier": rp.get("tier"), "reasons": reasons,
                          "table_reason": [x for x in reasons if x and any(w in x for w in TABLE_WORDS)],
                          "tests_run": rp.get("tests_run"), "seconds": rp.get("seconds"),
                          "failed_files": rp.get("failed_files") or [], "call_site": rp.get("call_site"),
                          "load1_start": rp.get("load1_start"), "load1_end": rp.get("load1_end"),
                          "cpu_count": rp.get("cpu_count"), "base": rp.get("base"), "commit": rp.get("commit"),
                          "files_selected": rp.get("files_selected"), "files_total": rp.get("files_total"),
                          "outcome": rp.get("outcome"), "exit_code": rp.get("exit_code"),
                          "timed_out": rp.get("timed_out")}
            writes = changed(root, rp)
            before = events[:i]
            cls = GP.red_class(before, task_id=p.get("task_id"), failed_files=rp.get("failed_files"),
                               writes=writes or [], base=rp.get("base"), at=_ts(t), window_s=WINDOW_S,
                               closure=GP.main_red(before))
            row["class"] = cls["class"]
            row["class_why"] = cls.get("why")
            row["writes"] = writes if writes is None else writes[:40]
            row["writes_count"] = None if writes is None else len(writes)
        acts = later(events, i, p.get("task_id"))
        row["later"] = acts[:14]
        row["next_act"] = next((a for a in acts if not a["what"].startswith("state ") or "-> blocked" not in a["what"]),
                               None)
        row["next_finish"] = next((a for a in acts if a["what"] == "dispatch_finished"), None)
        states = [a for a in acts if a["what"].startswith("state ")]
        row["last_state"] = states[-1]["what"].split("-> ")[-1] if states else None
        rows.append(row)
    return {"store": str(path), "unparsed_lines": bad, "events": len(events), "blocks": rows}


def main(argv):
    out = Path(argv[1])
    res = {"ran_at": datetime.utcnow().isoformat() + "Z", "repos": {r: replay(r) for r in REPOS}}
    out.write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")
    for r, v in res["repos"].items():
        print(f"{r}: store={v.get('store')} unparsed={v.get('unparsed_lines')} blocks={len(v['blocks'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
