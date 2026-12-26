"""REVIEW-021 F-01 to F-03: main's pass record outlives a held index and a dirty ledger, and a task main holds stays open.

`cc_tasks/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4.md`.

- F-01: a commit refused because another git writer held the index left the line uncommitted in the primary, because the
  `git checkout` that puts the ledger back needs the same lock. The next pass read that as a ledger that had moved, said
  the line was not committed, and dropped the kept copy. So did any uncommitted line of somebody else's.
- F-02: a kept branch's task was withdrawn with its unwanted parent though main already held its file, when an addendum
  of it was missing on main or differed there (AD-038 ADDENDUM 34 section 4: it is left alone, somebody took it up).
- F-03: the lines of a ledger that did move were in no record once the pass had refused them.
"""
from __future__ import annotations

import json

import pytest

from seldon.commands import dispatch_gate as GATE
from seldon.core import dispatch as D
from tests import test_a_kept_sessions_registered_task_reaches_main_with_its_file as KEPT
from tests import test_sel266_a_gate_record_project_runs_the_scoped_gate_at_merge as S266
from tests.dispatch_scaffold import git
from tests.test_a_kept_sessions_registered_task_reaches_main_with_its_file import _no_api_key, dc  # noqa: F401
from tests.test_mains_whole_run_does_not_hold_the_queue import kinds, ledgered, main_module  # noqa: F401


def _commits(repo) -> list:
    return [json.loads(x)["payload"]["commit"] for x in git(repo, "show", f"main:{S266.LEDGER}").stdout.splitlines()]


@pytest.fixture
def one_try(monkeypatch):
    """No wait for a held index: the wait has run out at the first refusal."""
    from seldon.core import filing as F
    real = F.settings
    monkeypatch.setattr(F, "settings", lambda *a, **k: {**real(*a, **k), "index_lock_wait_s": 0})


# ================================================================================ F-01: the kept line

def test_a_line_refused_by_a_held_index_is_committed_by_the_next_pass(ledgered, one_try, tmp_path, monkeypatch):  # noqa: F811
    repo, cfg, sha = ledgered
    monkeypatch.setenv(D.STUCK_STATE_ENV, str(tmp_path / "stuck.json"))
    M, lock, before = main_module(), repo / ".git" / "index.lock", (repo / S266.LEDGER).read_bytes()
    lock.write_text("", encoding="utf-8")
    M.take_in(repo, cfg, None)
    assert (repo / S266.LEDGER).read_bytes() == before, "the primary is put back without the index"
    assert M.pending_path(repo, cfg).is_file(), "the only copy is kept"
    lock.unlink()
    M.take_in(repo, cfg, None)
    assert _commits(repo) == ["old", sha] and not M.pending_path(repo, cfg).exists()
    assert git(repo, "status", "--porcelain").stdout == ""


def test_a_line_waits_for_somebody_elses_uncommitted_one(ledgered, tmp_path, monkeypatch):  # noqa: F811
    repo, cfg, sha = ledgered
    monkeypatch.setenv(D.STUCK_STATE_ENV, str(tmp_path / "stuck.json"))
    M, ledger = main_module(), repo / S266.LEDGER
    theirs = ledger.read_bytes() + b'{"payload": {"commit": "theirs", "passed": true}}\n'
    ledger.write_bytes(theirs)
    M.take_in(repo, cfg, None)
    assert ledger.read_bytes() == theirs, "their text is not touched"
    assert M.pending_path(repo, cfg).is_file(), "the only copy is kept"
    git(repo, "commit", "-qam", "their line")
    M.take_in(repo, cfg, None)
    assert _commits(repo) == ["old", "theirs", sha] and not M.pending_path(repo, cfg).exists()


def test_a_line_written_by_a_pass_that_died_before_its_commit_is_committed_once(ledgered):  # noqa: F811
    repo, cfg, sha = ledgered
    M, ledger = main_module(), repo / S266.LEDGER
    got = json.loads(M.pending_path(repo, cfg).read_text(encoding="utf-8"))["ledger"]
    ledger.write_bytes(ledger.read_bytes() + got["lines"].encode("utf-8"))
    M.take_in(repo, cfg, None)
    assert _commits(repo) == ["old", sha] and git(repo, "status", "--porcelain").stdout == ""


# ================================================================================ F-03: a ledger that did move

def test_the_lines_of_a_ledger_that_moved_are_on_the_record(ledgered):  # noqa: F811
    repo, cfg, sha = ledgered
    M = main_module()
    lines = json.loads(M.pending_path(repo, cfg).read_text(encoding="utf-8"))["ledger"]["lines"]
    (repo / S266.LEDGER).write_text('{"payload": {"commit": "other", "passed": true}}\n', encoding="utf-8")
    git(repo, "commit", "-qam", "rewritten")
    M.take_in(repo, cfg, None)
    (rec,) = kinds(repo, GATE.EVENT_LEDGER_RECORDED)
    assert not rec["committed"] and rec["reason"].startswith("ledger_moved")
    assert rec["lines"] == lines and sha in rec["lines"]


# ================================================================================ F-02: a task main holds

@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
@pytest.mark.parametrize("held", [None, "# main's own\n"], ids=["addendum_missing", "addendum_differs"])
def test_a_task_main_holds_is_not_withdrawn_for_its_addendum(tmp_path, neo4j_driver, dc, held):  # noqa: F811
    k = KEPT.Kept(tmp_path, neo4j_driver, dc, None, addendum=True)
    paths = [KEPT.CHILD] + ([KEPT.ADDENDUM] if held else [])
    (k.p / KEPT.CHILD).write_text(k.text)
    if held:
        (k.p / KEPT.ADDENDUM).write_text(held)
    git(k.p, "add", "--", *paths)
    git(k.p, "commit", "-q", "-m", "by hand", "--", *paths)
    k.end("withdrawn")
    assert KEPT._state(neo4j_driver, k.child)[0] == "proposed"
    assert not [r for rec in KEPT._records(k.p) for r in rec["withdrawn"]]
    assert k.clean() == ""
