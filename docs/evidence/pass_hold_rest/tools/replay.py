"""SEL-375 evidence tool: where in a producer's pass each of a consumer's refused passes read the lease.

Read-only. Usage:

    python docs/evidence/pass_hold_rest/tools/replay.py <consumer checkout> <first day> <last day> <producer checkout>...

A refused pass is one whose log says `refused: environment_in_flight: <producer>: ... phase pass since`. The moment it
read the lease is the end of the last `launch_gates` step of that pass in the consumer's own lock journal (SEL-314):
station (a) runs next and reads the leases first. A pass from before the consumer's release wrote step rows takes the
time of its `dispatch_refused` record instead (`by record`, ADDENDUM 16's own reading, a second or two late; one record
is written per holding window, so a second pass refused in one window has none). So does a pass whose first review came
before the producer took its lease: a later task's review met it. The producer's hold is the `pass_lease` hold of its lock journal that
covers that moment, and its step rows (each row's `at` is the step's END) place the moment in one of:

    release    before the release step ended
    opening    after the filing lock's wait, to the first `claims_in_flight` (whether a second lane is open)
    sweep      in a `sweep`, `sweep_stale_kept` or `sweep_scratch` step
    front      the rest, to the last `tree_state` before the first `evaluate_queue` (filing-lock wait, reap, redrive,
               reconcile, OODA, cadence)
    evaluate   then, to the end of `pass_alarms`
    middle     then, to the last step before the usage-limit gate (kept work, re-gates, main's child, imports)
    launch     then, to the end of the pass (limits, gates, premise review, launches, push)
    unplaced   no covering hold, or a hold without the step rows that bound these

`evaluate` and `launch` are the let-through stretches of `criterion.md` (column "by the criterion"). The rule as built
also lets `opening` and `sweep` through (column "by the rule").
"""
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from seldon.core.events import read_events

LET_THROUGH = ("evaluate", "launch")
RULE = LET_THROUGH + ("opening", "sweep")
SWEEPS = ("sweep", "sweep_stale_kept", "sweep_scratch")
FIRE = re.compile(r"^=== (\S+Z) \| seldon-dispatch fire")
REFUSED = re.compile(r"environment_in_flight: (\S+?): .*? holds it, task (\S+), phase pass since")
MIDDLE = ("land_kept_work", "main_red_regate", "record_pending", "verdict_work", "main_run_start", "project_imports")


def ts(s: str) -> float:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def holds(repo: Path) -> list:
    """Each finished `pass_lease` hold: its start, end and step rows in the order they ended."""
    open_, out = {}, []
    for line in (repo / ".seldon" / "lock_journal.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line) if line.strip() else {}
        if r.get("lock") != "pass_lease":
            continue
        rid = r["request_id"]
        if r["event"] == "acquired":
            open_[rid] = {"start": ts(r["at"]), "steps": []}
        elif r["event"] == "step" and rid in open_:
            open_[rid]["steps"].append((ts(r["at"]), r["step"], r["seconds"]))
        elif r["event"] == "released" and rid in open_:
            out.append({**open_.pop(rid), "end": ts(r["at"])})
    return out


def place(hold: dict | None, t: float) -> tuple:
    """`(stretch, the step that ended next)` for the moment `t` in `hold`."""
    if hold is None:
        return "unplaced", None
    s = hold["steps"]
    nxt = next((n for at, n, _ in s if at >= t), None)
    first = next((i for i, x in enumerate(s) if x[1] == "evaluate_queue"), None)
    release = max((at for at, n, _ in s if n == "release_step"), default=hold["start"])
    if t <= release:
        return "release", nxt
    if first is None:
        return "unplaced", nxt
    tree = max((at for at, n, _ in s[:first] if n == "tree_state"), default=None)
    alarms = max((at for at, n, _ in s if n == "pass_alarms"), default=None)
    if tree is None or alarms is None:
        return "unplaced", nxt
    if t <= tree:
        lock = max((at for at, n, _ in s[:first] if n == "filing_lock_wait"), default=release)
        claims = next((at for at, n, _ in s if n == "claims_in_flight"), release)
        return ("opening" if lock < t <= claims else "sweep" if nxt in SWEEPS else "front"), nxt
    if t <= alarms:
        return "evaluate", nxt
    middle = max((at for at, n, _ in s if n in MIDDLE), default=alarms)
    return ("middle" if t <= middle else "launch"), nxt


def main() -> int:
    consumer, first, last = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    producers = {Path(p).name: holds(Path(p)) for p in sys.argv[4:]}
    mine = []
    for h in holds(consumer):
        gates = [at for at, n, _ in h["steps"] if n == "launch_gates"]
        mine.append((h["start"], h["end"], max(gates) if gates else None))
    records = sorted(ts(e["timestamp"]) for e in read_events(consumer) if e.get("event_type") == "dispatch_refused"
                     and (e.get("payload") or {}).get("reason") == "environment_in_flight")
    lags, sources = [], Counter()
    fires, cur = [], None
    for line in (consumer / "logs" / "seldon_dispatch.log").read_text(errors="replace").splitlines():
        m = FIRE.match(line)
        if m:
            cur = {"at": m.group(1), "by": {}}
            fires.append(cur)
        elif cur is not None and line.startswith("refused: "):
            for name, _task in REFUSED.findall(line):
                cur["by"][name] = None
    days, per, steps = defaultdict(Counter), defaultdict(Counter), Counter()
    print("| fire | read | how | producer | stretch | the step that ended next |\n|---|---|---|---|---|---|")
    for i, f in enumerate(fires):
        if not f["by"] or not first <= f["at"][:10] <= last:
            continue
        lo, hi = ts(f["at"]), ts(fires[i + 1]["at"]) if i + 1 < len(fires) else float("inf")
        read = next((r for a, _b, r in mine if lo <= a < hi and r is not None), None)
        rec = next((r for r in records if lo <= r < hi), None)
        if read and rec:
            lags.append(rec - read)
        for name in f["by"]:
            def covering(t):
                return next((h for h in producers.get(name, []) if t and h["start"] <= t <= h["end"]), None)
            at = read if covering(read) or not rec else rec
            source = "no time" if at is None else ("by step" if at == read else "by record")
            sources[source] += 1
            hold = covering(at)
            where, nxt = place(hold, at) if at else ("unplaced", None)
            f["by"][name] = where
            per[name][where] += 1
            steps[(name, where, nxt)] += 1
            shown = datetime.fromtimestamp(at, timezone.utc).strftime("%H:%M:%S") if at else "-"
            print(f"| {f['at']} | {shown} | {source} | {name} | {where} | {nxt or '-'} |")
        day = days[f["at"][:10]]
        day["refused"] += 1
        day["let_through"] += all(w in LET_THROUGH for w in f["by"].values())
        day["rule"] += all(w in RULE for w in f["by"].values())
        day["unplaced"] += "unplaced" in f["by"].values()
    print("\n| day | refused for a producer's pass | cannot be placed | let through by the criterion | by the rule |"
          "\n|---|---:|---:|---:|---:|")
    days["all"] = sum(days.values(), Counter())
    for d in sorted(days):
        c = days[d]
        n = c["refused"] or 1
        print(f"| {d} | {c['refused']} | {c['unplaced']} | {c['let_through']} ({c['let_through'] / n:.0%}) | "
              f"{c['rule']} ({c['rule'] / n:.0%}) |")
    print(f"\nread times: {dict(sources)}; where both are known the record is {sorted(lags)[len(lags) // 2]:.1f} s after "
          f"the step's (median of {len(lags)}, largest {max(lags):.1f})" if lags else f"\nread times: {dict(sources)}")
    print("\n| producer | stretch | refusals |\n|---|---|---:|")
    for name in sorted(per):
        for where, c in per[name].most_common():
            print(f"| {name} | {where} | {c} |")
    print("\n| producer | stretch | next step to end | refusals |\n|---|---|---|---:|")
    for (name, where, nxt), c in steps.most_common():
        print(f"| {name} | {where} | {nxt or '-'} | {c} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
