"""A project's declared pass record gates the merge (SEL-024, AD-034 ADDENDUM 08, AD-034-R16 and R17).

**Why this exists.** On squiddy main, four tasks merged between the 2026-10-27 kit pass (`bc345c09`) and SQ-099's
(`d31501c7`) with no pass record, and SQ-101 merged at `67cde2da` with none, its RESULT calling 17 failures
"worktree-environmental" and reporting that ruff was not installed, so no lint ran. squiddy's DN-043 R-188 requires a
pass per kit commit and DN-052 R-237 makes the ledger main's; the merge round accepted whatever the session's RESULT
said, so the rule held only when a session chose to honour it.

**The rule lives in the project; seldon only reads it.** A project declares, in seldon.yaml:

    dispatch:
      gate_record:
        command: python -m squiddy kit record-pass   # run in the worktree, under the declared interpreter
        ledger: kit/ledger/passes.jsonl              # the tracked JSONL the command appends one line to
        commit_field: payload.commit                 # where a line names the commit it judged
        pass_field: payload.passed                   # true on a pass, anything else is not one
        failed_field: payload.failing                # optional: the list of what failed, on a line that is no pass
        timeout_s: 9000                              # the command's wall clock while it has no recorded runs
        stall_s: 600                                 # optional: stop it as `stalled` after this long without progress
        progress_paths: [kit/progress.json]          # optional: files whose change is progress (the ledger always is)
        requires: [ruff]                             # tools that must resolve on the command's PATH
        unrunnable_exits: [4, 5]                     # the command's own "I could not judge" exits
        tree_paths: [squiddy/]                       # what a pass covers; absent, the whole tree
        branch_line: discard                         # commit (default): the line merges with the branch;
                                                     # discard: read it, keep it in `gate_recorded`, merge none
        at: merge                                    # merge (default): every merge's gate, as above;
                                                     # scheduled: the full tier and the scheduled run (SEL-266)

or `gate_record: none` where the project keeps no ledger. Absent, the merge round is today's. The example values are
illustrative; a project's own are in its seldon.yaml.

**`at: scheduled` (SEL-266 Part B, filing e4bb351d).** The record stops being every merge's gate. The merge round plans
its gate from `dispatch.gate` (slices, a reach table, a budget) as it does for a `gate_command` project; a plan the
selection cannot vouch for (full) runs this command in the task's worktree, its line committed on the branch; and
R38's scheduled run on main runs it and commits its line on main as its own record commit, R39's red or green read
from that line's pass field (`dispatch_gate.run_record`). Under `scheduled` the record is the full tier, so a
`dispatch.gate_command` beside it is refused at load. The rules are `gate_record_rule.full_tier`, `gate_step` and
`scheduled_reading`. A command that finds main's tree already recorded, and so passes and appends nothing, is read
from the ledger by `coverage` below, as a tip is at a merge (SEL-275, AD-034 ADDENDUM 45). Prior art: Memon et al. 2017
(Google TAP: selection before merge, the whole suite in batches after), as AD-034 ADDENDUM 32 and squiddy DN-071 read it.

**Where the line goes.** By default the round commits the line the command appended on the branch, so it reaches main
with the fast-forward. squiddy's DN-052 R-237 item 1 says a branch's line "certifies the branch's tree for the
branch's own use and is never merged into main's ledger; the tip that merges is re-recorded on main". A project with
that rule declares `branch_line: discard`: the round reads the line, keeps the reading in its own `gate_recorded`
event (which coverage then reads alongside the ledger), restores the ledger as the branch had it, and merges the
recorded commit itself, so the tip is the exact commit the command judged.

**What "a record for the exact tip" means.** A line covers the tip when the commit it names has the tip's tree, apart
from the ledger itself and the housekeeping the merge round already rebases over without a round (the `merge=union`
files and `dispatch.shared_paths`). This is reproducible-build identity (the Reproducible Builds project's definition:
the same source produces the same artifact) applied at git's own unit, the tree: a commit is recorded, then the line
naming it is committed on top, so the merged tip is never the recorded commit itself but is byte-identical to it
where it matters. By default the whole tree is compared. A project whose own rule scopes a pass to part of the tree
declares that part in `tree_paths`: squiddy's `kitpass.pass_for` accepts a later commit whose `squiddy/` tree is
unchanged (check_pin.kit_matches), and seldon reads squiddy's ledger by squiddy's rule, not a stricter one of its own.
Without the scope, every commit main took during a long gate (a filed task file, a handoff) would be a new tree, and
a 108-minute kit pass could be outrun indefinitely. The newest line that covers the tip decides: a pass covers, a
later failure for the same tree does not.

**Two branches that each carry a line (SEL-319, AD-034-R78).** Under `at: scheduled`, the later of two such branches
conflicts with main in the ledger. When the ledger is all that conflicts and the branch only appended to it, the round
takes main's ledger, writes the branch's lines whole to `gate_record_lines_superseded`, and re-gates in full, so the tip
that merges gets a line of its own after main's last. A ledger declared `merge=union` has no such conflict.

**What a red record names (SEL-325, Amendment 61.1 of AD-034-R16).** `failed_field` is where a line lists what failed,
each entry a test file or a pytest summary line (`FAILED <path>::<test> ...`). The scheduled run and the merge round's
record put the test files among them in `gate_run.failed_files` (`failed_files` below), so a red main names what is red
and R39 runs those files in the merge gates that meet it. An entry that is no test file of the tree is kept beside them
as `failed_reading.unresolved`, and never in `failed_files`: a list that named nothing runnable would take the place of
the bounded set R39 otherwise runs. A run that names none says why in `failed_reading.reason`.

**"Environmental" is a refusal, not a pass.** A gate that could not run (a declared tool absent from its PATH, the
shell's 126/127, a usage error, python's `No module named` for its `-m` module, or one of the project's
`unrunnable_exits`) is `gate_unrunnable`: in MSA's terms an inspection-equipment failure, which yields no reading. It
blocks the merge and opens a huddle naming the tool; nothing is recorded as a pass. The classification reuses the
stations' (`seldon.core.stations.run_check`), so a gate and a `check:` line mean the same thing by "unrunnable".

**The round's limit is computed, and a stall stops it (SEL-144, AD-034-R55).** The merge round runs the command under
the limit the Stop gate computes for the same command in the same repository (`check_limits.limit_for` over the same
event-store history and nested ledger, SEL-095), with `timeout_s` as the hand value: the bound while the command has
no recorded runs, and the floor the data may only loosen below `min_samples`. A pass that makes no progress for
`stall_s` is stopped and recorded `stalled` (`pass_limit`, `run`): no new output line, where a line that repeats its
predecessor once its durations are masked (the stations' `no_progress_volatile`) is a heartbeat and not progress, and
no change to the ledger or a declared `progress_paths` file. The prior art and the default's basis are in
`docs/evidence/gate_record_limit/decision.md`.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path, PurePosixPath
from typing import Optional

from seldon.core import gate_record_rule as RR

#: The `dispatch:` key.
CONFIG_KEY = "gate_record"
#: The explicit "this project keeps no pass ledger" value.
NONE = "none"
#: Merge-round refusal reasons (AD-034-R16, R17). SEL-196: defined in the rule module, which decides them.
PASS_UNRECORDED = RR.PASS_UNRECORDED
GATE_UNRUNNABLE = RR.GATE_UNRUNNABLE
#: The events the record path writes: a pending record a locked path left (`PENDING`), and one run of the command
#: (`RECORDED`), whatever its outcome.
EVENT_PENDING = "gate_record_pending"
EVENT_RECORDED = "gate_recorded"
#: SEL-319 (AD-034-R78): the lines a branch carried and main did not take, whole, because main's ledger had moved.
EVENT_LINES_SUPERSEDED = "gate_record_lines_superseded"

_KEYS = {"command", "ledger", "commit_field", "pass_field", "timeout_s", "requires", "unrunnable_exits", "tree_paths",
         "branch_line", "stall_s", "progress_paths", "at", "failed_field"}
#: SEL-144 (AD-034-R55): the optional keys' defaults, each with its basis.
GATE_RECORD_DEFAULTS = {
    # The stall interval: a pass with no progress for this long is stopped as `stalled`. Basis (decision.md section
    # 3): in squiddy's 12 passing merge-round kit passes on record (2026-11-26 to 2026-12-05, `logs/dispatch/*.gate.log`)
    # the longest span over which the progress line did not change once its durations were masked was 261 s; DN-013
    # 4.4's gap stop is twice the longest recorded gap (Berndt, Baltes and Bach 2024, eq. 4), 522 s, rounded up to
    # the next ten minutes because 12 runs is below `min_samples` (20; DN-013 4.5: so few runs may loosen, not tighten).
    "stall_s": 600,
}
#: The stall interval's name as a row's tail and the limit's `gap_basis` give it.
STALL_KEY = f"dispatch.{CONFIG_KEY}.stall_s"
#: A pass stopped by the stall bound: no reading, like a timeout, but named for what happened.
OUTCOME_STALLED = "stalled"
#: The `call_site` the round's look rows carry (the Stop gate's are `stop_gate`).
CALL_SITE = "gate_record"
#: What the round does with the line the command appended on the branch (AD-034-R16): commit it on the branch, so it
#: reaches main with the merge, or discard it after reading it (squiddy R-237 item 1: a branch's line "is never merged
#: into main's ledger"), keeping the reading in seldon's `gate_recorded`.
BRANCH_LINE = ("commit", "discard")
_REQUIRED = ("command", "ledger", "commit_field", "pass_field", "timeout_s")
#: python's own message when `-m <module>` names a module it cannot import: the interpreter has no such install.
_NO_MODULE_RE = re.compile(r"^\S*python[\d.]*: No module named (\S+)", re.MULTILINE)


class GateRecordError(Exception):
    """The declaration is malformed."""


def parse(value) -> Optional[dict]:
    """The validated `dispatch.gate_record` value: None when absent or `none`, else the full mapping. Idempotent, so
    a block parsed once may be parsed again."""
    if value is None or value == NONE:
        return None
    if not isinstance(value, dict):
        raise GateRecordError(f"dispatch.{CONFIG_KEY} must be a mapping or {NONE!r}, got {value!r}")
    extra = sorted(set(value) - _KEYS)
    if extra:
        raise GateRecordError(f"dispatch.{CONFIG_KEY} has unknown key(s) {extra}; known: {sorted(_KEYS)}")
    missing = [k for k in _REQUIRED if k not in value]
    if missing:
        raise GateRecordError(f"dispatch.{CONFIG_KEY} is missing {missing}; every one is the project's to declare "
                              f"(seldon guesses neither its ledger's shape nor its gate's wall clock)")
    for k in ("command", "ledger", "commit_field", "pass_field"):
        if not isinstance(value[k], str) or not value[k].strip():
            raise GateRecordError(f"dispatch.{CONFIG_KEY}.{k} must be a non-empty string, got {value[k]!r}")
    failed_field = value.get("failed_field")
    if failed_field is not None and (not isinstance(failed_field, str) or not failed_field.strip()):
        raise GateRecordError(f"dispatch.{CONFIG_KEY}.failed_field must be a non-empty string, got {failed_field!r}")
    ledger = value["ledger"]
    if ledger.startswith("/") or ".." in ledger.split("/"):
        raise GateRecordError(f"dispatch.{CONFIG_KEY}.ledger {ledger!r} is not repository-relative")
    t = value["timeout_s"]
    if isinstance(t, bool) or not isinstance(t, (int, float)) or t <= 0:
        raise GateRecordError(f"dispatch.{CONFIG_KEY}.timeout_s must be a positive number of seconds, got {t!r}")
    requires = value.get("requires", [])
    if not isinstance(requires, list) or not all(isinstance(r, str) and r.strip() for r in requires):
        raise GateRecordError(f"dispatch.{CONFIG_KEY}.requires must be a list of tool names, got {requires!r}")
    exits = value.get("unrunnable_exits", [])
    if not isinstance(exits, list) or not all(isinstance(e, int) and not isinstance(e, bool) and e != 0
                                              for e in exits):
        raise GateRecordError(f"dispatch.{CONFIG_KEY}.unrunnable_exits must be a list of non-zero exit codes, got "
                              f"{exits!r}")
    paths = value.get("tree_paths", [])
    if not isinstance(paths, list) or not all(isinstance(x, str) and x.strip() and not x.startswith("/")
                                              and ".." not in x.split("/") for x in paths):
        raise GateRecordError(f"dispatch.{CONFIG_KEY}.tree_paths must be a list of repository-relative paths, got "
                              f"{paths!r}")
    stall = value.get("stall_s", GATE_RECORD_DEFAULTS["stall_s"])
    if isinstance(stall, bool) or not isinstance(stall, (int, float)) or stall <= 0:
        raise GateRecordError(f"{STALL_KEY} must be a positive number of seconds, got {stall!r}")
    progress = value.get("progress_paths", [])
    if not isinstance(progress, list) or not all(isinstance(x, str) and x.strip() and not x.startswith("/")
                                                 and ".." not in x.split("/") for x in progress):
        raise GateRecordError(f"dispatch.{CONFIG_KEY}.progress_paths must be a list of repository-relative paths, "
                              f"got {progress!r}")
    branch_line = value.get("branch_line", BRANCH_LINE[0])
    if branch_line not in BRANCH_LINE:
        raise GateRecordError(f"dispatch.{CONFIG_KEY}.branch_line must be one of {list(BRANCH_LINE)}, got "
                              f"{branch_line!r}")
    # SEL-266 Part B (filing e4bb351d): where the record is made. `merge` (default) is every merge's gate, as before.
    at = value.get("at", RR.AT_MERGE)
    if at not in RR.AT:
        raise GateRecordError(f"dispatch.{CONFIG_KEY}.at must be one of {list(RR.AT)}, got {at!r}")
    return {"command": value["command"], "ledger": ledger, "commit_field": value["commit_field"],
            "pass_field": value["pass_field"], "timeout_s": t, "requires": list(requires),
            "unrunnable_exits": list(exits), "tree_paths": list(paths), "branch_line": branch_line,
            "stall_s": stall, "progress_paths": list(progress), "at": at,
            "failed_field": failed_field}


# ------------------------------------------------------------------------------------------------- the ledger read

def _git(repo: Path, *args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def _field(obj, dotted: str):
    for part in dotted.split("."):
        if not isinstance(obj, dict):
            return None
        obj = obj.get(part)
    return obj


def ledger_lines(repo: Path, rev: str, decl: dict) -> list:
    """The ledger as `rev` carries it: `[(commit, passed)]` per parseable line, oldest first. A file read; no lock."""
    r = subprocess.run(["git", "-C", str(repo), "show", f"{rev}:{decl['ledger']}"], capture_output=True)
    if r.returncode != 0:
        return []
    return parse_lines(r.stdout.decode("utf-8", "replace"), decl)


def appended_lines(wt: Path, decl: dict) -> list:
    """The lines the working copy of the ledger holds beyond HEAD's: what the command just appended."""
    f = Path(wt) / decl["ledger"]
    if not f.is_file():
        return []
    r = subprocess.run(["git", "-C", str(wt), "show", f"HEAD:{decl['ledger']}"], capture_output=True)
    before = len([ln for ln in r.stdout.decode("utf-8", "replace").splitlines() if ln.strip()]) \
        if r.returncode == 0 else 0
    now = [ln for ln in f.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
    return parse_lines("\n".join(now[before:]), decl)


def parse_lines(text: str, decl: dict) -> list:
    """`[(commit, passed)]` for each parseable JSONL line of `text` naming a commit."""
    return [(commit, passed) for commit, passed, _ in _judged(text, decl)]


def _judged(text: str, decl: dict) -> list:
    """`[(commit, passed, line)]`, `line` the parsed object, for each line `parse_lines` reads."""
    out = []
    for raw in text.splitlines():
        if not raw.strip():
            continue
        try:
            line = json.loads(raw)
        except json.JSONDecodeError:
            continue
        commit = _field(line, decl["commit_field"])
        if isinstance(commit, str) and commit:
            out.append((commit, _field(line, decl["pass_field"]) is True, line))
    return out


#: What ends the path in an entry of `failed_field`: pytest's node id separator, or the one before its reason.
_PATH_END_RE = re.compile(r"::| - ")
_OUTCOME_RE = re.compile(r"^(?:FAILED|ERROR)\s+")


def resolve_failed(tree: Path, entry: str) -> Optional[str]:
    """SEL-325: the test file of `tree` an entry of `failed_field` names, repository-relative, or None. The path is taken
    as written when it is a file there, else by its longest tail that is one: a command that runs its suite from outside
    the tree writes `../<project>/tests/...`. Only a `.py` file counts, as in `gate_plan.parse_output`, since a merge
    gate hands these to pytest."""
    path = PurePosixPath(_PATH_END_RE.split(_OUTCOME_RE.sub("", entry.strip()), maxsplit=1)[0].strip())
    if path.suffix != ".py":
        return None
    parts = [p for p in path.parts if p not in ("/", "..")]
    for i in range(len(parts)):
        rel = "/".join(parts[i:])
        if (Path(tree) / rel).is_file():
            return rel
    return None


def failed_files(tree: Path, decl: dict, commit: Optional[str]) -> dict:
    """SEL-325: what the newest line for `commit` in `tree`'s working copy of the ledger says failed: `{files, reading}`.

    `files` are the test files of `tree` it names, sorted. `reading` is `{field, reason, unresolved}`: `reason` says in
    words why `files` is empty (None when it is not), and `unresolved` holds each entry that is no test file of the
    tree, as it was written. `commit` None: no line decided the run."""
    field, files, unresolved, reason = decl.get("failed_field"), set(), [], None
    ledger = Path(tree) / decl["ledger"]
    text = ledger.read_text(encoding="utf-8", errors="replace") if commit and ledger.is_file() else ""
    line = next(((passed, obj) for c, passed, obj in reversed(_judged(text, decl)) if c == commit), None)
    if not field:
        reason = f"dispatch.{CONFIG_KEY} declares no failed_field, so what the line says failed is not read"
    elif line is None or line[0]:
        reason = f"no failing line of {decl['ledger']} decided this run" + (f" for {commit[:12]}" if commit else "")
    else:
        named = _field(line[1], field)
        if named is None:
            reason = f"the line for {commit[:12]} holds no {field}"
        elif not isinstance(named, list):
            reason = f"{field} of the line for {commit[:12]} is not a list"
        elif not named:
            reason = f"{field} of the line for {commit[:12]} names no failed test"
        else:
            for entry in named:
                hit = resolve_failed(tree, entry) if isinstance(entry, str) else None
                if hit:
                    files.add(hit)
                else:
                    unresolved.append(entry if isinstance(entry, str) else json.dumps(entry))
            if not files:
                reason = f"nothing in {field} of the line for {commit[:12]} is a test file of the tree"
    return {"files": sorted(files), "reading": {"field": field, "reason": reason, "unresolved": unresolved}}


def tree_differences(repo: Path, recorded: str, tip: str, paths: Optional[list] = None) -> Optional[list]:
    """The paths (under `paths`, or anywhere) whose content differs between two commits' trees, or None when
    `recorded` is not a commit here."""
    if _git(repo, "cat-file", "-e", f"{recorded}^{{commit}}").returncode != 0:
        return None
    r = _git(repo, "diff", "--name-only", "--no-renames", recorded, tip, "--", *(paths or []))
    if r.returncode != 0:
        return None
    return [ln for ln in r.stdout.splitlines() if ln.strip()]


def coverage(repo: Path, tip: str, decl: dict, housekeeping, read: tuple | list = ()) -> dict:
    """Does the ledger at `tip` carry a pass for `tip`'s tree? `housekeeping(paths) -> set` names the paths among
    `paths` the merge round treats as housekeeping (`merge=union` files and `shared_paths`). `read` is lines the round
    read from the command and did not commit (`branch_line: discard`), newer than any the ledger holds.

    `{covered, tip, recorded, reason}`: `recorded` is the commit of the line that decided, `reason` is None when
    covered, `no_line` when no line covers the tip's tree, `recorded_fail` when the newest such line is not a pass.

    SEL-076 (REVIEW-004 F-09): when a line decided, `recorded_kind` says where it came from: `ledger_commit` (the
    ledger at `tip` holds it) or `gate_recorded` (a line in `read`, which no ledger commit holds: `branch_line:
    discard`), and for the latter `recorded_event` names the `gate_recorded` event, when `read`'s entry carries its id
    as a third element (`dispatch_worktree._read_lines`).

    SEL-196 (AD-041-R2): which line decides is `gate_record_rule.coverage_decision`; this function reads the ledger
    and answers its tree-difference questions from git.
    """
    return RR.coverage_decision(tip, ledger_lines(repo, tip, decl), read, decl["ledger"],
                                lambda commit: tree_differences(repo, commit, tip, decl.get("tree_paths")),
                                housekeeping)


# ------------------------------------------------------------------------------------------------- the gate run

def pass_limit(project_dir: Path, decl: dict, *, check_limit: dict, events: list, tree: Optional[Path] = None) -> dict:
    """SEL-144 (AD-034-R55): the limit the merge round's pass runs under. The Stop gate's computation for the same
    command in the same repository (`check_limits.limit_for` over `store_history(events)` and, for a nested command,
    its own ledger), with `timeout_s` as the hand value; the gap stop is the declared stall interval.

    `check_limit` is the project's loaded `dispatch.stations.check_limit` (`check_limits.load_config`), `events` the
    project's event store, `tree` the worktree the pass runs in."""
    from seldon.core import check_limits as CL
    repo = CL.repository_of(project_dir)
    lim = CL.limit_for(decl["command"], repository=repo, hand_s=float(decl["timeout_s"]), cfg=check_limit,
                       history=CL.store_history(events, repo), tree=tree, primary=Path(project_dir))
    return {**lim, "hand_name": f"dispatch.{CONFIG_KEY}.timeout_s", "gap_stop_s": float(decl["stall_s"]),
            "gap_basis": STALL_KEY}


def run(wt: Path, decl: dict, interpreter: Optional[str] = None, env: Optional[dict] = None,
        log_path: Optional[Path] = None, limit: Optional[dict] = None, volatile: Optional[list] = None,
        on_look=None) -> dict:
    """Run the declared command in `wt` through the stations' runner (AD-037-R14's path, AD-037-R15's interpreter).

    The row is `run_check`'s, with `outcome` one of `pass`, `fail`, `unrunnable` or `stalled`, and `missing` naming
    the tools or modules an unrunnable gate lacked. Never raises for a gate that cannot start: that is a reading of
    its own.

    SEL-043 (AD-037-R20): `log_path` gets the command's output line by line while it runs.

    SEL-144 (AD-034-R55): `limit` (`pass_limit`) is the computed limit it runs under, in place of `timeout_s` alone;
    `volatile` are the patterns a heartbeat line is masked by (the stations' `no_progress_volatile`); `on_look`
    receives the look rows (`stations.look_rows`). A stop by the stall interval is outcome `stalled`. Without
    `limit` the pass is bounded by `timeout_s` only, with no stall bound (the behaviour before SEL-144).
    """
    from seldon.core import stations as Q
    base = dict(os.environ if env is None else env)
    path_env = Q.interpreter_env(interpreter, base) if interpreter else base
    missing = [t for t in decl["requires"] if shutil.which(t, path=path_env.get("PATH")) is None]
    if missing:
        return {"command": decl["command"], "interpreter": interpreter, "outcome": "unrunnable", "exit": None,
                "seconds": 0.0, "missing": missing,
                "tail": f"required tool(s) not on the gate's PATH: {', '.join(missing)}"}
    progress = None
    if limit is not None:
        progress = {"masks": list(volatile or []),
                    "paths": [Path(wt) / x for x in [decl["ledger"], *decl.get("progress_paths", [])]]}
    row = Q.run_check(decl["command"], wt, decl["timeout_s"], env=base, interpreter=interpreter,
                      stream_to=log_path, stream_header="gate record", limit=limit, on_look=on_look,
                      progress=progress)
    tail = row.get("tail") or ""
    from seldon.core import check_limits as CL
    if row.get("limit_reason") == CL.REASON_LIMIT_HANG:
        watched = ", ".join([decl["ledger"], *decl.get("progress_paths", [])])
        row = {**row, "outcome": OUTCOME_STALLED,
               "tail": (f"stalled: no progress for {STALL_KEY} = {limit['gap_stop_s']:g} s (no new output line, a "
                        f"line repeating its predecessor with durations masked being none, and no change to "
                        f"{watched}); stopped at {row.get('seconds')} s, AD-034-R55. " + tail)}
    elif row["outcome"] == "fail" and row.get("exit") in decl["unrunnable_exits"]:
        row = {**row, "outcome": "unrunnable", "missing": [f"exit {row['exit']} (declared unrunnable)"]}
    elif row["outcome"] == "fail" and row.get("exit") == 1 and _NO_MODULE_RE.search(tail):
        row = {**row, "outcome": "unrunnable", "missing": [_NO_MODULE_RE.search(tail).group(1)]}
    elif row["outcome"] == "unrunnable" and "missing" not in row:
        argv0 = decl["command"].split()[0] if decl["command"].split() else decl["command"]
        row = {**row, "missing": [argv0] if row.get("exit") in Q.UNRUNNABLE_EXITS else ["usage"]}
    return row


def commit_ledger(wt: Path, decl: dict, tip: str, outcome: str) -> dict:
    """Commit the line the command appended to the ledger, alone, on the worktree's branch. `{committed, commit,
    stderr}`; nothing to commit is `committed: False` with no error (a command that recorded nothing)."""
    status = _git(wt, "status", "--porcelain", "--", decl["ledger"]).stdout.strip()
    if not status:
        return {"committed": False, "commit": None, "stderr": ""}
    add = _git(wt, "add", "--", decl["ledger"])
    if add.returncode != 0:
        return {"committed": False, "commit": None, "stderr": (add.stderr or add.stdout).strip()[-500:]}
    msg = (f"gate_record: {outcome} recorded for {tip[:12]} in {decl['ledger']} (AD-034-R16)\n\n"
           f"Written by the dispatcher's merge round from `{decl['command']}`.")
    c = _git(wt, "commit", "-q", "-m", msg, "--", decl["ledger"])
    if c.returncode != 0:
        return {"committed": False, "commit": None, "stderr": (c.stderr or c.stdout).strip()[-1000:]}
    return {"committed": True, "commit": _git(wt, "rev-parse", "HEAD").stdout.strip(), "stderr": ""}


def summary(row: dict) -> dict:
    """What an event or a merge record keeps of a gate run."""
    # SEL-043 (AD-037-R21): the wall clock beside the monotonic `seconds`, which leave out sleep.
    out = {k: row.get(k) for k in ("command", "interpreter", "outcome", "exit", "seconds", "missing", "started_at",
                                   "ended_at", "wall_seconds", "log_path", "timed_out", "limit_reason")
           if row.get(k) is not None} | {"asleep_s": row.get("asleep_s"), "tail": (row.get("tail") or "")[-600:]}
    # SEL-144 (AD-034-R55): the limit it ran under and where it came from, so a stop names its bound.
    lim = row.get("limit")
    if isinstance(lim, dict):
        out["limit"] = {k: lim.get(k) for k in ("category", "n", "look_s", "stop_s", "gap_stop_s", "basis",
                                                 "gap_basis", "hand_s", "longest_s", "backed_off", "nested")
                        if lim.get(k) is not None}
    return out
