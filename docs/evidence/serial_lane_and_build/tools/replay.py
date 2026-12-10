"""SEL-217 step 4: the replay of factory's pass log against the serial pass that launches a build beside its check-in.

Read-only over factory. Usage (from the task's worktree):

    python docs/evidence/serial_lane_and_build/tools/replay.py <factory checkout> <since ISO Z> <until ISO Z> \
        > docs/evidence/serial_lane_and_build/replay.md

Reads factory's pass log and its rotations and its event store with DIAG-007's own readers
(`docs/evidence/diag007/tools/episodes.py`: `read_tasks`, `read_passes`, the same pass classes), and DIAG-007's count
rows (`docs/evidence/diag007/silent_intervals_14d.csv`) with factory's point to look (`state/age_watch.json`).

Per pass that launched only a check-in (a `(supervisor pid` launch of a lane task and no other launch), with a next
pass: did the next pass launch a build, and does anything between say the build became eligible after the check-in's
pass? "Became eligible later" is read from factory's event store: the build was registered after the check-in's pass
fired, or an event names the build (a state change, an update, an addendum, a refusal) between the check-in's pass's
fire and the next pass's fire. A build with neither was eligible at the check-in's pass as far as the record shows, and
SEL-217's pass would have launched it there.

Then the count's rows longer than the point to look whose lost passes include such a pass: each replayed with the wait
ending at its first such pass (that pass's fire plus the seconds the actual launching pass took from fire to launch).
"""
import csv
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DIAG = HERE.parent / "diag007"
sys.path.insert(0, str(DIAG / "tools"))
import episodes as E  # noqa: E402


def events_by_task(repo: Path) -> dict:
    """id8 -> [(time, event_type, reason)] for every event whose payload names the task."""
    out = {}
    with open(repo / ".git/seldon/events.jsonl") as fh:
        for line in fh:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            p = ev.get("payload") or {}
            tid = p.get("task_id") or p.get("artifact_id") or p.get("worktree_task")
            if not tid:
                continue
            out.setdefault(str(tid)[:8], []).append((E.ts(ev.get("timestamp")), ev.get("event_type"),
                                                     p.get("reason") or p.get("to_state") or ""))
    return out


#: A refusal of the whole pass for a sibling's lease on factory's environment names the first task it would have
#: reviewed, but it is about the pass, not the task: the check-in's own pass passed the same review (it launched).
PASS_WIDE = {"environment_in_flight", "lease_held"}


def created_at(evs: list):
    return next((t for t, kind, _ in evs if kind == "artifact_created"), None)


def main() -> int:
    repo, since, until = Path(sys.argv[1]), E.ts(sys.argv[2]), E.ts(sys.argv[3])
    tasks, launches = E.read_tasks(repo)
    launched_at = {i: t for t, i in launches}
    passes, files = E.read_passes(repo, tasks)
    by_task = events_by_task(repo)
    say = print
    say("# SEL-217 replay: factory's passes that launched only a check-in, and the build the next pass launched\n")
    say(f"Read-only over factory `{repo}`. Pass log files: {files}. Event store `.git/seldon/events.jsonl`. "
        f"Window from {E.iso(since)} to {E.iso(until)} (DIAG-007's). Tool: "
        "`docs/evidence/serial_lane_and_build/tools/replay.py` (DIAG-007's readers).\n")
    win = [p for p in passes if since <= p["at"] <= until]
    lane_only = [p for p in win if p["lane_only"] and p["next"]]
    idx = {id(p): i for i, p in enumerate(passes)}
    say("## 1. Each pass that launched only a check-in\n")
    say("A build \"eligible at the check-in's pass\" is one the record shows no reason to have waited: registered "
        "before that pass fired, and named by no event between that fire and the fire of the pass that launched it (a "
        "refusal of a whole pass for a sibling's lease, `environment_in_flight` or `lease_held`, is the pass's and not "
        "the build's: the check-in's own pass passed that review). When the next pass launched no build, the "
        "first later pass that did is read the same way, with the passes between named by DIAG-007's letters.\n")
    say("| pass fired | check-in | next pass fired | s to next | build launched by | build | registered | "
        "events on the build between | verdict |")
    say("|---|---|---|---|---|---|---|---|---|")
    held_next = held_later = later = none = 0
    gaps = []
    verdicts = {}
    for p in lane_only:
        i = idx[id(p)]
        nxt = passes[i + 1]
        gap = (nxt["at"] - p["at"]).total_seconds()
        ci = ", ".join(tasks.get(x, {}).get("code", x) for x in p["bg"])
        j = next((k for k in range(i + 1, len(passes)) if passes[k]["builds"]), None)
        if j is None:
            verdicts[id(p)] = None
            none += 1
            say(f"| {E.iso(p['at'])} | {ci} | {E.iso(nxt['at'])} | {gap:.0f} | - | - | - | - | "
                "no build launched since |")
            continue
        q = passes[j]
        between_passes = passes[i + 1:j]
        b = q["builds"][0]
        evs = by_task.get(b, [])
        reg_at = created_at(evs)
        mid = [(t, k, r) for t, k, r in evs if t and p["at"] <= t < q["at"] and k != "artifact_created"
               and not (k == "dispatch_refused" and r in PASS_WIDE)]
        by = "the next pass" if j == i + 1 else (f"{E.iso(q['at'])}, after "
                                                 f"{' '.join(E.lost_class(x) for x in between_passes)}")
        between = "; ".join(f"{E.iso(t)} {k} {r}".strip() for t, k, r in mid) or "none"
        if reg_at is None or reg_at >= p["at"] or mid:
            verdict = "became eligible later"
            later += 1
            verdicts[id(p)] = None
        else:
            verdict = "eligible at the check-in's pass"
            verdicts[id(p)] = q
            if j == i + 1:
                held_next += 1
                gaps.append(gap)
            else:
                held_later += 1
        say(f"| {E.iso(p['at'])} | {ci} | {E.iso(nxt['at'])} | {gap:.0f} | {by} | "
            f"{tasks.get(b, {}).get('code', b)} ({b}) | {E.iso(reg_at)} | {between} | {verdict} |")
    held = held_next + held_later
    say(f"\nPasses that launched only a check-in, with a next pass: **{len(lane_only)}** (DIAG-007's count: 19). The "
        f"next pass launched a build eligible at the check-in's pass: **{held_next}**. A later pass did, after passes "
        f"that launched no build: **{held_later}**. The build became eligible later: {later}. No build launched since: "
        f"{none}.")
    if gaps:
        say(f"\nFor the {held_next}, fire to next fire: median {statistics.median(gaps):.0f} s, min {min(gaps):.0f} s, "
            f"max {max(gaps):.0f} s.")
    say(f"\nUnder SEL-217 the pass that launched the check-in launches that build too, so the passes that launched "
        f"only a check-in while a build was eligible fall from {held} to 0 (predicted 19 to 0; {len(lane_only) - held} "
        f"of the 19 had no build eligible at that pass by the record).")
    refute = 15
    say(f"\nRefutation condition (the task's): fewer than {refute} of the 19 had a build the same evaluation held "
        f"eligible. Read: {held}. {'Not refuted.' if held >= refute else 'REFUTED.'}\n")

    say("## 2. The count's long rows that include such a pass, replayed\n")
    cache = json.loads((repo / "state/age_watch.json").read_text())
    look = cache["by_category"]["queue_not_moving"]["look_h"]
    with open(DIAG / "silent_intervals_14d.csv", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["repo"] == "factory" and r["kind"] == "queue_not_moving"
                and since <= E.ts(r["start"]) <= until and float(r["hours"]) > look]
    say(f"Point to look {look} h (factory `state/age_watch.json`, computed {cache['computed_at']}). A row is replayed "
        f"from its first check-in-only pass whose build was eligible there (section 1): under SEL-217 the build "
        f"launches in that pass just after the check-in, so the wait ends at the check-in's `dispatch_launched` record "
        f"instead of the row's end, and the replayed hours are the counted hours less (row end - that record). The "
        f"count's hours are the watch's, not the wall's, and can start after the row's start; a replayed 0.00 is a "
        f"row whose counted hours began after the check-in's launch, which the count would not hold at all.\n")
    say("| start | end | counted h | lost passes | check-in pass that would launch the build | saved s | replayed h | "
        "under the point |")
    say("|---|---|---|---|---|---|---|---|")
    only_l = with_l = under = shorter = 0
    only_l_under = 0
    for r in rows:
        a, b = E.ts(r["start"]), E.ts(r["end"])
        h = float(r["hours"])
        inside = [p for p in passes if a < p["at"] <= b]
        last = max((i for i, p in enumerate(inside) if p["builds"]), default=None)
        lost = inside if last is None else inside[:last]
        ender = None if last is None else inside[last]
        letters = " ".join(E.lost_class(p) for p in lost)
        if not any(p["lane_only"] for p in lost):
            say(f"| {E.iso(a)} | {E.iso(b)} | {h:.2f} | {letters or '-'} | - | - | {h:.2f} | "
                f"{'yes' if h <= look else 'no'} |")
            continue
        with_l += 1
        only_l += 1 if all(E.lost_class(p).replace("t", "") == "L" for p in lost) else 0
        first = next((p for p in lost if verdicts.get(id(p)) is not None and verdicts[id(p)] is ender), None)
        if first is None or ender is None:
            say(f"| {E.iso(a)} | {E.iso(b)} | {h:.2f} | {letters} | none eligible | 0 | {h:.2f} | "
                f"{'yes' if h <= look else 'no'} |")
            continue
        ci_at = min(launched_at[x] for x in first["bg"] if x in launched_at)
        saved = (b - ci_at).total_seconds()
        new_h = max(h - saved / 3600, 0.0)
        shorter += 1
        under += 1 if new_h <= look else 0
        if all(E.lost_class(p).replace("t", "") == "L" for p in lost):
            only_l_under += 1 if new_h <= look else 0
        say(f"| {E.iso(a)} | {E.iso(b)} | {h:.2f} | {letters} | {E.iso(first['at'])} | {saved:.0f} | {new_h:.2f} | "
            f"{'yes' if new_h <= look else 'no'} |")
    say(f"\nLong rows: {len(rows)} (DIAG-007: 16). Including a check-in-only pass: {with_l} (DIAG-007: 14), of which "
        f"{only_l} lost only such passes (`L`, or `tL` where a release trial's gate ran first; DIAG-007 named 5 with "
        f"`L` alone). Replayed shorter: {shorter}. Replayed at or under the point to look: {under}; of the {only_l} "
        f"that lost only such passes, {only_l_under}. The hypothesis predicted DIAG-007's 5 `L`-only rows under the "
        f"point (about 0.10 h each) and the other 9 rows one poll shorter.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
