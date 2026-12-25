"""SEL-302 Part A: what the guard would have done to the calls already made.

    PYTHONPATH=. python docs/evidence/guard_signals/replay.py <calls.jsonl from extract.py> [--list <class>]

Reads each call as text (`controls.signal_refusal`) with the scratch folder and worktree its session had. Runs none.
Then sorts each call that sends a signal by name, pattern or search, by a rule that does not use the guard's answer:

* own: every such signal on the line is held by `-P`, `-g`, `-F`, a pid given to `ps`, or the session's own path.
* others: a pattern with no path in it, a `killall`, or more than one pattern. Any session, gate or app may match.
* cannot tell: every pattern names a path or a script file. The text does not say whether another session runs it too.
"""
import collections
import json
import os
import re
import sys
import time
from pathlib import Path

from seldon.core import controls as C
from seldon.core import dispatch as D

#: SEL-283's merge, from which a launch has a scratch folder of its own. Before it `$TMPDIR` was shared.
OWN_SCRATCH_SINCE = "2026-12-23T16:30"
#: A `kill` given what a search printed, directly or through a variable.
FED_KILL = re.compile(r"kill\b[^\n;|]*\$\((?:pgrep|ps) |(\w+)=\"?\$\((?:pgrep|ps) .*\bkill\b[^\n;|]*\$\{?\1", re.S)
PATHLIKE = re.compile(r"/|\.(?:sh|py|json|log|xml|mjs|js)\b")


def place(row: dict) -> str:
    code = D._SCRATCH_CODE.search(row["log"])
    if row["at"] < OWN_SCRATCH_SINCE or not code:
        return "/var/folders/shared/T"
    return str(D.scratch_home() / f"{code.group(0)[:D.SCRATCH_NAME_CHARS]}-{(row['session'] or '')[:8]}")


def signals(row: dict) -> tuple:
    """`(kinds, patterns, refusal)`: each matching signal the guard's reader met on the line, held or not."""
    met = []
    real_match, real_ps = C._match_not_held, C._ps_not_held

    def match(program, args, *a):
        why = real_match(program, args, *a)
        met.append((program, args, why))
        return why

    def ps(args, fed):
        why = real_ps(args, fed)
        met.append(("ps", args, why))
        return why
    C._match_not_held, C._ps_not_held = match, ps
    try:
        why, _ = C._signal_reach(row["command"], C._own_places(row["cwd"]))
    finally:
        C._match_not_held, C._ps_not_held = real_match, real_ps
    return met, why


def sort(met: list, why: str | None, command: str) -> str | None:
    if why is None:
        fed = any(m[0] != "pkill" and not m[2] for m in met) and FED_KILL.search(command)
        return "own" if fed or any(m[0] == "pkill" for m in met) else None
    if "killall" in why or "does not parse" in why:
        return "others"
    searched = "is given its processes" in why
    unheld = [m for m in met if m[2] and (m[0] == "pkill" or searched)]
    for program, args, reason in unheld:
        words = [a for a in args if not a.startswith("-")]
        if program == "ps" or "patterns" in reason or not words or not all(PATHLIKE.search(w) for w in words):
            return "others"
    return "cannot tell"


def main() -> int:
    rows = [json.loads(line) for line in Path(sys.argv[1]).open(encoding="utf-8")]
    rows = [r for r in rows if "SEL-302" not in r["log"]]             # this task's own session
    want = sys.argv[3] if len(sys.argv) > 3 else None
    table, sessions, slow = collections.Counter(), collections.defaultdict(set), 0.0
    reasons, by_repo = collections.Counter(), collections.Counter()
    for r in rows:
        os.environ["TMPDIR"] = place(r)
        hook = {"tool_name": "Bash", "tool_input": {"command": r["command"]}, "cwd": r["cwd"]}
        t = time.perf_counter()
        refused = C.signal_refusal(hook) is not None
        slow = max(slow, time.perf_counter() - t)
        met, why = signals(r)
        assert refused == (why is not None), r["id"]
        kind = sort(met, why, r["command"]) or "no such signal"
        table[kind, refused] += 1
        sessions[kind].add(r["session"])
        if refused:
            reasons[re.sub(r"has \d+ patterns", "has several patterns", re.sub(r" \(.*|`-[^`]*`.*|;.*", "", why))] += 1
            by_repo[r["repo"]] += 1
        if want == kind or (want == "refused" and refused):
            print(json.dumps([r["repo"], r["at"][:16], why, r["command"][:700]]))
    print(f"{len(rows)} calls hold the word kill, pkill or killall; {rows and min(r['at'] for r in rows)[:10]} to "
          f"{max(r['at'] for r in rows)[:10]}")
    for kind in ("own", "others", "cannot tell", "no such signal"):
        print(f"{kind:16} through {table[kind, False]:4}  refused {table[kind, True]:4}  sessions {len(sessions[kind])}")
    print("refused, by reason:", *(f"\n  {n:4} {w}" for w, n in reasons.most_common()))
    print("refused, by repository:", dict(by_repo.most_common()))
    print(f"slowest reading of one call: {slow * 1000:.1f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
