#!/usr/bin/env python3
"""SEL-392 Part A: which refused Stop rounds changed nothing, read from every registered repository's event store.

    PYTHONPATH=$(pwd -P) python docs/evidence/a_round_that_changed_nothing/tools/replay.py <repos root> <until>

`<until>` is an ISO time in UTC. Read only, no model call. A pair is two consecutive refused rounds (`stop_gate`,
verdict `block` or `no_progress`) of one session. Per pair:

- rows:  the failing rows are the same (part, command, exit, the gate's failed files, and the text of the gate's own
         tree, merges and answers rows, which name paths and are no command's output);
- tree:  the commit each round was gated on, from the `gate_run` record it names, and whether that tree was clean.
         A round whose gate did not run has none, and the pair reads `unread`;
- today: the fingerprints repeat (recomputed with this checkout's `round_fingerprint`, since old rounds were hashed
         by an older mask; a row's `output_sha256` cannot be made again and is taken as recorded)."""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

from seldon.core import stations as S
from seldon.core.events import store_path

KINDS = {"stop_gate", "gate_run", "dispatch_finished", "dispatch_launched", "dispatch_main_red_regated",
         "dispatch_regated"}
COUNTS = r"\b\d+ (?:passed|failed|skipped|deselected|xfailed|xpassed|warnings?|errors?)\b"


def load(store: Path, until: str) -> list:
    out = []
    with open(store, encoding="utf-8", errors="surrogateescape") as fh:
        for line in fh:
            if any(f'"{k}"' in line for k in KINDS):
                e = json.loads(line)
                if e.get("event_type") in KINDS and (e.get("timestamp") or "") <= until:
                    out.append(e)
    return out


def gate_parts(p: dict) -> list:
    """The round's rows as `stop_gate` builds them, from its record (the orphan `sections` row is in `parts`)."""
    parts = list(p.get("parts") or [])
    g = p.get("gate") or {}
    if g.get("outcome"):
        parts.append({"part": "gate", "checks": [{
            "command": f"seldon gate run (scoped; {g.get('reason')})", "exit": g.get("exit_code"),
            "outcome": "pass" if g["outcome"] == "pass" else "fail", "tail": g.get("tail") or ""}]})
    if p.get("dirt"):
        parts.append({"part": "tree", "checks": [{"command": "tree", "exit": 1, "outcome": "fail",
                                                  "tail": json.dumps([p["dirt"], p.get("dirt_by_check")])}]})
    a = p.get("answers_section")
    if a:
        parts.append({"part": "answers", "checks": [{"command": "answers", "exit": 1, "outcome": a["outcome"],
                                                     "tail": a.get("message") or a.get("error") or ""}]})
    if p.get("merge_commits"):
        parts.append({"part": "merges", "checks": [{"command": "merges", "exit": 1, "outcome": "fail",
                                                    "tail": json.dumps(p["merge_commits"])}]})
    return parts


def failing(p: dict) -> list:
    g = p.get("gate") or {}
    return sorted([part["part"] or "", "" if part["part"] == "gate" else c.get("command") or "", c.get("exit"),
                   c.get("tail") if part["part"] in ("tree", "answers", "merges", "sections")
                   else sorted(g.get("failed_files") or []) if part["part"] == "gate" else None]
                  for part in gate_parts(p) for c in part["checks"] if c.get("outcome") == "fail")


def main(root: Path, until: str) -> None:
    total, rows_out = Counter(), []
    for d in sorted(root.iterdir()):
        if not (d / "seldon.yaml").is_file():
            continue
        store = Path(store_path(d))
        if not store.is_file():
            continue
        events = load(store, until)
        runs = {e["event_id"]: e["payload"] for e in events if e["event_type"] == "gate_run"}
        sessions: dict = {}
        for e in events:
            if e["event_type"] == "stop_gate":
                sessions.setdefault(e["payload"].get("child_session_id"), []).append(e)
        src = {e["payload"].get("child_session_id"): e["payload"].get("source_file") for e in events
               if e["event_type"] == "dispatch_launched"}
        vol = list(S.STATIONS_DEFAULTS["no_progress_volatile"])
        for sid, evs in sessions.items():
            stem = Path(src.get(sid) or "?").stem
            m = re.match(r"\d{4}-\d\d-\d\d_([A-Za-z]+-?\w*)", stem)
            code = m.group(1) if m else stem[:24]
            verdicts = [e["payload"]["verdict"] for e in evs]
            pairs = []
            for k in range(1, len(evs)):
                a, b = evs[k - 1]["payload"], evs[k]["payload"]
                if a["verdict"] != "block" or b["verdict"] not in ("block", "no_progress"):
                    continue
                ra, rb = (runs.get((x.get("gate") or {}).get("gate_run")) for x in (a, b))
                same = failing(a) == failing(b)
                if not (ra and rb and ra.get("commit") and rb.get("commit")):
                    tree = "unread"
                elif ra["commit"] != rb["commit"]:
                    tree = "changed"
                else:
                    tree = "dirty" if ra.get("dirty") or rb.get("dirty") else "same"
                fp = [S.round_fingerprint(gate_parts(x), vol) for x in (a, b)]
                fc = [S.round_fingerprint(gate_parts(x), vol + [COUNTS]) for x in (a, b)]
                fr = a.get("fingerprint") and a.get("fingerprint") == b.get("fingerprint")
                pairs.append((k + 1, same, tree, bool(fr), fp[0] == fp[1], fc[0] == fc[1]))
                total[("rows same" if same else "rows differ", "tree " + tree)] += 1
                ga, gb = a.get("gate") or {}, b.get("gate") or {}
                shas = [[c.get("output_sha256") for q in x["parts"] for c in q["checks"]] for x in (a, b)]
                if ga.get("failed_files") and ga.get("failed_files") == gb.get("failed_files") and shas[0] == shas[1]:
                    total["same gate files, same check outputs"] += 1
                    total["  of which match today"] += fp[0] == fp[1]
                    total["  of which match with counts masked"] += fc[0] == fc[1]
            if not pairs:
                continue
            total["sessions with a consecutive pair"] += 1
            fin = next((e["payload"] for e in events if e["event_type"] == "dispatch_finished"
                        and e["payload"].get("child_session_id") == sid), {})
            hit = next((n for n, s, t, *_ in pairs if s and t == "same"), None)
            hit_un = next((n for n, s, t, *_ in pairs if s and t == "unread"), None)
            rows_out.append((d.name, code, str(sid)[:8], evs[0]["timestamp"][:10], "".join(
                {"block": "B", "pass": "P", "no_progress": "N"}.get(v, "?") for v in verdicts), hit, hit_un, len(evs),
                fin.get("outcome"), (fin.get("stop_gate") or {}).get("verdict"), pairs,
                sorted({Path(f).name for e in evs for f in (e["payload"].get("gate") or {}).get("failed_files") or []})))
    for k, v in sorted(total.items(), key=str):
        print(k, v)
    print("\nrepo | task | session | day | verdicts | first round with same rows and same clean tree | "
          "same rows, tree unread | finish | pairs (round, rows same, tree, recorded fp same, today same, counts masked)")
    for r in rows_out:
        early = r[5] is not None and (r[5] < r[7] or r[4][r[5] - 1] != "N")
        print("*" if early else " ", *r[:7], r[8], r[9], sep=" | ")
        print("     ", " ".join(f"{n}:{'r' if s else '-'}/{t}/{'F' if f else '-'}{'T' if x else '-'}{'C' if c else '-'}"
                                for n, s, t, f, x, c in r[10]), r[11])


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])
