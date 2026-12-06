"""Step 6: does a merge in seldon change the behaviour of another repository's running line, and how fast.

Reads: (1) what `import seldon` resolves to under each interpreter the dispatchers use; (2) each dispatcher's
launchd job (its ProgramArguments and environment); (3) seldon's release events in the window (built, promoted,
rolled back, removed); (4) the seldon code each consumer session actually ran, from the `path` its `stop_gate`
record carries (a release directory named by commit, or the live checkout); (5) for every red whole-suite gate of a
consumer whose failing file went red under two or more tasks, the newest seldon release promoted before the first red.
"""
import collections
import glob
import json
import plistlib
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import lib  # noqa: E402

print("== 1. what `import seldon` resolves to, per interpreter (run from /tmp)")
for py in ("/opt/anaconda3/bin/python", "/Users/brock/GitHub/squiddy/.venv/bin/python", "/Users/brock/GitHub/seldon/.venv/bin/python"):
    r = subprocess.run([py, "-c", "import seldon,sys;print(seldon.__file__)"], capture_output=True, text=True, cwd="/tmp")
    print(f"{py}: {(r.stdout or r.stderr).strip().splitlines()[-1][:160]}")

print("\n== 2. the dispatchers' launchd jobs")
for p in sorted(glob.glob(str(Path.home() / "Library/LaunchAgents/*.plist"))):
    if "dispatch" not in Path(p).name:
        continue  # only the dispatchers' jobs are this study's business; other jobs on the machine are not read
    try:
        d = plistlib.load(open(p, "rb"))
    except (plistlib.InvalidFileException, ValueError, OSError) as e:
        print(f"{Path(p).name}: unreadable ({e})")  # a dispatcher job that does not parse is reported
        continue
    args = " ".join(str(a) for a in d.get("ProgramArguments") or [])
    if "dispatch" not in args and "dispatch" not in p:
        continue
    env = {k: v for k, v in (d.get("EnvironmentVariables") or {}).items() if re.search(r"SELDON|PYTHONPATH|PATH$", k)}
    print(f"{Path(p).name}: interval {d.get('StartInterval')}; args: {args[:230]}; env: { {k: str(v)[:110] for k, v in env.items()} }")

sel = lib.Repo("seldon")
print("\n== 3. seldon's release events in the window")
rel = collections.defaultdict(list)
for t in ("release_built", "release_promoted", "release_rolled_back", "release_removed", "release_unpinned"):
    for e in sel.by_type.get(t, []):
        if lib.in_window(e["timestamp"]):
            rel[t].append(e)
    byday = collections.Counter(e["timestamp"][:10] for e in rel[t])
    print(f"{t}: {len(rel[t])}; by day {dict(sorted(byday.items()))}")
for t in ("release_promoted", "release_rolled_back"):
    if rel[t]:
        print(f"sample {t}: {json.dumps(rel[t][-1]['payload'])[:420]}")
why = collections.Counter(str((e["payload"].get("reason") or e["payload"].get("why") or ""))[:80] for e in rel["release_rolled_back"])
print(f"rolled back, by reason: {dict(why.most_common(5))}")
promoted = sorted((e["timestamp"], (e["payload"].get("commit") or e["payload"].get("release") or "")[:10]) for e in rel["release_promoted"])
first_rel = min((e["timestamp"] for e in sel.by_type.get("release_built", [])), default=None)
print(f"first release ever built: {first_rel}")

print("\n== 4. the seldon code each session ran (from its stop_gate `path`), per repository")
for n in lib.REPOS:
    r = lib.Repo(n)
    kinds = collections.Counter()
    shas = collections.OrderedDict()
    for e in r.by_type.get("stop_gate", []):
        if not lib.in_window(e["timestamp"]):
            continue
        path = e["payload"].get("path") or ""
        m = re.search(r"\.seldon/releases/([0-9a-f]{8,40})", path)
        if m:
            kinds["a release directory"] += 1
            shas.setdefault(m.group(1)[:10], e["timestamp"])
        elif "/GitHub/seldon" in path and n != "seldon":
            kinds["seldon's live checkout"] += 1
        elif not path:
            kinds["no path recorded"] += 1
        else:
            kinds["its own tree only"] += 1
    byday = collections.Counter(t[:10] for t in shas.values())
    print(f"{n}: stop gates by seldon code: {dict(kinds)}; distinct releases seen {len(shas)}; first seen by day {dict(sorted(byday.items()))}")

print("\n== 5. seldon merges to main in the window that changed seldon/ code")
log = lib.git("seldon", "log", "main", "--since=2026-12-01T00:00:00Z", "--until=2026-12-06T07:00:00Z",
              "--format=%H %cI %s", "--", "seldon/")
code_commits = [ln for ln in log.splitlines() if ln.strip()]
print(f"commits on main touching seldon/: {len(code_commits)}; by day: "
      f"{dict(sorted(collections.Counter(ln.split()[1][:10] for ln in code_commits).items()))}")

print("\n== 6. consumer reds shared by two or more tasks, and the newest seldon release promoted before the first")
for n in ("factory", "critical-thinking-ai"):
    r = lib.Repo(n)
    red = [e for e in r.by_type.get("gate_run", []) if lib.in_window(e["timestamp"]) and e["payload"].get("tier") == "full"
           and e["payload"].get("outcome") != "pass"]
    byfile = collections.defaultdict(list)
    for e in red:
        for f in e["payload"].get("failed_files") or []:
            byfile[f].append(e)
    for f, evs in sorted(byfile.items(), key=lambda kv: -len(kv[1])):
        tasks = {e["payload"].get("task_id") for e in evs}
        if len(tasks) < 2:
            continue
        first, last = min(e["timestamp"] for e in evs), max(e["timestamp"] for e in evs)
        before = [p for p in promoted if p[0] <= first]
        names_seldon = "seldon" in (r.root / f).read_text(errors="replace") if (r.root / f).exists() else None
        rel_txt = f"release {before[-1][1]} promoted {lib.hours(before[-1][0], first)*60:.0f} min before" if before else "no release promoted before it"
        print(f"{n} {f}: red in {len(evs)} gates of {len(tasks)} tasks, {first[5:16]} to {last[5:16]}; {rel_txt}; "
              f"the test file names seldon: {names_seldon}")
