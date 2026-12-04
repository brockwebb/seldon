"""SEL-072 Part A: what counts as merge evidence (REVIEW-003 F-01, F-02).

`cc_tasks/2026-11-29_SEL-072_merge_evidence_is_judged_on_the_argv_the_runner_executes_and_the_stations_smaller_review_003_findings.md`;
ruling AD-034 ADDENDUM 18 (R26 amended).

* F-01: `evidential_check` modelled a shell, but `stations.check_argv` runs a check as argv with no shell, so
  `true && pytest tests/` ran `/usr/bin/true` and counted, and the declared patterns (`re.search` over the raw text)
  counted `grep -q pytest <RESULT>` and `seldon gate plan`. A check is now classified by the argv the runner executes
  (its program and subcommand, after `env`, `python -m` and `dotenv run`), and every classified command here is run
  through `stations.run_check` on a tree whose test fails: a check classified evidence never passes there.
* F-02: `_gate_reading` counted a check without reading its outcome; an `unrunnable` check never blocks the Stop gate,
  so it is no evidence. Only checks whose outcome is `pass` count.

Prior art: mutation testing (DeMillo, Lipton and Sayward 1978): a check that passes on a planted-red tree detects no
fault and is not evidence; POSIX `exec` semantics: with no shell, `&&` is an argument, not an operator.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core import stations as Q
from seldon.core.events import append_event, make_event

OWN = "cc_tasks/2026-11-29_x.md"
RESULT = "cc_tasks/2026-11-29_x_RESULT.md"
PY = sys.executable
#: seldon's own `dispatch.evidence_commands` (seldon.yaml), read from the file so this test follows the declaration.
#: SEL-076 (AD-034 ADDENDUM 21): the regular expressions became command templates; the name is kept for the diff.
SELDON_PATTERNS = D.load_evidence_commands(
    __import__("yaml").safe_load((Path(__file__).resolve().parent.parent / "seldon.yaml").read_text())
    ["dispatch"]["evidence_commands"])


@pytest.fixture
def red_tree(tmp_path) -> Path:
    """A tree whose only test fails, with the task's own RESULT present (and naming pytest) and an empty `.env`."""
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_red.py").write_text("def test_red():\n    assert False\n", encoding="utf-8")
    (tmp_path / "cc_tasks").mkdir()
    (tmp_path / RESULT).write_text("# RESULT\n\nRan pytest. Recall used: none\n", encoding="utf-8")
    (tmp_path / ".env").write_text("", encoding="utf-8")
    return tmp_path


#: Every command a project might write as a Stop gate check, each run on the red tree below. A command classified
#: evidence must not pass there (it could have failed, and did).
RUN_ON_RED = [
    "pytest tests/ -q -p no:cacheprovider",
    f"{PY} -m pytest tests/ -q -p no:cacheprovider",
    "true && pytest tests/",                        # F-01 as reported: runs `true` with three arguments
    "echo ok && seldon verify",                     # runs `echo`
    "grep -q pytest " + RESULT,                     # reads only the session's own RESULT
    "pytest tests/ -p no:cacheprovider || true",    # argv: `||` and `true` are file arguments pytest cannot find
    f"sh -c '{PY} -m pytest tests/ -p no:cacheprovider || true'",
    f"sh -c 'true && {PY} -m pytest tests/ -p no:cacheprovider'",
    f"sh -c '{PY} -m pytest tests/ -p no:cacheprovider | cat'",
    f"env PYTHONPATH=. {PY} -m pytest tests/ -q -p no:cacheprovider",
    f"{PY} -m dotenv -f .env run -- env PYTHONPATH=. {PY} -m pytest tests/ -q -p no:cacheprovider",
    "test -f " + RESULT,
    "cat " + RESULT,
    "ls " + RESULT,
    "test -f " + RESULT + " && true",               # argv: `test` with too many arguments, which always fails
]


@pytest.mark.parametrize("patterns", [None, SELDON_PATTERNS], ids=["undeclared", "seldon_declared"])
@pytest.mark.parametrize("command", RUN_ON_RED)
def test_part_a_a_check_classified_evidence_does_not_pass_on_a_red_tree(red_tree, command, patterns):
    """REVIEW-003 F-01 (L4-1): the classifier is checked against the runner, not against its own shell model."""
    r = Q.run_check(command, red_tree, 120)
    if W.evidential_check(command, patterns):
        assert r["outcome"] != "pass", (command, r.get("tail"))


@pytest.mark.parametrize("command", [
    "true && pytest tests/", "echo ok && seldon verify", "grep -q pytest " + RESULT,
    f"sh -c '{PY} -m pytest tests/ || true'", f"sh -c '{PY} -m pytest tests/ | cat'",
])
@pytest.mark.parametrize("patterns", [None, SELDON_PATTERNS], ids=["undeclared", "seldon_declared"])
def test_part_a_the_reported_vacuous_checks_pass_on_a_red_tree_and_are_no_evidence(red_tree, command, patterns):
    """The negative half: each of these passes on the red tree (so it proves nothing), and none counts."""
    assert Q.run_check(command, red_tree, 120)["outcome"] == "pass", command
    assert not W.evidential_check(command, patterns), command


@pytest.mark.parametrize("command,evidential", [
    ("seldon gate plan", False),                    # F-01: prints a plan and exits 0 whatever the tree holds
    ("seldon gate main", False),                    # gates main, not this branch
    ("seldon gate run --full", True),
    # SEL-076 (AD-034 ADDENDUM 21): `seldon verify` checks the graph, not the branch's code; no longer evidence.
    ("seldon verify", False),
    ("env PYTHONPATH=. seldon verify", False),
    ("python -m pytest tests/ -q", True),
    ("pytest tests/", True),
    ("grep -q pytest " + RESULT, False),            # F-01: matched `\bpytest\b` anywhere in the text
    ("grep -q 'seldon verify' docs/x.md", False),
    ("echo seldon verify", False),
    ("true && pytest tests/", False),
    ('python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q '
     '-p no:cacheprovider -k "sel072 and part_a"', False),    # SEL-107 F-03: the dotenv file is unread (no tree)
    ("env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider", True),
    ("bash -o pipefail -c 'pytest tests/ && seldon verify'", False),   # SEL-076: every command in the chain
    ("bash -o pipefail -c 'pytest tests/ && seldon gate run'", True),
    ("sh -c 'grep -q pytest x; pytest tests/'", False),   # only an `&&` chain is classified (conservative)
])
def test_part_a_declared_patterns_match_the_executed_program_and_subcommand(command, evidential):
    assert W.evidential_check(command, SELDON_PATTERNS) is evidential, command


def test_part_a_the_executed_command_is_what_check_argv_runs(tmp_path):
    """The classifier's view (`executed_command`) is derived from `stations.check_argv`, the runner's own argv."""
    assert W.executed_command("true && pytest tests/") == ["true", "&&", "pytest", "tests/"]
    assert W.executed_command("pytest -q")[:1] == ["pytest"]
    # SEL-128 (REVIEW-011 F-04): `-u` and assignments read through only for allowed names
    # (`dispatch.evidence_env_names`); `B` and `A` are not, so the reading is `env` itself.
    assert W.executed_command(f"env -u NEO4J_USER NEO4J_URI=1 {PY} -m seldon verify") == ["seldon", "verify"]
    assert W.executed_command(f"env -u B A=1 {PY} -m seldon verify")[0] == "env"
    # SEL-107 (REVIEW-009 F-03): the dotenv file is read in the check's tree first.
    (tmp_path / ".env").write_text("NEO4J_URI=1\n", encoding="utf-8")
    assert W.executed_command(f"{PY} -m dotenv -f .env run --no-override -- seldon gate run", cwd=tmp_path) == \
        ["seldon", "gate", "run"]
    assert W.executed_command(f"{PY} -m dotenv -f .env run -- seldon gate run")[0] == "dotenv"
    assert W.executed_command("echo 'unterminated") is None


# ================================================================== F-02: only a passing check counts

def _gate_store(p: Path, checks: list) -> None:
    (p / "seldon_events.jsonl").write_text("", encoding="utf-8")
    append_event(p, make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted",
                               {"task_id": "t", "child_session_id": "c", "source_file": OWN}))
    append_event(p, make_event(Q.EVENT_STOP_GATE, "dispatcher", "accepted",
                               {"task_id": "t", "child_session_id": "c", "verdict": "pass", "failed": [],
                                "parts": [{"part": "A", "checks": checks}]}))


def test_part_a_an_unrunnable_check_is_not_counted_as_evidence(tmp_path):
    """REVIEW-003 F-02 as reported: a gate whose only check never ran read pass with one evidential check."""
    _gate_store(tmp_path, [{"command": "python -m pytest tests/test_missing.py", "outcome": "unrunnable",
                            "reason": Q.REASON_MISSING_FILE}])
    reading = S._gate_reading(tmp_path, "t", "c", SELDON_PATTERNS)
    assert reading["passed"] and reading["checks_run"] == 1 and reading["checks_evidential"] == 0
    assert W.gate_evidence({"stop_gate": reading}, None, None) is None


def test_part_a_a_passing_evidential_check_still_counts(tmp_path):
    _gate_store(tmp_path, [{"command": "python -m pytest tests/", "outcome": "pass"},
                           {"command": "python -m pytest tests/x.py", "outcome": "unrunnable"},
                           {"command": "grep -q x y.py", "outcome": "pass"}])
    reading = S._gate_reading(tmp_path, "t", "c", SELDON_PATTERNS)
    assert reading["checks_evidential"] == 1
    assert W.gate_evidence({"stop_gate": reading}, None, None)["source"] == "stop_gate"
