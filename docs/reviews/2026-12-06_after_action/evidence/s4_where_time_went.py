"""Step 4: where the time and the tokens went, per repository, in the window.

Definitions, each computed from the event store alone:
- session hours: sum of `dispatch_finished.wall_clock_s` (the model session, launch to exit).
- gate hours: `gate_run.seconds` by tier and call site (seldon, factory, critical-thinking-ai). Squiddy's gate is its
  kit pass, run as a check inside the session: `stop_gate` check seconds whose command names kitpass or pytest, and
  `gate_recorded.gate.seconds`.
- finished, waiting to merge: from a finish whose outcome is not merged (and whose session left a result) to that
  task's later merged finish, its move to a terminal state, or the window's end.
- idle with work filed: hours in which no session of the repository was running while at least one task that later
  launched had been filed and was not blocked. It is an upper reading of "idle with ready work": a task waiting on a
  declared predecessor or on a producer's lease is counted as filed work.
- tokens: per launch, the last cumulative `tokens` its `stop_gate`/`part_complete` records carry (input + cache
  writes + output, seldon's measure); a launch with none takes its `session_stop` reading; a launch with neither is
  counted as unread.
- product or machine: a task changes a product when its `**Touches:**` header names a product path of its repository
  (PRODUCT below) or, with no such header, when it is a build task of squiddy or critical-thinking-ai. Every seldon
  task, every check-in, review, diagnosis, return and filing answer is the machine or its record.
"""
import collections
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import lib  # noqa: E402

PRODUCT = {
    "squiddy": ("squiddy/", "kit/", "schema/", "tools/", "graphs/", "governed/"),
    "critical-thinking-ai": ("book/", "course/", "graphs/", "corpus/", "research/", "deliverables/"),
    "factory": ("graphs/", "corpus/", "library/"),
    "seldon": (),
}
MERGED = ("merged", "breaker_tripped_merged", "regated_merged")
tot_tokens = collections.Counter()
tot_share = collections.Counter()


def kind2(tk):
    k = tk["kind"]
    if k == "review" and re.search(r"REVIEW-\d+[A-Z]?-F\d", tk["source_file"] + tk["name"]):
        return "review fix"
    return k


for name in lib.REPOS:
    r = lib.Repo(name)
    fins = [e for e in r.finishes if lib.in_window(e["timestamp"])]
    print(f"\n== {name}")
    sess_h = sum((e["payload"].get("wall_clock_s") or 0) for e in fins) / 3600
    print(f"sessions finished: {len(fins)}; session hours: {sess_h:.1f}")

    gates = [e for e in r.by_type.get("gate_run", []) if lib.in_window(e["timestamp"])]
    by = collections.defaultdict(list)
    for e in gates:
        p = e["payload"]
        by[(p.get("call_site"), p.get("tier"))].append(p.get("seconds") or 0)
    for k, v in sorted(by.items()):
        print(f"gate_run {k}: n={len(v)} hours={sum(v)/3600:.1f} median_min={statistics.median(v)/60:.1f}")
    full = [e for e in gates if e["payload"].get("tier") == "full"]
    if full:
        ck = [e for e in full if r.tasks.get(e["payload"].get("task_id"), {}).get("kind") == "check-in"]
        print(f"whole-suite runs: {len(full)} = {sum(e['payload']['seconds'] for e in full)/3600:.1f} h; for check-ins: "
              f"{len(ck)} = {sum(e['payload']['seconds'] for e in ck)/3600:.1f} h; red: "
              f"{sum(1 for e in full if e['payload'].get('outcome') != 'pass')}")
        last48 = [e for e in full if e["timestamp"] >= "2026-12-04T07:00:00Z"]
        if last48:
            s = [e["payload"]["seconds"] for e in last48]
            ck48 = [e for e in last48 if r.tasks.get(e["payload"].get("task_id"), {}).get("kind") == "check-in"]
            print(f"  last 48 h of the window: {len(s)} runs, {sum(s)/3600:.1f} h, median {statistics.median(s)/60:.1f} min, "
                  f"tests in the last run {last48[-1]['payload'].get('tests_run')}; for check-ins {len(ck48)}")
    if name == "squiddy":
        secs, n = 0.0, 0
        for e in r.by_type.get("stop_gate", []):
            if not lib.in_window(e["timestamp"]):
                continue
            for part in e["payload"].get("parts") or []:
                for c in part.get("checks") or []:
                    if re.search(r"kitpass|pytest", c.get("command") or ""):
                        secs += float(c.get("seconds") or 0)
                        n += 1
        gr = [e for e in r.by_type.get("gate_recorded", []) if lib.in_window(e["timestamp"])]
        g = [float(e["payload"]["gate"].get("seconds") or 0) for e in gr]
        print(f"kit pass / pytest checks inside sessions: n={n} hours={secs/3600:.1f}; gate_recorded: n={len(g)} "
              f"hours={sum(g)/3600:.1f} median_min={(statistics.median(g)/60 if g else 0):.1f}")

    # A gate's length by day, from the first gate_run the store holds (the growth of the whole suite).
    allfull = [e for e in r.by_type.get("gate_run", []) if e["payload"].get("tier") == "full"
               and e["payload"].get("outcome") == "pass"]
    byday = collections.defaultdict(list)
    for e in allfull:
        byday[e["timestamp"][:10]].append(e["payload"].get("seconds") or 0)
    if byday:
        days = sorted(byday)
        pick = days[:2] + [d for d in days if d >= "2026-11-30"]
        print("whole-suite green runs by day (n, median s): " + "; ".join(
            f"{d[5:]} n={len(byday[d])} {statistics.median(byday[d]):.0f}s" for d in pick))

    # Finished and waiting to merge.
    waits, paperwork = [], []
    for tk in r.tasks.values():
        fs = tk["finishes"]
        for i, f in enumerate(fs):
            p = f["payload"]
            if not lib.in_window(f["timestamp"]) or p.get("outcome") in MERGED:
                continue
            if p.get("outcome") == "return_unfiled":
                # The work is on main; the task is not completed until its return is filed (AD-036-R41).
                done = next((w for w, s in tk["states"] if w > f["timestamp"] and s in ("completed", "superseded")), None)
                paperwork.append((lib.hours(f["timestamp"], min(done or lib.WINDOW_END, lib.WINDOW_END)), tk["code"]))
                continue
            if not p.get("result_present"):
                continue
            later = next((g["timestamp"] for g in fs[i + 1:] if g["payload"].get("outcome") in MERGED), None)
            term = next((w for w, s in tk["states"] if w > f["timestamp"] and s in ("completed", "superseded", "withdrawn")), None)
            nxt = next((g["timestamp"] for g in fs[i + 1:]), None)
            end = min(x for x in (later, term, nxt, lib.WINDOW_END) if x)
            waits.append((lib.hours(f["timestamp"], end), tk["code"], p.get("outcome"), (p.get("merge") or {}).get("reason")))
    print(f"finished with a result and not merged, hours to the next act on it: {lib.dist([w[0] for w in waits])}")
    for w in sorted(waits, reverse=True)[:4]:
        print(f"   {w[0]:.1f} h {w[1]} {w[2]} {w[3]}")
    if paperwork:
        print(f"merged, then not completed for want of a return (return_unfiled), hours to completion: "
              f"{lib.dist([w[0] for w in paperwork])}: " + ", ".join(f"{c} {h:.1f}" for h, c in sorted(paperwork, reverse=True)))

    # Idle with work filed: minute grid over the window.
    start, end = lib.ts(lib.WINDOW_START), lib.ts(lib.WINDOW_END)
    n = int((end - start).total_seconds() // 60)
    running = [0] * n
    waiting = [0] * n

    def mark(arr, a, b):
        ia = max(0, int((lib.ts(a) - start).total_seconds() // 60))
        ib = min(n, int((lib.ts(b) - start).total_seconds() // 60))
        for i in range(ia, ib):
            arr[i] += 1

    for tk in r.tasks.values():
        fin = {f["payload"].get("child_session_id"): f["timestamp"] for f in tk["finishes"]}
        for la in tk["launches"]:
            mark(running, la["timestamp"], fin.get(la["payload"].get("child_session_id")) or la["timestamp"])
        if tk["launches"]:
            blocked_spans = []
            st = tk["states"]
            for i, (w, s) in enumerate(st):
                if s == "blocked":
                    blocked_spans.append((w, st[i + 1][0] if i + 1 < len(st) else lib.WINDOW_END))
            a, b = tk["created"], tk["launches"][0]["timestamp"]
            if b > lib.WINDOW_START and a < lib.WINDOW_END and not blocked_spans:
                mark(waiting, max(a, lib.WINDOW_START), min(b, lib.WINDOW_END))
    stop_i = int((lib.ts(lib.OPERATOR_STOP) - start).total_seconds() // 60)
    idle = sum(1 for i in range(n) if running[i] == 0 and waiting[i] > 0)
    idle_before = sum(1 for i in range(stop_i) if running[i] == 0 and waiting[i] > 0)
    busy = sum(1 for i in range(n) if running[i] > 0)
    two = sum(1 for i in range(n) if running[i] > 1)
    print(f"window hours {n/60:.0f}; a session running {busy/60:.1f} h (two or more: {two/60:.1f} h); no session running "
          f"while a later-launched task was filed: {idle/60:.1f} h ({idle_before/60:.1f} h before his stop)")

    # Tokens by kind and by product/machine.
    tok = collections.Counter()
    share = collections.Counter()
    unread = 0
    readings = collections.defaultdict(list)
    for typ in ("stop_gate", "part_complete", "session_stop"):
        for e in r.by_type.get(typ, []):
            p = e["payload"]
            t = p.get("tokens") if typ != "session_stop" else (p.get("reading") or {}).get("tokens")
            if t is not None and p.get("task_id"):
                readings[p["task_id"]].append((e["timestamp"], t))
    for tk in r.tasks.values():
        fin = {f["payload"].get("child_session_id"): f["timestamp"] for f in tk["finishes"]}
        for la in tk["launches"]:
            a = la["timestamp"]
            b = fin.get(la["payload"].get("child_session_id")) or lib.WINDOW_END
            if not lib.in_window(b):
                continue
            rs = [t for (w, t) in readings.get(tk["id"], []) if a <= w <= b]
            if not rs:
                unread += 1
                continue
            t = max(rs)
            k = kind2(tk)
            tok[k] += t
            text = r.task_text(tk) or ""
            m = re.search(r"^\*\*Touches:\*\*\s*(.*)$", text, flags=re.M)
            if k in ("build", "review fix") and name != "seldon":
                if m:
                    product = any(seg.strip().strip("`").startswith(PRODUCT[name]) for seg in re.split(r"[,;]\s*", m.group(1)))
                else:
                    product = name in ("squiddy", "critical-thinking-ai")
            else:
                product = False
            label = "product" if product else ("record of the machine" if k in ("check-in", "return", "filing answers") else "machine")
            share[label] += t
    total = sum(tok.values())
    print(f"tokens read: {total/1e6:.2f}M ({total}) over launches; launches with no token reading: {unread}")
    print("  by kind: " + "; ".join(f"{k} {v/1e6:.2f}M ({100*v/total:.0f}%)" for k, v in tok.most_common()))
    print("  by what it changed: " + "; ".join(f"{k} {v/1e6:.2f}M ({100*v/total:.0f}%)" for k, v in share.most_common()))
    tot_tokens.update(tok)
    tot_share.update(share)

    # Commits on main in the window, by the first word of the subject.
    log = lib.git(name, "log", "main", "--since=2026-12-01T00:00:00Z", "--until=2026-12-06T07:00:00Z", "--format=%s")
    subj = [s for s in log.splitlines() if s.strip()]
    pref = collections.Counter(re.split(r"[(:\s]", s, maxsplit=1)[0].lower() for s in subj)
    print(f"commits on main in the window: {len(subj)}; by first word: {dict(pref.most_common(12))}")
    log48 = lib.git(name, "log", "main", "--since=2026-12-04T07:00:00Z", "--until=2026-12-06T07:00:00Z", "--format=%s")
    print(f"  in its last 48 h: {len([s for s in log48.splitlines() if s.strip()])}")

total = sum(tot_tokens.values())
print(f"\n== all four: {total/1e6:.2f}M tokens read")
print("by kind: " + "; ".join(f"{k} {v/1e6:.2f}M ({100*v/total:.0f}%)" for k, v in tot_tokens.most_common()))
print("by what it changed: " + "; ".join(f"{k} {v/1e6:.2f}M ({100*v/total:.0f}%)" for k, v in tot_share.most_common()))
