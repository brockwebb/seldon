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

The stage's plan half (which tier a gate runs, `core/gate_plan.py`) is not moved here. It is the rest of SEL-188R's R7
and waits for its own filing.

Rules only (AD-041-R1): no function here touches git, a file, the graph, a child process or the clock, and the module
imports only the standard library. **One departure, recorded in SEL-196's RESULT:** `coverage_decision` takes its two
readers as arguments, `difference(commit)` and `housekeeping(paths)`, instead of facts read beforehand. It asks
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
