"""SEL-146: a check that needs a shell is refused in every project, and the reader names a tilde, a comment and a
leading assignment.

`cc_tasks/2026-12-04_SEL-146_a_check_that_needs_a_shell_is_refused_in_every_project_and_the_reader_names_tilde_comment_and_assignment.md`,
from REVIEW-013 F-02 (major) and F-03 (minor); AD-037-R24 as amended. SEL-110 put registration's `check_needs_shell`
refusal inside `stations.parts_registration_refusal`, which returns before it in a project with no `qc.parts_baseline`
(factory declares no `qc:` block, so the filer of 8f17ed37 never got the rule). The refusal is now its own
registration-only static check (`stations.checks_registration_refusal`), not gated by the Parts baseline.
`stations.shell_syntax` also names the three forms a shell reads and exec passes literally: an unquoted word-initial
`~` (POSIX Shell Command Language §2.6.1), an unquoted word-initial `#` (§2.3 rule 9) and a leading `NAME=` word
(§2.9.1).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from seldon.commands import cc as CC
from seldon.core import dispatch as D
from seldon.core import stations as S

TASK_FILE = (Path(__file__).resolve().parents[1] / "cc_tasks"
             / "2026-12-04_SEL-146_a_check_that_needs_a_shell_is_refused_in_every_project_and_the_reader_names_"
               "tilde_comment_and_assignment.md")

TASK = """# TST-146: a task

**Parts:** A 1.

## Part A: the work

Acceptance:
- `check: test -f one.txt`
- `check: test -f a && test -f b`
"""

BASELINE = {"qc": {"parts_baseline": "baseline.txt"}}


def _task(tmp_path: Path, text: str = TASK) -> Path:
    task = tmp_path / "cc_tasks" / "t.md"
    task.parent.mkdir(exist_ok=True)
    task.write_text(text, encoding="utf-8")
    return task


@pytest.mark.parametrize("config", [{}, {"qc": {}}, BASELINE], ids=["no_qc", "qc_without_baseline", "baseline"])
def test_registration_refuses_a_shell_check_in_every_project(tmp_path, monkeypatch, config):
    """F-02: with no `qc:` block, or a `qc:` block that names no baseline, the file is refused as it is with one."""
    task = _task(tmp_path)
    monkeypatch.setattr(S, "parts_baseline", lambda *_a, **_k: set())
    refusal = CC.registration_static_refusal(task, tmp_path, config)
    assert refusal and refusal.startswith(S.CHECK_NEEDS_SHELL + ":"), refusal
    assert "`test -f a && test -f b`" in refusal and "`&&`" in refusal
    assert "test -f one.txt`:" not in refusal


def test_the_shell_refusal_is_its_own_check_and_not_the_parts_gate(tmp_path):
    task = _task(tmp_path)
    assert S.checks_registration_refusal(task.read_text(encoding="utf-8")).startswith(S.CHECK_NEEDS_SHELL + ":")
    assert S.parts_registration_refusal(task, tmp_path, {}) is None


def test_a_baseline_file_is_still_not_refused_on_the_parts_side(tmp_path, monkeypatch):
    task = _task(tmp_path, TASK.replace("**Parts:** A 1.\n", ""))
    monkeypatch.setattr(S, "parts_baseline", lambda *_a, **_k: {"cc_tasks/t.md"})
    assert S.parts_registration_refusal(task, tmp_path, BASELINE) is None
    failures = D.static_checks(task, None, tmp_path, BASELINE, registration=True)["failures"]
    assert not [f for f in failures if f["code"] == D.PARTS_UNDECLARED], failures


@pytest.mark.parametrize("config", [{}, BASELINE], ids=["no_qc", "baseline"])
def test_the_dispatcher_never_refuses_a_registered_task_for_it(tmp_path, monkeypatch, config):
    """AD-038-R48: a registered spec cannot be corrected, so `evaluate`'s static checks (registration=False) never
    re-read a task for `check_needs_shell`."""
    task = _task(tmp_path)
    monkeypatch.setattr(S, "parts_baseline", lambda *_a, **_k: set())
    evaluated = D.static_checks(task, None, tmp_path, config)
    assert not [f for f in evaluated["failures"] if f["code"] == S.CHECK_NEEDS_SHELL], evaluated["failures"]
    assert evaluated["candidate"], evaluated


def test_a_filing_is_not_refused_for_its_checks(tmp_path):
    """A filing is a report, not a task (AD-036-R17): its check lines are run by no station."""
    task = _task(tmp_path, TASK.replace("# TST-146: a task\n", "# TST-146: a task\n\n**Kind:** filing\n"))
    assert D.kind_of_text(task.read_text(encoding="utf-8")) == D.KIND_FILING
    failures = D.static_checks(task, None, tmp_path, {}, registration=True)["failures"]
    assert not [f for f in failures if f["code"] == S.CHECK_NEEDS_SHELL], failures


NAMED = [
    ("test -f ~/x", "~/x", "tilde"),
    ("ls ~", "~", "tilde"),
    ("pytest tests/ # slow", "# slow", "comment"),
    ("pytest tests/ #", "#", "comment"),
    ("FOO=1 pytest", "FOO=1", "assignment"),
    ("_X= pytest", "_X=", "assignment"),
    ("PYTHONPATH=. python -m pytest", "PYTHONPATH=.", "assignment"),
]


@pytest.mark.parametrize("command,word,kind", NAMED)
def test_the_reader_names_tilde_comment_and_leading_assignment(command, word, kind):
    found = S.shell_syntax(command)
    assert {"word": word, "kind": kind} in found, found


NOT_NAMED = [
    'test -f "~"',
    "test -f '~/x'",
    r"test -f \~/x",
    "ls a~b",
    "grep -q '#' f",
    'grep -q "#x" f',
    r"grep -q \# f",
    "grep -q a#b f",
    "echo x=1",
    "grep -c x=1 f",
    "env PYTHONPATH=. python -m pytest",
    "python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q",
    '"FOO"=1 pytest',
    "1X=2 pytest",
    "=1 pytest",
    'sh -c "FOO=1 pytest # slow ~/x"',
]


@pytest.mark.parametrize("command", NOT_NAMED)
def test_the_reader_never_names_a_quoted_or_later_form(command):
    assert S.shell_syntax(command) == [], command


def test_a_comment_holds_the_rest_of_the_line():
    """§2.3 rule 9: the `#` and every character after it up to the newline are one comment, read as one word."""
    assert S.shell_syntax("pytest tests/ # it's slow && so") == [{"word": "# it's slow && so", "kind": "comment"}]


def test_an_assignment_after_an_operator_begins_its_command():
    found = S.shell_syntax("a && FOO=1 b")
    assert {"word": "FOO=1", "kind": "assignment"} in found and {"word": "&&", "kind": "operator"} in found


def test_every_check_in_this_task_file_is_accepted():
    checks = S.file_checks(TASK_FILE.read_text(encoding="utf-8"))
    assert checks and all(S.shell_syntax(c) == [] for c in checks), checks
