"""Steps 1 and 5: every stop of work the record shows in the window, with its own times.

Sections: (A) his stop and each lift; (B) the usage limit, read as the cluster of `session_failed` finishes;
(C) dirty-tree refusals as episodes; (D) finished work that did not merge and waited over an hour; (E) pass-level
refusals as episodes; (F) passes that did not run; (G) whole-suite gates that went red, and how many shared a failing
test file with another task's red gate inside 24 hours (a red not caused by the change); (H) held alarms; (I) tasks
filed into a repository while its stop file was present; (J) the first check-in or diagnosis that names each
not-landed task (who noticed, when).
"""
import collections
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import lib  # noqa: E402

MERGED = ("merged", "breaker_tripped_merged", "regated_merged")
PASS_LOG = {"seldon": ["logs/seldon_dispatch.log"], "factory": ["logs/seldon_dispatch.log"],
            "squiddy": ["logs/squiddy_dispatch.log"], "critical-thinking-ai": ["logs/seldon_dispatch.log"]}
repos = {n: lib.Repo(n) for n in lib.REPOS}


def iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def episodes(times: list[str], gap_min: float) -> list[tuple[str, str, int]]:
    out = []
    for t in sorted(times):
        if out and lib.hours(out[-1][1], t) * 60 <= gap_min:
            out[-1] = (out[-1][0], t, out[-1][2] + 1)
        else:
            out.append((t, t, 1))
    return out


print("== A. his stop, and each lift")
for n, r in repos.items():
    d = r.root / ".seldon"
    for p in sorted(d.glob("DISPATCH_STOP*")):
        print(f"{n}: {p.name} placed (mtime) {iso(p.stat().st_mtime)}")
    for e in r.by_type.get("dispatch_observed_stop", []):
        if e["timestamp"] >= lib.WINDOW_START:
            print(f"   dispatcher first observed a stop file at {e['timestamp'][:19]}Z")
    last_before = max((e["timestamp"] for e in r.launches if e["timestamp"] < lib.OPERATOR_STOP), default=None)
    first_after = min((e["timestamp"] for e in r.launches if e["timestamp"] > lib.OPERATOR_STOP), default=None)
    print(f"   last launch before 02:42Z 12-06: {last_before and last_before[:19]}; first launch after: {first_after and first_after[:19]}")

print("\n== B. sessions that failed (no result), by repository and hour: the usage limit is the cluster")
allfail = []
for n, r in repos.items():
    f = [e for e in r.finishes if lib.in_window(e["timestamp"]) and e["payload"].get("outcome") == "session_failed"]
    allfail += [(e["timestamp"], n, e["payload"]["task_id"]) for e in f]
    print(f"{n}: {len(f)}; by hour: {dict(sorted(collections.Counter(e['timestamp'][:13] for e in f).items()))}")
cluster = [x for x in allfail if "2026-12-05T01:00" <= x[0] <= "2026-12-05T03:00"]
if cluster:
    print(f"cluster 2026-12-05 01:00Z to 03:00Z: {len(cluster)} sessions, first {min(cluster)[0][:19]}, last {max(cluster)[0][:19]}")
    back = []
    for t, n, tid in cluster:
        nxt = min((e["timestamp"] for e in repos[n].tasks[tid]["launches"] if e["timestamp"] > t), default=None)
        back.append(lib.hours(t, nxt) if nxt else None)
    print(f"   relaunched later: {sum(1 for b in back if b is not None)} of {len(back)}; hours to relaunch: {lib.dist(back)}")

print("\n== C. dirty-tree stuck notices as episodes (a gap over 30 min starts a new one)")
for n, r in repos.items():
    ev = [e for e in r.by_type.get("dispatch_stuck", []) if lib.in_window(e["timestamp"]) and e["payload"].get("criterion") == "dirty_tree"]
    if not ev:
        continue
    paths = collections.Counter(p for e in ev for p in (e["payload"].get("dirty_paths") or [])[:3])
    print(f"{n}: {len(ev)} notices on {len({e['payload'].get('task_id') for e in ev})} tasks; paths: {dict(paths.most_common(6))}")
    for a, b, c in episodes([e["timestamp"] for e in ev], 30):
        firsts = [e["payload"].get("first_seen") for e in ev if a <= e["timestamp"] <= b and e["payload"].get("first_seen")]
        print(f"   {a[:19]} to {b[11:19]} notices {c}; tree first seen dirty {min(firsts)[:19] if firsts else '?'}")

print("\n== D. finished with a result, not merged, over 1 h before the next act (merge, relaunch, terminal state)")
rows = []
for n, r in repos.items():
    for tk in r.tasks.values():
        fs = tk["finishes"]
        for i, f in enumerate(fs):
            p = f["payload"]
            if not lib.in_window(f["timestamp"]) or p.get("outcome") in MERGED or p.get("outcome") == "return_unfiled":
                continue
            if not p.get("result_present"):
                continue
            later = [g["timestamp"] for g in tk["launches"] if g["timestamp"] > f["timestamp"]]
            later += [g["timestamp"] for g in fs[i + 1:]]
            later += [w for w, s in tk["states"] if w > f["timestamp"] and s in ("completed", "superseded", "withdrawn")]
            later += [e["timestamp"] for e in r.by_type.get("dispatch_redrive", []) if e["payload"].get("task_id") == tk["id"] and e["timestamp"] > f["timestamp"]]
            end = min(later + [lib.WINDOW_END])
            h = lib.hours(f["timestamp"], end)
            if h > 1:
                rows.append((f["timestamp"], n, tk["code"], p.get("outcome"), (p.get("merge") or {}).get("reason"), h, tk["id"]))
print(f"episodes: {len(rows)}; hours: {lib.dist([x[5] for x in rows])}")
for x in sorted(rows):
    print(f"   {x[0][:16]} {x[1]} {x[2]} {x[3]}/{x[4]} waited {x[5]:.1f} h")

print("\n== E. pass-level refusals as episodes (gap over 20 min starts a new one), episodes over 30 min listed")
for n, r in repos.items():
    by = collections.defaultdict(list)
    for e in r.by_type.get("dispatch_refused", []):
        if lib.in_window(e["timestamp"]):
            by[e["payload"].get("reason")].append(e["timestamp"])
    for reason, ts_ in by.items():
        eps = episodes(ts_, 20)
        long = [(a, b, c) for a, b, c in eps if lib.hours(a, b) > 0.5]
        print(f"{n} {reason}: {len(ts_)} records, {len(eps)} episodes; over 30 min: "
              + "; ".join(f"{a[5:16]} for {lib.hours(a, b):.1f} h" for a, b, c in long))

print("\n== F. passes that did not run: gaps over 30 min between `fire` lines with no session of that repository running")
for n, r in repos.items():
    fires = []
    logs = [r.root / p for p in PASS_LOG[n]] + sorted((r.root / "logs" / "dispatch").glob("seldon_dispatch.*.log")) \
        + sorted((r.root / "logs").glob("*_dispatch.log.2026*"))
    for p in logs:
        if not p.exists():
            continue
        with open(p, errors="replace") as f:
            for line in f:
                m = re.match(r"=== (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ) \|", line)
                if m and lib.in_window(m.group(1)):
                    fires.append(m.group(1))
    fires = sorted(set(fires))
    spans = []
    for tk in r.tasks.values():
        fin = {f["payload"].get("child_session_id"): f["timestamp"] for f in tk["finishes"]}
        for la in tk["launches"]:
            spans.append((la["timestamp"], fin.get(la["payload"].get("child_session_id")) or la["timestamp"]))
    gaps = []
    for a, b in zip(fires, fires[1:]):
        h = lib.hours(a, b)
        if h > 0.5:
            covered = any(s <= a and e >= b for s, e in spans)
            part = any(s < b and e > a for s, e in spans)
            if not covered:
                gaps.append((a, b, h, part))
    print(f"{n}: fire lines read {len(fires)} (first {fires[0][:16] if fires else None}); gaps not covered by one running session: {len(gaps)}, "
          f"{sum(g[2] for g in gaps):.1f} h")
    for a, b, h, part in sorted(gaps, key=lambda g: -g[2])[:6]:
        print(f"   {a[:16]} to {b[5:16]} {h:.1f} h{' (a session ran in part of it)' if part else ''}")

print("\n== G. whole-suite gates that went red")
for n, r in repos.items():
    red = [e for e in r.by_type.get("gate_run", []) if lib.in_window(e["timestamp"]) and e["payload"].get("tier") == "full"
           and e["payload"].get("outcome") != "pass"]
    allf = [e for e in r.by_type.get("gate_run", []) if lib.in_window(e["timestamp"]) and e["payload"].get("tier") == "full"]
    if not allf:
        continue
    shared = 0
    files = collections.Counter()
    for e in red:
        ff = set(e["payload"].get("failed_files") or [])
        files.update(ff)
        for o in red:
            if o is e or o["payload"].get("task_id") == e["payload"].get("task_id"):
                continue
            if abs(lib.hours(e["timestamp"], o["timestamp"])) <= 24 and ff & set(o["payload"].get("failed_files") or []):
                shared += 1
                break
    nofile = sum(1 for e in red if not e["payload"].get("failed_files"))
    print(f"{n}: red {len(red)} of {len(allf)} whole-suite runs; sharing a failing file with another task's red inside 24 h: {shared}; "
          f"red with no failing file recorded (timeout or error): {nofile}")
    print(f"   red by day: {dict(sorted(collections.Counter(e['timestamp'][:10] for e in red).items()))}")
    print(f"   failing files: {dict(files.most_common(6))}")

print("\n== H. held alarms (`dispatch_held`): tasks, and the oldest age at an alarm")
for n, r in repos.items():
    ev = [e for e in r.by_type.get("dispatch_held", []) if lib.in_window(e["timestamp"])]
    if ev:
        ages = [e["payload"].get("age_s", 0) / 3600 for e in ev]
        esc = sum(1 for e in ev if e["payload"].get("escalated"))
        print(f"{n}: {len(ev)} alarms on {len({e['payload'].get('task_id') for e in ev})} tasks; age at alarm h: {lib.dist(ages)}; escalated: {esc}")

print("\n== I. tasks filed into a repository while its stop file was present (from 02:42Z 12-06 to its lift or now)")
LIFT = {"seldon": "2026-12-06T03:31:00Z", "factory": "2026-12-06T10:28:00Z"}
for n, r in repos.items():
    end = LIFT.get(n, "2026-12-07T00:00:00Z")
    inn = [tk for tk in r.tasks.values() if lib.OPERATOR_STOP <= tk["created"] < end]
    print(f"{n}: {len(inn)} filed while stopped (stop to {end[:16]}); by actor {dict(collections.Counter(t['actor'] for t in inn))}")
    for tk in inn[:6]:
        print(f"   {tk['created'][:16]} {tk['actor']} {lib.short(tk['name'], 100)}")

print("\n== J. who first named each not-landed task of section D: the first later task file that cites its code")
for x in sorted(rows, key=lambda x: -x[5])[:14]:
    when, n, code, outcome, reason, h, tid = x
    hit = None
    for m, rr in repos.items():
        for tk in rr.tasks.values():
            if tk["created"] <= when or tk["id"] == tid or code in ("other", "filing", "return"):
                continue
            text = (tk["name"] + " " + tk["description"])
            if re.search(rf"\b{re.escape(code)}\b", text) or (rr.task_text(tk) and re.search(rf"\b{re.escape(code)}\b", rr.task_text(tk)[:6000])):
                if hit is None or tk["created"] < hit[0]:
                    hit = (tk["created"], m, tk["code"], tk["actor"])
    if hit:
        print(f"   {n} {code} not merged {when[5:16]} ({outcome}/{reason}, waited {h:.1f} h): first named {lib.hours(when, hit[0]):.1f} h later by {hit[1]} {hit[2]} (filed by {hit[3]})")
    else:
        print(f"   {n} {code} not merged {when[5:16]} ({outcome}/{reason}, waited {h:.1f} h): no later task file names it")
