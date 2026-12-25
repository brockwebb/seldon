"""Work he asked for launches before work the factory files for itself (SEL-295, AD-034 ADDENDUM 52).

**The class.** `dispatch.asked_first: {authors: [...]}` names it once, in configuration, as the coordination lane
(`seldon.core.lane`) and the recurring-fault class (`seldon.core.fix_first`) are named. A candidate is a member when its
task file's author line (`**Authored by:**`, or `**Author:**`, the other spelling in use) OPENS with one of `authors`,
the kinds of thread he speaks to the factory in. Only the opening counts: a check-in, a review, a diagnosis or a return
names itself there, and may quote his words, or a Desktop thread, later in the same line.

It is on in every repository. `dispatch.asked_first: false` turns it off, and the order is then the one before it.
No author sets a priority: the line says who wrote the task, and it is there whether or not this class exists.

**The order** (`dispatch.fifo`): the coordination lane, finished work waiting to land, a fix for a fault that has
recurred, this class, everything else; first filed within each (DN-006 decision 9).

**Prior art.** AD-034 ADDENDUM 35's: Reinertsen 2011 (QCon, slide 23, held: factory_kg:reinertsen2011qcon), "High Cost of
Delay First" beside FIFO, and a class the operator names once, not a priority per job (Slurm QOS, Kubernetes
PriorityClass).
"""
from __future__ import annotations

import re
from pathlib import Path

#: The `seldon.yaml` key under `dispatch:`.
KEY = "asked_first"
#: The two spellings of a task file's author line, in the order they are read.
HEADERS = ("Authored by", "Author")
#: How the author line opens when a thread he speaks in wrote the task: every such form in the four repositories' task
#: files of 2026-12-11 to 2026-12-24 (`docs/evidence/asked_first/replay.md`).
AUTHORS_DEFAULT = ("Desktop thread", "Claude app thread", "factory coordinator, Desktop thread",
                   "factory coordinator (Desktop thread")
#: What a row carries when it is a member: `{header, value}`.
ROW_KEY = "asked_first"


class AskedFirstConfigError(ValueError):
    """`dispatch.asked_first` is malformed."""


def load(value) -> dict | bool:
    """`dispatch.asked_first`, validated. Absent (or `true`) is the default class. `false` is no class, and is returned
    as `False`, never None, so a second load of this loader's own output does not turn the class back on."""
    if value is False:
        return False
    if value is None or value is True:
        value = {}
    if not isinstance(value, dict):
        raise AskedFirstConfigError(f"dispatch.{KEY} must be a mapping with `authors`, or false, got {value!r}")
    unknown = sorted(set(value) - {"authors", "_re"})
    if unknown:
        raise AskedFirstConfigError(f"dispatch.{KEY} has unknown key(s) {unknown}: expected authors")
    authors = value.get("authors", list(AUTHORS_DEFAULT))
    if not isinstance(authors, list) or not authors or not all(isinstance(a, str) and a.strip() for a in authors):
        raise AskedFirstConfigError(f"dispatch.{KEY}.authors must be a non-empty list of the words an author line "
                                    f"opens with, got {authors!r}; `{KEY}: false` turns the class off")
    authors = [a.strip() for a in authors]
    return {"authors": authors, "_re": _opens(authors)}


def _opens(authors) -> re.Pattern:
    """An author line that opens with one of `authors` as whole words, an article before it allowed."""
    return re.compile(rf"\s*(?:an?\s+|the\s+)?(?:{'|'.join(re.escape(a) for a in authors)})\b", re.IGNORECASE)


def judge(text: str, asked: dict | bool | None) -> dict | None:
    """`{header, value}` when the task file `text` is one he asked for, else None. The first author line decides."""
    if not asked:
        return None
    from seldon.core import dispatch as D
    for header in HEADERS:
        value = D._header_value(text, header)
        if value is not None:
            return {"header": header, "value": value} if asked["_re"].match(value) else None
    return None


def annotate(rows: list, project_dir: Path, asked: dict | bool | None) -> set:
    """Set `row[ROW_KEY]` on every candidate row he asked for and return their task ids. With the class off nothing is
    read and nothing is set."""
    members = set()
    if not asked:
        return members
    for row in rows:
        if not row.get("candidate") or not row.get("source_file"):
            continue
        try:
            text = (Path(project_dir) / row["source_file"]).read_text(encoding="utf-8", errors="surrogateescape")
        except OSError:
            continue     # `static_checks` already made a task whose file is missing not a candidate
        got = judge(text, asked)
        if got:
            row[ROW_KEY] = got
            members.add(row["task_id"])
    return members
