"""SEL-150 Part A (AD-040-R5, AD-040 ADDENDUM 02 section 1): the cut-over accepts a tree whose only dirt is the store
it seals.

`cc_tasks/2026-12-05_SEL-150_the_event_store_cut_over_accepts_a_tree_whose_only_dirt_is_the_store_it_seals.md`. Under
a stop file `dispatch once` appends its observed-stop line to the tracked store and nothing commits it while the stop
stands, so the readiness check used to refuse the very cut-over the stop was set for (factory filing `96ec4349`). The
cut-over reads the tracked file's working-tree bytes under the store's lock, seals them and removes the file in its own
commit, so an uncommitted line of the store is carried, not lost: that one modification is accepted. Any other dirty
path, and an untracked store, are still refused. Uses the fixtures of `tests/test_sel103_cut_over.py`.
"""
from __future__ import annotations

import json

import pytest

from tests.dispatch_scaffold import git
from tests.test_sel103_cut_over import STORE, _common_store, _cut, _lines, _placement, _tracked_project, _unchanged


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _append_observed_stop(p) -> None:
    """One line appended to the tracked store and left uncommitted, as `dispatch once` writes under a stop."""
    from seldon.core.events import append_event, make_event
    append_event(p, make_event("note_recorded", "cc", "accepted", {"stem": "observed-stop"}))


@pytest.mark.parametrize("staged", [False, True], ids=["unstaged", "staged"])
def test_a_tree_whose_only_dirt_is_the_store_cuts_over_and_carries_the_line(tmp_path, staged):
    p = _tracked_project(tmp_path)
    _append_observed_stop(p)
    if staged:
        git(p, "add", "--", STORE)
    status = git(p, "status", "--porcelain", "--untracked-files=all").stdout.splitlines()
    assert status == [(f"M  {STORE}" if staged else f" M {STORE}")], status
    before = (p / STORE).read_bytes()

    res = _cut(p)
    assert res.exit_code == 0, res.output

    store = _common_store(p)
    assert store.read_bytes() == before
    stems = [e["payload"].get("stem") for e in _lines(store.read_text(encoding="utf-8"))]
    assert stems.count("observed-stop") == 1, stems
    from seldon.core import event_ref as ER
    assert ER.blob_bytes(p, ER.rev(p)) == before
    assert _placement(p) == "common_dir"
    assert not (p / STORE).exists()
    assert STORE not in git(p, "ls-tree", "-r", "--name-only", "HEAD").stdout.split()
    assert git(p, "status", "--porcelain", "--untracked-files=all").stdout == ""


def test_a_second_dirty_path_beside_the_store_still_refuses_naming_it(tmp_path):
    p = _tracked_project(tmp_path)
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    _append_observed_stop(p)
    (p / "stray.txt").write_text("x\n", encoding="utf-8")
    res = _cut(p)
    assert res.exit_code != 0
    assert "stray.txt" in res.output and "clean" in res.output, res.output
    _unchanged(p, head)


def test_an_untracked_store_still_refuses(tmp_path):
    p = _tracked_project(tmp_path)
    git(p, "rm", "-q", "--cached", "--", STORE)
    git(p, "commit", "-q", "-m", "test: the store leaves the index")
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    assert git(p, "status", "--porcelain", "--untracked-files=all").stdout.splitlines() == [f"?? {STORE}"]
    res = _cut(p)
    assert res.exit_code != 0
    assert STORE in res.output and "clean" in res.output, res.output
    _unchanged(p, head)


def test_the_store_modified_both_staged_and_unstaged_still_refuses(tmp_path):
    """`MM`: the index holds a third version of the store, neither HEAD's nor the file's. Only ` M` and `M ` are the
    store's own appended tail; `git rm --cached` in the cut-over refuses an `MM` path, so the readiness check does."""
    p = _tracked_project(tmp_path)
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    _append_observed_stop(p)
    git(p, "add", "--", STORE)
    _append_observed_stop(p)
    assert git(p, "status", "--porcelain").stdout.splitlines() == [f"MM {STORE}"]
    res = _cut(p)
    assert res.exit_code != 0
    assert STORE in res.output and "clean" in res.output, res.output
    _unchanged(p, head)


def test_the_reversal_does_not_take_the_exemption(tmp_path):
    """`--back` writes the ref's blob to the tracked path; it carries no working-tree bytes, so a dirty tree is still
    refused there whatever the path."""
    p = _tracked_project(tmp_path)
    assert _cut(p).exit_code == 0
    (p / STORE).write_text(json.dumps({"event_id": "x"}) + "\n", encoding="utf-8")
    res = _cut(p, "--back")
    assert res.exit_code != 0
    assert "clean" in res.output, res.output
