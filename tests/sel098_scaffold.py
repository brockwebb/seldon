"""SEL-098: an accepted record anchored at AD-034-R45 in a scaffold project's own register, read by the real reader.

`dispatch.concurrency: optimistic` is refused at load without such a record (AD-034-R45), and every process that loads
the project's config reads it: the pass, and each detached supervisor that merges. A monkeypatch reaches only this
test's process, so the scaffold carries a real register with a real record, written by `seldon.core.decisions` and
committed, as a project that opts in would write its own.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from seldon.core import decisions as dr
from seldon.core import optimistic as OP
from tests.dispatch_scaffold import git

#: The baseline the scaffold's record states, as `seldon dispatch status` prints it.
BASELINE = {"days": OP.READING_DAYS, "finishes": 10, "merged": 9, "merge_blocked": 1, "conflicts": 1,
            "rebase_conflict": 1, "regate_red_overlap": 0, "share": 0.1}
NOTE = "docs/design/opt_in.md"
NOTE_TEXT = "This project opts in to optimistic dispatch (AD-034-R45)."


def statement(baseline: dict | None = None, union: bool = True) -> str:
    words = OP.reading_words(baseline or BASELINE)
    return (f"The project opts in to `dispatch.concurrency: optimistic`; its baseline as "
            f"`seldon dispatch status` prints it: {words}"
            + ("; its append-only ledgers merge by union (merge=union, AD-034-R47)." if union else "."))


def opt_in(p: Path, *, union: bool = True, local: str = "OPT-1", date: str = "2026-12-01",
           commit: bool = True) -> str:
    """Declare the project's register and write one accepted record anchored at AD-034-R45 naming it."""
    repo = p.resolve().name
    cfg = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    cfg.setdefault("decisions", {"repository": repo})
    (p / "seldon.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    (p / NOTE).parent.mkdir(parents=True, exist_ok=True)
    (p / NOTE).write_text(NOTE_TEXT + "\n", encoding="utf-8")
    rid = f"{repo}:{local}"
    rec = {"id": rid, "kind": "decision", "statement": statement(union=union),
           "source": {"path": NOTE, "lines": [1, 1], "text": NOTE_TEXT},
           "scope": [repo], "rationale": {"path": NOTE, "anchor": OP.ANCHOR}, "review_only": "none"}
    dr.create(dr.universe(p, cfg), "accept", rec, date=date, decided_by="desktop")
    if commit:
        git(p, "add", "-A")
        git(p, "commit", "-q", "-m", "opt in to optimistic dispatch (AD-034-R45)")
        git(p, "push", "-q")
    return rid


def set_dispatch(p: Path, commit: bool = True, **keys) -> None:
    """Set keys of the scaffold's `dispatch:` block (and commit, so the tree stays clean for c7)."""
    cfg = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    cfg["dispatch"].update(keys)
    (p / "seldon.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    if commit and git(p, "diff", "--quiet", "--", "seldon.yaml", check=False).returncode:
        git(p, "add", "seldon.yaml")
        git(p, "commit", "-q", "-m", "dispatch config", "--", "seldon.yaml")
        git(p, "push", "-q")
