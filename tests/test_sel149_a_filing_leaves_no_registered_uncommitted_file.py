"""SEL-149: a filing whose commit did not happen leaves no registered, uncommitted task file.

`cc_tasks/2026-12-05_SEL-149_a_filing_whose_commit_did_not_happen_leaves_no_registered_uncommitted_file_and_the_cause_of_factorys_dirty_tree_of_2026_12_05_is_confirmed_first.md`;
the cause is in `docs/evidence/sel149/cause.md`.

factory, 2026-12-05T04:07Z: the tick's `seldon cc file` wrote REVIEW-016, its registration's `git add` took the file,
its path-scoped `git commit` met an `index.lock` the dispatcher held for its own record commit (`e7672ba0`), and the
`git rm --cached` that was to leave the file untracked met it too. The task was registered with `source_commit: null`
and its file left staged (`A`), which the reconciler reads as "a registered task file edited after registration", so
c7 refused all eight of factory's tasks for two passes.

The planted collision is a real one: the test writes `<git dir>/index.lock` the moment the task file's `git add`
returns, as a second git writer would, and removes it after a set time, so git itself refuses the commit.
"""
from __future__ import annotations

import subprocess
import threading
from pathlib import Path

import pytest
import yaml

import seldon.commands.cc as CC
from seldon.core import dispatch as D
from seldon.core import filing as F
from tests.dispatch_scaffold import NEO4J_DB, git, make_project

neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

TASK = """# CC Task — {stem}

**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Spend:** zero model calls.
**Network:** none.
**Dispatch:** hand (the operator, from the primary checkout)
**Parts:** A 1.00.

## 1. Do the thing.
"""


class _Planted:
    """A second git writer: holds `<git dir>/index.lock` from the moment the task file's `git add` returns.

    It lets go in one of two ways. `hold_s`: a timer removes the lock that long after the add, for a lock that must
    be freed while the commit still waits (the commit's wait is 30 s there, so the timer has seconds of margin).
    `until_failed="rm"`: the lock is removed the moment the first `git rm` (the unstage) has returned refused by it,
    for a lock that must outlast the commit's whole wait and then free the waiting unstage. That one is an event, not
    a time (SEL-154): with `hold_s=0.8` against two 0.4 s waits, the unstage's last try and the timer's removal fell
    at the same moment, and under a loaded suite the timer lost once (SEL-145's gate, 2026-12-05,
    `docs/evidence/sel149_bounded_lock_race/`).
    """

    def __init__(self, monkeypatch, module, attr: str, repo: Path, rel: str, hold_s: float | None = None,
                 until_failed: str | None = None):
        assert (hold_s is None) != (until_failed is None), "one release: a time or an event"
        self.lock = Path(subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=repo, capture_output=True,
                                        text=True, check=True).stdout.strip()) / "index.lock"
        self.calls: list = []
        self.timer = None
        self.planted = False
        self.released_on: tuple | None = None
        real = getattr(module, attr)

        def wrapper(d, *args):
            r = real(d, *args)
            self.calls.append((args[0] if args else "", r.returncode))
            if not self.planted and args[:1] == ("add",) and rel in args and r.returncode == 0:
                self.planted = True
                self.lock.write_text("", encoding="utf-8")
                if hold_s is not None:
                    self.timer = threading.Timer(hold_s, lambda: self.lock.unlink(missing_ok=True))
                    self.timer.daemon = True
                    self.timer.start()
            elif (until_failed and self.planted and self.released_on is None and args[:1] == (until_failed,)
                  and F.index_lock_held(r)):
                # The call met the lock and was refused; the caller's wait for it starts now. Free the index.
                self.released_on = (args[0], len(self.calls))
                self.lock.unlink(missing_ok=True)
            return r
        monkeypatch.setattr(module, attr, wrapper)

    def done(self) -> None:
        if self.timer is not None:
            self.timer.join(timeout=30)
        self.lock.unlink(missing_ok=True)

    def count(self, verb: str) -> int:
        return sum(1 for v, _rc in self.calls if v == verb)


@pytest.fixture
def repo(tmp_path):
    p = tmp_path / "repo"
    p.mkdir()
    git(p, "init", "-q", "-b", "main")
    git(p, "config", "user.email", "t@example.com")
    git(p, "config", "user.name", "t")
    (p / "README.md").write_text("x\n", encoding="utf-8")
    git(p, "add", "README.md")
    git(p, "commit", "-q", "-m", "init")
    (p / "cc_tasks").mkdir()
    return p


def _status(p: Path) -> str:
    return git(p, "status", "--porcelain", "--untracked-files=all").stdout


# ══════════════════════════════════════════════════════════════════════════════
# The registration's commit (no Neo4j)
# ══════════════════════════════════════════════════════════════════════════════

def test_reproduction_a_registration_commit_that_meets_a_held_index_waits_and_commits(repo, monkeypatch):
    """The incident, planted: the lock is held for 0.6 s after the add (the dispatcher's record commit took about
    two seconds in factory's store). Before SEL-149 the commit failed at once, the unstage failed too, and the file
    was left staged (`A`) with no commit."""
    rel = "cc_tasks/2026-12-05_REVIEW-016_planted.md"
    (repo / rel).write_text(TASK.format(stem="planted"), encoding="utf-8")
    planted = _Planted(monkeypatch, CC, "_git", repo, rel, hold_s=0.6)
    try:
        sha, failure = CC._commit_registered_file(repo, rel, "455fcc46-0000-0000-0000-000000000000", "planted")
    finally:
        planted.done()
    assert failure is None, f"the commit gave up on a lock held 0.6 s: {failure}; tree: {_status(repo)!r}"
    assert sha and git(repo, "cat-file", "-e", f"{sha}:{rel}", check=False).returncode == 0
    assert _status(repo) == ""
    assert planted.count("commit") >= 2, "the first commit met the lock and a later one landed"


def test_a_commit_that_meets_the_lock_past_its_bound_leaves_the_file_untracked_never_staged(repo, monkeypatch):
    """Past `filings.index_lock_wait_s` the commit gives up, and the unstage waits for the index too, so the file is
    left untracked (which the reconciler admits as a registered file to commit), never staged.

    The lock is held through every commit try and freed only once the unstage has met it (SEL-154), so the commit
    surely gives up and the unstage surely waits and then finds the index free, however loaded the suite is."""
    rel = "cc_tasks/2026-12-05_bounded.md"
    (repo / rel).write_text(TASK.format(stem="bounded"), encoding="utf-8")
    planted = _Planted(monkeypatch, CC, "_git", repo, rel, until_failed="rm")
    try:
        sha, failure = CC._commit_registered_file(repo, rel, "a" * 36, "bounded", wait_s=0.4)
    finally:
        planted.done()
    assert sha is None
    assert "index.lock" in failure and "0.4" in failure, failure
    assert planted.count("commit") >= 2, "the commit waited for the index before giving up"
    assert planted.released_on and planted.released_on[0] == "rm", "the unstage met the lock"
    assert planted.count("rm") >= 2, "the unstage waited for the index and tried again"
    assert _status(repo) == f"?? {rel}\n", "untracked, not `A`"


def test_a_failure_that_is_not_the_index_lock_is_not_retried(repo, monkeypatch):
    """A hook's refusal is the same on every try: one commit, then the file is untracked again."""
    rel = "cc_tasks/2026-12-05_hooked.md"
    (repo / rel).write_text(TASK.format(stem="hooked"), encoding="utf-8")
    real = CC._git
    calls = []

    def refusing(d, *args):
        calls.append(args[0])
        if args[:1] == ("commit",):
            return subprocess.CompletedProcess(["git", *args], 1, "", "pre-commit hook refused the commit")
        return real(d, *args)
    monkeypatch.setattr(CC, "_git", refusing)
    sha, failure = CC._commit_registered_file(repo, rel, "b" * 36, "hooked", wait_s=5)
    assert sha is None and "hook refused" in failure
    assert calls.count("commit") == 1
    assert _status(repo) == f"?? {rel}\n"


def test_the_wait_is_configured_and_a_malformed_one_refuses():
    assert F.settings({})["index_lock_wait_s"] == F.INDEX_LOCK_WAIT_S_DEFAULT
    assert F.settings({"filings": {"index_lock_wait_s": 5}})["index_lock_wait_s"] == 5
    for bad in (-1, "soon", True):
        with pytest.raises(F.FilingError, match="index_lock_wait_s"):
            F.settings({"filings": {"index_lock_wait_s": bad}})


def test_git_index_waiting_retries_only_the_lock_and_stops_at_its_bound():
    lock_msg = "fatal: Unable to create '/r/.git/index.lock': File exists."
    clock = {"t": 0.0}
    slept = []

    def sleep(s):
        slept.append(s)
        clock["t"] += s

    def always_locked(_d, *args):
        return subprocess.CompletedProcess(["git", *args], 128, "", lock_msg)
    r = F.git_index_waiting(Path("/r"), "commit", wait_s=2.0, git=always_locked, sleep=sleep,
                            clock=lambda: clock["t"])
    assert r.returncode == 128 and r.waited_s == pytest.approx(2.0) and r.tries == len(slept) + 1
    assert sum(slept) == pytest.approx(2.0), "never sleeps past the bound"
    assert slept[0] == F.INDEX_LOCK_FIRST_DELAY_S and max(slept) <= F.INDEX_LOCK_MAX_DELAY_S

    seq = iter([lock_msg, lock_msg, None])

    def frees_on_third(_d, *args):
        msg = next(seq)
        return subprocess.CompletedProcess(["git", *args], 128 if msg else 0, "", msg or "")
    clock["t"], slept[:] = 0.0, []
    r = F.git_index_waiting(Path("/r"), "commit", wait_s=30, git=frees_on_third, sleep=sleep,
                            clock=lambda: clock["t"])
    assert r.returncode == 0 and r.tries == 3


# ══════════════════════════════════════════════════════════════════════════════
# `seldon cc file`: committed, or nothing registered and nothing on disk (Neo4j)
# ══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def proj(tmp_path, monkeypatch, neo4j_available, clean_test_db):
    for var in D.API_KEY_VARS:
        monkeypatch.setenv(var, "x")
        monkeypatch.delenv(var)
    return make_project(tmp_path)


def _set_filings(p: Path, **kw) -> None:
    cfg = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    cfg["filings"] = {**(cfg.get("filings") or {}), **kw}
    (p / "seldon.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    git(p, "commit", "-q", "-am", f"filings {kw}")


def _registered(driver, rel: str) -> list:
    with driver.session(database=NEO4J_DB) as s:
        return [r["id"] for r in s.run("MATCH (t:ResearchTask {source_file: $sf}) RETURN t.artifact_id AS id", sf=rel)]


@neo4j_tests
def test_reproduction_a_filing_whose_commit_meets_a_held_index_is_committed_and_registered(proj, neo4j_driver,
                                                                                             monkeypatch):
    p = proj
    name = "2026-12-05_REVIEW-016_planted.md"
    rel = f"cc_tasks/{name}"
    planted = _Planted(monkeypatch, CC, "_git", p, rel, hold_s=1.0)
    try:
        out = F.file_task(p, TASK.format(stem="planted"), name=name)
    finally:
        planted.done()
    assert out["source_commit"], f"registered with source_commit null; tree: {_status(p)!r}"
    assert git(p, "cat-file", "-e", f"{out['source_commit']}:{rel}", check=False).returncode == 0
    assert _status(p) == "", "no registered, uncommitted task file is left"
    assert _registered(neo4j_driver, rel) == [out["artifact_id"]]


@neo4j_tests
def test_a_filing_whose_commit_cannot_happen_leaves_nothing_registered_and_nothing_on_disk(proj, neo4j_driver,
                                                                                            monkeypatch):
    """The lock outlasts `filings.index_lock_wait_s` (0.5 s here) and is released while the unstage still waits.

    Released on the unstage's first refused try, not after a set time (SEL-154: a timer against the two waits is the
    race that turned the bounded test above red under load)."""
    p = proj
    _set_filings(p, index_lock_wait_s=0.5)
    name = "2026-12-05_never_committed.md"
    rel = f"cc_tasks/{name}"
    planted = _Planted(monkeypatch, CC, "_git", p, rel, until_failed="rm")
    try:
        with pytest.raises(F.FilingError) as exc:
            F.file_task(p, TASK.format(stem="never"), name=name)
    finally:
        planted.done()
    msg = str(exc.value)
    assert F.COMMIT_FAILED in msg and "refused and removed" in msg and "index.lock" in msg, msg
    assert planted.released_on and planted.released_on[0] == "rm", "the commit gave up with the lock still held"
    assert not (p / rel).exists()
    assert _status(p) == ""
    assert _registered(neo4j_driver, rel) == [], "nothing registered"


@neo4j_tests
def test_an_addendum_whose_commit_meets_a_held_index_waits_and_commits(proj, monkeypatch):
    p = proj
    base = F.file_task(p, TASK.format(stem="base"), name="2026-12-05_base.md")
    name = "2026-12-05_base_ADDENDUM_01_more.md"
    rel = f"cc_tasks/{name}"
    planted = _Planted(monkeypatch, D, "git", p, rel, hold_s=0.6)
    try:
        out = F.file_task(p, "# Addendum 01\n\nMore.\n", name=name)
    finally:
        planted.done()
    assert out["addendum"] and out["base_task"] == base["artifact_id"]
    assert git(p, "cat-file", "-e", f"{out['source_commit']}:{rel}", check=False).returncode == 0
    assert _status(p) == ""
