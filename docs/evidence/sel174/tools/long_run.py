"""SEL-174R ADDENDUM 01 section 1.2: the long run, from every record seldon holds.

Usage: python long_run.py <worktree> <primary checkout> <scratch dir> <out dir>

Three inputs, each as far back as it goes:

1. every `gate_run` event in the primary's event store: per test file, its failures (time, call site) and the gates
   that ran it;
2. every per-test JUnit file the gate recorder left in the primary's `logs/dispatch/` (SEL-094): per test file, its
   test-seconds in each whole or scoped run (summed by SEL-169's `replay.junit_seconds`);
3. every fast-forward merge main's reflog holds: each is planned by the built planner (`gate_plan.plan`, SEL-171's
   selection) at its own commit against the commit before it, with the reach table `seldon.yaml` names. As in SEL-171's
   replay, every merge is planned against the one current table with its staleness checks off: the record of what
   each change touched is git, and the planner is deterministic, so this is "what the selection would have run",
   priced at the table's unit seconds.

The merge loop is checkpointed per merge (CLAUDE.md section 15): one JSON line per merge, flushed and fsynced, keyed by
(merge commit, base, table commit, planner code digest). Re-running the same command resumes; a changed planner or
table re-plans. Progress is printed every `PROGRESS_EVERY` merges. No model call, no test is run: tokens 0.
"""
from __future__ import annotations

import gzip
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

import yaml

WT = Path(sys.argv[1]).resolve()
PRIMARY = Path(sys.argv[2]).resolve()
SCRATCH = Path(sys.argv[3]).resolve()
OUT = Path(sys.argv[4]).resolve()
sys.path.insert(0, str(WT))
from seldon.core import gate_plan as GP  # noqa: E402
from seldon.core import gate_reach as GR  # noqa: E402
from seldon.core.events import read_events  # noqa: E402

#: How often the merge loop says how far it is (merges).
PROGRESS_EVERY = 10
_spec = importlib.util.spec_from_file_location("replay169", WT / "docs/evidence/sel163/tools/replay.py")
R169 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R169)


def git(cwd: Path, *args: str, check: bool = True) -> str:
    r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *args], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise SystemExit(f"git {args}: {r.stderr}")
    return r.stdout.strip()


def merges() -> list:
    """Main's fast-forward merges, oldest first: `(commit, base, when, branch)`; the base is the reflog entry before."""
    lines = git(WT, "reflog", "show", "--date=iso-strict", "--format=%H%x09%gd%x09%gs", "main").splitlines()
    rows = [ln.split("\t") for ln in lines]
    out = []
    for i, (sha, sel, subject) in enumerate(rows):
        if "Fast-forward" not in subject or i + 1 >= len(rows):
            continue
        when = sel[sel.index("{") + 1:sel.rindex("}")]
        branch = subject.split("merge ", 1)[1].split(":", 1)[0] if subject.startswith("merge ") else None
        out.append({"commit": sha, "base": rows[i + 1][0], "when": when, "branch": branch})
    return list(reversed(out))


def gate_records(events: list) -> dict:
    runs = GP.runs(events)
    failures = defaultdict(list)
    ran = defaultdict(int)
    for e in runs:
        q = e.get("payload") or {}
        for f in q.get("failed_files") or []:
            failures[f].append({"at": e.get("timestamp"), "call_site": q.get("call_site"), "tier": q.get("tier"),
                                "branch": q.get("branch")})
        for f in (q.get("tests") or []) if q.get("tier") == "scoped" else []:
            ran[f] += 1
    full = sum(1 for e in runs if (e.get("payload") or {}).get("tier") == "full")
    rows = [{"at": e.get("timestamp"), "call_site": (e.get("payload") or {}).get("call_site"),
             "tier": (e.get("payload") or {}).get("tier"), "outcome": (e.get("payload") or {}).get("outcome"),
             "seconds": (e.get("payload") or {}).get("seconds"),
             "files_selected": (e.get("payload") or {}).get("files_selected"),
             "tests": (e.get("payload") or {}).get("tests") if (e.get("payload") or {}).get("tier") == "scoped" else None,
             "failed_files": (e.get("payload") or {}).get("failed_files") or [],
             "branch": (e.get("payload") or {}).get("branch"), "selection": (e.get("payload") or {}).get("selection")}
            for e in runs]
    return {"runs": rows, "full_runs": full, "failures": dict(failures), "scoped_runs_of": dict(ran)}


def junit_seconds(log_dir: Path) -> dict:
    per_run = []
    for j in sorted(log_dir.glob("*.junit.xml")):
        try:
            per, wall, n = R169.junit_seconds(j)
        except Exception as exc:  # noqa: BLE001 -- a truncated junit (a killed gate) is named and skipped
            per_run.append({"file": j.name, "error": f"{type(exc).__name__}: {exc}"[:200]})
            continue
        per_run.append({"file": j.name, "wall_s": wall, "tests": n, "per_file": {k: round(v, 3) for k, v in per.items()}})
    return {"runs": per_run}


def planner_digest() -> str:
    h = hashlib.sha256()
    for rel in ("seldon/core/gate_plan.py", "seldon/core/gate_reach.py"):
        h.update((WT / rel).read_bytes())
    return h.hexdigest()[:16]


def plan_merges(gcfg: dict, gate_command: str, table, ms: list) -> list:
    ck = OUT / "merges.checkpoint.jsonl"
    digest = planner_digest()
    done = {}
    if ck.is_file():
        for ln in ck.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                done[r["key"]] = r
    GR.load = lambda tree, cmap, fork: (table, [])   # the docstring's counterfactual: one current table
    if not (SCRATCH / ".git").exists():
        git(WT, "clone", "-q", "--shared", "--no-checkout", str(WT), str(SCRATCH))
    t0, n_new = time.monotonic(), 0
    with ck.open("a", encoding="utf-8") as fh:
        for i, m in enumerate(ms, 1):
            key = f"{m['commit']}:{m['base']}:{table.commit}:{digest}"
            if key in done:
                continue
            row = {"key": key, **m}
            try:
                git(SCRATCH, "checkout", "-q", "--detach", "--force", m["commit"])
                p = GP.plan(SCRATCH, gcfg, base=m["base"], gate_command=gate_command, events=[], branch=m["branch"])
                files = sorted(table.units) if p["tier"] == GP.TIER_FULL else p["tests"]
                row.update({"tier": p["tier"], "reason": p["reason"], "changed": p["changed"],
                            "code": any(c.endswith(".py") for c in p["changed"]),
                            "selected": files, "selected_s": round(sum(table.seconds.get(f, 0.0) for f in files), 1),
                            "files_total": p["files_total"],
                            "always": p["always"]})
            except SystemExit as exc:
                row["error"] = str(exc)[:300]
            except GP.GateConfigError as exc:
                row["error"] = f"GateConfigError: {exc}"[:300]
            fh.write(json.dumps(row, sort_keys=True) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
            done[key] = row
            n_new += 1
            if n_new % PROGRESS_EVERY == 0:
                rate = n_new / max(1e-9, time.monotonic() - t0)
                print(f"merges: {i}/{len(ms)} planned ({n_new} this run, {rate:.2f}/s, "
                      f"ETA {(len(ms) - i) / max(rate, 1e-9):.0f} s)", flush=True)
    keyset = {f"{m['commit']}:{m['base']}:{table.commit}:{digest}" for m in ms}
    return [done[k] for k in (f"{m['commit']}:{m['base']}:{table.commit}:{digest}" for m in ms) if k in keyset]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    doc = yaml.safe_load((WT / "seldon.yaml").read_text(encoding="utf-8"))["dispatch"]
    gcfg = GP.load_gate_config(doc["gate"], doc["gate_command"])
    table = GR.read_table(WT / gcfg["coverage_map"]["table"])
    events = read_events(PRIMARY)
    recs = gate_records(events)
    (OUT / "gate_records.json").write_text(json.dumps(recs, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    js = junit_seconds(PRIMARY / "logs" / "dispatch")
    with gzip.open(OUT / "junit_seconds.json.gz", "wt", encoding="utf-8") as fh:
        json.dump(js, fh, sort_keys=True)
    ms = merges()
    rows = plan_merges(gcfg, doc["gate_command"], table, ms)
    with gzip.open(OUT / "merges.json.gz", "wt", encoding="utf-8") as fh:
        json.dump({"table": gcfg["coverage_map"]["table"], "table_commit": table.commit,
                   "table_seconds": {k: v for k, v in sorted(table.seconds.items())},
                   "worktree_head": git(WT, "rev-parse", "HEAD"), "merges": rows}, fh, sort_keys=True)
    print(json.dumps({"gate_runs": len(recs["runs"]), "junits": len(js["runs"]), "merges": len(rows),
                      "errors": sum(1 for r in rows if r.get("error"))}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
