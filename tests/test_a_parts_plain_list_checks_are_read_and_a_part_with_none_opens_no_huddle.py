"""SEL-224: a Part's checks written as a plain list item are read, and a Part that declares no check opens no
`check_unrunnable` huddle.

`cc_tasks/2026-12-10_SEL-224_a_part_s_checks_written_as_a_plain_list_item_are_read_and_a_part_that.md`; evidence in
`docs/evidence/part_checks_read/`. SEL-215 wrote ``- `check: CMD` passes.`` under its Part with no `Acceptance:` label,
and its Stop gate recorded `checks: []`: `part_criteria` read labelled lists and bare column-0 lines (SEL-058) and
not that form. Four of the five `check_unrunnable` huddles that started SEL-213's hold on 2026-12-10 had
`checks_unrunnable: []` and `parts_with_no_check_run: ["A"]` for a Part with no check at all (the returns SEL-164 and
SEL-210, whose Part A carries none by design under AD-034-R26, the authored SEL-170, and SEL-215 before this reader).
Planted task texts and planted finishes; no model calls.
"""
from __future__ import annotations

from pathlib import Path

from seldon.commands import dispatch as S
from seldon.core import dispatch as D
from seldon.core import stations as QS
from seldon.core.events import read_events


def _task(part_body: str, parts: str = "A 1.0") -> str:
    return (f"# SEL-999: a planted task\n\n**Parts:** {parts}\n\n## Why\n\nBecause.\n\n"
            f"## Part A: do it\n\n{part_body}\n")


# --------------------------------------------------------------------------------------------- the reader

def test_an_unlabelled_list_item_check_in_a_part_is_read_once():
    text = _task("1. Write the file.\n\n- `check: test -s docs/x.md` passes.\n")
    assert QS.part_criteria(text, "A")["checks"] == ["test -s docs/x.md"]


def test_sel215s_two_list_checks_are_read_in_order():
    text = _task("Do not: edit any test.\n\n- `check: test -s docs/a.md` passes.\n"
                 "- `check: test -s docs/b.md` passes.\n")
    assert QS.part_criteria(text, "A")["checks"] == ["test -s docs/a.md", "test -s docs/b.md"]


def test_the_other_list_markers_and_a_list_judgment_are_read():
    text = _task("* check: test -f a\n1. `check:` `test -f b` passes\n- judgment: only a reader can say\n")
    got = QS.part_criteria(text, "A")
    assert got["checks"] == ["test -f a", "test -f b"]
    assert got["judgments"] == ["only a reader can say"]


def test_a_premise_list_item_is_not_read_as_a_check():
    text = _task("- premise: the file exists | check: test -f a\n- `premise: x` | check: test -f b\n")
    assert QS.part_criteria(text, "A")["checks"] == []


def test_a_list_item_in_a_fenced_block_is_not_read():
    text = _task("```\n- `check: test -f fenced` passes.\n```\n\n- `check: test -f real` passes.\n")
    assert QS.part_criteria(text, "A")["checks"] == ["test -f real"]


def test_a_nested_list_item_quoting_the_form_is_not_read():
    # This task's own step 2 quotes the form inside an indented list; an example is not a check.
    text = _task("2. Tests first:\n   - A Part whose section holds ``- `check: CMD` passes.`` is read.\n"
                 "   - `check: test -f nested` is an example.\n")
    assert QS.part_criteria(text, "A")["checks"] == []


def test_a_labelled_list_and_a_bare_line_are_read_as_before_and_once_each():
    text = _task("check: test -f bare\n\nAcceptance:\n- `check: test -f listed` passes.\n"
                 "- `check: test -f bare` passes.\n\n- `check: test -f plain` passes.\n")
    assert QS.part_criteria(text, "A")["checks"] == ["test -f listed", "test -f bare", "test -f plain"]


def test_a_list_check_outside_every_part_is_not_a_parts():
    text = _task("1. Do it.\n") + "\n## Notes\n\n- `check: test -f elsewhere` passes.\n"
    assert QS.part_criteria(text, "A")["checks"] == []


# ------------------------------------------------------------------- registration's readers, the same way

def test_a_list_check_in_a_found_part_is_owned():
    text = _task("- `check: test -f a` passes.\n", parts="A 0.5, B 0.5")
    assert QS.unowned_checks(text, ["A", "B"]) == {"missing": ["B"], "checks": []}
    assert QS.parts_section_refusal(text) is None


def test_a_list_check_no_found_part_owns_is_unowned_and_refused_as_a_bare_line_is():
    bare = _task("1. Do it.\n", parts="A 0.5, B 0.5") + "\n## Part C notes\n\ncheck: test -f c\n"
    listed = _task("1. Do it.\n", parts="A 0.5, B 0.5") + "\n## Part C notes\n\n- `check: test -f c` passes.\n"
    for text in (bare, listed):
        assert QS.unowned_checks(text, ["A", "B"]) == {"missing": ["B"], "checks": ["test -f c"]}
        assert QS.parts_section_refusal(text).startswith(QS.PARTS_SECTION_MISSING)


def test_file_checks_carries_the_list_form():
    assert QS.file_checks(_task("- `check: test -f a` passes.\n")) == ["test -f a"]


# ------------------------------------------------------------------------------------------- the finish

def _project(tmp_path: Path) -> Path:
    (tmp_path / "seldon.yaml").write_text("project:\n  name: t\n", encoding="utf-8")
    return tmp_path


def _row(command: str, outcome: str, exit_code, **extra) -> dict:
    return {"command": command, "outcome": outcome, "exit": exit_code, "seconds": 0.1, "tail": "", **extra}


def _gate(project: Path, child: str, parts: list) -> None:
    S._emit(project, None, QS.EVENT_STOP_GATE,
            {"task_id": "t1", "child_session_id": child, "parts": parts, "failed": [], "verdict": "pass", "round": 1})


def _finish(project: Path, child: str) -> dict:
    S._emit(project, None, D.EVENT_LAUNCHED, {"task_id": "t1", "child_session_id": child})
    finish = {"task_id": "t1", "child_session_id": child, "outcome": "merged"}
    return finish


def _finished(project: Path) -> list:
    return [e["payload"] for e in read_events(project) if e["event_type"] == D.EVENT_FINISHED]


def _huddles(project: Path) -> list:
    return [e["payload"] for e in read_events(project)
            if e["event_type"] == QS.EVENT_HUDDLE and (e.get("payload") or {}).get("opened_by") == "check_unrunnable"]


def test_a_finish_whose_part_declared_no_check_opens_no_huddle_and_still_names_the_part(tmp_path):
    # The return's shape (SEL-164, SEL-210): Part A has no check by design; the gate is its evidence.
    project = _project(tmp_path)
    finish = _finish(project, "c1")
    _gate(project, "c1", [{"part": "A", "answers": [], "checks": []}])
    S._emit(project, None, D.EVENT_FINISHED, finish)
    row = _finished(project)[-1]
    assert row["checks_unrunnable"] == [] and row["parts_with_no_check_run"] == ["A"]
    assert _huddles(project) == []


def test_a_part_with_no_check_beside_a_part_whose_checks_ran_opens_no_huddle(tmp_path):
    project = _project(tmp_path)
    finish = _finish(project, "c2")
    _gate(project, "c2", [{"part": "A", "answers": [], "checks": []},
                          {"part": "B", "answers": [], "checks": [_row("test -f b", "pass", 0)]}])
    S._emit(project, None, D.EVENT_FINISHED, finish)
    assert _finished(project)[-1]["parts_with_no_check_run"] == ["A"]
    assert _huddles(project) == []


def test_a_declared_check_that_could_not_run_still_opens_the_huddle_as_sel167_gave_it(tmp_path):
    # SEL-216's case: the session stopped before writing the test file its check names.
    project = _project(tmp_path)
    finish = _finish(project, "c3")
    _gate(project, "c3", [{"part": "A", "answers": [],
                           "checks": [_row("python -m pytest tests/test_x.py -q", "unrunnable", 4,
                                           reason=QS.REASON_MISSING_FILE, missing=["tests/test_x.py"])]}])
    S._emit(project, None, D.EVENT_FINISHED, finish)
    huddles = _huddles(project)
    assert len(huddles) == 1, huddles
    h = huddles[0]
    assert h["checks_unrunnable"] == [{"part": "A", "command": "python -m pytest tests/test_x.py -q", "exit": 4,
                                       "reason": QS.REASON_MISSING_FILE}]
    assert h["parts_with_no_check_run"] == ["A"]
    assert h["task_id"] == "t1" and h["child_session_id"] == "c3" and h["stop_gate_event_id"]
    assert "1 check(s) could not run" in h["reading"] and "no check of Part A ran" in h["reading"]


def test_a_part_whose_declared_checks_recorded_neither_pass_nor_fail_opens_the_huddle(tmp_path):
    # A declared check with an outcome that is not pass, fail or unrunnable (a skipped row) ran nowhere.
    project = _project(tmp_path)
    finish = _finish(project, "c4")
    _gate(project, "c4", [{"part": "A", "answers": [], "checks": [_row("test -f a", "skipped", None)]}])
    S._emit(project, None, D.EVENT_FINISHED, finish)
    huddles = _huddles(project)
    assert len(huddles) == 1 and huddles[0]["checks_unrunnable"] == []
    assert "no check of Part A ran" in huddles[0]["reading"]
