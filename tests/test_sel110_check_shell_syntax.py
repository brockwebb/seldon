"""SEL-110: registration refuses a check that holds shell syntax, since a check runs without a shell.

`cc_tasks/2026-12-02_SEL-110_registration_refuses_a_check_that_holds_shell_syntax_it_runs_without_a_shell.md`,
answering factory filing `8f17ed37` and its two addenda; AD-037-R24 as amended (AD-037-R26). A check runs by exec
(`stations.check_argv`: `shlex.split`, then exec), so `-f "$SELDON_PRIMARY_CHECKOUT/.env"`, `test ! -e a && test ! -e
b` and `ls dir/prefix_*.json` could never pass, and registration accepted every one (six sessions lost). One reader,
`stations.shell_syntax`, now names the words that need a shell (POSIX Shell Command Language §2.3, §2.6.2, §2.10,
§2.13), at registration only: for every `check:` a Part carries and for every `premise: ... | check:`.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from seldon.commands import cc as CC
from seldon.core import dispatch as D
from seldon.core import ooda as O
from seldon.core import stations as S

TASK_FILE = (Path(__file__).resolve().parents[1] / "cc_tasks"
             / "2026-12-02_SEL-110_registration_refuses_a_check_that_holds_shell_syntax_it_runs_without_a_shell.md")

REFUSED = [
    'python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- pytest',
    "ls ${HOME}/x",
    "test ! -e a && test ! -e b",
    "a || b",
    "a ; b",
    "a | b",
    "a &",
    "a > out",
    "a >> out",
    "a < in",
    "a 2>&1",
    "ls dir/prefix_*.json",
    "ls a?.txt",
    "ls [ab].txt",
    "a&&b",
    "a>out",
    "test $(cat n) -eq 1",
    "echo `date`",
    'sh -c "a" && b',
    'echo -c "$HOME"',
]

ACCEPTED = [
    'grep -q "a|b" f',
    "grep -q 'a*b' f",
    'find . -name "*.json"',
    'sh -c "ls dir/prefix_*.json && true"',
    "grep -q '$HOME' f",
    'pytest tests/ -q -k "x and part_a"',
    "test -f docs/evidence/sel105/rulings.md",
    r"ls a\*b",
    "[ -f x ]",
    'grep -c "^end$" f',
    "seldon verify",
    # The script of `<shell> -c` reaches a shell: check_argv's shlex.split leaves `$(...)` inside double quotes
    # alone, and sh expands it, as its author meant (SEL-047's and SEL-061's working premises have this form).
    'sh -c "test $(grep -c x log.txt) -le 2"',
    'sh -c "python -m dotenv -f \\"$SELDON_PRIMARY_CHECKOUT/.env\\" run -- pytest"',
    "bash -lc 'ls out/*.json'",
]


@pytest.mark.parametrize("command", REFUSED)
def test_the_reader_names_shell_syntax_a_check_would_pass_to_argv_literally(command):
    assert S.shell_syntax(command), command


@pytest.mark.parametrize("command", ACCEPTED)
def test_the_reader_never_names_a_quoted_word_or_plain_argv(command):
    assert S.shell_syntax(command) == [], command


def test_every_check_in_this_task_file_is_accepted():
    text = TASK_FILE.read_text(encoding="utf-8")
    checks = S.file_checks(text)
    assert "pytest tests/test_sel110_check_shell_syntax.py -q" in checks
    assert all(S.shell_syntax(c) == [] for c in checks), checks


def test_the_reader_names_the_word_and_what_it_is():
    [found] = S.shell_syntax('python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- pytest')
    assert found["word"] == "$SELDON_PRIMARY_CHECKOUT/.env" and found["kind"] == "parameter expansion"
    [found] = S.shell_syntax("ls dir/prefix_*.json")
    assert found["word"] == "dir/prefix_*.json" and found["kind"] == "pattern"
    [found] = S.shell_syntax("a&&b")
    assert found["word"] == "&&" and found["kind"] == "operator"


TASK = """# TST-001: a task

**Parts:** A 1.

## Part A: the work

Acceptance:
- `check: test -f one.txt`
- `check: test ! -e a && test ! -e b`
- `check: ls out/prefix_*.json`
"""


def test_registration_refuses_a_part_check_that_needs_a_shell(tmp_path, monkeypatch):
    task = tmp_path / "cc_tasks" / "t.md"
    task.parent.mkdir()
    task.write_text(TASK, encoding="utf-8")
    monkeypatch.setattr(S, "parts_baseline", lambda *_a, **_k: set())
    # SEL-146 (REVIEW-013 F-02): the refusal is its own registration check, no longer inside the Parts gate.
    refusal = S.checks_registration_refusal(task.read_text(encoding="utf-8"))
    assert refusal and refusal.startswith(S.CHECK_NEEDS_SHELL + ":"), refusal
    assert "`test ! -e a && test ! -e b`" in refusal and "`&&`" in refusal
    assert "`ls out/prefix_*.json`" in refusal and "`out/prefix_*.json`" in refusal
    assert "test -f one.txt" not in refusal
    assert "check_argv" in refusal and "sh -c" in refusal
    task.write_text(TASK.replace("- `check: test ! -e a && test ! -e b`\n", "")
                    .replace("ls out/prefix_*.json", "sh -c 'ls out/prefix_*.json'"), encoding="utf-8")
    assert S.checks_registration_refusal(task.read_text(encoding="utf-8")) is None
    assert S.parts_registration_refusal(task, tmp_path, {"qc": {"parts_baseline": "x"}}) is None


def test_a_baseline_file_stays_exempt(tmp_path, monkeypatch):
    task = tmp_path / "cc_tasks" / "t.md"
    task.parent.mkdir()
    task.write_text(TASK, encoding="utf-8")
    monkeypatch.setattr(S, "parts_baseline", lambda *_a, **_k: {"cc_tasks/t.md"})
    assert S.parts_registration_refusal(task, tmp_path, {"qc": {"parts_baseline": "x"}}) is None


def test_registration_static_checks_refuse_and_the_dispatcher_does_not_re_read(tmp_path, monkeypatch):
    """The refusal is at registration only: a task already registered with such a check is not held by the
    dispatcher's evaluate, which calls the same `static_checks` without `registration=True` (AD-038-R48)."""
    task = tmp_path / "cc_tasks" / "t.md"
    task.parent.mkdir()
    task.write_text(TASK, encoding="utf-8")
    monkeypatch.setattr(S, "parts_baseline", lambda *_a, **_k: set())
    config = {"qc": {"parts_baseline": "x"}}
    refusal = CC.registration_static_refusal(task, tmp_path, config)
    assert refusal and refusal.startswith(S.CHECK_NEEDS_SHELL + ":"), refusal
    evaluated = D.static_checks(task, None, tmp_path, config)
    assert not [f for f in evaluated["failures"] if f["code"] == S.CHECK_NEEDS_SHELL], evaluated["failures"]


def _never(*_a, **_k):
    raise AssertionError("a premise that needs a shell is refused before it runs")


def test_registration_refuses_a_premise_that_needs_a_shell_before_running_it(tmp_path):
    task = tmp_path / "t.md"
    task.write_text("**Premises:**\n- premise: env exists | check: `test -f \"$SELDON_PRIMARY_CHECKOUT/.env\"`\n"
                    "- premise: later | check: `ls out/*.json` | at: launch\n", encoding="utf-8")
    refusal = S.premises_registration_refusal(task, tmp_path, {}, run=_never)
    assert refusal and refusal.startswith(S.CHECK_NEEDS_SHELL + ":"), refusal
    assert "$SELDON_PRIMARY_CHECKOUT/.env" in refusal and "out/*.json" in refusal
    task.write_text("**Premises:**\n- premise: quoted | check: `grep -q '$HOME' t.md`\n", encoding="utf-8")
    assert S.premises_registration_refusal(task, tmp_path, {}) is None


def test_ooda_reads_premises_with_the_same_reader():
    assert not hasattr(O, "_SHELL_SYNTAX_RE")
    assert O.CHECK_NEEDS_SHELL in O.MECHANICAL_CODES


def test_the_r18_retry_wraps_a_refused_shell_premise_in_sh_c(tmp_path):
    """AD-038-R18's sh_c rule still reaches a shell premise, now refused `check_needs_shell` before it runs."""
    (tmp_path / "cc_tasks").mkdir()
    p = tmp_path / "cc_tasks" / "t.md"
    p.write_text("# T\n\n**Premises:**\n- premise: dirs | check: `test -d cc_tasks && test -d cc_tasks`\n",
                 encoding="utf-8")
    seen, records = [], []

    def register(path):
        seen.append(path)
        return {"artifact_id": "id", "rel_path": "cc_tasks/t.md"}

    out = O.retry_registration(tmp_path, p, "check_needs_shell: 1 check(s) ...", register=register,
                               holders=lambda: [], allocate=_never,
                               review=lambda pd, text: S.review_premises(Path(pd), text, dict(S.STATIONS_DEFAULTS),
                                                                         stage="registration"),
                               record=records.append)
    assert seen == [p] and "check: `sh -c 'test -d cc_tasks && test -d cc_tasks'`" in p.read_text()
    assert out["retried"]["rules"] == [O.RULE_SH_C]
    assert records[0]["first_refusal_code"] == O.CHECK_NEEDS_SHELL
