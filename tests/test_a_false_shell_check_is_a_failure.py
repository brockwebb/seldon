"""SEL-278 (factory filing b28030e8, AD-038-R4 as amended by ADDENDUM 30): a `sh -c` check that does not pass is a
failure unless a file its script names is absent.

critical-thinking-ai CTAI-137 merged on 2026-12-23 with `sh -c "! grep -q 'waits for the network' <file>"` false: the
missing-file reading took the whole script for one file name, found no such file, and recorded `unrunnable`, which the
Stop gate lets through. No `sh -c` check had ever been recorded as failing. These tests run the real commands through
the Stop gate's own runner in a scratch tree; none needs Neo4j.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from seldon.core import stations as S
from tests.dispatch_scaffold import git

WAITS = "waits for the network"


@pytest.fixture
def tree(tmp_path) -> Path:
    (tmp_path / "docs").mkdir()
    for name in ("docs/a.csv", "a"):
        (tmp_path / name).write_text(f"one row {WAITS}\n", encoding="utf-8")
    return tmp_path


def _run(command: str, tree: Path, branch: str | None = None, **kw) -> dict:
    return S.run_station_check(command, tree, 20, branch, **kw)


@pytest.mark.parametrize("command", [
    f"sh -c \"! grep -q '{WAITS}' docs/a.csv\"",                    # row 1: CTAI-137's form
    f"sh -c \"! grep -q '{WAITS}' a\"",                             # row 2
    "grep -q 'not in the file' docs/a.csv",                         # row 3: no shell
    f"sh -c \"! cat docs/a.csv 2>&1 | grep -q '{WAITS}'\"",         # row 4: FAC-55R's form
])
def test_the_filings_four_false_checks_fail(tree, command):
    r = _run(command, tree)
    assert (r["outcome"], r["exit"]) == ("fail", 1), r
    assert "missing" not in r and "reason" not in r


@pytest.mark.parametrize("command, missing", [
    # CTAI-102's form.
    ('sh -c "grep -q cand docs/gone.md"', ["docs/gone.md"]),
    # seldon task 8315cc7a's form: the file is named inside wrappers, and one of the two is there.
    ('sh -c "env PYTHONPATH=. python -m pytest docs/a.csv tests/test_gone.py::test_x -q"', ["tests/test_gone.py"]),
    ('sh -c "PYTHONPATH=x/y grep -q cand docs/gone.md"', ["docs/gone.md"]),
    ('sh -c "cat docs/a.csv | grep -q -f docs/gone.txt"', ["docs/gone.txt"]),
    ('sh -c "grep -q cand < docs/gone.md"', ["docs/gone.md"]),
    ('sh -c "test -f docs/a.csv && grep -q cand docs/gone.md"', ["docs/gone.md"]),
])
def test_a_script_naming_an_absent_file_stays_unrunnable_and_names_the_file(tree, command, missing):
    r = _run(command, tree)
    assert r["outcome"] == "unrunnable", r
    assert r["reason"] == S.REASON_MISSING_FILE and r["missing"] == missing


@pytest.mark.parametrize("command", [
    'sh -c "test -f docs/gone.md"',
    'sh -c "[ -f docs/gone.md ]"',
    'sh -c "[ -s docs/a.csv ] && test -f docs/gone.md"',
    # The absent file is what the test read, so the grep after it never ran: the test decided the exit.
    'sh -c "test -f docs/gone.md && grep -q x docs/gone.md"',
    'sh -c "! test -f docs/a.csv"',
])
def test_a_script_that_tests_for_a_file_and_does_not_pass_is_a_failure(tree, command):
    assert _run(command, tree)["outcome"] == "fail"


@pytest.mark.parametrize("shell", ["bash -c", "/bin/sh -c", "sh -ec", "sh -e -c", "sh -c -e", "bash -o pipefail -c",
                                   "env PYTHONPATH=x/y sh -c"])
def test_every_spelling_of_a_shells_script_reads_the_same(tree, shell):
    false = _run(f"{shell} \"! grep -q '{WAITS}' docs/a.csv\"", tree)
    assert false["outcome"] == "fail", false
    absent = _run(f'{shell} "grep -q x docs/gone.md"', tree)
    assert absent["outcome"] == "unrunnable" and absent["missing"] == ["docs/gone.md"], absent


@pytest.mark.parametrize("script", [
    "test $(grep -c . docs/gone.md) -ge 3",     # command substitution
    "grep -q x docs/*_gone.md",                 # a glob
    "F=docs/gone.md; grep -q x $F docs/no.md",  # parameter expansion
    "cd docs && grep -q nothing docs/a.csv",    # the directory the names are read from has moved
    "if grep -q nothing docs/gone.md; then exit 0; else exit 1; fi",    # a compound command
    "diff docs/a.csv - << E",                   # a here-document
])
def test_a_script_that_cannot_be_split_with_confidence_is_decided_by_its_exit(script, tree):
    """No file is known to be missing. A wrong `fail` is seen at once by the session; a wrong `unrunnable` merges."""
    command = f"sh -c '{script}'"
    assert S.named_paths(command) == []
    r = _run(command, tree)
    assert r["outcome"] == "fail" and "missing" not in r, r


@pytest.mark.parametrize("command", [
    "sh -c \"grep -q 'cc/return' docs/a.csv\"",              # the pattern holds a slash
    "sh -c \"grep -q -A 3 -e 'x.md' docs/a.csv\"",
    "sh -c \"python -c 'import sys; sys.exit(3/1 > 1)' docs/a.csv\"",     # a program, not a file
    "sh -c \"grep nothing docs/a.csv > docs/out.txt\"",      # a file the script writes
    "sh -c \"false > docs/out.txt; grep nothing docs/out.txt\"",
    "sh -c \"false && true > docs/out.txt\"",
])
def test_a_pattern_a_program_and_a_written_file_are_not_missing_files(tree, command):
    r = _run(command, tree)
    assert r["outcome"] == "fail", r


def test_a_script_naming_a_file_only_the_branch_holds_is_the_wrong_tree(tree):
    """AD-038-R4's first case reaches a shell check too: `git cat-file` was asked for the script before."""
    git(tree, "init", "-q", "-b", "main")
    git(tree, "config", "user.email", "t@example.com")
    git(tree, "config", "user.name", "t")
    git(tree, "add", "--", "a")
    git(tree, "commit", "-q", "-m", "a")
    git(tree, "checkout", "-q", "-b", "feat")
    git(tree, "add", "--", "docs/a.csv")
    git(tree, "commit", "-q", "-m", "docs")
    git(tree, "checkout", "-q", "main")
    r = _run('sh -c "grep -q x docs/a.csv"', tree, branch="feat")
    assert (r["outcome"], r["reason"], r["missing"]) == ("unrunnable", S.REASON_WRONG_TREE, ["docs/a.csv"]), r


@pytest.mark.parametrize("command", [
    'sh -c "sleep 30; grep -q x docs/gone.md"',
    "tail -f docs/a.csv docs/gone.md",
])
def test_a_check_its_limit_stopped_stays_the_limits_failure(tree, command):
    """SQ-170: the stop's `fail` was rewritten to `unrunnable`, whatever stopped it."""
    limit = {"category": "t|check|x", "look_s": 0.1, "stop_s": 0.4, "gap_stop_s": 60.0, "n": 0, "basis": "test"}
    r = _run(command, tree, limit=limit)
    assert r["outcome"] == "fail" and r["timed_out"] is True and r["limit_reason"] == "limit_stop", r
    assert "missing" not in r
    hand = S.run_station_check(command, tree, 0.3, None)
    assert hand["outcome"] == "fail" and hand["timed_out"] is True, hand


def test_a_passing_check_is_untouched(tree):
    r = _run(f"sh -c \"grep -q '{WAITS}' docs/a.csv || cat docs/gone.md\"", tree)
    assert r["outcome"] == "pass" and "missing" not in r


# ------------------------------------------------------------------------------------------- the first article

def _first_article(tmp_path, monkeypatch, check: str) -> dict:
    """`inspect` over one `first_article` record whose loop's check is `check`, run in the project's tree."""
    import yaml

    from seldon.commands import dispatch_stations as ST
    from seldon.core import dispatch as D
    from seldon.core.events import append_event, make_event
    from tests.dispatch_scaffold import make_project

    p = make_project(tmp_path)
    task = "aaaaaaaa-0000-0000-0000-000000000001"
    (p / "cc_tasks" / "t1.md").write_text(
        f"# CC Task\n\n**Spend:** est. 100K tokens.\n**Parts:** A 1.0.\n**First article:** docs, `{check}`\n\n"
        "## Part A\n\nAcceptance:\n- `judgment: nothing to run`\n", encoding="utf-8")
    (p / "out1.txt").write_text(f"{WAITS}\n", encoding="utf-8")
    append_event(p, make_event("dispatch_launched", "dispatcher", "accepted",
                               {"task_id": task, "source_file": "cc_tasks/t1.md", "child_session_id": "child-1",
                                "launched_at": "2026-12-23T00:00:00Z"}))
    append_event(p, make_event(S.EVENT_FIRST_ARTICLE, "cc", "accepted",
                               {"task_id": task, "loop": "docs", "output": str(p / "out1.txt"), "cwd": str(p)}))
    cfg = D.load_dispatch_config(p, yaml.safe_load((p / "seldon.yaml").read_text()))
    return ST.inspect_in_flight(p, cfg, task, holder=True)


def test_a_false_first_article_check_under_a_shell_stops_the_line(tmp_path, monkeypatch):
    got = _first_article(tmp_path, monkeypatch, f"sh -c \"! grep -q '{WAITS}' {{output}}\"")
    assert [s["reason"] for s in got["stops"]] == ["first_article_fail"], got
    assert got["huddles"] == []


def test_a_first_article_check_naming_an_absent_file_is_a_huddle(tmp_path, monkeypatch):
    got = _first_article(tmp_path, monkeypatch, 'sh -c "grep -q -f docs/gone.txt {output}"')
    assert got["stops"] == []
    assert [h["missing"] for h in got["huddles"]] == [["docs/gone.txt"]], got
