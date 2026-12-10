"""SEL-211 steps 5 and 6, read-only: the replay of SEL-211's change over every supervisor that died under its task, and
the number that shows the change worked. Writes stdout only (markdown); nothing in any repository is changed.

    PYTHONPATH=<this checkout> python docs/evidence/serial_dead_claim/tools/replay.py [--root ~/GitHub]

The rows are DIAG-004's (`docs/evidence/diag004/relaunch/dead_holders.txt`): every `dispatch_finished` whose outcome
is `holder_gone` or `released_unfinished` (the finishes a dead holder leaves), and every hand block whose reason says
the supervisor was lost (the death no pass ended). For each:

- the project's pass form, from its `seldon.yaml` (parallel; serial with a coordination lane; serial with no lane);
- the launch the dead holder made (its last `dispatch_launched` for the task before the death): in place (the holder
  held the pass lease, `_launch_inplace`) or under a worktree supervisor (its `dispatch_launched` carries `touches`;
  the supervisor's own lease names the task, so `_classify` puts it in `running` and `_reap_stale` judges it);
- the death: the last `timestamp` of the launch's segment of its session log (the CLI's stream-json records carry
  one); the first pass fire after it in the project's pass logs (`logs/*_dispatch.log*`);
- what happened (the finish, or the hand), and what the changed pass would do at that first pass: an in-place claim
  in a serial project is put to `inplace_holder_gone` itself (the real function, on the recorded `claimed_by`, under a
  lease body this process holds), and a supervised one goes to `_reap_stale` as before.

Step 6's number, per row: seconds from the session log's last line to the event that ended the claim (the finish,
or the hand's block). Predicted after SEL-211 for an in-place claim in a serial project: at most one poll interval
(`dispatch.poll_interval_s`) after the first pass can run.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path

import yaml

REPOS = ["seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory"]
LOST = ("holder_gone", "released_unfinished")
_TS = re.compile(r'"timestamp":"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})')
_FIRE = re.compile(r"^=== (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})Z? \| \S+ fire")
_HEADER = re.compile(r"^=== (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})")


def ts(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s[:19]) if s else None


def store_of(repo: Path) -> Path | None:
    return next((c for c in (repo / ".git" / "seldon" / "events.jsonl", repo / "seldon_events.jsonl") if c.exists()),
                None)


def form_of(repo: Path) -> tuple:
    d = (yaml.safe_load((repo / "seldon.yaml").read_text()) or {}).get("dispatch") or {}
    mp, lane = d.get("max_parallel") or 1, bool(d.get("coordination_lane"))
    form = "parallel" if mp > 1 else ("serial, lane" if lane else "serial, no lane")
    return form, d.get("log_dir") or "logs/dispatch", d.get("poll_interval_s")


def events(store: Path) -> list:
    out = []
    with open(store, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def last_line_time(log: Path, launched_at: datetime | None) -> datetime | None:
    """The last stream-json `timestamp` of the log segment whose header is the first at or after the launch."""
    if not log.is_file() or launched_at is None:
        return None
    lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
    starts = [(i, ts(m.group(1))) for i, x in enumerate(lines) if (m := _HEADER.match(x))]
    seg = next(((i, t) for i, t in starts if t >= launched_at.replace(microsecond=0)), None)
    if seg is None:
        return None
    end = next((i for i, _t in starts if i > seg[0]), len(lines))
    found = [ts(m.group(1)) for x in lines[seg[0]:end] for m in [_TS.search(x)] if m]
    return max(found) if found else seg[1]


def first_fire_after(repo: Path, at: datetime | None) -> datetime | None:
    if at is None:
        return None
    fires = []
    for log in list((repo / "logs").glob("*_dispatch.log*")) + list((repo / "logs" / "dispatch").glob("*_dispatch.*.log")):
        with open(log, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                m = _FIRE.match(line)
                if m and (t := ts(m.group(1))) > at:
                    fires.append(t)
    return min(fires) if fires else None


def changed_pass_reaps(claimed_by: str | None) -> bool:
    """`inplace_holder_gone` itself, on the recorded claim, under a lease body this process holds (the pass's)."""
    from seldon.commands import dispatch_worktree as W
    from seldon.core import dispatch as D

    class Held:
        pass
    with tempfile.TemporaryDirectory() as d:
        held = Held()
        held.path = Path(d) / "dispatch.lock"
        held.path.write_text(json.dumps({"holder": D.holder_id(), "pid": os.getpid()}))
        return W.inplace_holder_gone({"claimed_by": claimed_by}, held)


def rows(root: Path) -> list:
    out = []
    for name in REPOS:
        repo = root / name
        store = store_of(repo)
        if store is None or not (repo / "seldon.yaml").is_file():
            continue
        form, log_dir, poll = form_of(repo)
        evs = events(store)
        for i, e in enumerate(evs):
            p = e.get("payload") or {}
            kind = e.get("event_type")
            hand = (kind == "artifact_updated" and "supervisor lost" in str(p.get("block_reason")
                                                                             or (p.get("properties") or {}).get("block_reason")))
            if not ((kind == "dispatch_finished" and p.get("outcome") in LOST) or hand):
                continue
            tid = p.get("task_id") or p.get("artifact_id")
            launch = next((x for x in reversed(evs[:i]) if x.get("event_type") == "dispatch_launched"
                           and (x.get("payload") or {}).get("task_id") == tid), None)
            lp = (launch or {}).get("payload") or {}
            stem = lp.get("stem") or Path(lp.get("source_file") or "").stem
            death = last_line_time(repo / log_dir / f"{stem}.log", ts(lp.get("launched_at") or (launch or {}).get("timestamp")))
            ended = ts(e.get("timestamp"))
            fire = first_fire_after(repo, death)
            inplace = launch is not None and "touches" not in lp
            if inplace and form != "parallel":
                reaps = changed_pass_reaps(lp.get("claimed_by"))
                after = (f"blocked `holder_gone` (or landed under R30) at the first pass, {fire}Z: an in-place claim, "
                         f"`inplace_holder_gone` = {reaps}") if reaps else "left in flight (the flock cannot speak for it)"
            elif inplace:
                after = "unchanged: the parallel pass classifies and reaps it as before"
            else:
                after = "unchanged: a worktree supervisor's lease names the task, so `_reap_stale` judges it, as before"
            out.append({"repo": name, "form": form, "poll": poll, "task": (tid or "")[:8], "stem": stem,
                        "claimed_by": lp.get("claimed_by"), "launch": "in place" if inplace else "worktree supervisor",
                        "death": death, "first_fire": fire, "ended": ended,
                        "ended_by": "a hand (cc block)" if hand else f"the pass ({p.get('outcome')})",
                        "wait_s": int((ended - death).total_seconds()) if ended and death else None,
                        "after": after})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path.home() / "GitHub"))
    a = ap.parse_args()
    rs = rows(Path(a.root))
    print("| repository | pass form | task | launch | session log's last line | first pass after | ended by | "
          "ended at | step 6: seconds, last line to end | the changed pass at the first pass after |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r in rs:
        print(f"| {r['repo']} | {r['form']} | {r['task']} {r['stem'][:40]} | {r['launch']} | {r['death']}Z | "
              f"{r['first_fire']}Z | {r['ended_by']} | {r['ended']}Z | {r['wait_s']} | {r['after']} |")
    serial = [r for r in rs if r["form"] != "parallel"]
    print(f"\nrows: {len(rs)}; in a serial project: {len(serial)}; poll intervals: "
          f"{sorted({(r['repo'], r['poll']) for r in serial})}")


if __name__ == "__main__":
    main()
