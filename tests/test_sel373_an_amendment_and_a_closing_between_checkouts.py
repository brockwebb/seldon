"""SEL-374 (AD-033-R18, REVIEW-028 F-02 and F-05): an amendment and a closing of one record do not pass each other.

Two tasks that write the register run side by side (AD-034-R80). One could amend a record while the other closed it, and
the merged register held an amendment of a closed record, which one checkout refuses. The look over every checkout also
ended in a FileNotFoundError when the dispatcher removed a worktree, or numbered a pending record, while it was read.
"""
from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from seldon.core import decisions as dr
from tests.test_loop001_register_seq import _accept, _cfg, _commit_on, _git, _merge, _record, repo  # noqa: F401

ON = {"date": "2026-10-20", "decided_by": "desktop"}


def _u(root: Path) -> dr.Universe:
    return dr.universe(root, _cfg(root))


# ----------------------------------------------------------------------- F-02, F-05: the register over checkouts

def _deprecate(root: Path) -> None:
    dr.transition(dr.universe(root, _cfg(root)), "deprecate", "proj:R-1", date="2026-10-20", decided_by="desktop",
                  reason="gone")


def _amend(root: Path) -> None:
    dr.amend(dr.universe(root, _cfg(root)), "proj:R-1", date="2026-10-20", decided_by="desktop", reason="more",
             amendment={"clause": "all", "text": "A new duty."})


@pytest.mark.parametrize("first, second", [(_deprecate, _amend), (_amend, _deprecate)],
                         ids=["closed_then_amended", "amended_then_closed"])
def test_f02_one_branch_does_not_amend_the_record_another_closes(repo, first, second):  # noqa: F811
    first(repo.parent / "wt-a")
    with pytest.raises(dr.RegisterError, match=r"proj:R-1"):
        second(repo.parent / "wt-b")


def test_f05_a_worktree_removed_while_the_ids_are_read_does_not_end_the_reading(repo, monkeypatch):  # noqa: F811
    wa, wb = repo.parent / "wt-a", repo.parent / "wt-b"
    note = wa / "docs/design/2026-10-20_DN-002_new.md"
    note.write_text("# DN-002\n\n## R-7 Not yet recorded\n\nText.\n", encoding="utf-8")
    real = Path.read_text

    def read(self, *a, **k):
        if self == note.resolve() or self == note:
            note.unlink(missing_ok=True)            # the dispatcher removed the tree after the listing
        return real(self, *a, **k)
    monkeypatch.setattr(Path, "read_text", read)
    try:
        got = dr.next_id(dr.universe(wb, _cfg(wb)), "R-")
    except FileNotFoundError as exc:
        got = repr(exc)
    assert got == "R-4"


def _amending_record(root: Path) -> None:
    dr.create(_u(root), "accept", {**_record("R-2", 7, "It changes the first."),
                                   "amends": [{"target": "proj:R-1", "clause": "all"}]}, **ON)


@pytest.mark.parametrize("first, second", [(_deprecate, _amending_record), (_amending_record, _deprecate)],
                         ids=["closed_then_named", "named_then_closed"])
def test_a_new_record_that_amends_a_record_is_an_amendment_too(repo, first, second):  # noqa: F811
    first(repo.parent / "wt-a")
    with pytest.raises(dr.RegisterError, match=r"proj:R-1.*wt-a.*AD-033-R18"):
        second(repo.parent / "wt-b")
    assert dr.Register("proj", repo.parent / "wt-b").pending_files() == [], "a refusal writes nothing"


def test_a_superseding_record_closes_its_target(repo):  # noqa: F811
    _amend(repo.parent / "wt-a")
    with pytest.raises(dr.RegisterError, match=r"proj:R-1.*wt-a"):
        dr.create(_u(repo.parent / "wt-b"), "supersede",
                  {**_record("R-2", 7, "It replaces the first."), "supersedes": ["proj:R-1"]}, **ON)
    assert dr.Register("proj", repo.parent / "wt-b").pending_files() == []


@pytest.mark.parametrize("change", [_amend, _amending_record])
def test_an_amendment_main_has_numbered_does_not_hold_a_closing(repo, change):  # noqa: F811
    """The order is settled then, and a branch cut earlier cannot bring main in. `a`'s worktree still stands."""
    wa, wb = repo.parent / "wt-a", repo.parent / "wt-b"
    change(wa)
    left = {p.name: p.read_bytes() for p in dr.Register("proj", wa).pending_files()}
    _commit_on(wa, "a")
    _merge(repo, "a")
    assert {p.name: p.read_bytes() for p in dr.Register("proj", wa).pending_files()} == left, "still listed there"
    _deprecate(wb)
    _commit_on(wb, "b")
    _merge(repo, "b")
    reg = dr.Register("proj", repo)
    assert reg.verify() == [] and dr.fold(reg.events())["proj:R-1"].status == "deprecated"
    assert reg.events()[-1]["event"] == "deprecate"


@pytest.mark.parametrize("amend_first", [True, False])
def test_an_amendment_and_an_acceptance_do_not_refuse_each_other(repo, amend_first):  # noqa: F811
    dr.create(_u(repo), "propose", {**_record("R-2", 7, "Proposed."), "waits_on": "a measurement"}, **ON)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "proposed")
    for b in "ab":
        _git(repo.parent / f"wt-{b}", "rebase", "-q", "main")
    todo = [lambda w: dr.amend(_u(w), "proj:R-2", reason="more", amendment={"clause": "all", "text": "A duty."}, **ON),
            lambda w: dr.transition(_u(w), "accept", "proj:R-2", reason="yes", **ON)]
    for b, act in zip("ab", todo if amend_first else todo[::-1]):
        act(repo.parent / f"wt-{b}")


def test_an_amendment_and_a_closing_at_the_same_moment_give_one(repo):  # noqa: F811
    gate = threading.Barrier(2)

    def write(name, act):
        u = _u(repo.parent / f"wt-{name}")
        u.records("proj")
        gate.wait()
        try:
            act(u)
            return "written"
        except dr.RegisterError as exc:
            return str(exc)
    with ThreadPoolExecutor(2) as pool:
        out = list(pool.map(write, "ab", (
            lambda u: dr.amend(u, "proj:R-1", reason="more", amendment={"clause": "all", "text": "A duty."}, **ON),
            lambda u: dr.transition(u, "deprecate", "proj:R-1", reason="gone", **ON))))
    assert sorted(o == "written" for o in out) == [False, True], out


# ------------------------------------------------------------------------------------- F-05: a file gone at its reading

def _before_read(monkeypatch, path: Path, act) -> None:
    """`act()` runs once, just before `path` is read: after the listing that named it."""
    real, done = Path.read_text, []

    def read(self, *a, **k):
        if self.name == path.name and self.resolve().parent == path.resolve().parent and not done:
            done.append(1)
            act()
        return real(self, *a, **k)
    monkeypatch.setattr(Path, "read_text", read)


def test_a_checkout_that_is_gone_holds_nothing(repo, monkeypatch):  # noqa: F811
    wa = repo.parent / "wt-a"
    _accept(wa, "R-2", 7, "Never merged.")
    [p] = dr.Register("proj", wa).pending_files()
    _before_read(monkeypatch, p, lambda: _git(repo, "worktree", "remove", "--force", str(wa)))
    assert _accept(repo.parent / "wt-b", "R-2", 7, "Another ruling.")


def test_a_pending_record_numbered_as_it_is_read_still_holds_its_id(repo, monkeypatch):  # noqa: F811
    wa = repo.parent / "wt-a"
    _accept(wa, "R-2", 7, "One ruling.")
    _commit_on(wa, "a")
    _git(repo, "merge", "--ff-only", "-q", "a")
    _git(repo, "worktree", "remove", "--force", str(wa))
    [p] = dr.Register("proj", repo).pending_files()
    _before_read(monkeypatch, p, lambda: dr.number_register(repo, _cfg(repo)))
    with pytest.raises(dr.RegisterError, match=r"already taken in .*proj \(00002_proj-r-2_accept.yaml\)"):
        _accept(repo.parent / "wt-b", "R-2", 7, "Another ruling.")


def test_a_branch_merged_and_removed_during_the_look_still_holds_its_id(repo, monkeypatch):  # noqa: F811
    """Its record is on main by then, so main is looked at after the branches."""
    wa = repo.parent / "wt-a"
    _accept(wa, "R-2", 7, "One ruling.")
    _commit_on(wa, "a")
    [p] = dr.Register("proj", wa).pending_files()

    def land():
        _merge(repo, "a")
        _git(repo, "worktree", "remove", "--force", str(wa))
    _before_read(monkeypatch, p, land)
    with pytest.raises(dr.RegisterError, match="already taken"):
        _accept(repo.parent / "wt-b", "R-2", 7, "Another ruling.")


def test_a_file_that_is_listed_and_cannot_be_read_frees_no_id(repo):  # noqa: F811
    wa, wb = repo.parent / "wt-a", repo.parent / "wt-b"
    _accept(wa, "R-2", 7, "One ruling.")
    [p] = dr.Register("proj", wa).pending_files()
    text = p.read_text(encoding="utf-8")
    p.write_text("<<<<<<< ours\n\t: [", encoding="utf-8")
    with pytest.raises(dr.RegisterError, match="cannot be read"):
        _accept(wb, "R-2", 7, "Another ruling.")
    p.write_text(text, encoding="utf-8")
    p.rename(p.with_suffix(".kept"))
    p.symlink_to("nowhere.yaml")                    # listed every time, never there
    with pytest.raises(dr.RegisterError, match="cannot be read"):
        _accept(wb, "R-2", 7, "Another ruling.")
    assert dr.next_id(_u(wb), "R-") == "R-4"
