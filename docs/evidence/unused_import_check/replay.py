"""SEL-381: `gate_plan.plan` on the recorded change sets of SEL-363, which left an unused import in `seldon/`, and of
the changes that landed after it, with the pyflakes check in its own file and declared under `must_run`.

Each gate's tree is rebuilt as SEL-260's `replay.py` rebuilds it: a shared clone, the recorded branch at the recorded
`commit`, `main` at the recorded `fork`, the event store as it stood before the gate, the gate's own clock. The plans:

- `recorded`: that tree and its own configuration. It must equal the plan the store holds.
- `no row yet`: the two test files of this branch laid over both the fork and the branch (so the change set is the same),
  and this branch's budget block. The new file has no row in the reach table: the state from the merge until main's
  next recording.
- `with a row`: the same, with the new file's row in the table, recorded here by seldon's own recorder.
- `row, not declared`: the same without the new `must_run` entry: what a separate file alone would have done.

Added after the first run (`replay_first_run.txt`), which charged the file what it cost on a machine at load 70:

- `timed by a gate`: no row, charged TIMED_S, as after the first gate that ran it (Amendment 60.1).
- `row at table pace`: the row charged TABLE_PACE_S, what the recording costs at the pace the table was drawn.

Run from the worktree root, everything committed, credentials in the environment as the gate has them:
    PYTHONPATH=. python docs/evidence/unused_import_check/replay.py <event store> <primary checkout> first|second
`first` is the three plans of the first run, `second` the two added.
Writes only under a fresh temporary directory, removed at the end. Exits 1 if the prediction fails for SEL-363.
"""
from __future__ import annotations

import copy
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import yaml

from seldon.core import gate_budget as GB
from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR

NEW = "tests/test_no_unused_import_or_undefined_name_in_the_package.py"
OLD = "tests/test_sel081_store_lock_and_reconcile.py"
TABLE = "state/reach_table.json.gz"
#: Event-store lines of the landed changes' budgeted gates, from SEL-363's on (SEL-363 was gated twice).
SEL363 = (31984, 31988)
LATER = (32114, 32203, 32261, 32295, 32329, 32422, 32442, 32448)
#: The slowest of this task's plain runs of the file (load 70; 2.5 s when quieter).
TIMED_S = 14.8
#: 19.3 (the table's row for tests/test_sel077_part_b.py, which makes the same scan) times 0.91, the highest of three
#: ratios of the two files' seconds, recorded side by side (replay.md).
TABLE_PACE_S = 17.6
WHO = {**os.environ, "GIT_AUTHOR_NAME": "replay", "GIT_COMMITTER_NAME": "replay",
       "GIT_AUTHOR_EMAIL": "replay@example.invalid", "GIT_COMMITTER_EMAIL": "replay@example.invalid"}


def git(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=WHO)
    if r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed in {cwd}: {r.stderr.strip()}")
    return r.stdout.strip()


def own_row(scratch: Path) -> dict:
    """The new file's reach row, recorded on this branch's HEAD by the packaged recorder."""
    here = Path.cwd()
    tree, out = scratch / "rec_tree", scratch / "rec_out"
    git(scratch, "clone", "-q", "--shared", str(here), str(tree))
    dispatch = yaml.safe_load(Path("seldon.yaml").read_text(encoding="utf-8"))["dispatch"]
    cmap = GP.load_gate_config(dispatch["gate"], dispatch.get("gate_command"))["coverage_map"]
    got = GR.record(tree, out, cmap["record"], cmap["copies"], primary=None, env_primary=here, only=[NEW],
                    say=lambda s: None)
    t = GR.table_from_checkpoint(out / GR.CHECKPOINT, scratch / "one.json.gz", units=got["units"],
                                 commit=got["commit"], rcfg=cmap["record"], copies=cmap["copies"], source="replay")
    return t.units[NEW]


def overlay(tree: Path, files: dict, message: str) -> None:
    for path, data in files.items():
        (tree / path).write_bytes(data)
    git(tree, "add", "-f", *files)
    git(tree, "commit", "-q", "--no-verify", "-m", message)


def charge_as_timed() -> None:
    """Make the planner find the new file in a scoped gate's per-test record, at TIMED_S."""
    read = GB.scoped_run_costs

    def with_the_new_file(events, primary, files):
        return {**read(events, primary, files), **({NEW: TIMED_S} if NEW in files else {})}
    GB.scoped_run_costs = with_the_new_file


def table_with(row: dict, tree: Path) -> bytes:
    doc = json.loads(gzip.decompress((tree / TABLE).read_bytes()))
    doc["units"][NEW] = row
    return gzip.compress(json.dumps(doc, sort_keys=True).encode("utf-8"), mtime=0)


def replay(scratch: Path, primary: Path, p: dict, events: list, at: datetime, files, budget: dict | None) -> dict:
    """The plan for the gate record `p`; `files(tree)` gives what is laid over both sides, `budget` replaces its own."""
    tree = Path(tempfile.mkdtemp(dir=scratch)) / "tree"
    git(scratch, "clone", "-q", "--shared", "--no-checkout", str(primary), str(tree))
    fork, commit = p["fork"], p["commit"]
    if files is not None:
        git(tree, "checkout", "-q", "--detach", fork)
        laid = files(tree)
        overlay(tree, laid, "overlay on the fork")
        fork = git(tree, "rev-parse", "HEAD")
        git(tree, "checkout", "-q", "--detach", commit)
        overlay(tree, laid, "overlay on the branch")
        commit = git(tree, "commit-tree", "HEAD^{tree}", "-p", fork, "-m", "the change")
    git(tree, "checkout", "-q", "-B", p["branch"], commit)
    git(tree, "branch", "-f", "main", fork)
    dispatch = yaml.safe_load((tree / "seldon.yaml").read_text(encoding="utf-8"))["dispatch"]
    block = copy.deepcopy(dispatch["gate"])
    if budget is not None:
        block["budget"] = budget
    got = GP.plan(tree, GP.load_gate_config(block, dispatch.get("gate_command")), base="main",
                  gate_command=dispatch.get("gate_command"), events=events, branch=p["branch"], now=at,
                  primary=primary)
    shutil.rmtree(tree)
    return got


def main(store: Path, primary: Path, which: str) -> int:
    lines = store.read_text(encoding="utf-8").splitlines()
    budget = yaml.safe_load(Path("seldon.yaml").read_text(encoding="utf-8"))["dispatch"]["gate"]["budget"]
    undeclared = copy.deepcopy(budget)
    undeclared["must_run"].pop(NEW)
    mine = {f: Path(f).read_bytes() for f in (NEW, OLD)}
    scratch = Path(tempfile.mkdtemp(prefix="sel381_replay_"))
    ok = True
    try:
        row = own_row(scratch)
        print(f"{NEW}: row recorded, {row['seconds']} unit-seconds, reads "
              f"{sum(f.startswith('seldon/') for f in row['reads'])} paths under seldon/, lists {row['lists']}")
        first = (("no row yet", lambda t: mine, budget),
                 ("with a row", lambda t: {**mine, TABLE: table_with(row, t)}, budget),
                 ("row, not declared", lambda t: {**mine, TABLE: table_with(row, t)}, undeclared))
        paced = {**row, "seconds": TABLE_PACE_S}
        second = (("timed by a gate", lambda t: mine, budget),
                  ("row at table pace", lambda t: {**mine, TABLE: table_with(paced, t)}, budget))
        variants = {"first": first, "second": second}[which]
        if which == "second":
            charge_as_timed()
        for line in SEL363 + LATER:
            ev = json.loads(lines[line - 1])
            p, was = ev["payload"], ev["payload"]["budget"]
            at = datetime.fromisoformat(ev["timestamp"].replace("Z", "+00:00"))
            events = [json.loads(x) for x in lines[:line - 1] if x.strip()]
            print(f"\n== line {line}  {ev['timestamp']}  {p['call_site']}  task {p['task_id'][:8]}  {p['branch']}  "
                  f"change_set {p['change_set']}")
            print(f"   the store: planned {was['planned_files']} of {was['selected_files']} files, {was['planned_s']} of "
                  f"{was['selected_s']} s; the old file left out: {OLD in was['left_out']}")
            rec = replay(scratch, primary, p, events, at, None, None)
            same = rec["tests"] == p["tests"] and rec["budget"]["planned_s"] == was["planned_s"]
            print(f"   recorded: equals the store's plan: {same}")
            for label, files, bcfg in variants:
                got = replay(scratch, primary, p, events, at, files, bcfg)
                b, before, after = got["budget"], set(rec["tests"]), set(got["tests"])
                print(f"   {label}: same change set {got['change_set'] == p['change_set']}; planned "
                      f"{b['planned_files']} of {b['selected_files']} files, {b['planned_s']} s; the check selected "
                      f"{NEW in after or NEW in b['left_out']}, kept {NEW in after}, why {b['always'].get(NEW)}")
                print(f"      lose their place: {sorted(before - after) or 'none'}")
                print(f"      gain one: {sorted(after - before) or 'none'}")
                if bcfg is budget and line in SEL363:
                    ok = ok and same and NEW in after and b["planned_s"] <= budget["seconds"] \
                        and got["change_set"] == p["change_set"]
            sys.stdout.flush()
    finally:
        shutil.rmtree(scratch)
    print("\nPREDICTION", "HOLDS" if ok else "FAILS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]))
