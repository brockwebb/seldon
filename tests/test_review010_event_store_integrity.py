"""REVIEW-010 Part B: the two data-loss findings on the `common_dir` event store (AD-040), each red on the reviewed code.

`cc_tasks/2026-12-03_REVIEW-010_review_2572_changed_lines_of_seldon_code_merged_since_e06a596e.md`, findings
F-01 and F-02 in `docs/reviews/2026-12-03_REVIEW-010_review_2572_changed_lines_of_seldon_code_merged_since_e06a596e/`.

* F-01: under `common_dir` a reader refuses a missing store (`StoreMissing`, AD-040-R3) but a writer created a new,
  history-less one. In a clone that has not fetched `refs/seldon/events` (a plain `git clone` does not), the first
  write started a second history: readers then read it as the whole log, the seal made a new root commit, and origin's
  history and this clone's could never be joined. A writer now refuses as a reader does when the repository's history
  ever tracked the store's file (so its history exists somewhere), and still creates the store in a repository that
  never had one.
* F-02: under `common_dir` the append-only proof is the seal's (`event_ref.seal` refuses a store that does not begin
  with the ref's blob); the pass printed that refusal and went on, and `seldon verify` never read it, so a rewritten
  or truncated store went unseen while every later line stayed unsealed. `check_event_log` now fails it.

Real git repositories in `tmp_path`; no Neo4j, no network.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
import yaml

from seldon.core import event_ref as ER
from seldon.core import events as EV


def git(cwd: Path, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)}: {done.stderr}")
    return done.stdout.strip()


def _repo(tmp_path: Path, tracked_history: bool) -> Path:
    """A primary on `common_dir` with a bare origin. With `tracked_history`, main's history once tracked the store's
    file (as a cut-over repository's does: the file left the tree, its history stayed)."""
    p = tmp_path / "proj"
    p.mkdir(parents=True)
    git(p, "init", "-q", "-b", "main")
    git(p, "config", "user.email", "t@t")
    git(p, "config", "user.name", "t")
    old = json.dumps(EV.make_event("note_recorded", "cc", "accepted", {"stem": "old"})) + "\n"
    if tracked_history:
        (p / EV.EVENTS_FILENAME).write_text(old, encoding="utf-8")
        git(p, "add", EV.EVENTS_FILENAME)
        git(p, "commit", "-q", "-m", "a tracked store")
        git(p, "rm", "-q", EV.EVENTS_FILENAME)
    (p / "seldon.yaml").write_text(
        yaml.safe_dump({"event_store": {"path": EV.EVENTS_FILENAME, "placement": "common_dir"}}), encoding="utf-8")
    git(p, "add", "seldon.yaml")
    git(p, "commit", "-q", "-m", "cut over")
    if tracked_history:
        # What `event_ref._forward` does: the tracked file's bytes become the common-directory store.
        EV.common_dir_store(p).write_text(old, encoding="utf-8")
    bare = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True, capture_output=True)
    git(p, "remote", "add", "origin", str(bare))
    git(p, "push", "-q", "-u", "origin", "main")
    return p


def _append(p: Path, n: int, tag: str = "e") -> list:
    evs = [EV.make_event("note_recorded", "cc", "accepted", {"stem": f"{tag}{i}"}) for i in range(n)]
    EV.append_events(p, evs)
    return evs


# ------------------------------------------------------------------ F-01

def test_an_append_in_a_clone_that_has_not_fetched_the_ref_refuses_and_starts_no_second_history(tmp_path):
    p = _repo(tmp_path, tracked_history=True)
    _append(p, 2)
    assert ER.seal(p)["sealed"]
    assert ER.push(p)["pushed"]
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(tmp_path / "origin.git"), str(clone)], check=True, capture_output=True)
    # A plain clone: no fetch refspec for refs/seldon/*, so neither the ref nor origin's copy of it is here.
    assert ER.rev(clone) is None and ER.rev(clone, ER.TRACKING_REF.format(remote="origin")) is None
    with pytest.raises(EV.StoreMissing, match="refs/seldon/events"):
        _append(clone, 1, "clone")
    assert not EV.common_dir_store(clone).exists() or EV.common_dir_store(clone).stat().st_size == 0
    assert ER.rev(clone) is None
    # Once the ref is fetched, the store is restored and the append continues origin's history.
    ER.ensure_refspec(clone)
    git(clone, "fetch", "-q", "origin")
    _append(clone, 1, "clone")
    assert [e["payload"]["stem"] for e in EV.read_events(clone)] == ["old", "e0", "e1", "clone0"]
    assert ER.seal(clone)["old"] == ER.rev(p)


def test_an_append_in_a_repository_that_never_had_a_store_still_creates_it(tmp_path):
    p = _repo(tmp_path, tracked_history=False)
    _append(p, 1)
    assert [e["payload"]["stem"] for e in EV.read_events(p)] == ["e0"]


# ------------------------------------------------------------------ F-02

def _pushed_store(tmp_path: Path) -> Path:
    p = _repo(tmp_path, tracked_history=False)
    _append(p, 2)
    ER.seal(p)
    ER.push(p)
    return p


def test_verify_fails_a_common_dir_store_rewritten_after_its_seal(tmp_path):
    from seldon.commands.verify import check_event_log
    p = _pushed_store(tmp_path)
    assert check_event_log(p).symbol != "fail"
    store = EV.store_path(p)
    lines = store.read_text(encoding="utf-8").splitlines(keepends=True)
    store.write_text(lines[1] + lines[0], encoding="utf-8")      # the same lines, reordered: not an append
    result = check_event_log(p)
    assert result.symbol == "fail"
    assert "refs/seldon/events" in result.summary or any("refs/seldon/events" in d for d in result.details or [])


def test_verify_fails_a_common_dir_store_truncated_below_its_seal(tmp_path):
    from seldon.commands.verify import check_event_log
    p = _pushed_store(tmp_path)
    store = EV.store_path(p)
    store.write_text(store.read_text(encoding="utf-8").splitlines(keepends=True)[0], encoding="utf-8")
    assert check_event_log(p).symbol == "fail"


def test_verify_passes_a_common_dir_store_appended_after_its_seal(tmp_path):
    from seldon.commands.verify import check_event_log
    p = _pushed_store(tmp_path)
    _append(p, 1, "later")
    assert check_event_log(p).symbol != "fail"
