"""SEL-270: two handoffs of one date are ordered by the commit that added each, not by file mtime.

Filing f6ec1393 (factory FAC-484): git keeps no modification time, so a fresh checkout stamps every file when it
writes it, and in factory's dispatched worktree of 2026-12-19 the earlier of two FCT-28 handoffs of 2026-12-17 had the
later mtime and opened the thread. The record's own time for a committed file is the commit that added it.

Each case builds a real git repository in tmp_path, commits A then B under one date, then sets A's mtime later than
B's, as a checkout can.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from seldon.commands.go import _find_latest_handoff, _handoff_sort_key, assemble_go_context
from seldon.core.handoff import handoff_commit_times, handoff_files, handoff_order

A = "2026-12-17_FCT-28_with_additions_waits_on_three_edits.md"
B = "2026-12-17_FCT-28_draft_v2_waits_on_his_review.md"
COMMIT_A = 1_797_520_157  # 2026-12-17T15:09:17Z
COMMIT_B = COMMIT_A + 108


def _git(repo: Path, *args: str, when: int | None = None) -> None:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    if when is not None:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = f"@{when} +0000"
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)


def _commit(repo: Path, name: str, body: str, when: int) -> Path:
    path = repo / "handoffs" / name
    path.write_text(body)
    _git(repo, "add", f"handoffs/{name}")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", name, when=when)
    return path


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A committed before B on one date; A's mtime then set later than B's, as a checkout can."""
    (tmp_path / "handoffs").mkdir()
    _git(tmp_path, "init", "-q")
    a = _commit(tmp_path, A, "EARLIER_BY_COMMIT", COMMIT_A)
    b = _commit(tmp_path, B, "LATER_BY_COMMIT", COMMIT_B)
    os.utime(b, (1_000.0, 1_000.0))
    os.utime(a, (2_000.0, 2_000.0))
    return tmp_path


class TestCommitOrderDecidesATie:
    def test_handoff_files_puts_the_later_commit_first(self, repo):
        assert [p.name for p in handoff_files(repo)] == [B, A]

    def test_go_picker_opens_on_the_later_commit(self, repo):
        assert _find_latest_handoff(str(repo)).name == B

    def test_the_two_readers_agree(self, repo):
        assert handoff_files(repo)[0] == _find_latest_handoff(str(repo))

    def test_the_tie_break_is_the_adding_commits_time(self, repo):
        times = handoff_commit_times(repo / "handoffs")
        assert times.problem is None
        assert times.times == {A: COMMIT_A, B: COMMIT_B}

    def test_go_brief_carries_the_later_commits_body(self, repo):
        out = assemble_go_context(project_dir=str(repo))
        assert "LATER_BY_COMMIT" in out
        assert "EARLIER_BY_COMMIT" not in out

    def test_a_later_edit_does_not_move_a_handoff(self, repo):
        """The adding commit is the time, not the last commit that touched the file."""
        (repo / "handoffs" / A).write_text("EARLIER_BY_COMMIT, edited")
        _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "edit", when=COMMIT_B + 500)
        assert handoff_files(repo)[0].name == B


class TestUncommittedHandoff:
    def test_a_handoff_being_written_ranks_above_every_committed_one_of_its_date(self, repo):
        c = repo / "handoffs" / "2026-12-17_being_written_now.md"
        c.write_text("NOT_YET_COMMITTED")
        os.utime(c, (10.0, 10.0))  # older mtime than both committed ones: the tier, not the time, decides
        assert handoff_files(repo)[0] == c
        assert _find_latest_handoff(str(repo)) == c

    def test_an_uncommitted_handoff_of_an_earlier_date_stays_below(self, repo):
        c = repo / "handoffs" / "2026-12-16_older_date_uncommitted.md"
        c.write_text("X")
        assert handoff_files(repo)[-1] == c


class TestFallbackToMtime:
    def test_outside_any_git_repository_mtime_decides_and_says_so(self, tmp_path, monkeypatch):
        outside = tmp_path / "no_repo"
        (outside / "handoffs").mkdir(parents=True)
        # GIT_CEILING_DIRECTORIES keeps git from finding a repository above tmp_path (the basetemp may sit in one).
        monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
        for name, m in ((A, 2_000.0), (B, 1_000.0)):
            p = outside / "handoffs" / name
            p.write_text(name)
            os.utime(p, (m, m))
        order = handoff_order(outside)
        assert [p.name for p in order.files] == [A, B]
        assert order.problem is not None and "mtime" in order.problem
        assert _find_latest_handoff(str(outside)).name == A
        assert "mtime" in assemble_go_context(project_dir=str(outside))

    def test_a_failing_git_falls_back_and_never_raises(self, repo, tmp_path, monkeypatch):
        bin_dir = tmp_path / "fake_bin"
        bin_dir.mkdir()
        fake = bin_dir / "git"
        fake.write_text("#!/bin/sh\necho broken >&2\nexit 1\n")
        fake.chmod(0o755)
        monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
        order = handoff_order(repo)
        assert [p.name for p in order.files] == [A, B]  # mtime: A was stamped later
        assert order.problem is not None and "broken" in order.problem
        assert _find_latest_handoff(str(repo)).name == A

    def test_a_missing_git_falls_back(self, repo, monkeypatch):
        monkeypatch.setenv("PATH", "/nonexistent")
        order = handoff_order(repo)
        assert order.files[0].name == A and order.problem is not None

    def test_no_tie_means_nothing_to_say(self, tmp_path, monkeypatch):
        monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
        (tmp_path / "handoffs").mkdir()
        (tmp_path / "handoffs" / "2026-12-17_a.md").write_text("a")
        (tmp_path / "handoffs" / "2026-12-18_b.md").write_text("b")
        assert handoff_order(tmp_path).problem is None


class TestDatesStillDecideFirst:
    def test_a_later_date_committed_earlier_still_wins(self, tmp_path):
        (tmp_path / "handoffs").mkdir()
        _git(tmp_path, "init", "-q")
        _commit(tmp_path, "2026-12-18_later_date.md", "LATER_DATE", COMMIT_A)
        _commit(tmp_path, "2026-12-17_earlier_date.md", "EARLIER_DATE", COMMIT_B)
        assert handoff_files(tmp_path)[0].name == "2026-12-18_later_date.md"
        assert _find_latest_handoff(str(tmp_path)).name == "2026-12-18_later_date.md"

    def test_sort_key_keeps_the_date_first(self, repo):
        times = handoff_commit_times(repo / "handoffs")
        assert _handoff_sort_key(repo / "handoffs" / B, times.times)[0] == "2026-12-17"


class TestOneGitCallPerDirectory:
    def test_ordering_calls_git_once(self, repo, monkeypatch):
        import seldon.core.handoff as h

        calls = []
        real = h.subprocess.run

        def counting(*args, **kwargs):
            calls.append(args[0])
            return real(*args, **kwargs)

        monkeypatch.setattr(h.subprocess, "run", counting)
        for i in range(5):
            (repo / "handoffs" / f"2026-12-17_extra_{i}.md").write_text("x")
        handoff_files(repo)
        assert len(calls) == 1
