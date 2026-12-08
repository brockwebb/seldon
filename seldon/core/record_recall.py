"""The record at a coordinator's start and at the turn of need (AD-036-R49, R50; SEL-178R).

    seldon go [--brief] <handoff>      # R49: the records that bear on the handoff, printed first
    seldon recall --query "<text>"     # R50: the records that answer a question, when it arises

**Why this exists.** On 2026-12-07 the factory coordinator twice asked or stated something whose answer was on record
(CTAI-089's RESULT, SEL-158's and SEL-170's spend decision). Over thirteen coordinator threads, 14 searches ran in
264 hours and ten threads ran none (SEL-180, `docs/evidence/sel178/observed_remeasured.md`). RECALL-001 pushes the
record to a dispatched session when its task is filed; nothing pushed it to a coordinator, and the search a
coordinator could have run did not reach RESULTs at all. AD-036 ADDENDUM 26 decided the fix: a record tier for the
internal arm (R48, `seldon.core.prior_art`), and this module's two read paths over it.

**Prior art, adopted** (ADDENDUM 26 section 2, held in `docs/evidence/sel178/prior_art_held.md`). Anthropic's
"Effective context engineering for AI agents" names the hybrid this is: some context is "dropped into context up
front" and the rest is retrieved "just-in-time". R49 is the up-front half, at the point a fresh context begins (the
handoff it opens from); R50 is the just-in-time half, for a question that arises mid-thread, which is where both of
2026-12-07's misses arose. Both apply the "active delivery" finding RECALL-001 already adopted (Weber, Aha and
Becerra-Fernandez 2001): a repository a user must remember to query is rarely queried. claude-mem does the same by
hooks into a second store; seldon borrows the mechanism and keeps its one record (R51).

**No model call.** Both paths are lexical: RECALL-001's BM25 and touch selection over its candidates, with the served
arm (which loads a dense encoder) off; and the record tier's BM25 over paragraphs. A hit is one line with an id a
reader can open: a RECALL-001 id (`<repo>:<RESULT stem>`, a decision id, an Issue) or a record-tier citation
(`<repo>:<path>:<line>`).

**Monitoring, not a gate** (`~/GitHub/CLAUDE.md` section 16; ADDENDUM 26 section 5). Each run appends one line to the
prior-art query log (`purpose: coordinator_start` or `recall_query`, with the ids printed and the seconds taken) and
commits it as a search does (AD-036-R11). Nothing is refused, stopped or alerted on.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from seldon.core import prior_art as pa
from seldon.core import recall as R

#: The log line purposes this module writes (the prior-art query log, AD-036-R11).
PURPOSE_START = "coordinator_start"
PURPOSE_QUERY = "recall_query"
#: Where a line came from: RECALL-001's retrieval, or the record tier (AD-036-R48).
SOURCE_RECALL = "recall"
SOURCE_RECORD = "record tier"


@dataclass
class Line:
    """One printed hit: an id a reader can open, where it came from, and a short headline."""
    id: str
    kind: str
    repo: str
    path: Optional[str]
    date: str
    headline: str
    source: str

    def render(self) -> str:
        return f"  - {self.kind}  {self.id}  {self.date or '?'}  {self.headline}"


@dataclass
class Found:
    """What one run found: the lines (at most `top_n`), the notes on what could not be searched, and the seconds."""
    lines: list
    top_n: int
    notes: list = field(default_factory=list)
    seconds: float = 0.0
    record_tier: bool = False
    #: `prior_art.commit_appends`'s outcome for the run's log line (AD-036-R11); None when nothing was logged.
    logged: Optional[dict] = None

    def as_payload(self) -> dict:
        return {"lines": [l.__dict__ for l in self.lines], "top_n": self.top_n, "notes": list(self.notes),
                "seconds": self.seconds, "record_tier": self.record_tier}


def _recall_settings(project_dir: Path, config: dict) -> R.Settings:
    s = R.settings(config, project_dir)
    if s is None:
        raise R.RecallError("seldon.yaml has no `recall:` block (RECALL-001); `recall.top_n` sets how many hits "
                            "print (AD-036-R49, R50)")
    return s


def _prior_art(project_dir: Path, config: dict, notes: list) -> Optional[pa.Settings]:
    """The project's prior-art settings, or None (named in `notes`) when it has no usable `prior_art:` block: then
    there is no record tier and no query log, and RECALL-001's lines still print."""
    try:
        return pa.settings(project_dir, config)
    except pa.PriorArtError as exc:
        notes.append(f"record tier not searched and nothing logged: {exc}")
        return None


def _paragraph(tool: pa.Internal, h: pa.Hit, chars: int) -> str:
    """The first `chars` characters of the hit's paragraph, on one line: what a reader sees before opening it."""
    return R._clip(tool.excerpt(h), chars)


def _record_lines(tool: pa.Internal, hits: list, chars: int, seen: set) -> list:
    """One line per FILE the record tier returned, at its best paragraph, in rank order; files in `seen` skipped."""
    out = []
    for h in hits:
        if (h.root, h.path) in seen:
            continue
        seen.add((h.root, h.path))
        out.append(Line(id=f"{h.root}:{h.cite()}", kind="record", repo=h.root, path=h.path,
                        date=R._date_of(Path(h.path).name), headline=_paragraph(tool, h, chars),
                        source=SOURCE_RECORD))
    return out


def _mentions(code: str, text: str) -> bool:
    """Does `text` carry `code` as a whole token? `SEL-15` is not in `SEL-158`, and `AD-036` is not in `AD-036-R48`;
    `_` and `.` around it are separators (`..._SEL-158_..._RESULT.md`)."""
    return re.search(rf"(?<![A-Za-z0-9-]){re.escape(code)}(?![A-Za-z0-9-])", text) is not None


def _names(code: str, path: str) -> bool:
    """Is `path` a file of the task or decision `code`? Its file name carries the code (`..._SEL-158_..._RESULT.md`),
    or a directory on its path is the code's evidence directory (`docs/evidence/sel158/`, the repositories' form)."""
    p = Path(path)
    return _mentions(code, p.name) or code.lower().replace("-", "") in p.parts[:-1]


def _recall_line(h: R.Hit) -> Line:
    kind = f"{h.kind} DEAD END" if h.dead_end else h.kind
    return Line(id=h.id, kind=kind, repo=h.repo, path=h.path, date=h.date, headline=h.headline, source=SOURCE_RECALL)


def _log(project_dir: Path, config: dict, pas: Optional[pa.Settings], before: Optional[dict], record: dict,
         what: str) -> Optional[dict]:
    """Append the run's one line to the prior-art query log and commit it, as a search does (AD-036-R11)."""
    if pas is None:
        return None
    pa.log_query(pas, record)
    return pa.commit_appends(project_dir, config, before or {}, f"record: {what} (AD-036-R49, R50)")


def for_query(project_dir: Path, config: dict, text: str, *, log: bool = True,
              record_tool: Optional[pa.Internal] = None, pool: Optional[list] = None) -> Found:
    """R50: the record that answers `text`, at most `recall.top_n` lines, by code and with no model call.

    The record tier first, one line per file (its hits hold every query term in one paragraph, AD-036-R3's matching),
    then RECALL-001's lexical candidates (BM25 over RESULTs, Issues and decisions, at least `min_shared_terms` shared
    terms) not already printed. The served arm is off: it loads a dense encoder. The query is logged.

    `log=False`, `record_tool` (a record-tier `Internal` already loaded) and `pool` (RECALL-001's candidates, already
    read) are for a measurement that runs many queries (`docs/evidence/sel178/tools/after_built.py`), as
    `recall.recall`'s `pool` is for a replay; the command passes none of them.

    Raises:
        RecallError: No `recall:` block, or a malformed one.
        PriorArtError: An empty query, or one holding a double quote (the receipt grammar quotes it).
    """
    started = time.monotonic()
    project_dir = Path(project_dir).resolve()
    rs = _recall_settings(project_dir, config)
    pa.terms_of(text)                 # the arm's own query rule, checked before anything is loaded
    notes: list = []
    pas = _prior_art(project_dir, config, notes)
    before = pa.append_state(project_dir, [pas.log]) if pas is not None and log else None
    lines: list = []
    seen: set = set()
    record_tier = bool(pas and pas.record_roots)
    if record_tier:
        tool = record_tool or pa.Internal(pas, pa.TIER_RECORD)
        res = tool.search(text)
        lines.extend(_record_lines(tool, res["hits"], rs.headline_chars, seen))
    elif pas is not None:
        notes.append(f"no record tier: prior_art.internal.{pa.RECORD_INCLUDE_KEY} is not set (AD-036-R48)")
    rs_lex = R.Settings(**{**R.asdict(rs), "served_enabled": False})
    repos = R.repositories(project_dir, config)
    cands = R.candidates(repos, rs_lex, notes) if pool is None else pool
    for h in R._lexical_hits(text, repos, cands, rs_lex, notes):
        if (h.repo, h.path) in seen:
            continue
        seen.add((h.repo, h.path))
        lines.append(_recall_line(h))
    found = Found(lines=lines[: rs.top_n], top_n=rs.top_n, notes=notes,
                  seconds=round(time.monotonic() - started, 3), record_tier=record_tier)
    found.logged = None if not log else _log(project_dir, config, pas, before,
                        {"arm": "recall", "purpose": PURPOSE_QUERY, "query": text, "record_tier": record_tier,
                         "printed": [l.id for l in found.lines], "seconds": found.seconds},
                        f"recall query {text!r}")
    return found


def for_handoff(project_dir: Path, config: dict, handoff: Path, *, log: bool = True,
                record_tool: Optional[pa.Internal] = None) -> Found:
    """R49: the records that bear on the handoff a coordinator opens from, at most `recall.top_n` lines, by code and
    with no model call.

    RECALL-001's retrieval on the handoff's text first (its configured selection: under `touch`, what the handoff
    cites and touches), with the served arm off. Then, while slots remain, the record tier on each task or decision
    id the handoff names that no line covers yet, in order of first mention: the best record-tier hit in a file whose
    name carries the id (its RESULT, its evidence), across every repository the tier searches. The run is logged.
    `log` and `record_tool` are for a measurement, as in `for_query`.

    Raises:
        RecallError: No `recall:` block, or a malformed one.
    """
    started = time.monotonic()
    project_dir = Path(project_dir).resolve()
    handoff = Path(handoff).resolve()
    rs = _recall_settings(project_dir, config)
    notes: list = []
    pas = _prior_art(project_dir, config, notes)
    before = pa.append_state(project_dir, [pas.log]) if pas is not None and log else None
    text = handoff.read_text(encoding="utf-8", errors="replace")
    r = R.recall(project_dir, config, text, task_stem=handoff.stem, use_served=False)
    notes.extend(r.notes)
    lines = [_recall_line(h) for h in r.hits][: rs.top_n]
    seen = {(l.repo, l.path) for l in lines if l.path}
    record_tier = bool(pas and pas.record_roots)
    if record_tier and len(lines) < rs.top_n:
        tool = record_tool or pa.Internal(pas, pa.TIER_RECORD)
        covered = " ".join(f"{l.id} {l.path or ''}" for l in lines)
        for code in R.cited(text):
            if len(lines) >= rs.top_n:
                break
            if _mentions(code, covered):
                continue
            named = [h for h in tool.search(code)["hits"] if _names(code, h.path)]
            got = _record_lines(tool, named[:1], rs.headline_chars, seen)
            lines.extend(got)
            covered += " " + " ".join(l.id for l in got)
    elif pas is not None and not record_tier:
        notes.append(f"no record tier: prior_art.internal.{pa.RECORD_INCLUDE_KEY} is not set (AD-036-R48)")
    found = Found(lines=lines, top_n=rs.top_n, notes=notes, seconds=round(time.monotonic() - started, 3),
                  record_tier=record_tier)
    found.logged = None if not log else _log(project_dir, config, pas, before,
                        {"arm": "recall", "purpose": PURPOSE_START, "handoff": handoff.name,
                         "record_tier": record_tier, "printed": [l.id for l in found.lines],
                         "seconds": found.seconds},
                        f"coordinator start on {handoff.name}")
    return found


def render(found: Found, heading: str) -> str:
    """The printed block: a heading line naming how many lines and how long, the lines, and any notes."""
    tier = "RECALL-001 and the record tier" if found.record_tier else "RECALL-001"
    out = [f"{heading}: {len(found.lines)} record(s) ({tier}; at most {found.top_n}; {found.seconds} s; no model "
           f"call)"]
    out.extend(l.render() for l in found.lines)
    if not found.lines:
        out.append("  (none)")
    out.extend(f"  (note: {n})" for n in found.notes)
    return "\n".join(out)
