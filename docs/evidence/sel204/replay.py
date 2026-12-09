"""SEL-204 replay. Read-only over the nine event stores DIAG-003 read (`docs/evidence/diag003/stores.py`); writes
nothing but stdout.

    python docs/evidence/sel204/replay.py --rule hypothesis    # Part A: the rule as written in this script
    python docs/evidence/sel204/replay.py --rule built         # Part C: `seldon.core.stations.inspect` itself

Each launch is the `dispatch_launched` record and its task's records up to the task's next launch (DIAG-003's
`readings_recomputed.py` grouping). For every launch with a `part_complete` it reports:

1. **Coverage.** A launch is *answerable* when a `stop_gate` record of its own answers at least one of its
   `part_complete` records (the Stop hook ran that Part's checks). The amended rule (AD-037-R36 (b)) takes the
   reading once after the session exits and before the merge round, so every answerable launch gets a `milestone`
   for each answered Part. Today's count is the launches that have one.
2. **One reading per token count.** Groups of `part_complete` records of one launch carrying one token count, and
   how many of those groups get more than one CPI (the station's old rule: 0.60 then 3.00 for FAC-163's A and C).
3. **Huddles.** cpi huddles written in the window (the old rule's), and how many the amended rule opens.

`--rule hypothesis` computes earned as the shares (`planned_share` on the record) of every distinct Part whose
`part_complete` carries a token count no higher than the reading's. `--rule built` runs `stations.inspect(...,
exited=True)` over each launch's records with the earlier `milestone`, `huddle` and first-article records taken out
(so every Part is answered afresh) and an `emit` that only collects; it reads each task file from the repository's
primary checkout, as the dispatcher does, and runs no check (no first-article record is left to run one).
"""
from __future__ import annotations

import argparse
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "diag003"))
from stores import load, REPOS, ROOT  # noqa: E402  (DIAG-003's loader, unchanged)

#: DIAG-003's hand line, kept only to count what the old rule would have opened.
OLD_LINE = 0.8
#: Records the built replay removes so every Part is answered afresh and no check is run.
STRIPPED = ("milestone", "huddle", "huddle_closed", "first_article", "first_article_pass")


def launches(repo: str) -> list:
    evs, _bad, _path = load(repo)
    out, cur = [], {}
    for e in evs:
        p = e.get("payload") or {}
        t, tid = e.get("event_type"), p.get("task_id")
        if t == "dispatch_launched":
            cur[tid] = {"repo": repo, "tid": tid, "launch": e, "records": []}
            out.append(cur[tid])
        elif tid in cur:
            cur[tid]["records"].append(e)
    return out


def summary(L: dict) -> dict:
    recs = L["records"]
    pcs = [e for e in recs if e.get("event_type") == "part_complete"]
    answered = set()
    for e in recs:
        if e.get("event_type") == "stop_gate":
            for part in (e.get("payload") or {}).get("parts") or []:
                answered.update(part.get("answers") or [])
    return {"pcs": pcs, "answered": [pc for pc in pcs if pc["event_id"] in answered],
            "milestones": [e for e in recs if e.get("event_type") == "milestone"],
            "cpi_huddles": [e for e in recs if e.get("event_type") == "huddle"
                            and (e.get("payload") or {}).get("opened_by") == "cpi"],
            "estimate": (((L["launch"].get("payload") or {}).get("criteria") or {}).get("c4") or {})
            .get("declared_tokens")}


def readings_old(pcs: list, estimate) -> dict:
    """The station's rule before SEL-204: earned = shares of the Parts written so far, in order."""
    out, done = {}, []
    for pc in pcs:
        p = pc.get("payload") or {}
        done.append(p.get("part"))
        tokens, share = p.get("tokens"), p.get("planned_share")
        if not tokens or not estimate or share is None:
            continue
        shares = {}
        for x in pcs:
            xp = x.get("payload") or {}
            if xp.get("part") in done and xp.get("planned_share") is not None:
                shares.setdefault(xp.get("part"), xp["planned_share"])
        out[pc["event_id"]] = round(sum(shares.values()) / (tokens / estimate), 4)
    return out


def readings_hypothesis(pcs: list, estimate) -> dict:
    """AD-037-R36 (a): earned = shares of every Part whose record carries a token count no higher than this one's."""
    out = {}
    for pc in pcs:
        p = pc.get("payload") or {}
        tokens = p.get("tokens")
        if not tokens or not estimate or p.get("planned_share") is None:
            continue
        shares = {}
        for x in pcs:
            xp = x.get("payload") or {}
            if xp.get("tokens") is not None and xp["tokens"] <= tokens and xp.get("planned_share") is not None:
                shares.setdefault(xp.get("part"), xp["planned_share"])
        out[pc["event_id"]] = round(sum(shares.values()) / (tokens / estimate), 4)
    return out


def built(L: dict) -> tuple[dict, list, list]:
    """`stations.inspect(..., exited=True)` over the launch's records: (cpi by answered event id, milestones,
    huddles opened by `cpi`)."""
    from seldon.core import stations as S
    events = [L["launch"]] + [e for e in L["records"] if e.get("event_type") not in STRIPPED]
    written = []
    out = S.inspect(ROOT / L["repo"], L["tid"], events, S.load_stations_config({}), 300.0,
                    emit=lambda kind, payload: written.append((kind, payload)),
                    run=lambda *a, **k: {"outcome": "unrunnable", "exit": None, "seconds": 0.0},
                    judge=None, disk=None, band=None, exited=True)
    ms = out.get("milestones") or []
    return ({m["answers"]: m.get("cpi") for m in ms}, ms,
            [h for k, h in written if k == "huddle" and h.get("opened_by") == "cpi"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rule", choices=("hypothesis", "built"), required=True)
    args = ap.parse_args()

    rows, n_pc, n_ans, ms_today, ms_new, huddles_old, huddles_new = [], 0, 0, 0, 0, 0, 0
    groups = groups_split_old = groups_split_new = 0
    below_old = below_new = 0
    unanswered_by_new = []
    for repo in REPOS:
        for L in launches(repo):
            s = summary(L)
            if not s["pcs"]:
                continue
            n_pc += 1
            ms_today += bool(s["milestones"])
            huddles_old += len(s["cpi_huddles"])
            if s["answered"]:
                n_ans += 1
            old = readings_old(s["pcs"], s["estimate"])
            if args.rule == "hypothesis":
                new = readings_hypothesis(s["pcs"], s["estimate"])
                got_ms = bool(s["answered"])
                new_huddles = []
            else:
                new, ms, new_huddles = built(L)
                got_ms = bool(ms)
                missing = [pc["event_id"] for pc in s["answered"] if pc["event_id"] not in {m["answers"] for m in ms}]
                if missing:
                    unanswered_by_new.append((repo, (L["launch"].get("payload") or {}).get("source_file"), missing))
            ms_new += got_ms and bool(s["answered"])
            huddles_new += len(new_huddles)
            # one reading per token count, over the answered Parts (those a milestone is written for)
            by_tokens: dict = {}
            for pc in (s["answered"] if args.rule == "built" else s["pcs"]):
                t = (pc.get("payload") or {}).get("tokens")
                if t:
                    by_tokens.setdefault(t, []).append(pc["event_id"])
            for t, ids in by_tokens.items():
                if len(ids) < 2:
                    continue
                groups += 1
                if len({old.get(i) for i in ids if old.get(i) is not None}) > 1:
                    groups_split_old += 1
                if len({new.get(i) for i in ids if new.get(i) is not None}) > 1:
                    groups_split_new += 1
            below_old += sum(1 for v in old.values() if v is not None and v < OLD_LINE)
            below_new += sum(1 for v in new.values() if v is not None and v < OLD_LINE)
            rows.extend(v for v in new.values() if v is not None)

    print(f"rule: {args.rule}")
    print(f"launches with a part_complete: {n_pc}")
    print(f"  with a milestone today: {ms_today} ({ms_today / n_pc:.1%})")
    print(f"  answerable (a stop_gate of the launch answers one of its part_complete records): {n_ans}")
    print(f"  answerable launches that get a milestone by this rule: {ms_new} of {n_ans}")
    if args.rule == "built":
        print(f"  answerable launches with an answered Part and no milestone by the built rule: {len(unanswered_by_new)}")
        for r in unanswered_by_new[:20]:
            print("    ", r)
    print(f"groups of 2+ part_complete records at one token count: {groups}")
    print(f"  with more than one CPI by the old rule: {groups_split_old}")
    print(f"  with more than one CPI by this rule: {groups_split_new}")
    print(f"Part readings computed by this rule: {len(rows)}; median CPI "
          f"{round(statistics.median(rows), 3) if rows else None}")
    print(f"  below {OLD_LINE} by the old rule: {below_old}; by this rule: {below_new} (a row each, no huddle)")
    print(f"cpi huddles written in the window (old rule, as recorded): {huddles_old}")
    print(f"cpi huddles this rule opens: {huddles_new}")


if __name__ == "__main__":
    main()
