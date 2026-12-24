"""The gate record: the record half of the gate stage's rule module (AD-041-R1, R2; SEL-196, plan item 6).

A project that declares `dispatch.gate_record` asks the merge round for a pass record of the exact tip it merges
(`core/gate_record.py`, AD-034-R16 to R18). Two of the round's decisions about that record are rules over facts the
round reads. They live here, and they are tested here (`tests/test_gate_record_rule.py`):

1. `coverage_decision`: which line of the ledger (or of the lines a round read and did not commit) decides whether the
   tip's tree is recorded, and what it says: a pass covers, a fail is `recorded_fail`, no line is `no_line`.
2. The record step, as `commands/dispatch_worktree.py:_ensure_record` takes it, in three parts:
   - `must_run`: whether the step runs the declared command;
   - `without_running`: what the step decides when it does not run it;
   - `after_running`: what it decides after a run, from the run's outcome, the dirt it left and the coverage of the
     new tip.

3. SEL-266 Part B (filing e4bb351d), where the record is made (`dispatch.gate_record.at`): `records_at_merge` (every
   merge's gate, the default), `full_tier` and `gate_step` (what runs a full plan: the gate command, or the record
   under `at: scheduled`), and `scheduled_reading` (the scheduled run's outcome, read from the line's pass field, or
   since SEL-275 from the ledger's line for the same tree when the command passed and appended nothing).

The stage's plan half (which tier a gate runs, `core/gate_plan.py`) is not moved here. It is the rest of SEL-188R's R7
and waits for its own filing.

Rules only (AD-041-R1): no function here touches git, a file, the graph, a child process or the clock, and the module
imports only the standard library. **One departure, recorded in SEL-196's RESULT:** `coverage_decision` takes its two
readers as arguments, `difference(commit)` and `housekeeping(paths)`, instead of facts read beforehand
(`scheduled_reading` takes `coverage()` the same way, asked only when it decides). It asks
them newest line first, and only until a line decides. A squiddy ledger holds hundreds of lines, so reading every
line's tree difference first would add two git calls per line to every merge round. The rule tests pass dictionaries.
No event, refusal or merge outcome changed when the rules moved here (AD-041-R8).

Prior art: reproducible-build identity (the Reproducible Builds project: the same source gives the same artifact),
applied at git's own unit, the tree, as `core/gate_record.py`'s docstring sets out. Functional core, imperative shell
(Bernhardt, 2012) is the split between this module and `_ensure_record`, which AD-041 adopts.
"""
from __future__ import annotations

from typing import Callable, Iterable, Optional

#: Merge-round refusal reasons. `core/gate_record.py` re-exports the first two under the same names (AD-034-R16, R17).
PASS_UNRECORDED = "pass_unrecorded"
GATE_UNRUNNABLE = "gate_unrunnable"
#: The round's refusal when the gate command wrote something besides its ledger line.
UNCOMMITTED_CHANGES = "uncommitted_changes"
#: `coverage_decision`'s reasons for a tip that is not covered.
NO_LINE = "no_line"
RECORDED_FAIL = "recorded_fail"
#: Where the deciding line came from (SEL-076, REVIEW-004 F-09).
FROM_LEDGER = "ledger_commit"
FROM_EVENT = "gate_recorded"
#: `without_running`'s `deferred`: a caller holding the filing lock may not run the command (AD-034-R18), and no run
#: has been recorded for this tree, so the record is deferred to the pass's record step.
FILING_LOCK = "filing_lock"

#: SEL-266 Part B (filing e4bb351d): `dispatch.gate_record.at`, where the declared pass record is made. `merge` (the
#: default, the behaviour before SEL-266): the merge round asks for a record of every tip it merges. `scheduled`: the
#: record is the project's full tier, run by the merge round only when the task's header asks for the whole (SEL-293) and by R38's scheduled run on
#: main; a scoped plan runs the selected tests (Memon et al. 2017: selection before merge, everything in batches after).
AT_MERGE, AT_SCHEDULED = "merge", "scheduled"
AT = (AT_MERGE, AT_SCHEDULED)
#: What runs a full plan: the project's `dispatch.gate_command`, or its declared pass record (`at: scheduled`).
FULL_BY_COMMAND, FULL_BY_RECORD = "gate_command", "gate_record"
#: SEL-275 (AD-034 ADDENDUM 45): the kind of a scheduled run's step when the command ran no test because the ledger
#: already covers the tree. Not `FULL_BY_RECORD`: `gate_budget.ran_tests` reads that kind's pass as every test file
#: having run then (AD-034-R57), and here none did.
COVERED_BY_RECORD = "gate_record_covered"
#: `scheduled_reading`'s reason for that pass.
COVERED = "covered"
#: `gate_step`'s answer for a scoped plan: the selected tests, markers and commands (`gate_plan._steps`).
STEP_SCOPED = "scoped"
#: `scheduled_reading`'s outcomes, `gate_plan`'s own (R33), so a scheduled run made by the record is read by R39 as any.
OUTCOME_PASS, OUTCOME_FAIL, OUTCOME_TIMEOUT = "pass", "fail", "timeout"


def records_at_merge(decl: Optional[dict]) -> bool:
    """SEL-266: whether the merge round asks for a record of every tip (`at: merge`), as it did before SEL-266. False
    with no declaration and with `at: scheduled`."""
    return bool(decl) and decl.get("at", AT_MERGE) == AT_MERGE


def full_tier(gate_command: Optional[str], decl: Optional[dict]) -> Optional[str]:
    """SEL-266: what runs a full plan in this project: `gate_record` under `at: scheduled`, else `gate_command` when
    one is declared, else None (no full tier: a change no evidence covers is `ungated`, AD-034-R26). The two are never
    declared together under `scheduled`: `dispatch.load_dispatch_config` refuses that as an ambiguous full tier."""
    if decl and decl.get("at") == AT_SCHEDULED:
        return FULL_BY_RECORD
    return FULL_BY_COMMAND if gate_command else None


def gate_step(tier: str, gate_command: Optional[str], decl: Optional[dict]) -> Optional[str]:
    """SEL-266: what a merge-round gate runs for a plan of `tier` (`gate_plan.TIER_SCOPED` or `TIER_FULL`): `scoped`
    (the selected tests; never the record command), or the full tier `full_tier` names (None when there is none)."""
    if tier == STEP_SCOPED:
        return STEP_SCOPED
    return full_tier(gate_command, decl)


def scheduled_reading(row_outcome: str, appended: Iterable, commit: str,
                      coverage: Optional[Callable[[], dict]] = None) -> dict:
    """SEL-266 (AD-034-R38, R39 as amended): the scheduled run's outcome when the record command is the full tier, read
    from the line the command appended for main's head `commit`, never from its exit status alone.

    `row_outcome` is the command's run (`gate_record.run`: pass, fail, unrunnable or stalled), `appended` the
    `(commit, passed)` lines it appended. In order: a run that could not judge (`unrunnable`) is `fail` with reason
    `gate_unrunnable`, and its lines are not a reading; a stalled one is `timeout`; the newest appended line naming
    `commit` decides, `pass` when its pass field is true, else `fail` (`recorded_fail`); no such line is `fail`
    (`no_line`). Returns `{outcome, line, reason}`, `line` the deciding `(commit, passed)` or None.

    SEL-275 (filing a857a9dd, AD-034 ADDENDUM 45): a command that passed and appended no line at all may have found
    `commit`'s tree already recorded (squiddy R-352). `coverage()` then answers from the ledger, as it does for a merge
    (`coverage_decision`): covered is `pass` with reason `covered`; otherwise `fail` with its own reason
    (`recorded_fail`, `no_line`); either way the answer is returned as `coverage`. It is asked in no other case: exit 0
    alone is not a pass, and a command that did not pass, or that wrote a line for some other commit, is not excused
    by an older line."""
    if row_outcome == "unrunnable":
        return {"outcome": OUTCOME_FAIL, "line": None, "reason": GATE_UNRUNNABLE}
    if row_outcome == "stalled":
        return {"outcome": OUTCOME_TIMEOUT, "line": None, "reason": "stalled"}
    appended = list(appended)
    if row_outcome == "pass" and not appended and coverage is not None:
        cov = coverage()
        return {"outcome": OUTCOME_PASS if cov["covered"] else OUTCOME_FAIL, "line": None,
                "reason": COVERED if cov["covered"] else cov["reason"], "coverage": cov}
    mine = [tuple(x)[:2] for x in appended if tuple(x)[0] == commit]
    if not mine:
        return {"outcome": OUTCOME_FAIL, "line": None, "reason": NO_LINE}
    line = mine[-1]
    return {"outcome": OUTCOME_PASS if line[1] is True else OUTCOME_FAIL, "line": line,
            "reason": None if line[1] is True else RECORDED_FAIL}


def coverage_decision(tip: str, ledger_lines: Iterable, read: Iterable, ledger: str,
                      difference: Callable[[str], Optional[list]],
                      housekeeping: Callable[[list], Iterable[str]]) -> dict:
    """Does a line carry a pass for `tip`'s tree? `{covered, tip, recorded, lines, reason}`, and when a line decided,
    `recorded_kind` (and `recorded_event` for a read line).

    `ledger_lines` are the ledger's `(commit, passed)` at `tip`, oldest first; `read` are the lines the round read and
    did not commit (`branch_line: discard`), each `(commit, passed[, event_id])`, newer than any the ledger holds.
    `difference(commit)` is the paths whose content differs between `commit`'s tree and the tip's, or None when
    `commit` is not a commit here. `housekeeping(paths)` names those of `paths` the round rebases over without a
    re-gate (`merge=union` files and `shared_paths`).

    The newest line whose commit has the tip's tree, apart from the ledger itself and the housekeeping, decides: a pass
    covers, and a fail is `recorded_fail`, even when an older line for the same tree passed. A line naming an unknown
    commit decides nothing. No deciding line is `no_line`.
    """
    lines = [(c, p, None) for c, p in ledger_lines] + \
        [(x[0], x[1], {"event_id": x[2] if len(x) > 2 else None}) for x in read]
    for commit, passed, read_from in reversed(lines):
        diff = difference(commit)
        if diff is None:
            continue
        rest = set(diff) - {ledger}
        if rest and not rest <= set(housekeeping(sorted(rest))):
            continue
        origin = {"recorded_kind": FROM_LEDGER} if read_from is None else \
            {"recorded_kind": FROM_EVENT, "recorded_event": read_from["event_id"]}
        return {"covered": passed, "tip": tip, "recorded": commit, "lines": len(lines),
                "reason": None if passed else RECORDED_FAIL, **origin}
    return {"covered": False, "tip": tip, "recorded": None, "lines": len(lines), "reason": NO_LINE}


def refusal(reason: str, ledger: str, **detail) -> dict:
    """The record step's block: the round refuses the merge for `reason`, naming the ledger."""
    return {"ok": False, "reason": reason, "files": [ledger], "detail": detail}


def must_run(cov: dict, run_record: bool) -> bool:
    """Whether the record step runs the declared command: only when no line covers the tip and the caller may run it
    (a caller holding the filing lock may not, AD-034-R18)."""
    return not cov["covered"] and run_record


def without_running(cov: dict, tip: str, last: Optional[dict], ledger: str) -> dict:
    """The step's decision when it does not run the command (`must_run` is False).

    A covered tip merges as it is (`{ok, tip, record}`, `ran: False`). Otherwise the round refuses it. `last` is the
    newest `gate_recorded` this task wrote for the tip's tree, or None:
    - the last run could not run the gate: `gate_unrunnable`, naming that run's gate;
    - any other last run: `pass_unrecorded`, naming its gate;
    - no run at all: `pass_unrecorded`, with the record deferred to the pass's record step (`filing_lock`).
    """
    if cov["covered"]:
        return {"ok": True, "tip": tip, "record": {"coverage": cov, "ran": False}}
    if last and last["outcome"] == "unrunnable":
        return refusal(GATE_UNRUNNABLE, ledger, record=cov, gate=last["gate"])
    return refusal(PASS_UNRECORDED, ledger, record=cov, gate=(last or {}).get("gate"),
                   deferred=None if last else FILING_LOCK)


def after_running(cov: dict, rec: dict, dirt: Optional[list], after: Optional[dict], new_tip: Optional[str],
                  ledger: str) -> dict:
    """The step's decision after the command ran. `cov` is the coverage before the run, `rec` the `gate_recorded`
    payload, `dirt` the paths the run left uncommitted besides the linked ones, `after` the coverage of `new_tip`,
    the worktree's HEAD after the run. The round reads `dirt` only for a gate that ran, and `after` only on a clean
    tree; each is None when it was not read.

    In order:
    - a gate that could not run: `gate_unrunnable`, naming the run's gate;
    - a run that left anything uncommitted: `uncommitted_changes`, naming the paths. Nothing merges on a tree nobody
      committed;
    - no line covers the new tip: `pass_unrecorded`, with the coverage after and any error committing the line;
    - otherwise the new tip merges, with the record of the run.
    """
    if rec["outcome"] == "unrunnable":
        return refusal(GATE_UNRUNNABLE, ledger, record=cov, gate=rec["gate"])
    if dirt:
        return {"ok": False, "reason": UNCOMMITTED_CHANGES, "files": dirt, "detail": {"gate": rec["gate"]}}
    if not after["covered"]:
        return refusal(PASS_UNRECORDED, ledger, record=after, gate=rec["gate"], commit_error=rec.get("commit_error"))
    return {"ok": True, "tip": new_tip, "record": {"coverage": after, "ran": True, "gate": rec["gate"],
                                                   "ledger_commit": rec["ledger_commit"]}}
