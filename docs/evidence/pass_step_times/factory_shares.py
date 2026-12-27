"""SEL-330: what `read_steps.py` rounds or does not print, for the same launching passes of one repository.

    python docs/evidence/pass_step_times/factory_shares.py <repository path> [--first N]

Read-only, standard library only. Reads `<repository>/.seldon/lock_journal.jsonl` and the repository's event store
(`.git/seldon/events.jsonl`, or `seldon_events.jsonl` in the tree where it has not been moved).
A launching pass is chosen as `read_steps.py` chooses it, and its time runs from the lease to the end of its first claim.
Printed: per pass its seconds, its largest step's share, the seconds of the three largest steps over all passes, its count of
`premise_review` rows and the load at its first launch (`dispatch_launched` `load1`, joined on the pass's holder and time);
then the unrounded median of the largest share, each step's median share, and rank correlations with the load.
Last, from the event store and the released rows alone, so for days before SEL-314 too: per UTC day the median time from the
lease to the first claim and the median load, for the passes that launched.
"""
import argparse
import json
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

SLACK = timedelta(seconds=2)


def ts(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(timezone.utc)


def rho(xs: list, ys: list) -> float:
    """Spearman's rank correlation; tied values share their mean rank."""
    def ranks(v):
        return [sum(y < x for y in v) + (sum(y == x for y in v) + 1) / 2 for x in v]
    return statistics.correlation(ranks(xs), ranks(ys))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repository", type=Path)
    ap.add_argument("--first", type=int, default=20)
    a = ap.parse_args()

    holds: dict = defaultdict(list)
    for text in (a.repository / ".seldon/lock_journal.jsonl").open(encoding="utf-8"):
        r = json.loads(text)
        holds[r.get("request_id")].append(r)
    launches, claims = defaultdict(list), defaultdict(list)
    store = a.repository / ".git/seldon/events.jsonl"
    if not store.is_file():
        store = a.repository / "seldon_events.jsonl"             # a repository whose store is still in its tree
    for text in store.open(encoding="utf-8"):
        if '"dispatch_launched"' not in text and '"in_progress"' not in text:
            continue
        ev = json.loads(text)
        p = ev["payload"]
        if ev["event_type"] == "dispatch_launched":
            launches[p.get("claimed_by")].append((ts(ev["timestamp"]), p.get("load1"), p.get("task_id")))
        elif ev["event_type"] == "artifact_state_changed" and p.get("to_state") == "in_progress":
            claims[p.get("artifact_id")].append(ts(ev["timestamp"]))

    def first_launch(rows: list):
        """(start of the hold, its first launch) of a released pass, or None when it launched nothing."""
        end = next((r for r in rows if r["event"] == "released"), None)
        if end is None or end["lock"] != "pass_lease" or not isinstance(end.get("held_s"), (int, float)):
            return None
        stop = ts(end["at"])
        start = stop - timedelta(seconds=end["held_s"])
        got = sorted(x for x in launches[end.get("holder")] if start - SLACK <= x[0] <= stop + SLACK)
        return (start, got[0]) if got else None

    passes = []
    for rows in holds.values():
        end = next((i for i, r in enumerate(rows) if r["event"] == "released"), None)
        steps = [r for r in rows[:end] if r["event"] == "step"]
        names = [r["step"] for r in steps]
        if not steps or rows[0]["lock"] != "pass_lease" or "claim" not in names:
            continue
        at = names.index("claim")
        if not {"worktree_wait", "session"} & set(names[at:]) or len(passes) >= a.first:
            continue
        got: Counter = Counter()
        for r in steps[:at + 1]:
            got[r["step"]] += r["seconds"]
        launch = first_launch(rows)
        passes.append(dict(at=rows[0]["at"][:19], got=got, total=sum(got.values()), load=launch[1][1] if launch else None,
                           reviews=names[:at + 1].count("premise_review")))
    if not passes:
        print("no launching pass with step rows")
        return
    every: Counter = Counter()
    for p in passes:
        every.update(p["got"])
    three = [k for k, _ in every.most_common(3)]
    print(f"{a.repository.name}: {len(passes)} launching pass(es); the three steps with the most seconds: {', '.join(three)}")
    for p in passes:
        top, s = p["got"].most_common(1)[0]
        p["share"] = s / p["total"]
        p["three"] = sum(p["got"][k] for k in three)
        print(f"  {p['at']}Z total {p['total']:6.1f} s, largest {top:<16} {p['share']:5.1%}; the three {p['three']:6.1f} s "
              f"({p['three'] / p['total']:.0%}), the rest {p['total'] - p['three']:5.1f} s; premise_review rows {p['reviews']}; "
              f"load {p['load']}")
    print(f"largest step's share: median {statistics.median(p['share'] for p in passes):.2%}; above 50 % in "
          f"{sum(p['share'] > .5 for p in passes)}, above 30 % in {sum(p['share'] > .3 for p in passes)}, of {len(passes)}")
    print(f"the three together: median {statistics.median(p['three'] / p['total'] for p in passes):.0%}; "
          f"lease to claim: median {statistics.median(p['total'] for p in passes):.1f} s")
    print("each step's share, median over the passes: " + ", ".join(
        f"{k} {m:.1%}" for m, k in sorted(((statistics.median(p["got"][k] / p["total"] for p in passes), k) for k in every),
                                          reverse=True)[:8]))
    known = [p for p in passes if p["load"] is not None]
    if len(known) > 2:
        load = [p["load"] for p in known]
        print(f"load at launch, {len(known)} pass(es): median {statistics.median(load):.1f}, {min(load)} to {max(load)}")
        print("rank correlation with the load: total "
              f"{rho(load, [p['total'] for p in known]):.2f}, " + ", ".join(
                  f"{k} {rho(load, [p['got'][k] for p in known]):.2f}" for k in three)
              + f", the rest {rho(load, [p['total'] - p['three'] for p in known]):.2f}")

        for name, part in (("30 or less", [p for p in known if p["load"] <= 30]), ("above 30", [p for p in known if p["load"] > 30])):
            if part:
                print(f"  load {name}: {len(part)} pass(es), largest share median "
                      f"{statistics.median(p['share'] for p in part):.1%}, total median "
                      f"{statistics.median(p['total'] for p in part):.1f} s")
    each = [p["got"]["premise_review"] / p["reviews"] for p in passes if p["reviews"]]
    print(f"premise reviews before the first claim: median {statistics.median(p['reviews'] for p in passes):.0f} a pass, "
          f"{statistics.median(each):.1f} s each")

    days = defaultdict(list)
    for rows in holds.values():
        found = first_launch(rows)
        if found:
            start, (when, load, task) = found
            claimed = [c for c in claims[task] if start - SLACK <= c <= when + SLACK]
            if claimed and load is not None:
                days[f"{start:%Y-%m-%d}"].append(((claimed[-1] - start).total_seconds(), load))
    print("per UTC day, every pass that launched: passes; lease to claim, median s; load at launch, median; the same for the "
          "passes at a load of 30 or less; and of 15 or less")
    for day in sorted(days)[-9:]:
        cells = []
        for limit in (float("inf"), 30, 15):
            rows = [r for r in days[day] if r[1] <= limit]
            cells.append(f"{len(rows):3}; {statistics.median(r[0] for r in rows):6.0f}; "
                         f"{statistics.median(r[1] for r in rows):6.1f}" if rows else f"  0; {'-':>6}; {'-':>6}")
        print(f"  {day}: " + " | ".join(cells))


if __name__ == "__main__":
    main()
