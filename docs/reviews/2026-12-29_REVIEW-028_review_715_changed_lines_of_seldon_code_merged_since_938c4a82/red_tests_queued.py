"""REVIEW-028: the tests that show the queued findings F-02 and F-05, red on a94027c4. SEL-374 moves them into its own file.

Run from the repository root (they sit outside `tests/`, so its fixtures are named):
`python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest -p tests.conftest -p no:cacheprovider <this file>`
"""
from __future__ import annotations

from pathlib import Path

import pytest

from seldon.core import decisions as dr
from tests.test_loop001_register_seq import _accept, _cfg, repo  # noqa: F401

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
