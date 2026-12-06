"""Step 7a.1 and 7a.2: the standing measurements, and which fixes have a before and an after.

Part 1 lists each standing store: whether git tracks it (so an overwritten file still has a history), how many
commits changed it, and which of factory's and seldon's scripts name it (what reads or writes it).
Part 2 reads `scripts/lessons.yaml` dispositions (a kind of failure, the fix said to answer it, its date) against
`state/lessons.json`'s weekly counts, and counts fixes with a before and an after. It also counts the per-task
evidence folders and the one-time readings that sit only there.
"""
import collections
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import lib  # noqa: E402

FAC = lib.GITHUB / "factory"
STORES = [
    ("factory", "seldon_events.jsonl"), ("factory", "state/lessons.json"), ("factory", "state/failure_classes.json"),
    ("factory", "state/age_watch.json"), ("factory", "state/tick_log.jsonl"), ("factory", "state/tick.json"),
    ("factory", "state/week_latest.json"), ("factory", "state/cost_manager/remaining.json"),
    ("factory", "docs/baselines/FB-1.md"), ("factory", "bank/grants"), ("factory", "site"),
    ("factory", ".seldon/lock_journal.jsonl"), ("factory", ".seldon/dispatch_last_pass.json"),
    ("factory", "logs/dispatch"), ("factory", "state/prior_art_verdicts.jsonl"),
    ("seldon", ".git/seldon/events.jsonl"), ("seldon", "state/prior_art_queries.jsonl"),
    ("seldon", "docs/decisions/register"), ("squiddy", "kit/ledger/passes.jsonl"),
]
print("== 1. standing stores: tracked by git, commits that changed it, scripts that name it")
scripts = {p: p.read_text(errors="replace") for d in (FAC / "scripts", lib.GITHUB / "seldon" / "seldon" / "core",
                                                        lib.GITHUB / "seldon" / "seldon" / "commands")
           for p in d.glob("*.py")}
for repo, rel in STORES:
    p = lib.GITHUB / repo / rel
    exists = p.exists()
    tracked = bool(subprocess.run(["git", "-C", str(lib.GITHUB / repo), "ls-files", "--", rel], capture_output=True, text=True).stdout.strip())
    ncommits = 0
    if tracked:
        ncommits = len(lib.git(repo, "log", "--format=%h", "--", rel).splitlines())
    key = Path(rel).name if not p.is_dir() else rel.rstrip("/").split("/")[-1] + "/"
    readers = sorted({s.stem for s, text in scripts.items() if key in text})
    size = p.stat().st_size if exists and p.is_file() else (sum(1 for _ in p.iterdir()) if exists else 0)
    print(f"{repo}:{rel} | exists {exists} | {'tracked' if tracked else 'not tracked'} | commits {ncommits} | "
          f"{'bytes' if exists and p.is_file() else 'entries'} {size} | named by: {', '.join(readers[:9]) or 'nothing'}")

print("\n== 2. per-task evidence folders (one-time readings)")
for n in lib.REPOS:
    d = lib.GITHUB / n / "docs" / "evidence"
    dirs = [x for x in d.iterdir() if x.is_dir()] if d.exists() else []
    recent = [x for x in dirs if x.stat().st_mtime >= lib.ts(lib.WINDOW_START).timestamp()]
    print(f"{n}: {len(dirs)} folders under docs/evidence; changed since 2026-12-01: {len(recent)}")

print("\n== 3. lessons: weekly counts kept, and dispositions with a before and an after")
lessons = json.loads((FAC / "state" / "lessons.json").read_text())
kinds = lessons.get("kinds")
print(f"lessons.json at {lessons.get('at')}, since {lessons.get('since')}; kinds: {len(kinds)}; "
      f"estimates keys: {list((lessons.get('estimates') or {}).keys())[:8]}")
sample = kinds[0] if isinstance(kinds, list) else next(iter(kinds.values()))
print(f"a kind's fields: {list(sample.keys())[:24]}")
# A kind with a disposition carries a `recount`: the count after the disposition's date, computed as before it, and
# a verdict in words (falling, not falling, reopened, holding below a count, too soon, never reopens).
verdicts = collections.Counter()
types = collections.Counter()
for k in (kinds if isinstance(kinds, list) else kinds.values()):
    d, rc = k.get("disposition"), k.get("recount")
    if not d or not rc:
        verdicts["no disposition"] += 1
        continue
    verdicts[rc.get("verdict") or "no verdict"] += 1
    types[d.get("type") or "?"] += 1
print(f"kinds with a disposition and a recount: {sum(v for kk, v in verdicts.items() if kk != 'no disposition')} of "
      f"{sum(verdicts.values())}; by disposition type: {dict(types)}")
print(f"recount verdicts: {dict(verdicts.most_common())}")

print("\n== 4. the failure-class register: classes with a fix, and instances since the fix")
reg = json.loads((FAC / "state" / "failure_classes.json").read_text())
with_fix = [c for c in reg["classes"] if c.get("fixes")]
win_fix = []
for c in with_fix:
    for f in c.get("fix_list") or []:
        if lib.in_window(f.get("date")):
            after = sum(1 for i in c["instance_list"] if i["at"] > f["date"])
            before = sum(1 for i in c["instance_list"] if i["at"] <= f["date"])
            win_fix.append((c["id"], f.get("repo"), f.get("code"), f["date"][:10], before, after, f.get("change")))
print(f"classes: {len(reg['classes'])}; with at least one fix: {len(with_fix)}; fixes dated in the window: {len(win_fix)}")
zero = sum(1 for x in win_fix if x[5] == 0)
print(f"fixes in the window with no instance of their class since: {zero}; with at least one since: {len(win_fix) - zero}; "
      f"with no instance before either (nothing to compare): {sum(1 for x in win_fix if x[4] == 0)}")
for x in sorted(win_fix, key=lambda x: -x[5])[:12]:
    print(f"   {x[0][:60]} | {x[1]} {x[2]} {x[3]} | before {x[4]} after {x[5]} | {x[6]}")
