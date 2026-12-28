"""SEL-352 item 7, read only: the merge gates since 2026-12-11 that started after their project's gate settings had
changed on main since their session's launch, and how those ended.

    python docs/evidence/gate_settings_at_start/count.py [--root ~/GitHub] [--since 2026-12-11] > count.md

A gate is a `gate_run` at call site `merge_gate` or `regate`, or a `gate_recorded` (the record made at the merge). Its
session's settings are `seldon.yaml` at the head of main when the process that ran it loaded them; its own are the file
at the `base` it was measured against. Two moments of loading are counted:

- `session`: the newest `dispatch_launched` of the task before the gate. The head of main then is read from main's
  reflog, which says when a commit arrived; a commit's own date can be earlier.
- a gate a pass made for kept work (after a `dispatch_finished` of the same launch) was run by a process that had just
  loaded main's file, so it did not meet the gap. It is counted apart.

Compared as the file declares them, by the five settings a gate now reads from main (`gate_plan.GATE_SETTINGS`).
"""
from __future__ import annotations

import argparse
import bisect
import json
import subprocess
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

import yaml

TYPES = ("dispatch_launched", "dispatch_finished", "gate_run", "gate_recorded")


def ts(raw: str) -> datetime:
    return datetime.fromisoformat(raw.replace("Z", "+00:00"))


def git(repo: Path, *a) -> str:
    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def store(repo: Path) -> Path | None:
    for p in (repo / ".git/seldon/events.jsonl", repo / "seldon_events.jsonl"):
        if p.is_file():
            return p
    return None


def events(path: Path, since: str) -> list:
    out = []
    with path.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if not any(f'"{t}"' in line for t in TYPES):
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            if e.get("event_type") in TYPES and e.get("timestamp", "") >= since:
                out.append(e)
    return sorted(out, key=lambda e: e["timestamp"])


def main_moves(repo: Path, branch: str) -> list:
    out = []
    for line in git(repo, "reflog", "show", "--date=iso-strict", "--format=%H %gd", branch).splitlines():
        sha, sel = line.split(" ", 1)
        out.append((datetime.fromisoformat(sel[sel.index("{") + 1:-1]).astimezone(timezone.utc), sha))
    return sorted(out)


def survey(repo: Path, since: str) -> dict | None:
    s = store(repo)
    if s is None:
        return None
    evs = events(s, "2026-12-01")
    config = yaml.safe_load((repo / "seldon.yaml").read_text(encoding="utf-8")) or {}
    branch = (config.get("dispatch") or {}).get("branch", "main")
    moves = main_moves(repo, branch)
    times = [m[0] for m in moves]

    @lru_cache(None)
    def blob(sha):
        return git(repo, "rev-parse", f"{sha}:seldon.yaml").strip()

    @lru_cache(None)
    def settings(b):
        d = (yaml.safe_load(git(repo, "cat-file", "blob", b)) or {}).get("dispatch") or {}
        return {"gate_command": d.get("gate_command"), "gate_timeout_s": d.get("gate_timeout_s"), "gate": d.get("gate"),
                "gate_record": d.get("gate_record"), "stations.interpreter": (d.get("stations") or {}).get("interpreter")}

    out = {"repo": repo.name, "gates": 0, "by_pass": 0, "unread": 0, "met": []}
    launched, finished = {}, {}
    for e in evs:
        p, kind = e.get("payload") or {}, e["event_type"]
        tid = p.get("task_id")
        if kind == "dispatch_launched":
            launched[tid] = e
            continue
        if kind == "dispatch_finished":
            finished[tid] = e
            continue
        if e["timestamp"] < since or (kind == "gate_run" and p.get("call_site") not in ("merge_gate", "regate")):
            continue
        gate = p.get("gate") or {}
        out["gates"] += 1
        ln = launched.get(tid)
        fin = finished.get(tid)
        if ln and fin and fin["timestamp"] > ln["timestamp"]:
            out["by_pass"] += 1
            continue
        started = p.get("started_at") or gate.get("started_at") or e["timestamp"]
        base = p.get("base") or git(repo, "merge-base", p.get("tip") or "", branch).strip()
        i = bisect.bisect_right(times, ts(ln["timestamp"])) - 1 if ln else -1
        if i < 0 or not base or not blob(base):
            out["unread"] += 1
            continue
        a, b = blob(moves[i][1]), blob(base)
        if a == b:
            continue
        old, new = settings(a), settings(b)
        diff = [k for k in old if old[k] != new[k]]
        if diff:
            out["met"].append({"task": tid[:8], "file": Path(ln["payload"].get("source_file", "")).name[:60],
                               "launched": ln["timestamp"][:19], "started": started[:19], "settings": diff,
                               "outcome": p.get("outcome"), "seconds": p.get("seconds") or gate.get("seconds"),
                               "event": e["event_id"][:8]})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path.home() / "GitHub"))
    ap.add_argument("--since", default="2026-12-11")
    a = ap.parse_args()
    rows = [r for d in sorted(Path(a.root).iterdir()) if (d / "seldon.yaml").is_file() and (d / ".git").is_dir()
            for r in [survey(d, a.since)] if r and r["gates"]]
    print(f"| Repository | Merge gates since {a.since} | Run by a pass on kept work | Not readable | Settings had moved "
          "| Of those, red or timed out |\n|---|---|---|---|---|---|")
    for r in rows + [{"repo": "**all**", "met": [m for r in rows for m in r["met"]],
                      **{k: sum(r[k] for r in rows) for k in ("gates", "by_pass", "unread")}}]:
        bad = sum(m["outcome"] != "pass" for m in r["met"])
        print(f"| {r['repo']} | {r['gates']} | {r['by_pass']} | {r['unread']} | {len(r['met'])} | {bad} |")
    print("\n| Repository | Task | Launched (UTC) | Gate started | Settings that differed | Outcome | Seconds | Event |"
          "\n|---|---|---|---|---|---|---|---|")
    for r in rows:
        for m in r["met"]:
            print(f"| {r['repo']} | `{m['task']}` {m['file']} | {m['launched']} | {m['started']} | "
                  f"{', '.join(m['settings'])} | {m['outcome']} | {m['seconds']} | `{m['event']}` |")


if __name__ == "__main__":
    main()
