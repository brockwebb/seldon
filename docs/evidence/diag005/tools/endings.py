"""DIAG-005, read-only. How the episodes the pass logs or the path's own commits do not settle were ended.

P1 (seldon, 2026-10-12, a Desktop session's uncommitted files): MODEL-002's station events after the notice.
P3 (squiddy, 2026-10-22, `.githooks/commit-msg`): the commits in the half hour around it.
P5 (factory, 2026-11-24, untracked `logs/`): every commit from 23:30Z to 00:20Z and the history of `.gitignore`.
P6 (factory, 2026-11-28, a build's log): commits naming the log or the build that day.
P8/P9 (seldon, 2026-12-07, `seldon.yaml`): when SEL-176 reached main, and every later pass that printed
`seldon.yaml NOT committed` or a `dispatch_config_unreadable` line.

Writes stdout only.
"""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")


def git(repo, *a):
    return subprocess.run(["git", "-C", str(ROOT / repo), *a], capture_output=True, text=True, timeout=120).stdout


def store_of(repo):
    for c in (ROOT / repo / ".git" / "seldon" / "events.jsonl", ROOT / repo / "seldon_events.jsonl"):
        if c.exists():
            return c


print("P1 seldon MODEL-002 (019844b9): station events 2026-10-12T13:00Z to 2026-10-13T13:00Z")
with open(store_of("seldon"), encoding="utf-8", errors="replace") as fh:
    for n, line in enumerate(fh, 1):
        if "019844b9" not in line or '"link_created"' in line:
            continue
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        t = e.get("timestamp", "")[:19]
        if "2026-10-12T13:00" <= t <= "2026-10-13T13:00":
            p = e.get("payload") or {}
            props = p.get("properties", p)
            keep = {k: props[k] for k in ("state", "to_state", "from_state", "criterion", "passes", "exit_code",
                                          "outcome", "dirty_paths") if k in props}
            print(f"   {n} {t}Z {e.get('event_type')} actor={e.get('actor')} {json.dumps(keep)[:300]}")
print("   commits on main 2026-10-12T13:00Z to 2026-10-13T12:10Z:")
for ln in git("seldon", "log", "main", "--since=2026-10-12T13:00:00Z", "--until=2026-10-13T12:10:00Z", "--reverse",
              "--format=%cI %h %s").splitlines()[:25]:
    print("     " + ln[:170])

print("\nP3 squiddy: commits on main 2026-10-22T11:30Z to 12:10Z")
for ln in git("squiddy", "log", "main", "--since=2026-10-22T11:30:00Z", "--until=2026-10-22T12:10:00Z", "--reverse",
              "--format=%cI %h %s").splitlines():
    print("     " + ln[:170])

print("\nP5 factory: commits on main 2026-11-24T23:30Z to 2026-11-25T00:20Z")
for ln in git("factory", "log", "main", "--since=2026-11-24T23:30:00Z", "--until=2026-11-25T00:20:00Z", "--reverse",
              "--format=%cI %h %s").splitlines():
    print("     " + ln[:170])
print("   history of factory .gitignore:")
for ln in git("factory", "log", "main", "--reverse", "--format=%cI %h %s", "--", ".gitignore").splitlines():
    print("     " + ln[:170])
print("   factory .gitignore lines naming logs now:",
      [ln for ln in (ROOT / "factory" / ".gitignore").read_text().splitlines() if "log" in ln.lower()])

print("\nP6 factory: commits on main 2026-11-28T14:00Z to 22:00Z naming the build, its log or desktop_commit")
for ln in git("factory", "log", "main", "--since=2026-11-28T14:00:00Z", "--until=2026-11-28T22:00:00Z", "--reverse",
              "--format=%cI %h %s").splitlines():
    if re.search(r"fac40|index build|desktop_commit|FCT-9|logs", ln, re.I):
        print("     " + ln[:190])

print("\nP8/P9 seldon: SEL-176 on main")
for ln in git("seldon", "log", "main", "--reverse", "--format=%cI %h %s", "--grep=SEL-176").splitlines()[:6]:
    print("     " + ln[:170])
logs = sorted((ROOT / "seldon" / "logs" / "dispatch").glob("seldon_dispatch.*.log")) + [
    ROOT / "seldon" / "logs" / "seldon_dispatch.log"]
FIRE = re.compile(r"^=== (20\S+Z) \| ")
hits, fires, unread = [], 0, []
for log in logs:
    at = None
    with open(log, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = FIRE.match(line)
            if m:
                at = m.group(1)
                fires += at >= "2026-12-07T06:30:00Z"
                continue
            if at and "seldon.yaml NOT committed" in line:
                hits.append(at)
            if at and ("dispatch_config_unreadable" in line or "cannot read" in line and "release" in line):
                unread.append((at, line.strip()[:200]))
print(f"   passes that printed `seldon.yaml NOT committed`, whole log: {hits}")
print(f"   passes fired since 2026-12-07T06:30Z: {fires}; lines naming an unreadable configuration since: "
      f"{len([u for u in unread if u[0] >= '2026-12-07T06:30:00Z'])}")
for u in unread[:6]:
    print("     ", u)
n = 0
with open(store_of("seldon"), encoding="utf-8", errors="replace") as fh:
    for line in fh:
        if '"dispatch_config_unreadable"' in line:
            n += 1
            if n <= 4:
                e = json.loads(line)
                print("   event:", e.get("timestamp", "")[:19], json.dumps(e.get("payload"))[:300])
print(f"   dispatch_config_unreadable events in seldon's store: {n}")
