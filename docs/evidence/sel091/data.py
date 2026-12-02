"""SEL-092 Part A: what the tracked event store has cost, read from every registered repository by script.

Run from seldon's root (a worktree or the primary):  python docs/evidence/sel091/data.py > docs/evidence/sel091/data_out.txt

Read-only. It runs `git log` in each repository and reads each repository's `seldon_events.jsonl` from disk; it writes
nothing but stdout. The repository list is factory's `portfolio.repositories` (the one list, SEL-052), resolved from the
primary checkout's sibling `factory/seldon.yaml`.

What it prints, per repository whose store is tracked:
  1. when the store entered git (the commit that added it);
  2. per ISO week since then, on main: all commits, `record:` commits (the subject the reconcile writes, AD-038-R1),
     and commits whose every changed path is a journal file (the store, the prior-art query log, the verdict ledger),
     with each one's share of all commits;
  3. every recorded merge block, stuck entry, kept worktree or refusal whose reason or named files involve the store
     or its sibling journals (`ff_refused`, `main_kept_moving`, `union_invalid`, `uncommitted_changes`,
     `rebase_conflict` naming the store, `dirty_tree` whose dirty paths include the store, any payload naming
     `event_store`), with its date, task and the files named;
  4. whether any event records how long a hooked commit took (the task's "where recorded").
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve()
STORE = "seldon_events.jsonl"
#: The journal classes (seldon/core/reconcile.py JOURNAL_CLASSES): the store and the prior-art query log and verdict
#: ledger. A commit that changes only these is the machine recording its own journal.
JOURNALS = {STORE, "state/prior_art_queries.jsonl", "state/prior_art_verdicts.jsonl",
            "governed/ledger/events.jsonl"}
#: The merge-block reasons a store in the working tree can cause (AD-034 ADDENDUM 09, 11, 19; SEL-078).
STORE_REASONS = {"ff_refused", "main_kept_moving", "union_invalid", "uncommitted_changes"}
BRANCH = "main"


def primary() -> Path:
    """The primary checkout: this file's repository's common git dir's parent."""
    r = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=HERE.parent,
                       capture_output=True, text=True, check=True)
    return Path(r.stdout.strip()).parent


def repositories() -> dict[str, Path]:
    factory = primary().parent / "factory"
    cfg = yaml.safe_load((factory / "seldon.yaml").read_text())
    return {name: (factory / rel).resolve() for name, rel in cfg["portfolio"]["repositories"].items()}


def git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} in {repo}: {r.stderr.strip()}")
    return r.stdout


def entered(repo: Path) -> tuple[str, str] | None:
    out = git(repo, "log", BRANCH, "--diff-filter=A", "--format=%h %ad", "--date=short", "--", STORE).split("\n")
    out = [x for x in out if x.strip()]
    return tuple(out[-1].split()) if out else None


def weekly(repo: Path, since: str) -> list[tuple[str, int, int, int]]:
    """(ISO week, all commits, `record:` commits, journal-only commits) per week on main since `since`."""
    raw = git(repo, "log", BRANCH, f"--since={since}T00:00:00", "--format=\x1e%h\x1f%ad\x1f%s", "--date=short",
              "--name-only")
    rows = collections.OrderedDict()
    for block in raw.split("\x1e")[1:]:
        head, _, files = block.partition("\n")
        h, d, subject = head.split("\x1f", 2)
        paths = {f for f in files.split("\n") if f.strip()}
        y, w, _ = dt.date.fromisoformat(d).isocalendar()
        key = f"{y}-W{w:02d}"
        a = rows.setdefault(key, [0, 0, 0])
        a[0] += 1
        a[1] += subject.startswith("record:")
        a[2] += bool(paths) and paths <= JOURNALS
    return sorted((k, *v) for k, v in rows.items())


def _names_store(obj) -> bool:
    s = json.dumps(obj)
    return STORE in s or "event_store" in s or "prior_art_queries" in s or "prior_art_verdicts" in s


def store_of(repo: Path) -> Path:
    """The repository's store under its placement (SEL-103): the tracked file, or `<git common dir>/seldon/events.jsonl`
    once the repository has cut over (AD-040-R1). `events.store_path` is the one path function seldon's code uses."""
    from seldon.core.events import store_path
    return store_path(repo)


def seal_readings(repo: Path) -> dict:
    """SEL-103 Part C (AD-040 section 8): the seal's compare-and-swap, read from the dispatcher's logs in the primary
    (`logs/`, gitignored), the only place the pass reports it (`dispatch._seal_store` prints; it records no event). A
    seal that took more than one attempt lost a swap and retried; `NOT sealed` is a refusal. Per day, so "more than once a
    day" can be read off."""
    import re
    retries, refused = collections.Counter(), collections.Counter()
    logs = sorted((repo / "logs").rglob("*.log")) if (repo / "logs").is_dir() else []
    day = re.compile(r"(20\d\d-\d\d-\d\d)")
    for log in logs:
        last = "undated"
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            m = day.search(line)
            if m:
                last = m.group(1)
            if line.startswith("seal: ") and "(attempt " in line:
                retries[last] += 1
            if "refs/seldon/events NOT sealed" in line:
                refused[last] += 1
    return {"logs": len(logs), "retries": dict(sorted(retries.items())), "refused": dict(sorted(refused.items()))}


def blocks(repo: Path) -> list[dict]:
    out = []
    path = store_of(repo)
    for n, line in enumerate(path.open(encoding="utf-8"), 1):
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        t, p = e.get("event_type"), e.get("payload") or {}
        if t == "dispatch_finished":
            m = p.get("merge") if isinstance(p.get("merge"), dict) else {}
            reason = m.get("reason")
            files = m.get("files") or []
            row = {"date": e["timestamp"][:10], "type": t, "reason": reason, "task": (p.get("task_id") or "")[:8],
                   "files": files, "attempts": m.get("attempts"), "line": n}
            if reason in ("ff_refused", "main_kept_moving", "union_invalid"):
                out.append(row)
            elif reason in ("uncommitted_changes", "rebase_conflict") and _names_store(files):
                out.append(row)
            elif reason == "regate_red":
                # The gate's red tests, from its log in the repository's primary (gitignored, so only the newest
                # gate of each task survives). A red in the parallel-dispatch tests is the store's race or its
                # hooked commits under load (SEL-078, SEL-079); any other red is not counted here.
                log = repo / ((m.get("gate") or {}).get("log_path") or "-")
                reds = [ln.split("::", 1)[1].strip() for ln in (log.read_text(errors="replace").splitlines()
                        if log.is_file() else []) if ln.startswith("FAILED tests/test_dispatch_parallel.py::")]
                if reds:
                    row["files"] = sorted(set(reds))
                    row["reason"] = "regate_red (newest gate log of the task)"
                    out.append(row)
        elif t == "dispatch_stuck":
            if p.get("criterion") == "dirty_tree" and any(x in JOURNALS for x in p.get("dirty_paths") or []):
                out.append({"date": e["timestamp"][:10], "type": t, "reason": "dirty_tree:event_log",
                            "task": (p.get("task_id") or "")[:8],
                            "files": [x for x in p["dirty_paths"] if x in JOURNALS], "line": n})
        elif t == "kept_events_unreconciled":
            out.append({"date": e["timestamp"][:10], "type": t, "reason": p.get("reason"),
                        "task": (p.get("task_id") or "")[:8], "files": [], "line": n})
        # `worktree_kept` repeats its `dispatch_finished`'s reason, so it is not counted a second time.
    return out


def timing_fields(repo: Path) -> list[str]:
    """Any payload key that could carry a hooked commit's duration."""
    keys = set()
    for line in store_of(repo).open(encoding="utf-8"):
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        for k in (e.get("payload") or {}):
            if "commit" in k and any(s in k for s in ("_s", "second", "elapsed", "duration", "ms")):
                keys.add(f"{e.get('event_type')}.{k}")
    return sorted(keys)


def main() -> int:
    for name, repo in repositories().items():
        print(f"\n## {name} ({repo.name})")
        if not (repo / ".git").exists():
            print("not a git repository at that path; listed, not read")
            continue
        tracked = subprocess.run(["git", "-C", str(repo), "ls-files", "--error-unmatch", STORE],
                                 capture_output=True).returncode == 0
        from seldon.core.events import store_in_tree
        cut_over = not store_in_tree(repo)
        if not tracked and not cut_over:
            print(f"{STORE} is not tracked here; nothing to count")
            continue
        if cut_over:
            print(f"placement common_dir: the store is {store_of(repo)} (cut over; SEL-103)")
        first = entered(repo)
        print(f"store entered git: {first[0]} on {first[1]}" if first else "store entered git: not found on main")
        rows = weekly(repo, first[1] if first else "2026-01-01")
        tot = [sum(r[i] for r in rows) for i in (1, 2, 3)]
        print("| week | commits | record: | share | journal-only | share |")
        print("|---|---|---|---|---|---|")
        for wk, a, r, j in rows:
            print(f"| {wk} | {a} | {r} | {r / a:.0%} | {j} | {j / a:.0%} |")
        print(f"| total | {tot[0]} | {tot[1]} | {tot[1] / max(tot[0], 1):.0%} | {tot[2]} | {tot[2] / max(tot[0], 1):.0%} |")
        b = blocks(repo)
        print(f"store-related blocks, stuck entries, kept worktrees, refusals: {len(b)}")
        for x in b:
            print(f"- {x['date']} {x['type']} {x['reason']} task {x['task']} files {x['files']}"
                  + (f" attempts {x['attempts']}" if x.get("attempts") else "") + f" (store line {x['line']})")
        if cut_over:
            seals = seal_readings(repo)
            print(f"seal compare-and-swap, from {seals['logs']} dispatcher log(s): retries by day {seals['retries'] or 'none'}; "
                  f"refusals by day {seals['refused'] or 'none'}")
        tf = timing_fields(repo)
        print("payload keys that could time a hooked commit: " + (", ".join(tf) if tf else "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
