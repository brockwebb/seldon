"""SEL-209R2 step 1: make the plan again for every `gate_run` record that names a reach-table reason, with the planner
of the tree this tool is run from, and print what it plans beside what the record planned.

Read-only for the repository: it reads the event store (resolved from `git rev-parse --git-common-dir`, as DIAG-008's
`with_store.py` does, because the worktree guard refuses a command line naming a path under `.git/`) and makes one
scratch clone (`git clone --shared --no-checkout`, under the directory given) whose HEAD it moves to each record's
`commit`. The plan is `gate_plan.plan(tree, gcfg, base=<record's fork>, ...)` with the gate configuration read from
that commit's own `seldon.yaml` by this tree's `load_gate_config`, `events=[]` and no closure: the tier and its
reasons do not depend on the store (R31's last-failed files add files, never a reason).

Each changed path is also classed independently of `plan`, as DIAG-008's `changed_paths.py` classes it (full, slice,
test, table), so the replay's prediction (a plan with no `table` path is scoped) is checked against the declarations
and not only against the code under test.

    PYTHONPATH=$(pwd -P) python docs/evidence/sel209/tools/replay_plans.py <since, ISO UTC> <until> <scratch dir>
"""
import json
import subprocess
import sys
from pathlib import Path

import yaml

from seldon.core import gate_plan as GP

TABLE_REASONS = ("coverage_map_stale", "coverage_map_missing", "coverage_map_unreadable")


def git(cwd, *args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


def store_path() -> Path:
    common = git(".", "rev-parse", "--git-common-dir").stdout.strip()
    return Path(common).resolve() / "seldon" / "events.jsonl"


def records(store: Path, since: str, until: str) -> list:
    out = []
    with open(store, encoding="utf-8") as fh:
        for line in fh:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            p = e.get("payload") or {}
            ts = e.get("timestamp") or ""
            if e.get("event_type") != "gate_run" or not (since <= ts < until):
                continue
            if any(str(r).startswith(TABLE_REASONS) for r in p.get("reasons") or []):
                out.append(e)
    return out


def classify(path: str, gcfg: dict) -> str:
    cmap = gcfg["coverage_map"]
    if (Path(path).name == "conftest.py" or GP._any(path, gcfg["full_paths"]) or path == cmap["table"]
            or GP._any(path, cmap["forced"])):
        return "full"
    if any(GP._any(path, s["paths"]) for s in gcfg["slices"]):
        return "slice"
    if GP._any(path, gcfg["test_globs"]):
        return "test"
    return "table"


def main() -> int:
    since, until, scratch = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    repo = Path(git(".", "rev-parse", "--show-toplevel").stdout.strip())
    clone = scratch / "clone"
    if not clone.is_dir():
        r = git(scratch, "clone", "--quiet", "--shared", "--no-checkout", str(repo), str(clone))
        if r.returncode != 0:
            print(f"clone failed: {r.stderr.strip()}", file=sys.stderr)
            return 1
    recs = records(store_path(), since, until)
    n = scoped = no_table_path = 0
    for e in recs:
        p = e["payload"]
        fork, commit = p.get("fork"), p.get("commit")
        head = f"{e['timestamp'][:19]}Z task {(p.get('task_id') or '')[:8]} {p.get('call_site')} " \
               f"record: {p.get('tier')} ({p.get('tests_run')} tests, {p.get('seconds')} s)"
        r = git(clone, "checkout", "--quiet", "--force", "--detach", commit)
        if r.returncode != 0:
            print(f"{head}\n    cannot check out {commit}: {r.stderr.strip()[:200]}")
            continue
        git(clone, "clean", "-fdq")
        conf = yaml.safe_load((clone / "seldon.yaml").read_text(encoding="utf-8"))["dispatch"]
        gcfg = GP.load_gate_config(conf.get("gate"), conf.get("gate_command"))
        plan = GP.plan(clone, gcfg, base=fork, gate_command=conf.get("gate_command"), events=[])
        kinds: dict = {}
        for path in plan["changed"]:
            kinds.setdefault(classify(path, gcfg), []).append(path)
        n += 1
        scoped += plan["tier"] == GP.TIER_SCOPED
        no_table_path += not kinds.get("table")
        counts = ", ".join(f"{k} {len(kinds.get(k, []))}" for k in ("slice", "test", "full", "table"))
        print(head)
        print(f"    fork {fork[:10]} commit {commit[:10]}; changed {len(plan['changed'])}: {counts}")
        print(f"    replayed: {plan['tier']} ({plan['files_selected']}/{plan['files_total']} files); "
              f"reason: {plan['reason']}")
        for r_ in plan["reasons"][1:]:
            print(f"      also: {r_}")
        reach = plan.get("reach") or {}
        if reach.get("untrusted"):
            print(f"    table not trusted, recorded as a field: {reach['untrusted']}")
        if plan.get("budget"):
            print(f"    budget applied: binding {plan['budget'].get('binding')}")
        for k in ("full", "table"):
            for path in kinds.get(k, []):
                print(f"      {k:5s} {path}")
    print(f"\n{n} table-reason gate record(s) between {since} and {until}; replayed scoped {scoped}, full {n - scoped}; "
          f"{no_table_path} of {n} had no changed path the table plans")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
