"""Step 2: how long a fix waited.

A fix task is a task (not a filing) filed or first launched in the window whose file carries a `**Failure class:**`
header, a `**Lands:**` header, a filing it answers (`**Answers:**`, `**Filing answered:**`, `**Filings answered:**`)
or the word fix in its title. For each: hours filed to first launch, first launch to first merge, and the number of
other tasks launched in that repository between its filing and its launch. A task not launched (or not merged) by
the window's end is counted as waiting to the window's end and marked.

Recurrence while it waited: the instances factory's failure-class register (`state/failure_classes.json`, read as
it stands, never rebuilt) holds for the class the task's header names, dated between the task's filing and its merge.

Beside it, the same wait for build tasks that are not fixes and for check-ins, and the age of filings (the
cross-repository route a fault takes: a consumer files, the producer answers with a task).
"""
import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import lib  # noqa: E402

REGISTER = lib.GITHUB / "factory" / "state" / "failure_classes.json"
reg = json.loads(REGISTER.read_text())
classes = {}
for c in reg["classes"]:
    classes[c["id"]] = c
    for k in c.get("keys") or []:
        classes.setdefault(k if isinstance(k, str) else str(k), c)
print(f"failure-class register: generated {reg['generated']}, {len(reg['classes'])} classes")

HEAD = lambda h, text: re.search(rf"^\*\*{h}:\*\*\s*(.*)$", text, flags=re.M)  # noqa: E731


def why_fix(tk: dict, text: str) -> list[str]:
    why = []
    if HEAD("Failure class", text):
        why.append("class")
    if HEAD("Lands", text):
        why.append("lands")
    if HEAD("Answers", text) or HEAD("Filing answered", text) or HEAD("Filings answered", text):
        why.append("answers")
    title = text.splitlines()[0] if text else tk["name"]
    if re.search(r"\bfix", title, flags=re.I):
        why.append("title")
    return why


rows_all = []
for name in lib.REPOS:
    r = lib.Repo(name)
    launch_times = sorted((e["timestamp"], e["payload"]["task_id"]) for e in r.launches)
    fix, other_build, checkin = [], [], []
    for tk in r.tasks.values():
        first_launch = tk["launches"][0]["timestamp"] if tk["launches"] else None
        if not (lib.in_window(tk["created"]) or lib.in_window(first_launch)):
            continue
        text = r.task_text(tk) or ""
        if HEAD("Kind", text) and "filing" in HEAD("Kind", text).group(1).lower():
            continue
        if tk["kind"].startswith("filing ("):
            continue
        merged = r.first_merge(tk)
        end_wait = first_launch or lib.WINDOW_END
        wait = lib.hours(tk["created"], end_wait)
        if wait is None or wait < 0:
            continue
        run = lib.hours(first_launch, merged) if first_launch and merged else None
        between = sum(1 for t, tid in launch_times if tk["created"] < t < end_wait and tid != tk["id"])
        row = {"repo": name, "code": tk["code"], "name": tk["name"], "filed": tk["created"], "launched": first_launch,
               "merged": merged, "wait_h": wait, "run_h": run, "between": between, "kind": tk["kind"]}
        why = why_fix(tk, text)
        if why:
            row["why"] = "+".join(why)
            m = HEAD("Failure class", text)
            cid = m.group(1).split("|")[0].strip().strip("`") if m else None
            row["class"] = cid
            c = classes.get(cid) if cid else None
            if c:
                end = merged or lib.WINDOW_END
                row["recur"] = sum(1 for i in c["instance_list"] if tk["created"] < i["at"] <= end)
                row["class_total"] = c["instances"]
            else:
                row["recur"] = None
            fix.append(row)
        elif tk["kind"] == "check-in":
            checkin.append(row)
        else:
            other_build.append(row)
    print(f"\n== {name}")
    for label, rows in (("fix tasks", fix), ("other tasks (not check-ins)", other_build), ("check-ins", checkin)):
        nl = sum(1 for x in rows if not x["launched"])
        nm = sum(1 for x in rows if x["launched"] and not x["merged"])
        print(f"{label}: {len(rows)} (never launched by window end: {nl}; launched, not merged under this task: {nm})")
        print(f"   filed->launch h : {lib.dist([x['wait_h'] for x in rows])}")
        print(f"   launch->merge h : {lib.dist([x['run_h'] for x in rows])}")
        b = sorted(x["between"] for x in rows)
        if b:
            print(f"   other launches between filing and launch: median {b[len(b)//2]}, max {b[-1]}, sum {sum(b)}")
    by_why = collections.Counter(x["why"] for x in fix)
    print(f"fix tasks by what marks them: {dict(by_why)}")
    known = [x for x in fix if x["recur"] is not None]
    print(f"fix tasks whose header names a class the register holds: {len(known)} of {len(fix)}; "
          f"instances of their classes while they waited to merge: {sum(x['recur'] for x in known)}; "
          f"with at least one recurrence: {sum(1 for x in known if x['recur'])}")
    rows_all += fix

    # Filings: the cross-repository route. Age from filed to closed (any terminal state), open ones to window end.
    ages, open_n = [], 0
    for tk in r.tasks.values():
        if not tk["kind"].startswith("filing ("):
            continue
        closed = next((w for w, s in tk["states"] if s in ("completed", "superseded", "withdrawn", "closed")), None)
        if closed and closed < lib.WINDOW_START:
            continue
        if tk["created"] >= lib.WINDOW_END:
            continue
        if closed and closed < lib.WINDOW_END:
            ages.append(lib.hours(tk["created"], closed))
        else:
            open_n += 1
            ages.append(lib.hours(tk["created"], lib.WINDOW_END))
    if ages:
        print(f"filings open at any time in the window: {len(ages)} (still open at window end: {open_n}); "
              f"age h: {lib.dist(ages)}")

print("\n== the twenty longest waits, filed to first launch, all four repositories")
print("repo | code | wait h | launch->merge h | other launches between | recurrences while waiting (class total) | what")
for x in sorted(rows_all, key=lambda x: -x["wait_h"])[:20]:
    run = f"{x['run_h']:.1f}" if x["run_h"] is not None else ("not merged" if x["launched"] else "not launched")
    rec = (("no class header" if not x["class"] else "class not in register") if x["recur"] is None
           else f"{x['recur']} ({x.get('class_total')})")
    print(f"{x['repo']} | {x['code']} | {x['wait_h']:.1f} | {run} | {x['between']} | {rec} | {lib.short(x['name'], 95)}"
          f" | class: {x['class']} | filed {x['filed'][:16]}")

print("\n== the ten fix tasks with the most recurrences of their class between filing and merge")
for x in sorted([x for x in rows_all if x["recur"]], key=lambda x: -x["recur"])[:10]:
    run = f"{x['run_h']:.1f}" if x["run_h"] is not None else ("not merged" if x["launched"] else "not launched")
    print(f"{x['repo']} | {x['code']} | wait {x['wait_h']:.1f} h | launch->merge {run} | recurrences {x['recur']} of "
          f"{x.get('class_total')} | {x['class']} | {lib.short(x['name'], 80)}")

out = Path(__file__).with_name("s2_fix_rows.json")
out.write_text(json.dumps(rows_all, indent=0))
print(f"\nrows written: {out.name} ({len(rows_all)})")
