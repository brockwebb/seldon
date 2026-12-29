"""Launches whose Stop gate was still refusing when the session ended, over every registered repository (SEL-361, Part A).

    python docs/evidence/launch_settings/capped.py [ROOT]      # ROOT: the directory of repositories

A launch is listed when the last `stop_gate` record it wrote refused the Stop: verdict `block`, or the one-time ask for an
unrecorded Part (`parts_unrecorded.asked`), which refuses over a passing verdict. The CLI's cap is one way to end so; a
limit, a lost network or a kill is another. `run` is how many refusals in a row ended the launch, by the store alone.
Read-only. Each store is read once through seldon's own reader.
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

from seldon.core.events import read_events

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / "GitHub")


def refused(gate: dict) -> bool:
    return gate.get("verdict") == "block" or bool((gate.get("parts_unrecorded") or {}).get("asked"))


def main() -> None:
    for logs in sorted(ROOT.glob("*/logs/dispatch")):
        repo = logs.parents[1]
        gates, finishes, launched, completed = defaultdict(list), defaultdict(list), {}, set()
        for e in read_events(repo):
            p, kind = e.get("payload") or {}, e.get("event_type")
            sid = p.get("child_session_id")
            if kind == "stop_gate" and sid:
                gates[sid].append((e.get("timestamp"), p))
            elif kind == "dispatch_finished" and sid:
                finishes[sid].append((e.get("timestamp"), p))
            elif kind == "dispatch_launched" and sid:
                launched[sid] = p
        last = Counter(g[-1][1].get("verdict") for g in gates.values())
        longest = 0
        print(f"{repo.name}: launches {len(launched)}, with a Stop gate {len(gates)}, last verdict {dict(last)}")
        for sid, rows in gates.items():
            run = 0
            for _, g in reversed(rows):
                if not refused(g):
                    break
                run += 1
            longest = max(longest, len([1 for _, g in rows if refused(g)]))
            if run:
                ends = [(t, p.get("outcome"), p.get("ok"), p.get("failure"), p.get("exit_code")) for t, p in finishes[sid]]
                g = rows[-1][1]
                print("  ", sid[:8], rows[-1][0], g.get("verdict"), "run", run, "of", len(rows), "| finish", ends,
                      "|", (launched.get(sid) or {}).get("log_path") or g.get("task_id"))
        print("   most refusals in one launch:", longest)


if __name__ == "__main__":
    main()
