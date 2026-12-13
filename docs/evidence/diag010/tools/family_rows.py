"""DIAG-010 evidence (copied unchanged in what it reads from docs/evidence/diag007/tools).

DIAG-007 evidence, step 1: the family `waiting_queue@factory` as the record holds it.

Adapted from factory `docs/evidence/diag020/family_rows.py` (DIAG-020, the same family in seldon). Read-only.

Prints, and writes `family_rows.md` and `family_events.json` into the evidence directory:
1. the count's factory rows of the family from the 14-day re-run (silent_intervals_14d.csv in the evidence
   directory), by who ended them and by length against the point to look;
2. the watch's raises of the family in factory (factory `state/tick.json` age_watch.raised);
3. the spans the watch counts as ended by a person or a Desktop thread (factory `state/age_watch.json`
   repeat_spans);
4. 2 and 3 merged the way `age_watch.family_events` merges them (overlapping spans are one event), from SINCE.

Usage (from the task's worktree):

    /opt/anaconda3/bin/python docs/evidence/diag010/tools/family_rows.py <factory checkout> <since, ISO Z>
"""
import csv
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
REPO = "factory"
FAMILY_KINDS = ("queue_not_moving", "idle_slot_with_candidates")


def ts(s):
    return datetime.strptime(s[:19] + "Z", "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) if s else None


def family_cat(cat: str) -> bool:
    return cat == "queue_not_moving" or cat.startswith("idle_slot:")


def main() -> int:
    primary = Path(sys.argv[1])
    since = ts(sys.argv[2])
    out = []
    say = out.append
    cache = json.loads((primary / "state/age_watch.json").read_text())
    q = cache["by_category"].get("queue_not_moving") or {}
    look_q = q.get("look_h")
    say(f"# The family waiting_queue@{REPO} in the record\n")
    say(f"Point to look for `queue_not_moving`: {look_q} h (factory state/age_watch.json, computed "
        f"{cache['computed_at']}; n = {q.get('n')} self-cleared episodes of every repository). The task was filed at "
        f"a point of 0.198 h (n 1017).\n")
    with open(HERE / "silent_intervals_14d.csv", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["kind"] in FAMILY_KINDS]
    summary = json.loads((HERE / "silent_intervals_14d.json").read_text())
    say(f"## 1. The count's rows, 14 days to {summary.get('now') or summary.get('until') or 'the re-run'}\n")
    say("| repository | kind | rows | hours | rows past the queue's point to look | their hours | median h | max h |")
    say("|---|---|---|---|---|---|---|---|")
    for repo in sorted({r["repo"] for r in rows}):
        for kind in FAMILY_KINDS:
            rs = [float(r["hours"]) for r in rows if r["repo"] == repo and r["kind"] == kind]
            if not rs:
                continue
            past = [h for h in rs if h > look_q]
            rs.sort()
            say(f"| {repo} | {kind} | {len(rs)} | {sum(rs):.1f} | {len(past)} | {sum(past):.1f} | "
                f"{rs[len(rs) // 2]:.3f} | {rs[-1]:.2f} |")
    mine = [r for r in rows if r["repo"] == REPO]
    say(f"\n### {REPO}'s rows past the point to look, by who ended them\n")
    enders, hours = Counter(), Counter()
    for r in mine:
        if float(r["hours"]) > look_q:
            enders[(r["kind"], r["ended_by"])] += 1
            hours[(r["kind"], r["ended_by"])] += float(r["hours"])
    say("| kind | ended by | rows | hours |")
    say("|---|---|---|---|")
    for k, n in sorted(enders.items(), key=lambda kv: -kv[1]):
        say(f"| {k[0]} | {k[1]} | {n} | {hours[k]:.1f} |")
    say(f"\n### Every {REPO} row past the point to look\n")
    say("| kind | start | end | h | ended by | how | waiting (first three) | slots |")
    say("|---|---|---|---|---|---|---|---|")
    for r in sorted(mine, key=lambda r: r["start"]):
        if float(r["hours"]) > look_q:
            say(f"| {r['kind']} | {r['start']} | {r['end']} | {float(r['hours']):.2f} | {r['ended_by']} | "
                f"{r['reason'][:70]} | {', '.join(r['holding_up'].split(', ')[:3])} | {r['detail'][:80]} |")
    tick = json.loads((primary / "state/tick.json").read_text())
    raised = (tick.get("age_watch") or {}).get("raised") or {}
    say(f"\n## 2. The watch's raises of the family in {REPO} (factory state/tick.json), all the record holds\n")
    say("| category | episode start | raised at | raise minus start, h |")
    say("|---|---|---|---|")
    spans = []
    n_raises = 0
    for cat, entries in sorted(raised.items()):
        if not family_cat(cat):
            continue
        for x in entries:
            if isinstance(x, dict):
                parts = str(x.get("key") or "").split("|")
                repo = x.get("repo") or (parts[0] if parts else "")
                start = x.get("start") or (parts[4] if len(parts) > 4 else None)
                if repo != REPO:
                    continue
                a, b = ts(start), ts(x["at"])
                say(f"| {cat} | {start} | {x['at']} | {(b - a).total_seconds() / 3600:.2f} |")
                if b >= since:
                    spans.append((a, b, f"raise {cat}"))
                    n_raises += 1
    say(f"\n## 3. The spans a person or a Desktop thread ended (factory state/age_watch.json repeat_spans), {REPO}\n")
    say("| category | start | end | h |")
    say("|---|---|---|---|")
    n_spans = 0
    for cat, rs in sorted((cache.get("repeat_spans") or {}).items()):
        if not family_cat(cat):
            continue
        for r in rs:
            if r.get("repo") == REPO:
                a, b = ts(r["start"]), ts(r["end"])
                say(f"| {cat} | {r['start']} | {r['end']} | {(b - a).total_seconds() / 3600:.2f} |")
                if b >= since:
                    spans.append((a, b, f"hand-ended {cat}"))
                    n_spans += 1
    spans.sort(key=lambda s: (s[0], s[1]))
    events = []
    for a, b, what in spans:
        if events and a <= events[-1][1]:
            events[-1][1] = max(events[-1][1], b)
            events[-1][2].append(what)
        else:
            events.append([a, b, [what]])
    say(f"\n## 4. Merged as age_watch.family_events merges them, from {sys.argv[2]}\n")
    say(f"{n_raises} raises and {n_spans} hand-ended spans ending at or after {sys.argv[2]} make {len(events)} events "
        f"(overlapping spans are one).\n")
    say("| # | start | end | h | made of |")
    say("|---|---|---|---|---|")
    for i, (a, b, what) in enumerate(events, 1):
        say(f"| {i} | {a:%Y-%m-%dT%H:%M:%SZ} | {b:%Y-%m-%dT%H:%M:%SZ} | {(b - a).total_seconds() / 3600:.2f} | "
            f"{'; '.join(what)} |")
    text = "\n".join(out) + "\n"
    (HERE / "family_rows.md").write_text(text)
    (HERE / "family_events.json").write_text(json.dumps(
        [{"start": f"{a:%Y-%m-%dT%H:%M:%SZ}", "end": f"{b:%Y-%m-%dT%H:%M:%SZ}", "made_of": what}
         for a, b, what in events], indent=1) + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
