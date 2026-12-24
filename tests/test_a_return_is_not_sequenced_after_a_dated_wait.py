"""SEL-258: filing 6321c318 (factory DIAG-028, condition 1) is answered: a pass that launches nothing names what it holds.

For seven hours a pass that launched nothing printed only its `premise_waiting` lines, never the two returns held
`predecessor_unfinished`. Such a pass now prints one line per task it holds behind a predecessor, with the predecessor,
as its pass record already names them.

The filing's other half, that `seldon cc return` sequenced a return after a task whose launch premise waited for a later
date, was tested here until SEL-284 (AD-036-R65): a return is no longer sequenced after any open task its section does
not name (tests/test_an_answer_no_one_acts_on_starts_no_session.py). No database.
"""
from __future__ import annotations

from seldon.commands import dispatch as S


def _held_row(task_id: str, source: str, pred_id: str, code: str) -> dict:
    return {"task_id": task_id, "source_file": source, "candidate": True, "failed": ["c2"],
            "criteria": {"c2": {"ok": False}},
            "predecessors_unfinished": [{"id": pred_id, "code": code, "state": "proposed"}]}


def test_a_pass_that_launches_nothing_names_each_task_held_behind_a_predecessor():
    rows = [
        {"task_id": "aaaaaaaa1111", "source_file": "cc_tasks/FAC-415.md", "candidate": True, "failed": [],
         "criteria": {}},
        _held_row("d8964dc7ffff", "cc_tasks/FAC-433.md", "0dd2723a0000", "FAC-415"),
        _held_row("fd70f06effff", "cc_tasks/FAC-434.md", "d8964dc70000", "FAC-433"),
        {"task_id": "bbbbbbbb2222", "candidate": False, "not_a_candidate_reason": "completed",
         "source_file": "cc_tasks/old.md"},
    ]
    lines = S._held_behind_predecessor_lines(rows, {})
    assert lines == [
        "  d8964dc7 predecessor_unfinished: c2  cc_tasks/FAC-433.md",
        "      waits on 0dd2723a FAC-415 (proposed)",
        "  fd70f06e predecessor_unfinished: c2  cc_tasks/FAC-434.md",
        "      waits on d8964dc7 FAC-433 (proposed)",
    ]


def test_both_nothing_launched_branches_print_the_held_tasks():
    # The serial pass's and the parallel pass's early "nothing launched" returns each print the held lines; before
    # SEL-258 neither printed any refusal line. A wiring check, not a behaviour one: a real pass needs Neo4j, which the
    # acceptance check does not carry; the lines themselves are tested above.
    import inspect

    from seldon.commands import dispatch_worktree as W
    serial = inspect.getsource(S)
    i = serial.index('"nothing launched: every eligible task has a false premise"')
    assert "_echo_held_behind_predecessor(" in serial[i:i + 400]
    parallel = inspect.getsource(W)
    j = parallel.index('"nothing launched: every task this pass would launch has a false premise"')
    assert "_echo_held_behind_predecessor(" in parallel[j:j + 400]
