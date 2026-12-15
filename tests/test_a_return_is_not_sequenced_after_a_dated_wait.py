"""SEL-258: filing 6321c318 (factory DIAG-028, condition 1) is answered.

1. `seldon cc return` wrote factory FAC-433 `After:` FAC-415, a task filed early whose `at: launch` premise waits for
   2026-12-20, so the return could not launch before that date. `latest_open` now passes over a task whose launch
   premise names a later date, as SEL-052 passes over a FUTURE task; a live wait (today, past, or no date) is still
   chosen, so a return still queues behind live work.
2. For seven hours a pass that launched nothing printed only its `premise_waiting` lines, never the two returns held
   `predecessor_unfinished`. Such a pass now prints one line per task it holds behind a predecessor, with the
   predecessor, as its pass record already names them.

No database: `latest_open`'s query is answered by a stand-in driver that returns the rows the graph would, newest
first, and the premises are read from real task files in a scratch consumer, so this file runs wherever the
acceptance check runs.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

from seldon.commands import dispatch as S
from seldon.core import returns as RT

TODAY = date(2026, 12, 15)


class _Result:
    def __init__(self, rows):
        self._rows = rows

    def data(self):
        return list(self._rows)


class _Session:
    def __init__(self, rows):
        self._rows = rows

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def run(self, *_a, **_k):
        return _Result(self._rows)


class _Driver:
    """The graph's answer to `latest_open`'s query: open, non-filing tasks with a file, newest first."""

    def __init__(self, rows):
        self._rows = rows

    def session(self, database=None):
        return _Session(self._rows)


def _task(root: Path, stem: str, premises: list | None = None) -> dict:
    lines = [f"# {stem}", "", "**Status:** proposed"]
    if premises is not None:
        lines += ["**Premises:**", *premises]
    lines += ["", "## Part A", "", "Do it."]
    (root / "cc_tasks").mkdir(parents=True, exist_ok=True)
    (root / "cc_tasks" / f"{stem}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"f": f"cc_tasks/{stem}.md", "d": stem}


def _dated(day: str) -> str:
    compact = day.replace("-", "")
    return (f"- premise: it is {day} or later | check: sh -c \"test $(date +%Y%m%d) -ge {compact}\" | at: launch")


def test_a_return_passes_over_a_task_whose_launch_premise_waits_for_a_later_date(tmp_path):
    older = _task(tmp_path, "2026-12-10_FAC-414_live_work")
    newest = _task(tmp_path, "2026-12-13_FAC-415_dated_wait", [_dated("2026-12-20")])
    assert RT.latest_open(_Driver([newest, older]), "db", tmp_path, today=TODAY) == "2026-12-10_FAC-414_live_work"


def test_none_when_the_only_open_task_is_a_dated_wait(tmp_path):
    only = _task(tmp_path, "2026-12-13_FAC-415_dated_wait", [_dated("2026-12-20")])
    assert RT.latest_open(_Driver([only]), "db", tmp_path, today=TODAY) is None


def test_a_wait_due_today_or_past_is_live_and_still_chosen(tmp_path):
    for day in ("2026-12-15", "2026-12-01"):
        newest = _task(tmp_path, f"2026-12-13_FAC-9_{day}", [_dated(day)])
        older = _task(tmp_path, "2026-12-10_FAC-1_older")
        assert RT.latest_open(_Driver([newest, older]), "db", tmp_path, today=TODAY) == newest["d"], day


def test_a_launch_premise_naming_no_date_is_a_live_wait_and_still_chosen(tmp_path):
    newest = _task(tmp_path, "2026-12-13_FAC-7_waits_on_a_file",
                   ["- premise: the report exists | check: test -f out/report.md | at: launch"])
    older = _task(tmp_path, "2026-12-10_FAC-1_older")
    assert RT.latest_open(_Driver([newest, older]), "db", tmp_path, today=TODAY) == newest["d"]


def test_a_later_date_in_a_premise_checked_at_registration_is_not_a_wait(tmp_path):
    # Only an `at: launch` premise waits (AD-038-R27, R47); a registration premise that names a date held when the
    # task was registered, so the task is live work.
    newest = _task(tmp_path, "2026-12-13_FAC-8_names_a_date",
                   ["- premise: the plan of 2026-12-20 is filed | check: test -f plan.md"])
    older = _task(tmp_path, "2026-12-10_FAC-1_older")
    assert RT.latest_open(_Driver([newest, older]), "db", tmp_path, today=TODAY) == newest["d"]


def test_sel052_future_task_is_still_passed_over_and_a_missing_file_is_still_chosen(tmp_path):
    future = {"f": "cc_tasks/2026-12-14_FAC-2_parked.md", "d": "FUTURE: a parked idea"}
    missing = {"f": "cc_tasks/2026-12-12_FAC-3_not_on_disk.md", "d": "an open task"}
    assert RT.latest_open(_Driver([future, missing]), "db", tmp_path, today=TODAY) == "2026-12-12_FAC-3_not_on_disk"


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
