"""SEL-363 (factory filing c04cc96e): a finish names the tests its branch removed or newly skips, when neither the task
file, an addendum of it nor the RESULT says them by name.

Of 2,501 merges, 72 removed a test and 7 of those said it nowhere (`docs/evidence/deleted_tests/`); the gate said
nothing in any of the 72. `tests_removed_unsaid` is on every `dispatch_finished`, and the Stop gate tells the session
once, while it can still add the sentence. Nothing is refused.

The first group is the seven silent merges, cut down to made-up files of the same shape.
"""
from __future__ import annotations

import json
import shlex
import subprocess
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import removed_tests as RT
from seldon.core import stations as Q
from seldon.core.events import append_event, make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (
    RESEARCH_YAML, SELDON_REPO, add_task, git, make_project, register, run_cli, task_states, wait_until, write_stub,
)

STEM = "2026-12-28_SEL-900_the_change"
TASK, RESULT = f"cc_tasks/{STEM}.md", f"cc_tasks/{STEM}_RESULT.md"
CHILD = "11111111-2222-3333-4444-555555555555"
FIELD = "tests_removed_unsaid"

OLD = "def test_a_held_row_is_refused():\n    row = make('held')\n    assert admit(row) is False\n    assert log() == ['refused']\n"
NEW = "def test_a_held_row_waits_for_its_return():\n    for n in range(3):\n        queue.push(n)\n    assert [q.id for q in queue.drain()] == [0, 1, 2]\n"
KEPT = "def test_kept():\n    assert True\n"


def _write(at: Path, files: dict, message: str) -> None:
    for rel, text in files.items():
        path = at / rel
        if text is None:
            path.unlink()
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    git(at, "add", "-A")
    git(at, "commit", "-q", "-m", message)


def _repo(tmp_path, before: dict, after: dict, *, task="# the change\n", result="# RESULT\n", message="work") -> Path:
    """A repository whose `main` holds `before` and whose branch `work` is `after` (None: the file is deleted)."""
    p = tmp_path / "r"
    p.mkdir()
    git(p, "init", "-q", "-b", "main")
    for k, v in (("user.email", "t@example.org"), ("user.name", "t"), ("commit.gpgsign", "false")):
        git(p, "config", k, v)
    _write(p, {TASK: task, **before}, "base")
    git(p, "checkout", "-q", "-b", "work")
    _write(p, {RESULT: result, **after}, message)
    return p


def _unsaid(p: Path) -> list:
    return [(r["test"], r["how"]) for r in RT.unsaid(p, "main", "work", TASK, RESULT)]


# ------------------------------------------------------------------------------------- the seven silent merges

F = "tests/test_rows.py"
SILENT = {
    # A test replaced by one of the changed rule; the task names the file for another reason.
    "SEL-328": dict(before={F: OLD + KEPT}, after={F: NEW + KEPT}, task=f"Read `{F}` first.\n",
                    gone=[f"{F}::test_a_held_row_is_refused"]),
    # Replaced, and neither text names even the file.
    "FAC-60": dict(before={F: OLD + KEPT}, after={F: NEW + KEPT}, gone=[f"{F}::test_a_held_row_is_refused"]),
    # Replaced; the task lists the file under Touches.
    "FAC-611": dict(before={F: OLD + KEPT}, after={F: NEW + KEPT}, task=f"**Touches:** src/rows.py, {F}\n",
                    gone=[f"{F}::test_a_held_row_is_refused"]),
    # Replaced, in a class of a test file two folders down.
    "ARN-018": dict(before={"tests/page/test_page.py": "class TestPage:\n    def test_old(self):\n        assert target(2) == 9\n"},
                    after={"tests/page/test_page.py": "class TestPage:\n    def test_floor(self):\n        for d in days:\n            assert low(d)\n"},
                    gone=["tests/page/test_page.py::TestPage::test_old"]),
    # Two files, three tests; the RESULT lists the files as changed and says no more.
    "HB-133": dict(before={F: OLD + "def test_b():\n    assert wind('b') == 4\n" + KEPT,
                           "tests/test_wind.py": "def test_pair():\n    assert left == right\n"},
                   after={F: NEW + KEPT, "tests/test_wind.py": "def test_one_record():\n    with opened() as f:\n        f.read()\n"},
                   result=f"## Files changed\n\n- `{F}`\n- `tests/test_wind.py`\n",
                   gone=[f"{F}::test_a_held_row_is_refused", f"{F}::test_b", "tests/test_wind.py::test_pair"]),
    # Gone with the switch they tested; only a comment in the test file and the commit message say so.
    "CTAI-033R3": dict(before={F: "def test_f13_a():\n    assert toggle()\ndef test_f13_b():\n    assert not toggle(1)\n" + KEPT},
                       after={F: "# The f13 tests went with the toggle.\n" + KEPT}, message="the f13 tests go with the toggle",
                       gone=[f"{F}::test_f13_a", f"{F}::test_f13_b"]),
    # Gone with the script they tested; the RESULT says that the script went, and names the test file.
    "CTAI-043R4": dict(before={F: OLD + KEPT, "tools/pick.py": "x = 1\n"}, after={F: KEPT, "tools/pick.py": None},
                       result=f"`tools/pick.py` was retired. `{F}` passes.\n",
                       gone=[f"{F}::test_a_held_row_is_refused"]),
}


@pytest.mark.parametrize("case", SILENT)
def test_each_of_the_seven_silent_merges_would_have_been_named(tmp_path, case):
    gone = SILENT[case]["gone"]
    p = _repo(tmp_path, **{k: v for k, v in SILENT[case].items() if k != "gone"})
    assert _unsaid(p) == [(t, "removed") for t in gone]


# ------------------------------------------------------------------------------------- what is not named

def _with(mark: str, text: str = OLD) -> str:
    return f"import pytest\n{mark}\n{text}"


XFAIL = "@pytest.mark.xfail(reason='later')"
GONE_NAME = "test_a_held_row_is_refused"
QUIET = {
    "renamed": dict(before={F: OLD}, after={F: OLD.replace(GONE_NAME, "test_a_held_row_is_turned_away")}),
    "renamed_and_edited_a_little": dict(
        before={F: OLD}, after={F: OLD.replace(GONE_NAME, "test_a_held_row_is_turned_away").replace("False", "None")}),
    "moved": dict(before={F: OLD + KEPT}, after={F: KEPT, "tests/test_other.py": OLD}),
    "a_file_renamed": dict(before={F: OLD}, after={F: None, "tests/test_lines.py": OLD}),
    "named_by_the_result": dict(before={F: OLD + KEPT}, after={F: KEPT}, result=f"`{GONE_NAME}` went with its rule.\n"),
    "named_by_the_task": dict(before={F: OLD + KEPT}, after={F: KEPT}, task=f"Remove `{GONE_NAME}`.\n"),
    "named_by_an_addendum": dict(before={F: OLD + KEPT, f"cc_tasks/{STEM}_ADDENDUM_01_x.md": f"Drop {GONE_NAME}.\n"},
                                 after={F: KEPT}),
    "a_skip_on_a_new_test": dict(before={F: KEPT}, after={F: KEPT + _with(XFAIL)}),
    "a_whole_file_gone_and_named": dict(before={F: OLD + KEPT}, after={F: None}, result=f"`{F}` is deleted.\n"),
    "a_conftest_deleted": dict(before={"tests/conftest.py": "import pytest\n", F: OLD}, after={"tests/conftest.py": None}),
    "a_mark_moved_from_the_test_to_its_module": dict(
        before={F: _with(XFAIL)}, after={F: "import pytest\npytestmark = pytest.mark.xfail(reason='later')\n" + OLD}),
    "a_skip_taken_off": dict(before={F: _with(XFAIL)}, after={F: OLD}),
    "a_skip_said_by_name": dict(before={F: OLD}, after={F: _with(XFAIL)}, result=f"{GONE_NAME} is expected to fail.\n"),
    "a_file_that_is_no_test_file": dict(before={"tools/rows.py": OLD}, after={"tools/rows.py": "x = 1\n"}),
}


@pytest.mark.parametrize("case", QUIET)
def test_what_is_no_removal_or_is_said_by_name_is_not_named(tmp_path, case):
    assert _unsaid(_repo(tmp_path, **QUIET[case])) == []


# ------------------------------------------------------------------------------------- what is named besides

LOUD = {
    "a_new_xfail_on_an_old_test": (dict(before={F: OLD}, after={F: _with(XFAIL)}), "skipped"),
    "a_skip_under_a_condition": (
        dict(before={F: OLD}, after={F: "import pytest\n" + OLD.replace("    row", "    if slow:\n        pytest.skip('slow')\n    row")}),
        "skipped"),
    "a_module_mark": (
        dict(before={F: OLD}, after={F: "import pytest\npytestmark = [pytest.mark.skip(reason='x')]\n" + OLD}), "skipped"),
    "a_skip_at_the_head_of_the_module": (
        dict(before={F: OLD}, after={F: "import pytest\npytest.skip('x', allow_module_level=True)\n" + OLD}), "skipped"),
    "a_changed_file_in_the_result_is_not_a_removal_said": (
        dict(before={F: OLD + KEPT}, after={F: KEPT}, result=f"Changed: {F}\n"), "removed"),
    "a_whole_file_gone_and_not_named": (dict(before={F: OLD}, after={F: None}), "removed"),
    "a_longer_name_is_not_this_one": (
        dict(before={F: OLD + KEPT}, after={F: KEPT}, result=f"`{GONE_NAME}_twice` is new.\n"), "removed"),
}


@pytest.mark.parametrize("case", LOUD)
def test_what_is_named_with_how_it_went(tmp_path, case):
    shape, how = LOUD[case]
    assert _unsaid(_repo(tmp_path, **shape)) == [(f"{F}::{GONE_NAME}", how)]


def test_a_class_mark_names_the_tests_of_the_class_alone(tmp_path):
    text = "import pytest\n{}class TestA:\n    def test_x(self):\n        assert x\ndef test_y():\n    assert y\n"
    p = _repo(tmp_path, {F: text.format("")}, {F: text.format("@pytest.mark.skip\n")})
    assert _unsaid(p) == [(f"{F}::TestA::test_x", "skipped")]


def test_the_branch_is_compared_with_where_it_left_main_not_with_mains_head(tmp_path):
    """A test main gained since is not one the branch removed."""
    p = _repo(tmp_path, {F: KEPT}, {"src/x.py": "x = 1\n"})
    git(p, "checkout", "-q", "main")
    _write(p, {F: KEPT + OLD}, "main goes on")
    assert _unsaid(p) == []


def test_a_test_file_that_cannot_be_parsed_is_said_and_never_read_as_nothing_removed(tmp_path):
    p = _repo(tmp_path, {F: OLD}, {F: "def test_x(:\n"})
    with pytest.raises(RT.NotCompared, match=F):
        _unsaid(p)


def test_the_line_gives_the_count_and_the_first_few_and_does_not_claim_it_is_said_nowhere():
    rows = [{"test": f"{F}::test_{i}", "how": "removed"} for i in range(241)]
    said = RT.line(rows)
    assert "241" in said and f"{F}::test_0" in said and "test_240" not in said
    assert f"+{241 - RT.SHOWN} more" in said and "by name" in said
    assert len(said) < 1000


# ------------------------------------------------------------------------------------- the finish

#: Port 1 never listens. The hook runs here with no password, and each wrong one it would offer counts toward Neo4j's
#: lockout, which refuses every process on the machine for 5 s (as `tests/test_init.py` records).
NO_NEO4J = "bolt://127.0.0.1:1"


def _project(tmp_path, *, result: str | None = "# RESULT\n") -> Path:
    """A dispatched project on the session's branch, whose test `GONE_NAME` the branch removed."""
    with pytest.MonkeyPatch.context() as env:
        env.setenv("NEO4J_URI", NO_NEO4J)
        p = make_project(tmp_path)
    add_task(p, STEM)
    _write(p, {F: OLD + KEPT}, "tests")
    git(p, "checkout", "-q", "-b", "worktree-w")
    _write(p, {F: KEPT, **({RESULT: result} if result else {})}, "work")
    append_event(p, make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted", {
        "task_id": "t-1", "child_session_id": CHILD, "source_file": TASK, "log_path": f"logs/dispatch/{STEM}.log"}))
    return p


def _finishes(p: Path) -> list:
    return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED]


def _finish(p: Path, outcome="session_failed", **kw) -> dict:
    """Written by the one writer every finish goes through."""
    S._emit(p, None, D.EVENT_FINISHED, {"task_id": "t-1", "child_session_id": CHILD, "outcome": outcome,
                                        "source_file": TASK, "result_path": RESULT, "ok": outcome == "merged", **kw})
    return _finishes(p)[-1]


ROW = {"test": f"{F}::{GONE_NAME}", "how": "removed"}


def test_a_finish_that_merged_nothing_compares_its_kept_branch(tmp_path, capsys):
    p = _project(tmp_path)
    got = _finish(p, "merge_blocked", branch="worktree-w")
    assert got[FIELD] == [ROW] and got["outcome"] == "merge_blocked"
    assert GONE_NAME in capsys.readouterr().err, "and one line of the pass's log"


def test_a_finish_with_nothing_to_name_writes_the_empty_list(tmp_path, capsys):
    p = _project(tmp_path, result=f"# RESULT\n\n`{GONE_NAME}` went.\n")
    got = _finish(p, "merge_blocked", branch="worktree-w")
    assert got[FIELD] == [] and f"{FIELD}_error" not in got
    assert "by name" not in capsys.readouterr().err


@pytest.mark.parametrize("payload, why", [
    ({}, "no branch"),
    ({"branch": "worktree-gone"}, "worktree-gone"),
    ({"outcome": "merged", "branch": "worktree-w", "merge": {"commit": "c" * 40}}, "merged_onto"),
])
def test_a_branch_that_could_not_be_compared_says_why_and_the_finish_is_still_written(tmp_path, payload, why):
    got = _finish(_project(tmp_path), **payload)
    assert got[FIELD] is None and why in got[f"{FIELD}_error"]


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
@pytest.mark.parametrize("dispatch_extra", [{}, {"max_parallel": 2}], ids=["serial", "parallel"])
def test_a_green_merge_still_merges_and_its_finish_names_the_test(tmp_path, neo4j_driver, monkeypatch, dispatch_extra):
    for var in D.API_KEY_VARS:
        monkeypatch.setenv(var, "x")
        monkeypatch.delenv(var)
    p = make_project(tmp_path, dispatch_extra=dispatch_extra)
    add_task(p, STEM)
    _write(p, {F: OLD + KEPT}, "tests")
    write_stub(p, {STEM: {"replace": {F: [OLD, ""]}}})
    register(p, neo4j_driver, load_domain_config(RESEARCH_YAML), STEM, "2026-12-28T00:00:01Z")
    out = run_cli(p, dispatch_group, ["once"])
    wait_until(p, lambda: len(_finishes(p)) >= 1, "1 finish")
    [done] = _finishes(p)
    assert done["outcome"] == "merged" and done["ok"] is True, out.output
    assert done[FIELD] == [ROW], done.get(f"{FIELD}_error")
    assert task_states(neo4j_driver)[STEM] == "completed"


# ------------------------------------------------------------------------------------- the Stop gate

def _stop(p: Path):
    """Run the Stop hook as the CLI runs it: the decision it prints, or None when the session may end."""
    cmd = S._session_settings(p, D.load_dispatch_config(p))["hooks"]["Stop"][0]["hooks"][0]["command"]
    r = subprocess.run(shlex.split(cmd), capture_output=True, text=True, cwd=p, input=json.dumps(
        {"hook_event_name": "Stop", "cwd": str(p), "stop_hook_active": False, "session_id": "x"}),
        env={"PATH": "/usr/bin:/bin", "SELDON_SESSION_ID": CHILD, "PYTHONPATH": str(SELDON_REPO), "HOME": str(p)})
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout) if r.stdout.strip() else None


def _gate(p: Path) -> dict:
    return [e["payload"] for e in read_events(p) if e["event_type"] == Q.EVENT_STOP_GATE][-1]


def test_the_session_is_told_once_and_the_gate_does_not_fail(tmp_path):
    p = _project(tmp_path)
    told = _stop(p)
    assert told["decision"] == "block" and ROW["test"] in told["reason"] and "RESULT" in told["reason"], told
    assert _gate(p)["verdict"] == "pass" and _gate(p)[FIELD] == {"tests": [ROW], "asked": True}
    assert S._gate_reading(p, "t-1", CHILD)["passed"] is True, "its branch merges as it did"
    assert _stop(p) is None, "it is not asked twice"
    assert _gate(p)["verdict"] == "pass" and _gate(p)[FIELD] == {"tests": [ROW], "asked": False}


def test_a_session_that_answers_leaves_an_empty_list(tmp_path):
    p = _project(tmp_path)
    assert _stop(p) is not None
    _write(p, {RESULT: f"# RESULT\n\nRemoved: `{GONE_NAME}`.\n"}, "say it")
    assert _stop(p) is None
    assert _gate(p)[FIELD] == {"tests": [], "asked": False}
    assert _finish(p, "merge_blocked", branch="worktree-w")[FIELD] == []


def test_a_session_with_no_result_is_not_asked(tmp_path):
    p = _project(tmp_path, result=None)
    assert _stop(p) is None
    assert FIELD not in _gate(p)


def test_a_comparison_that_fails_never_holds_the_session(tmp_path):
    p = _project(tmp_path)
    _write(p, {F: "def test_x(:\n"}, "broken")
    assert _stop(p) is None
    assert _gate(p)["verdict"] == "pass" and FIELD not in _gate(p)
