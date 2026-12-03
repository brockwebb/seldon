#!/usr/bin/env python3
"""DIAG-002 evidence: what each `queue_not_moving` episode was, read from the record (zero tokens, writes two files).

    python docs/evidence/diag002/attribute.py --factory <factory checkout> --now 2026-12-03T04:22:00Z \
        --pmset <file of `pmset -g log` Sleep lines> --out docs/evidence/diag002

Imports factory's `scripts/silent_intervals.py` and calls its own readers and its own `queue_history`, so every
episode here is the count's episode. Nothing in factory is written. Two things are added to each episode:

1. the write the count's `ender` took as "who ended it": its event type, its task, the state it set, and whether the
   build that launched at the episode's end is the task that write was about;
2. what the dispatcher's passes did while the episode ran: seconds by pass outcome, seconds with no pass started for
   longer than the count's own `no_pass_factor` poll intervals, and how much of that the machine slept.

Outputs: `episodes_attributed.csv` (one row per episode) and `attribution.md` (the tables the RESULT quotes).
"""
import argparse
import csv
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

FIRST = re.compile(r"dispatcher|the tick|check-in|task session|review session|by factory:OODA|by coordinator$")
PERSON = re.compile(r"Desktop|human|not dispatched")
SLEEP_RE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) ([-+]\d{4}) Sleep\s.*?(\d+) secs\s*$")


def cls(open_, ended):
    if open_:
        return "open"
    if FIRST.search(ended):
        return "no_person"
    if PERSON.search(ended):
        return "person"
    return "other"


def sleeps(path):
    out = []
    for line in Path(path).read_text().splitlines():
        m = SLEEP_RE.match(line)
        if not m:
            continue
        t = datetime.strptime(m.group(1) + m.group(2), "%Y-%m-%d %H:%M:%S%z").astimezone(timezone.utc)
        out.append((t, t + timedelta(seconds=int(m.group(3)))))
    return out


def overlap(a0, a1, spans):
    return sum(max(0.0, (min(a1, b1) - max(a0, b0)).total_seconds()) for b0, b1 in spans)


def running_spans(t, now):
    """[(from, to)] in which the task's state was in_progress, from its own state events."""
    out, start = [], None
    for at, st, *_ in sorted(t.states, key=lambda x: x[0]):
        if st == "in_progress" and start is None:
            start = at
        elif st != "in_progress" and start is not None:
            out.append((start, at))
            start = None
    if start is not None:
        out.append((start, now))
    return out


def free_seconds(s, end, spans, slots_at):
    """Seconds of [s, end] in which fewer builds were in_progress than the repository had slots at that moment."""
    marks = sorted({s, end} | {x for a, b in spans for x in (a, b) if s < x < end})
    free = 0.0
    for t0, t1 in zip(marks, marks[1:]):
        mid = t0 + (t1 - t0) / 2
        n = sum(1 for a, b in spans if a <= mid < b)
        if n < slots_at(mid):
            free += (t1 - t0).total_seconds()
    return free


def what_it_was(free_share, top):
    if free_share < 0.5:
        return "A. every slot ran a build for most of it (no wait: the replay dated it back to the last build move)"
    if top.startswith("launched"):
        return "B. the hand-off between two passes (a pass had just launched or landed work)"
    if top.startswith("nothing_eligible"):
        return "C. the dispatcher read no candidate (the count's waiting task was not one then)"
    if top.startswith("no_pass_started:machine_asleep"):
        return "D. no pass started: the machine slept"
    if top.startswith("no_pass_started"):
        return "E. no pass started for over 3 polls, machine awake or no power record (a long pass, or no dispatcher)"
    if top.startswith("refused"):
        return "F. whole pass refused (" + top.split(":", 1)[1] + ")"
    if top == "stopped":
        return "G. dispatch stopped by its owner"
    if top.startswith("nothing_launched"):
        return "H. candidates deferred (" + top.split(":", 2)[2] + ")"
    if top == "premise_waiting":
        return "I. every chosen task's premise false"
    return "J. other (" + top + ")"


def pass_label(p, slots, is_check_in):
    if not p.finished:
        return "pass_not_finished"
    if p.launched:
        return ("launched_check_in_only" if all(is_check_in(i, p.files.get(i, "")) for i in p.launched)
                else "launched_build")
    if p.outcome == "refused":
        return f"refused:{p.refused}"
    if p.outcome == "nothing":
        waits = sorted({r for _, r, on in p.lines if on and r})
        if p.nothing == "eligible":
            why = sorted({r for _, r, on in p.lines if not on and r})
            return "nothing_eligible:" + "+".join(why or ["unnamed"])
        full = p.running is not None and p.running >= slots
        return ("nothing_launched:" + ("every_slot_running" if full else "slot_free") + ":"
                + "+".join(waits or ["no_wait_line"]))
    return p.outcome or "unknown"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--factory", required=True)
    ap.add_argument("--now", required=True)
    ap.add_argument("--pmset", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--look", type=float, default=0.633)
    a = ap.parse_args()
    root = Path(a.factory)
    sys.path.insert(0, str(root / "scripts"))
    import silent_intervals as si  # factory's own reader

    cfg = si.load_config(si.CONFIG_DEFAULT)
    si.ACTORS = dict(cfg["actors"])
    si.set_resolve(cfg)
    now = si.ts(a.now)
    since = now - timedelta(days=a.days)
    base = (root / cfg["repos_root"]).resolve()
    paths = {}
    for name, _ in si.pp.read_registry(root / cfg["registry"]):
        p = root if name == cfg["self_name"] else base / name
        if p.is_dir():
            paths[name] = p
    sessions = si.read_sessions(paths, cfg)
    table = si.outcome_table(cfg)
    asleep = sleeps(a.pmset)
    power_from = min((s for s, _ in asleep), default=None)
    par_since = si.ts(cfg["parallel_since"])

    captured = {}
    real_ender = si.ender

    def ender(rec, t0, t1, ids, sess):
        who = real_ender(rec, t0, t1, ids, sess)
        first = None
        for at, actor, s, kind, which in sorted(rec.actor_events, key=lambda x: x[0]):
            if at <= t0 or at > t1 or actor == "dispatcher":
                continue
            if ids is not None and not (set(x for x in which if x) & ids):
                continue
            if actor in ("governed_sync", "seldon-req"):
                continue
            first = (at, actor, kind, which)
            break
        captured[(rec.name, t0, t1)] = first
        return who

    si.ender = ender
    rows = []
    for name, path in sorted(paths.items()):
        rec = si.read_repo(name, path, cfg, since, sessions, now)
        if rec.unread and not rec.tasks:
            continue
        if "queue" not in cfg or not rec.dispatcher:
            continue
        si.read_passes(rec, cfg["pass_logs"].get(name, []), since, now, table)
        is_ci = si.check_in_reader(rec.tasks, cfg["check_in_pattern"])
        ooda = re.compile(cfg["check_in_pattern"])
        slots = rec.max_parallel
        limit = cfg["no_pass_factor"] * rec.poll_s
        passes = [p for p in rec.passes]
        spans = [sp for t in rec.tasks.values() if not ooda.match(t.name or "") for sp in running_spans(t, now)]

        def slots_at(at, name=name, slots=slots):
            return 1 if (name == cfg["self_name"] and at < par_since) else slots
        first_pass = passes[0].at if passes else None
        for e in si.queue_history(rec, cfg, since, now, sessions):
            s, end = max(e["start"], since), e["end"] or now
            who = str(e["ended_by"])
            c = cls(e["open"], who)
            first = captured.get((name, e["start"], e["end"])) if e["end"] else None
            f_kind = f_code = f_state = ""
            f_same = ""
            f_at_h = ""
            if first and c != "no_person" or (first and c == "no_person" and who != "dispatcher (by itself)"):
                at, actor, kind, which = first
                tids = [x for x in which if x and x in rec.tasks]
                f_kind = kind
                f_code = "+".join(rec.tasks[t].code or t[:8] for t in tids)
                if kind == "artifact_state_changed" and tids:
                    f_state = next((st for t0, st, *_ in rec.tasks[tids[0]].states if t0 == at), "")
                f_at_h = round((at - s).total_seconds() / 3600, 3)
                # the build that started at the episode's end: its launch event, or its state change to in_progress
                # (seldon writes the state change a few seconds before `dispatch_launched`)
                launched_at_end = {t.id for t in rec.tasks.values() if not ooda.match(t.name or "")
                                   and (any(l == e["end"] for l, _ in t.launches)
                                        or any(st_at == e["end"] and st == "in_progress" for st_at, st, *_ in t.states))}
                f_same = ("yes" if set(tids) & launched_at_end else "no") if launched_at_end else "no_build_launched"
            # what the passes did between start and end
            secs = Counter()
            inside = [p for p in passes if s <= p.at < end]
            before = [p for p in passes if p.at < s]
            marks = ([(s, pass_label(before[-1], slots, is_ci) if before else "before_first_pass_in_log")]
                     + [(p.at, pass_label(p, slots, is_ci)) for p in inside] + [(end, "")])
            for (t0, lab), (t1, _) in zip(marks, marks[1:]):
                d = (t1 - t0).total_seconds()
                if first_pass is None or t1 <= first_pass:
                    secs["no_pass_log_for_this_time"] += d
                    continue
                if d > limit:
                    gap0 = t0 + timedelta(seconds=limit)
                    secs[lab] += limit
                    slept = overlap(gap0, t1, asleep)
                    if power_from is None or gap0 < power_from:
                        secs["no_pass_started:no_power_record"] += d - limit
                    else:
                        secs["no_pass_started:machine_asleep"] += slept
                        secs["no_pass_started:machine_awake"] += d - limit - slept
                else:
                    secs[lab] += d
            total = sum(secs.values()) or 1.0
            top = secs.most_common(1)[0] if secs else ("", 0)
            dur = (end - s).total_seconds()
            free_share = round(free_seconds(s, end, spans, slots_at) / dur, 2) if dur > 0 else 1.0
            wrong_slots = (name == cfg["self_name"] and s < par_since and e.get("running") == 1 and slots == 2)
            rows.append(dict(
                repo=name, start=si.iso(s), end=si.iso(end), open=e["open"], hours=e["hours"], how=e.get("how") or "",
                ended_by=who, cls=c, running=e.get("running"), slots=e.get("slots"), n_waiting=len(e.get("waiting") or []),
                waiting=", ".join(e.get("waiting") or [])[:120],
                one_slot_days_read_with_two=wrong_slots, slot_free_share=free_share,
                what_it_was=what_it_was(free_share, top[0]),
                first_write=f_kind, first_write_task=f_code, first_write_state=f_state, first_write_at_h=f_at_h,
                build_launched_at_end_is_that_task=f_same,
                top_pass_reading=top[0], top_share=round(top[1] / total, 2),
                passes=len(inside),
                seconds_by_reading="; ".join(f"{k}={int(v)}" for k, v in secs.most_common())))
    out = Path(a.out)
    with (out / "episodes_attributed.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    L = []
    P = L.append
    P(f"# DIAG-002: the count's queue_not_moving episodes, attributed (--now {a.now}, {a.days} days)\n")
    P(f"Made by `docs/evidence/diag002/attribute.py`; one row per episode in `episodes_attributed.csv`. "
      f"{len(rows)} episodes; the point to look used for 'long' is {a.look} h.\n")

    def table_of(title, sel, key, hours=True):
        P(f"\n## {title}\n")
        g = defaultdict(lambda: [0, 0.0])
        for r in sel:
            k = key(r)
            g[k][0] += 1
            g[k][1] += r["hours"]
        P("| | n | hours |\n|---|---|---|")
        for k, (n, h) in sorted(g.items(), key=lambda x: -x[1][0]):
            P(f"| {k} | {n} | {h:.1f} |")
        P(f"| all | {len(sel)} | {sum(r['hours'] for r in sel):.1f} |")

    person = [r for r in rows if r["cls"] == "person"]
    table_of("1. Episodes the count says a person or a Desktop thread ended: what that first write was", person,
             lambda r: r["first_write"] + (f" -> {r['first_write_state']}" if r["first_write_state"] else ""))
    table_of("2. The same episodes: how the episode ended, and whether the build that launched was the task written about",
             person, lambda r: f"{r['how']} / launched task is the one written about: {r['build_launched_at_end_is_that_task']}")
    table_of("3. The same episodes: first write, by whether the episode was already past the point to look when it came",
             person, lambda r: (r["first_write"] + (f" -> {r['first_write_state']}" if r["first_write_state"] else "")
                                + (" / after the point to look" if r["first_write_at_h"] != "" and r["first_write_at_h"] > a.look
                                   else " / before the point to look")))
    long_ = [r for r in rows if r["hours"] > a.look and not r["open"]]
    P(f"\n## 4. Closed episodes longer than the point to look ({len(long_)}): seconds by what the passes read\n")
    tot = Counter()
    by_repo = defaultdict(Counter)
    for r in long_:
        for part in r["seconds_by_reading"].split("; "):
            if not part:
                continue
            k, v = part.rsplit("=", 1)
            tot[k] += int(v)
            by_repo[r["repo"]][k] += int(v)
    allh = sum(tot.values()) / 3600
    P("| reading of the pass in force | hours | share |\n|---|---|---|")
    for k, v in tot.most_common():
        P(f"| {k} | {v / 3600:.1f} | {v / 3600 / allh:.0%} |")
    P(f"| all | {allh:.1f} | |")
    P("\n### by repository (hours; readings over 1 h)\n")
    for repo, c in sorted(by_repo.items()):
        P(f"- {repo}: " + ", ".join(f"{k} {v / 3600:.1f}" for k, v in c.most_common() if v >= 3600))
    table_of("5. Closed episodes longer than the point to look, by the reading that held most of each", long_,
             lambda r: r["top_pass_reading"])
    table_of("6. Closed episodes longer than the point to look, by who the count says ended them", long_,
             lambda r: r["cls"])
    short = [r for r in rows if r["hours"] <= a.look and not r["open"]]
    table_of("7. Closed episodes at or under the point to look, by the reading that held most of each", short,
             lambda r: r["top_pass_reading"])
    wrong = [r for r in rows if r["one_slot_days_read_with_two"]]
    table_of("8. factory episodes from its one-slot days read as `1 of 2 slot(s) running`", wrong, lambda r: r["cls"])
    P(f"\nOf these, longer than the point to look: {sum(r['hours'] > a.look for r in wrong)}.")
    table_of("9. Every closed episode by slots as read", [r for r in rows if not r["open"]],
             lambda r: f"{r['repo']}: {r['running']} of {r['slots']}")
    closed = [r for r in rows if not r["open"]]
    table_of("11. Every closed episode by what it was", closed, lambda r: r["what_it_was"])
    table_of("12. Closed episodes longer than the point to look by what it was", long_, lambda r: r["what_it_was"])
    table_of("13. Episodes the count says a person or a Desktop thread ended, by what it was", person,
             lambda r: r["what_it_was"])
    table_of("14. The same, longer than the point to look", [r for r in person if r["hours"] > a.look],
             lambda r: r["what_it_was"])
    table_of("15. Closed episodes by how the count says each ended and whether a slot was free",
             closed, lambda r: f"{r['how']} / " + ("slot free under half the time" if r["slot_free_share"] < 0.5
                                                    else "slot free"))
    table_of("16. Closed episodes with every slot running a build for most of it (A), by repository",
             [r for r in closed if r["what_it_was"].startswith("A.")], lambda r: r["repo"])

    def p80(v):
        v = sorted(v)
        return v[min(len(v) - 1, int(0.8 * len(v)))] if v else float("nan")

    np_all = [r["hours"] for r in closed if r["cls"] == "no_person"]
    np_real = [r["hours"] for r in closed if r["cls"] == "no_person" and not r["what_it_was"].startswith("A.")]
    np_wait = [r["hours"] for r in closed if r["cls"] == "no_person" and r["what_it_was"][0] not in "AC"]
    P("\n## 17. The point to look (80th percentile of episodes that ended with no person), recomputed\n")
    P("| sample | n | p50 | p80 |\n|---|---|---|---|")
    for lab, v in (("as the count has it", np_all), ("without A", np_real), ("without A and C", np_wait)):
        vs = sorted(v)
        P(f"| {lab} | {len(v)} | {vs[len(vs) // 2]:.3f} | {p80(v):.3f} |")
    P("\n## 10. Open episodes\n")
    for r in rows:
        if r["open"]:
            P(f"- {r['repo']}: since {r['start']} ({r['hours']} h), waiting {r['waiting']}; {r['seconds_by_reading'][:300]}")
    (out / "attribution.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
