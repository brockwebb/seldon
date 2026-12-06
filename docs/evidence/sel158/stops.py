"""SEL-158 Part A step 4: every `hard_stopped` finish with reason `spend_ceiling` since 2026-11-28, in the event stores
of seldon, factory, squiddy and critical-thinking-ai, with its estimate, tokens and what became of the work.

Read only: it changes none of them. Run from the repository root:
    python docs/evidence/sel158/stops.py > docs/evidence/sel158/stops.out.txt

The GitHub root is the primary checkout's parent (`$SELDON_PRIMARY_CHECKOUT/..`), so it runs from a worktree too.
Seldon's store left its working tree at the cut-over (AD-040); the other three still track theirs (the reader of
SEL-157's `docs/reviews/2026-12-06_after_action/evidence/lib.py`).

What became of the work, read in this order:
  merged_redrive  a later `dispatch_finished` of the SAME task landed on main (`stations.LANDED_OUTCOMES`);
  merged_replay   a later landed finish of a task whose file names this task's number with an `R` (CTAI-076 ->
                  CTAI-076R);
  taken_up        no replay by name, but a later landed task cites the stopped task's id or stem (an OODA's
                  successor took its changes up, or a filing answered it);
  kept_branch     neither, and the kept branch still exists (commits ahead of its base counted);
  lost            neither, and the branch is gone.
A replay that landed is reported with the kept branch's state too: a replay that rebuilt the work by hand (CTAI-076R)
is work lost and paid for twice, which the RESULT counts separately from a replay of a branch that was kept.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

GITHUB = Path(os.environ.get("SELDON_PRIMARY_CHECKOUT") or Path(__file__).resolve().parents[3]).parent
REPOS = ["seldon", "factory", "squiddy", "critical-thinking-ai"]
SINCE = "2026-11-28T00:00:00Z"
LANDED = ("merged", "return_unfiled", "parts_not_in_merge")
NUM_RE = re.compile(r"\d{4}-\d{2}-\d{2}_([A-Z][A-Z0-9]*-\d+[A-Za-z0-9]*)_")


def store_path(repo: str) -> Path:
    root = GITHUB / repo
    moved = root / ".git" / "seldon" / "events.jsonl"
    return moved if moved.exists() else root / "seldon_events.jsonl"


def read_events(repo: str) -> list:
    out = []
    with open(store_path(repo), encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    out.sort(key=lambda e: e.get("timestamp") or "")
    return out


def number(source_file: str | None) -> str | None:
    m = NUM_RE.search(Path(source_file or "").name)
    return m.group(1) if m else None


def git(repo: str, *args) -> str | None:
    r = subprocess.run(["git", "-C", str(GITHUB / repo), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def fate(repo: str, events: list, fin: dict) -> dict:
    p = fin["payload"]
    tid, src, at = p.get("task_id"), p.get("source_file"), fin.get("timestamp") or ""
    num = number(src)
    later = [e for e in events if e.get("event_type") == "dispatch_finished" and (e.get("timestamp") or "") > at
             and (e.get("payload") or {}).get("outcome") in LANDED]
    same = [e for e in later if (e.get("payload") or {}).get("task_id") == tid]
    replays, citers = [], []
    for e in later:
        other = (e.get("payload") or {}).get("source_file") or ""
        n = number(other)
        if n and num and n != num and re.fullmatch(re.escape(num) + r"R\d*", n):
            replays.append(other)
            continue
        path = GITHUB / repo / other
        if other and other != src and path.is_file():
            text = path.read_text(encoding="utf-8", errors="replace")
            if tid and (tid in text or (src and Path(src).stem in text)):
                citers.append(other)
    branch = p.get("branch")
    branch_state = None
    if branch:
        tip = git(repo, "rev-parse", "--verify", "-q", f"refs/heads/{branch}")
        if tip is None:
            branch_state = "gone"
        else:
            ahead = git(repo, "rev-list", "--count", f"{p.get('base')}..{tip}") if p.get("base") else None
            branch_state = f"kept ({ahead} commit(s) ahead of its base)" if ahead is not None else "kept"
    if same:
        what = "merged_redrive"
    elif replays:
        what = "merged_replay"
    elif citers:
        what = "taken_up"
    elif branch_state and branch_state.startswith("kept"):
        what = "kept_branch"
    else:
        what = "lost"
    return {"fate": what, "redrive": [(e.get("payload") or {}).get("outcome") for e in same],
            "replays": sorted(set(replays)), "cited_by_landed": sorted(set(citers)), "branch": branch,
            "branch_state": branch_state}


def main() -> None:
    rows = []
    for repo in REPOS:
        events = read_events(repo)
        stops = {}
        for e in events:
            pl = e.get("payload") or {}
            if e.get("event_type") == "session_stop" and pl.get("reason") == "spend_ceiling" and pl.get("kind") == "hard":
                stops.setdefault(pl.get("task_id"), []).append(e)
        for e in events:
            pl = e.get("payload") or {}
            if e.get("event_type") != "dispatch_finished" or (e.get("timestamp") or "") < SINCE:
                continue
            if pl.get("outcome") != "hard_stopped" or "spend_ceiling" not in ((pl.get("hard_stop") or {}).get("reasons") or []):
                continue
            stop = next((s["payload"] for s in reversed(stops.get(pl.get("task_id"), []))
                         if (s.get("timestamp") or "") <= (e.get("timestamp") or "")), {})
            reading = stop.get("reading") or {}
            rows.append({"repo": repo, "finished_at": e.get("timestamp"), "task_id": pl.get("task_id"),
                         "number": number(pl.get("source_file")), "source_file": pl.get("source_file"),
                         "estimate": reading.get("estimate"), "ceiling": reading.get("ceiling"),
                         "binding": reading.get("binding"), "tokens": reading.get("tokens"),
                         "station": stop.get("station"), **fate(repo, events, e)})
    rows.sort(key=lambda r: r["finished_at"] or "")
    for r in rows:
        print(json.dumps(r, sort_keys=True))
    counts = {}
    for r in rows:
        counts[r["fate"]] = counts.get(r["fate"], 0) + 1
    print(json.dumps({"total": len(rows), "by_fate": counts, "since": SINCE, "repos": REPOS}, sort_keys=True))


if __name__ == "__main__":
    main()
