"""SEL-276 step 1: how often has a merge the pass made itself run a gate, or a kept worktree's checks, before this
change? Read only. Every registered repository's event store, one row per path.

    python docs/evidence/gate_under_filing_lock/count.py /Users/brock/GitHub

A finish names its path: `breaker.remerged` (remerge_breaker_green), `regate` (regate), `finished_by: pass`
(land_lost), the R42 key (regate_main_red). `gates` counts the finishes with a gate_run of their task between the
task's previous dispatch_finished and this one that the round started (call sites `regate`, `merge_gate`,
`gate_record`), and `gate_s` their seconds. The filing lock keeps no journal, so "under the lock" is read from the code
the pass ran, not from a record: `seldon dispatch regate` takes no filing lock and is told apart only for the regate
path (`dispatch_regated.by`).
"""
import json
import sys
from pathlib import Path

from seldon.core import gate_plan as GP

REPOS = ("seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory")
SITES = ("regate", "merge_gate", "gate_record")


def store(root: Path) -> Path:
    common = root / ".git" / "seldon" / "events.jsonl"
    return common if common.exists() else root / "seldon_events.jsonl"


def path_of(p: dict, explicit: set) -> str | None:
    if p.get(GP.R42_FINISH_KEY):
        return "regate_main_red"
    if (p.get("breaker") or {}).get("remerged"):
        return "remerge_breaker_green"
    if p.get("finished_by") == "pass":
        return "land_lost"
    if p.get("regate"):
        return "regate (by hand)" if p["regate"].get("regate_id") in explicit else "regate"
    return None


def main(home: Path) -> None:
    for repo in REPOS:
        path = store(home / repo)
        rows, explicit, since, checks, first, last = {}, set(), {}, [], None, None
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            e = json.loads(line)
            p, kind = e.get("payload") or {}, e.get("event_type")
            tid = p.get("task_id")
            if kind == "dispatch_regated":
                if p.get("by") == "explicit":
                    explicit.add(p.get("regate_id"))
                else:
                    checks.append((e["timestamp"], sum(c.get("seconds") or 0 for c in p.get("checks") or [])))
            elif kind == GP.EVENT_GATE_RUN and p.get("call_site") in SITES and tid:
                since.setdefault(tid, []).append((p.get("call_site"), p.get("seconds") or 0, p.get("tier")))
            elif kind == "dispatch_finished" and tid:
                first, last = first or e["timestamp"], e["timestamp"]
                runs, name = since.pop(tid, []), path_of(p, explicit)
                if name:
                    rows.setdefault(name, []).append((e["timestamp"], tid[:8], p.get("outcome"), runs))
        print(f"\n## {repo}: finishes {first} to {last}")
        if checks:
            print(f"regate checks run by a pass: {len(checks)} attempts, {sum(s for _t, s in checks):.0f} s, "
                  f"longest {max(s for _t, s in checks):.0f} s")
        for name, fins in sorted(rows.items()):
            gated = [f for f in fins if f[3]]
            print(f"{name}: {len(fins)} finishes, {len(gated)} with a gate")
            for at, tid, outcome, runs in gated:
                print(f"  {at} {tid} {outcome}: " + ", ".join(f"{c} {t} {s:.0f} s" for c, s, t in runs))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
