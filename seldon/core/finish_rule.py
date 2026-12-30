"""Finish classification: the finish stage's rule module (AD-041-R1, R2; SEL-205, plan item 7).

A worktree session has exited and `commands/dispatch_worktree.py:finish_session` has read what it left: its exit
code, whether its RESULT is committed on the branch, its Stop gate, the classifier's breaker, the task's graph state
and the model receipt. Which outcome the finish records, and so whether the branch goes on to the merge round or the
task is blocked with its worktree kept, is a rule over those facts. It lives here as `classify_finish`, and it is
tested here (`tests/test_finish_rule.py`), one test per outcome.

The cascade, in its order (the first that holds decides):

1. the graph could not be read: `database_unavailable` (AD-038-R2, R6);
2. the classifier's breaker tripped on work that is not green: `classifier_breaker` (DISP-002), unless the session
   was cut off by its transport, which is read first and gives `interrupted` as in 6 (SEL-165, AD-034-R21);
3. the task ended under its session (a terminal state): `session_failed`, recording `task_terminal` (SEL-034);
4. the dispatcher hard-stopped the session: `hard_stopped`, with the stops' reasons (SEL-042, AD-034-R25);
5. the andon was pulled on the launch: `session_stopped`, with its reasons (SEL-065, AD-037-R25);
5a. the exit was not 0 and the account's usage limit refused the launch before any model turn: `usage_limit`, with
   the refused limit and its reset time, which the automatic redrive answers at that time (SEL-155, AD-038-R53);
5b. the exit was not 0 and the account's usage limit refused the session's next turn after it had worked:
   `interrupted` (or `interrupted_thrice`, as 6), its interruption reading naming `usage_limit` and the refused limit
   beside it, so the redrive waits for the limit's hold and the relaunch resumes the kept worktree (SEL-252, AD-038
   ADDENDUM 29). Not when the interruption reading excludes the session (a station stopped it, or its Stop gate let it
   go): then the cascade goes on as before;
6. the Stop gate did not pass or the exit was not 0, and the session was cut off by its transport: `interrupted`,
   or `interrupted_thrice` once two redrives came before it (SEL-040, AD-034-R21, R22). SEL-286 (AD-034-R69): so is a
   session that had worked, whose host slept and which woke to a 401 on its sign-in; the interruption reading decides;
7. the Stop gate did not pass: `stop_gate_unpassed` (FRICTION-002 Part C). A model the vendor refused is no outcome of
   its own (SEL-373): the outcome says what answers the block, and `_finish_unmerged` names the model under every one;
8. the exit was not 0, the RESULT is not committed, or the task is neither `in_progress` nor `completed`:
   `session_failed` (DN-006 decision 4, AD-034-R6);
9. the model receipt is not verified: `model_substituted` (AD-035-R6);
10. otherwise: `merge`.

The finish's step before the cascade, a CLI that exited before its first model turn (`launch_failed`, DISP-001R), is
read from the log before any of these facts exist, and stays in `finish_session`.

Rules only (AD-041-R1): nothing here touches git, a file, the graph, a child process or the clock, and the module
imports only the standard library. **One departure, as SEL-196 made for `coverage_decision`:** five facts are
readers, `hard_stops()`, `andon()`, `usage_limit()`, `limit_after_work()` and `interruption()`, asked only when the
cascade reaches them, as the inline cascade read them. The first two each read the whole event store, the two limit
readers read the session's log, and `interruption()` stamps the finish's `ended_at` from the clock and reads the
session's log; reading them first would add two store reads to every finish. `interruption()` is read at most once
per finish (5b and 6 share its reading). The rule tests
pass constants. The outcome names the rest of seldon also defines (`interruption.INTERRUPTED`,
`usage_limit.USAGE_LIMIT`, `models.SUBSTITUTED`) are pinned equal in the tests, since this module may not import them.

No event, refusal, exit code or merge outcome changed when the cascade moved here (AD-041-R8).

Prior art: functional core, imperative shell (Bernhardt, 2012), the split AD-041 adopts between this module and
`finish_session`, which reads the facts and applies the outcome.
"""
from __future__ import annotations

from typing import Callable, Iterable, Optional, Tuple

#: The outcome that sends the branch on to the merge round (`dispatch_worktree._merge`); every other is unmerged.
MERGE = "merge"
DATABASE_UNAVAILABLE = "database_unavailable"
CLASSIFIER_BREAKER = "classifier_breaker"
SESSION_FAILED = "session_failed"
#: SEL-042 (AD-034-R25): the outcome of a session the dispatcher hard-stopped. Never merged, never completed.
HARD_STOPPED = "hard_stopped"
#: SEL-065 (AD-037-R25): the outcome of a session whose andon was pulled.
SESSION_STOPPED = "session_stopped"
#: The same names as `core/interruption.py`'s (pinned in the tests).
INTERRUPTED = "interrupted"
INTERRUPTED_THRICE = "interrupted_thrice"
#: SEL-155 (AD-038-R53): the same name as `core/usage_limit.py`'s (pinned in the tests).
USAGE_LIMIT = "usage_limit"
STOP_GATE_UNPASSED = "stop_gate_unpassed"
#: The same name as `seldon.models.SUBSTITUTED` (pinned in the tests).
MODEL_SUBSTITUTED = "model_substituted"

#: The graph states a finished session may leave its task in and still merge.
RUNNING_OR_DONE = ("in_progress", "completed")


def is_green(exit_code, result_committed, gate: Optional[dict]) -> bool:
    """The session's own evidence that its work is done: exit 0, its RESULT committed on the branch, and a Stop gate
    that RAN and passed. A gate that never ran (no Part declared) is not evidence here, though it lets an ordinary
    finish through: the breaker's veto is lifted only by a pass on the record."""
    return exit_code == 0 and bool(result_committed) and (gate or {}).get("verdict") == "pass"


def _interrupted_outcome(facts: dict, record: dict) -> dict:
    """`interrupted`, or `interrupted_thrice` once AD-034-R22's redrives came before it."""
    outcome = INTERRUPTED if record["interruption"]["resumes_before"] < facts["max_resumes"] else INTERRUPTED_THRICE
    return {"outcome": outcome, "record": {**record, "failure": outcome}}


def _interrupted(facts: dict, interruption: Callable[[], Tuple[dict, bool]]) -> Optional[dict]:
    """The interrupted outcome when the transport cut the session off, else None (SEL-165: read before a breaker)."""
    reading, _worth = interruption()
    if not reading["interrupted"]:
        return None
    return _interrupted_outcome(facts, {"interruption": reading})


def classify_finish(facts: dict, *, hard_stops: Callable[[], Iterable[dict]], andon: Callable[[], Iterable[dict]],
                    interruption: Callable[[], Tuple[dict, bool]],
                    usage_limit: Optional[Callable[[], Optional[dict]]] = None,
                    limit_after_work: Optional[Callable[[], Optional[dict]]] = None) -> dict:
    """The outcome of a worktree session's finish: `{outcome, record}`, where `record` is what the finish record
    carries for that outcome beyond the facts (empty for most).

    `facts`: `exit_code`; `committed` (the RESULT is on the branch); `gate` (the Stop gate reading, whose `passed`
    decides); `green` (`is_green` over those three, which the shell reads first for the breaker's record, so the
    record and the outcome read one value); `breaker` (the classifier's breaker tripped); `database_failed` (the
    graph could not be read);
    `graph_state`; `terminal_states`; `receipt_ok`; `max_resumes` (AD-034-R22's redrives).

    The readers are asked only when the cascade reaches them: `hard_stops()` and `andon()` return this launch's
    stops, oldest first; `interruption()` returns `(reading, worth_recording)`, the interruption reading and whether
    it says more than an ordinary failure (only then is it recorded); `usage_limit()` returns the refused limit
    (`usage_limit.classify`: its type and `resets_at`) of a launch the account refused before any model turn, or
    None. It is asked only for a non-zero exit; a caller with no log to read passes none. `limit_after_work()`
    (SEL-252) returns the refused limit that cut off a session which had worked (`usage_limit.classify_after_work`),
    or None; asked only for a non-zero exit, after `usage_limit()`, and likewise optional.
    """
    read = interruption
    seen: list = []

    def interruption() -> Tuple[dict, bool]:
        if not seen:
            seen.append(read())
        return seen[0]

    if facts["database_failed"]:
        return {"outcome": DATABASE_UNAVAILABLE, "record": {}}
    if facts["breaker"] and not facts["green"]:
        # SEL-165 (filing dc4c5ad8; AD-034-R21): the transport is read before the breaker. A session the network cut
        # off is `interrupted` and resumed whatever else its log holds; only a breaker with no transport evidence is
        # a `line` stop for a person. Green work never reaches here (AD-034 ADDENDUM 02, unchanged).
        cut_off = _interrupted(facts, interruption)
        return cut_off or {"outcome": CLASSIFIER_BREAKER, "record": {}}
    if facts["graph_state"] in facts["terminal_states"]:
        return {"outcome": SESSION_FAILED, "record": {"task_terminal": facts["graph_state"]}}
    stops = list(hard_stops())
    if stops:
        return {"outcome": HARD_STOPPED,
                "record": {"hard_stop": {"reasons": [s.get("reason") for s in stops], "stops": stops}}}
    pulled = list(andon())
    if pulled:
        return {"outcome": SESSION_STOPPED,
                "record": {"andon": {"reasons": [s.get("reason") for s in pulled], "stops": pulled}}}
    if facts["exit_code"] != 0 and usage_limit is not None:
        limit = usage_limit()
        if limit is not None:
            return {"outcome": USAGE_LIMIT, "record": {"failure": USAGE_LIMIT, "usage_limit": limit}}
    if facts["exit_code"] != 0 and limit_after_work is not None:
        # SEL-252 (AD-038 ADDENDUM 29): the account refused the next turn of a session that had worked. Its stop is
        # the account's, as a transport cut-off is the network's (AD-034-R21), so it is resumed, not failed.
        limit = limit_after_work()
        if limit is not None:
            reading, _worth = interruption()
            if not reading.get("excluded"):
                reading = {**reading, "interrupted": True,
                           "evidence": [*reading.get("evidence", []), USAGE_LIMIT]}
                return _interrupted_outcome(facts, {"interruption": reading, "usage_limit": limit})
    record: dict = {}
    if not facts["gate"]["passed"] or facts["exit_code"] != 0:
        reading, worth = interruption()
        if worth:
            record["interruption"] = reading
        if reading["interrupted"]:
            return _interrupted_outcome(facts, record)
    if not facts["gate"]["passed"]:
        return {"outcome": STOP_GATE_UNPASSED, "record": record}
    if facts["exit_code"] != 0 or not facts["committed"] or facts["graph_state"] not in RUNNING_OR_DONE:
        return {"outcome": SESSION_FAILED, "record": record}
    if not facts["receipt_ok"]:
        return {"outcome": MODEL_SUBSTITUTED, "record": {"failure": MODEL_SUBSTITUTED}}
    return {"outcome": MERGE, "record": {}}
