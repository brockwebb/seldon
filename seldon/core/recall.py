"""Recall at registration: the repositories' own history, put in front of the task (RECALL-001).

**Why this exists.** AD-031-R1 says the rulings reach a task by retrieval from the governed graph,
and registration does that for RULINGS (`constrained_by`). The operator asked for more on 2026-10-02
and again on 2026-10-17: "have we tried this before, has this worked in the past". The record
already holds the answer, and nothing surfaced it at the point of decision: prior RESULTs, Issues
open and resolved, decision records, and the branches the dispatcher kept because they failed.
Squiddy DN-009 R-40 / EX-REQ-13 make internal precedent half of prior art. This module retrieves
that precedent when a task is registered, prints it, records it, and hands it to the launched
session ahead of CLAUDE.md. A second record, the RESULT's `Recall used:` line, measures whether a
hit changed the task (Part B), and that number decides whether a cross-agent knowledge exchange is
worth building.

**Prior art, adopted.** This is the retrieve step of case-based reasoning (Aamodt and Plaza 1994,
"Case-Based Reasoning: Foundational Issues", the retrieve / reuse / revise / retain cycle), and the
"active delivery" finding of lessons-learned systems (Weber, Aha and Becerra-Fernandez 2001,
"Intelligent lessons learned systems"): a repository a user must remember to query is rarely
queried, so the lesson is pushed into the process at the decision point. The agent-memory form of
the same cycle is ReMe (arXiv 2512.10696, in the squiddy library: retrieval, reranking and
rewriting of past experience before a step). What RECALL-001 adds is the measurement: a hit is
counted as USED only when the RESULT names it, so the chart reads the reuse rate rather than the
retrieval rate.

**Retrieval.** Two arms, zero model calls:

* the LEXICAL arm, Okapi BM25 (Robertson and Zaragoza 2009, textbook k1 and b from `recall.bm25`)
  over every candidate below, with Seldon's own tokenizer (`seldon.core.governed`'s word pattern
  and stop list, so recall and ruling binding read text the same way). A candidate must share
  `recall.min_shared_terms` distinct query terms with the task, so a task with no history prints
  `Recall: none` rather than the top of an arbitrary ranking;
* the SERVED arm, squiddy's hybrid `search` verb (FTS5 BM25 plus the pinned dense encoder, DN-025
  R-110) over each repository's governed graph named in `recall.served.graphs`. A served hit that
  is a RESULT document joins the same candidate; the two rankings are fused by reciprocal rank
  fusion (Cormack, Clarke and Buettcher 2009), k from config, the value squiddy itself uses.

An arm that cannot run (no index built, a broken register, a sibling missing) is NAMED in the
Recall block and in the record; it never drops out silently.

**Candidates**, per repository (this one, then each `decisions.repositories` sibling, then each repository the
`recall:` block lists, SEL-370):

* ``result``: every file matching `recall.result_globs` (a task's RESULT);
* ``issue``: every Issue artifact folded from the repository's event store, open or resolved;
* ``decision`` (``catch`` for an operator catch, Part C): every record in its decision register,
  whatever its status, since a rejected or superseded decision is history too;
* ``worktree_kept`` and ``superseded``: tasks whose branch the dispatcher kept, or which were
  walked to superseded, with the reason the record gives. One whose reason names a failure
  (`recall.failure_terms`) is marked ``dead end``.

The query is the task's title, its premises and its Part headings (the task file's own statement of
what it is about); the task's own files are excluded.

**Records.** `recall_listed` (registration: the hits, the arms, the notes) and `recall_used` (the
RESULT's line, at `cc complete` or at the dispatcher's merge). Both are audit-only events: the
chart reads them, nothing projects them.

**The context manager's thin caller (SEL-246; factory DN-029 section 2 and task 4; AD-036 ADDENDUM 31 as amended).**
New selection is factory's context manager's, a unit seldon calls and never imports: `recall.context_command` names
it, run once per launch with JSON in (`task_file`, `moment`, `repository`, `session_log_dir`) and JSON out
(`sections`, each `heading`, `lines` and `source_ids`; `reader_command`; the `index` and `pushes` paths), on the
pattern of `dispatch.gate_command`. `context_launch` runs it, `context_block` prints its sections after the Recall
block, the dispatcher places its `reader_command` as a `PostToolUseFailure` hook and, after the session, folds its
push file into one `recall_pushed` record (`fold_pushes`). A key that is unset, or a command that fails or prints what
is not that shape, gives no section and no hook and is recorded in `dispatch_launched`'s `context` field: a recorded
absence, never a fallback.
"""
from __future__ import annotations

import math
import os
import re
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable, Optional

import yaml

from seldon.core.events import store_path as _store_path

#: Event types this module writes. Audit-only (`seldon.core.sync`): no graph node is projected.
EVENT_LISTED = "recall_listed"
EVENT_USED = "recall_used"
#: SEL-246: after a session whose launch placed the context manager's reader, what the reader pushed and failed to read.
EVENT_PUSHED = "recall_pushed"

#: SEL-246 (DN-029 section 2): the `recall:` keys naming the context manager's command and how long a launch waits on it.
CONTEXT_COMMAND_KEY = "context_command"
CONTEXT_TIMEOUT_KEY = "context_timeout_s"
#: What `dispatch_launched.context.context_command` says when the repository's own block sets no command.
CONTEXT_UNSET = "unset"
#: The one moment this caller asks for (DN-029 section 4; the failed call is the reader's, the edit is not built).
CONTEXT_MOMENT = "launch"
#: The per-launch directory, `<dispatch.log_dir>/context/<child session id>/`, that the unit writes its index and its
#: reader writes its push file into: one per launch, so two sessions never share a push file and a fold reads one launch.
CONTEXT_LOG_SUBDIR = "context"
#: How much of the command's first stderr line, and of an unreadable push-file line, is recorded.
CONTEXT_STDERR_CHARS = 500

#: The RESULT line Part B requires. A task registered with a `recall_listed` record owes it.
USED_LINE_RE = re.compile(r"^[ \t>*-]*\**Recall used\**\s*:\**\s*(?P<value>.*)$", re.IGNORECASE | re.MULTILINE)

#: Kinds a hit can be. The order is the render order of the legend, not a ranking.
KINDS = ("result", "issue", "decision", "catch", "worktree_kept", "superseded")
DEAD_END_KINDS = frozenset({"worktree_kept", "superseded"})

#: The `recall:` keys every project that turns recall on must set. A missing key is a configuration
#: error named at registration, never a default the reader cannot see.
_REQUIRED = ("top_n", "min_shared_terms", "max_file_bytes", "headline_chars", "result_globs",
             "failure_terms", "bm25", "served")

_H1_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")
_PREMISE_RE = re.compile(r"^\s*-\s*premise:\s*(?P<text>[^|\n]+)", re.MULTILINE | re.IGNORECASE)
_PART_RE = re.compile(r"^##\s+Part\s+[^:\n]+:\s*(?P<text>.+?)\s*$", re.MULTILINE)


class RecallError(ValueError):
    """The `recall:` block is malformed, or a RESULT's `Recall used:` line is refused."""


@dataclass(frozen=True)
class Settings:
    top_n: int
    min_shared_terms: int
    max_file_bytes: int
    headline_chars: int
    result_globs: tuple
    failure_terms: tuple
    k1: float
    b: float
    served_enabled: bool
    served_k: int
    rrf_k: int
    served_graphs: dict
    #: SEL-060: `recall.selection`, validated by :func:`selection_of`; None keeps RECALL-001's lexical selection.
    selection: Optional[dict] = None


#: SEL-370 (AD-031-R9): the `recall:` key listing the repositories every search reads, `{name: path}`, the paths
#: relative to the searching project's PRIMARY checkout. Shared by `ref:` with the rest of the block. Not
#: `decisions.repositories`: that map also decides whose registers are checked against each other, whose passes hold
#: this project's (`stations.environment_repositories`) and how `<project>:<ref>` resolves (`cross_project`).
REPOSITORIES_KEY = "repositories"


def listed_repositories(block: Optional[dict]) -> dict:
    """`recall.repositories` of a resolved block, validated; `{}` when absent.

    Raises:
        RecallError: It is not a `{name: path}` mapping.
    """
    listed_ = (block or {}).get(REPOSITORIES_KEY)
    if listed_ is None:
        return {}
    if not isinstance(listed_, dict) or not all(isinstance(x, str) and x for kv in listed_.items() for x in kv):
        raise RecallError(f"seldon.yaml recall.{REPOSITORIES_KEY} must map repository names to paths, got {listed_!r}")
    return dict(listed_)


#: SEL-060: a `recall:` block may name another file's block, `ref: <file>#<dotted.key>` (the `prior_art` form,
#: AD-036 ADDENDUM 03), relative to the PRIMARY checkout; its own keys override the referenced block's, key by key.
REF_KEY = "ref"


def resolve_block(block: dict, project_dir: Optional[Path]) -> dict:
    """The `recall:` block with its `ref:` read and this project's own keys laid over it.

    Raises:
        RecallError: A malformed reference, a missing file or key, or a referenced value that is not a mapping.
    """
    if not isinstance(block, dict) or REF_KEY not in block:
        return block
    from seldon.core import worktree as WT

    ref = block[REF_KEY]
    if not isinstance(ref, str) or "#" not in ref:
        raise RecallError(f"seldon.yaml recall.ref {ref!r} is not a reference: expected `<file>#<dotted.key>`")
    base = Path(project_dir or Path.cwd()).resolve()
    try:
        base = WT.primary_checkout(base)
    except WT.WorktreeError:
        pass
    rel, dotted = ref.split("#", 1)
    written = Path(os.path.expanduser(rel))
    target = (written if written.is_absolute() else Path(base) / written).resolve()
    if not target.is_file():
        raise RecallError(f"seldon.yaml recall.ref {ref!r} names {target}, which does not exist")
    node = yaml.safe_load(target.read_text(encoding="utf-8"))
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            raise RecallError(f"seldon.yaml recall.ref {ref!r}: {target} has no {dotted!r}")
        node = node[part]
    if not isinstance(node, dict) or REF_KEY in node:
        raise RecallError(f"seldon.yaml recall.ref {ref!r} must name a `recall:` mapping that is not itself a reference")
    return {**node, **{k: v for k, v in block.items() if k != REF_KEY}}


def settings(config: dict, project_dir: Optional[Path] = None) -> Optional[Settings]:
    """The `recall:` block of seldon.yaml, validated, or None when the project has not turned recall on.

    Args:
        config: The parsed seldon.yaml.
        project_dir: Where a `ref:` is resolved from (its primary checkout); the working directory when omitted.

    Raises:
        RecallError: The block is present and a key is missing or malformed.
    """
    block = (config or {}).get("recall")
    if block is None:
        return None
    if not isinstance(block, dict):
        raise RecallError("seldon.yaml recall: must be a mapping")
    block = resolve_block(block, project_dir)
    missing = [k for k in _REQUIRED if k not in block]
    if missing:
        raise RecallError(f"seldon.yaml recall: block missing {missing}")
    listed_repositories(block)
    served = block["served"] or {}
    miss = [k for k in ("enabled", "k", "rrf_k", "graphs") if k not in served]
    if miss:
        raise RecallError(f"seldon.yaml recall.served missing {miss}")
    try:
        s = Settings(top_n=int(block["top_n"]), min_shared_terms=int(block["min_shared_terms"]),
                     max_file_bytes=int(block["max_file_bytes"]), headline_chars=int(block["headline_chars"]),
                     result_globs=tuple(block["result_globs"]), failure_terms=tuple(block["failure_terms"]),
                     k1=float(block["bm25"]["k1"]), b=float(block["bm25"]["b"]),
                     served_enabled=bool(served["enabled"]), served_k=int(served["k"]),
                     rrf_k=int(served["rrf_k"]), served_graphs=dict(served["graphs"] or {}),
                     selection=selection_of(block.get("selection")))
    except (TypeError, ValueError, KeyError) as exc:
        raise RecallError(f"seldon.yaml recall: block is malformed: {exc}") from exc
    if s.top_n < 1 or s.min_shared_terms < 1:
        raise RecallError("seldon.yaml recall.top_n and recall.min_shared_terms must be at least 1")
    return s


#: SEL-060: the `recall.selection` keys a `mode: touch` block must set. No defaults: each value's basis is in the
#: seldon.yaml comment beside it.
_SELECTION_REQUIRED = ("mode", "noise_paths", "max_citing_share", "max_tasks_per_file", "max_file_hits",
                       "max_issue_hits", "dead_end_days", "lexical_min_shared_terms")
SELECTION_MODES = ("lexical", "touch")


def selection_of(block) -> Optional[dict]:
    """`recall.selection`, validated; None when absent (RECALL-001's lexical selection, unchanged).

    Raises:
        RecallError: A missing key, an unknown mode, or a value of the wrong type.
    """
    if block is None:
        return None
    if not isinstance(block, dict):
        raise RecallError("seldon.yaml recall.selection must be a mapping")
    mode = block.get("mode")
    if mode not in SELECTION_MODES:
        raise RecallError(f"seldon.yaml recall.selection.mode must be one of {SELECTION_MODES}, got {mode!r}")
    if mode == "lexical":
        return {"mode": "lexical"}
    missing = [k for k in _SELECTION_REQUIRED if k not in block]
    if missing:
        raise RecallError(f"seldon.yaml recall.selection (mode touch) is missing {missing}")
    lex = block["lexical_min_shared_terms"]
    if not isinstance(lex, dict) or any(k not in KINDS for k in lex) or any(
            v is not None and (isinstance(v, bool) or not isinstance(v, int) or v < 1) for v in lex.values()):
        raise RecallError("seldon.yaml recall.selection.lexical_min_shared_terms must map hit kinds "
                          f"({', '.join(KINDS)}) to a whole number of at least 1, or null for no lexical hit")
    for k in ("max_tasks_per_file", "max_file_hits", "max_issue_hits", "dead_end_days"):
        v = block[k]
        if isinstance(v, bool) or not isinstance(v, int) or v < 0:
            raise RecallError(f"seldon.yaml recall.selection.{k} must be a whole number, got {v!r}")
    share = block["max_citing_share"]
    if isinstance(share, bool) or not isinstance(share, (int, float)) or not 0 < share <= 1:
        raise RecallError(f"seldon.yaml recall.selection.max_citing_share must be a share in (0, 1], got {share!r}")
    if not isinstance(block["noise_paths"], list) or not all(isinstance(x, str) for x in block["noise_paths"]):
        raise RecallError("seldon.yaml recall.selection.noise_paths must be a list of globs")
    # SEL-061 (AD-031-R8): optional, so a touch block written before the stage existed keeps SEL-060's list exactly;
    # absent is 0, the stage off.
    prev = block.get("max_previous_hits", 0)
    if isinstance(prev, bool) or not isinstance(prev, int) or prev < 0:
        raise RecallError(f"seldon.yaml recall.selection.max_previous_hits must be a whole number, got {prev!r}")
    return {**{k: block[k] for k in _SELECTION_REQUIRED}, "noise_paths": tuple(block["noise_paths"]),
            "lexical_min_shared_terms": {k: lex.get(k) for k in KINDS}, "max_previous_hits": prev}


# ================================================================================================ the query

def query_of(task_text: str) -> str:
    """The task's title, premises and Part headings: what the task file says it is about."""
    parts = []
    m = _H1_RE.search(task_text or "")
    if m:
        parts.append(m.group(1))
    parts.extend(p.group("text").strip() for p in _PREMISE_RE.finditer(task_text or ""))
    parts.extend(p.group("text").strip() for p in _PART_RE.finditer(task_text or ""))
    return "\n".join(x for x in parts if x)


def tokens(text: str) -> list[str]:
    """Seldon's tokenizer (`seldon.core.governed`): lowercased words of three or more characters, stop terms out."""
    from seldon.core.governed import STOP_TERMS, _WORD_RE

    return [w for w in (t.lower() for t in _WORD_RE.findall(text or "")) if w not in STOP_TERMS]


# =========================================================================================== the candidates

@dataclass
class Candidate:
    kind: str
    id: str
    date: str
    headline: str
    repo: str
    text: str
    path: Optional[str] = None
    status: Optional[str] = None
    reason: Optional[str] = None
    dead_end: bool = False
    task_id: Optional[str] = None


@dataclass
class Hit:
    kind: str
    id: str
    date: str
    headline: str
    repo: str
    path: Optional[str]
    status: Optional[str]
    dead_end: bool
    score: float
    shared_terms: list
    arms: list
    #: SEL-060: why this hit was chosen, one line (`the task cites SEL-055`, `changed seldon/core/recall.py`).
    why: str = ""

    def line(self) -> str:
        """Kind, id, date, headline (RECALL-001 Part A step 2); under it, when the selection gave one, why it was
        chosen (SEL-060 Part B). The second line is indented past the hit marker, so a reader of the first is
        unchanged."""
        kind = f"{self.kind} DEAD END" if self.dead_end else self.kind
        status = f" [{self.status}]" if self.status and self.kind in ("issue", "decision", "catch",
                                                                       "worktree_kept", "superseded") else ""
        first = f"  - {kind}{status}  {self.id}  {self.date or '?'}  {self.headline}"
        return f"{first}\n      why: {self.why}" if self.why else first


@dataclass
class Recall:
    query: str
    hits: list
    notes: list = field(default_factory=list)
    repositories: dict = field(default_factory=dict)

    def as_payload(self) -> dict:
        return {"query": self.query, "hits": [asdict(h) for h in self.hits], "notes": list(self.notes),
                "repositories": {k: str(v) for k, v in self.repositories.items()}}


def _clip(text: str, n: int) -> str:
    one = " ".join((text or "").split())
    return one if len(one) <= n else one[: n - 3].rstrip() + "..."


def _date_of(name: str) -> str:
    m = _DATE_RE.search(name or "")
    return m.group(1) if m else ""


def _declared(config: dict) -> dict:
    """The project's own `decisions.repositories`, `{name: path}` as written."""
    return ((config or {}).get("decisions") or {}).get("repositories") or {}


def repositories(project_dir: Path, config: dict) -> dict:
    """`{name: root}`: this repository, then each sibling `decisions.repositories` names, then each repository the
    resolved `recall:` block lists (`recall.repositories`, SEL-370). A listed repository already in the map, by name or
    by place, is not added again: this project is on the shared list too, and a worktree stands for its primary.

    A sibling's relative path is resolved against the PRIMARY checkout, not the working directory: from
    `.claude/worktrees/<name>`, `../squiddy` would name a directory inside the worktrees folder.
    """
    from seldon.core import worktree as WT

    project_dir = Path(project_dir).resolve()
    block = (config or {}).get("decisions") or {}
    own = block.get("repository") or ((config or {}).get("project") or {}).get("name") or project_dir.name
    try:
        base = WT.primary_checkout(project_dir)
    except WT.WorktreeError:
        base = project_dir
    out = {own: project_dir}
    for name, rel in _declared(config).items():
        p = Path(os.path.expanduser(str(rel)))
        out[name] = p if p.is_absolute() else (base / p).resolve()
    places = {Path(base).resolve(), *(Path(p).resolve() for p in out.values())}
    for name, rel in listed_repositories(resolve_block((config or {}).get("recall") or {}, project_dir)).items():
        p = (base / Path(os.path.expanduser(rel))).resolve()
        if name not in out and p not in places:
            out[name] = p
            places.add(p)
    return out


def _repo_config(root: Path) -> dict:
    cfg = root / "seldon.yaml"
    if not cfg.is_file():
        return {}
    return yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}


def _results(repo: str, root: Path, s: Settings) -> list[Candidate]:
    seen, out = set(), []
    for pattern in s.result_globs:
        for p in sorted(root.glob(pattern)):
            if p in seen or not p.is_file() or p.stat().st_size > s.max_file_bytes:
                continue
            seen.add(p)
            text = p.read_text(encoding="utf-8", errors="replace")
            m = _H1_RE.search(text)
            head = m.group(1) if m else next((ln for ln in text.splitlines() if ln.strip()), p.stem)
            out.append(Candidate(kind="result", id=f"{repo}:{p.stem}", date=_date_of(p.name),
                                 headline=_clip(head, s.headline_chars), repo=repo, text=text,
                                 path=p.relative_to(root).as_posix()))
    return out


def _fold_artifacts(events: list) -> dict:
    """`{artifact_id: {"type", "props", "state", "created", "changed"}}` from a repository's event store."""
    arts: dict = {}
    for e in events:
        p = e.get("payload") or {}
        t, aid = e.get("event_type"), p.get("artifact_id")
        if not aid:
            continue
        if t == "artifact_created":
            arts[aid] = {"type": p.get("artifact_type"), "props": dict(p.get("properties") or {}),
                         "state": p.get("to_state") or "proposed", "created": e.get("timestamp"),
                         "changed": e.get("timestamp")}
        elif aid in arts and t == "artifact_updated":
            arts[aid]["props"].update(p.get("properties") or {})
        elif aid in arts and t == "artifact_state_changed":
            arts[aid]["state"] = p.get("to_state")
            arts[aid]["changed"] = e.get("timestamp")
    return arts


def _names_failure(text: str, s: Settings) -> bool:
    low = (text or "").lower()
    return any(re.search(r"(?<![a-z])" + re.escape(t.lower()), low) for t in s.failure_terms)


def _from_events(repo: str, root: Path, s: Settings) -> list[Candidate]:
    """Issues and dead-end tasks, folded from the repository's event store."""
    from seldon.core.events import read_events

    if not _store_path(root).is_file():
        return []
    events = read_events(root)
    arts = _fold_artifacts(events)
    out = []
    for aid, a in arts.items():
        if a["type"] != "Issue":
            continue
        pr = a["props"]
        text = "\n".join(str(pr.get(k) or "") for k in ("name", "description", "resolution"))
        out.append(Candidate(kind="issue", id=f"{repo}:issue-{aid[:8]}", date=str(a["created"] or "")[:10],
                             headline=_clip(pr.get("name") or pr.get("description") or aid, s.headline_chars),
                             repo=repo, text=text, status=a["state"]))
    kept: dict = {}
    for e in events:
        if e.get("event_type") == "worktree_kept":
            p = e.get("payload") or {}
            if p.get("task_id"):
                kept.setdefault(p["task_id"], []).append((e.get("timestamp"), p))
    for aid, a in arts.items():
        if a["type"] != "ResearchTask" or (aid not in kept and a["state"] != "superseded"):
            continue
        pr = a["props"]
        src = pr.get("source_file") or ""
        stem = Path(src).stem if src else aid[:8]
        if aid in kept:
            kind, date = "worktree_kept", str(kept[aid][-1][0] or "")[:10]
            reason = " | ".join(f"{p.get('reason') or p.get('outcome') or ''}" for _ts, p in kept[aid])
            extra = "\n".join(str(p.get("result_reason") or "") for _ts, p in kept[aid])
        else:
            kind, date = "superseded", str(a["changed"] or "")[:10]
            reason = str(pr.get("superseded_reason") or pr.get("reason") or "")
            extra = ""
        text = "\n".join(str(x) for x in (pr.get("name"), pr.get("description"), reason, extra) if x)
        dead = _names_failure(reason, s)
        head = pr.get("name") or stem
        if reason:
            head = f"{head}: {reason}"
        out.append(Candidate(kind=kind, id=f"{repo}:{stem}", date=date, headline=_clip(head, s.headline_chars),
                             repo=repo, text=text, path=src or None, status=a["state"], reason=reason or None,
                             dead_end=dead, task_id=aid))
    return out


def _decisions(repo: str, root: Path, s: Settings) -> list[Candidate]:
    from seldon.core import decisions as dr

    block = (_repo_config(root).get("decisions") or {})
    reg = dr.Register(repo, root, block.get("register_dir", dr.DEFAULT_REGISTER_DIR))
    if not reg.exists():
        return []
    out = []
    for rec in dr.fold(reg.events()).values():
        statement = dr._statement_of(rec)
        kind = "catch" if rec.get("kind") == "catch" else "decision"
        head = statement.splitlines()[0] if statement else rec.id
        if kind == "catch":
            head = f"{rec.get('catch_class')}: {head}"
        out.append(Candidate(kind=kind, id=rec.id, date=str(rec.get("date") or ""),
                             headline=_clip(head, s.headline_chars), repo=repo, text=rec.text(),
                             path=(rec.get("source") or {}).get("path"), status=rec.status))
    return out


def candidates(repos: dict, s: Settings, notes: list) -> list[Candidate]:
    """Every candidate in every repository. A source that cannot be read is named in `notes`."""
    from seldon.core import decisions as dr

    out: list[Candidate] = []
    for repo, root in repos.items():
        if not Path(root).is_dir():
            notes.append(f"{repo}: {root} does not exist; its history is not searched")
            continue
        out.extend(_results(repo, root, s))
        try:
            out.extend(_from_events(repo, root, s))
        except (OSError, ValueError) as exc:
            notes.append(f"{repo}: event store unreadable ({type(exc).__name__}: {exc})")
        try:
            out.extend(_decisions(repo, root, s))
        except (dr.BrokenRegister, dr.RegisterError, OSError, yaml.YAMLError) as exc:
            notes.append(f"{repo}: decision register not searched ({_clip(str(exc), 200)})")
    return out


# =============================================================================================== the arms

def bm25(query_terms: list[str], cands: list[Candidate], s: Settings) -> list[tuple[int, float, list]]:
    """`[(candidate index, score, shared terms)]`, best first, for candidates sharing any query term.

    Okapi BM25 with idf = ln((N - df + 0.5) / (df + 0.5) + 1), the non-negative form (Robertson and
    Zaragoza 2009, eq. 3.3 with Lucene's +1).
    """
    q = sorted(set(query_terms))
    if not q or not cands:
        return []
    docs = [Counter(tokens(c.text + "\n" + c.headline)) for c in cands]
    n = len(docs)
    avg = sum(sum(d.values()) for d in docs) / n or 1.0
    df = {t: sum(1 for d in docs if t in d) for t in q}
    idf = {t: math.log((n - df[t] + 0.5) / (df[t] + 0.5) + 1.0) for t in q}
    out = []
    for i, d in enumerate(docs):
        shared = [t for t in q if t in d]
        if not shared:
            continue
        dl = sum(d.values())
        score = sum(idf[t] * d[t] * (s.k1 + 1) / (d[t] + s.k1 * (1 - s.b + s.b * dl / avg)) for t in shared)
        out.append((i, score, shared))
    out.sort(key=lambda r: (-r[1], cands[r[0]].id))
    return out


def _manifest_paths(graph_dir: Path) -> dict:
    """`{doc_id: repository-relative path}` from a governed graph's manifest."""
    man = graph_dir / "corpus" / "manifest.yaml"
    if not man.is_file():
        return {}
    data = yaml.safe_load(man.read_text(encoding="utf-8")) or {}
    return {d["id"]: d.get("source_url") for d in data.get("documents") or [] if isinstance(d, dict) and d.get("id")}


def served(query: str, repos: dict, cands: list[Candidate], s: Settings, notes: list) -> list[int]:
    """Candidate indices in the order squiddy's served `search` ranked their documents, over every configured graph.

    Only a document that is a candidate (a RESULT on disk) is kept: the served graph also holds rulings, which
    reach a task through `constrained_by` already (AD-031-R1), and task files, which are not outcomes.
    """
    if not s.served_enabled or not s.served_graphs:
        return []
    by_path = {(c.repo, c.path): i for i, c in enumerate(cands) if c.kind == "result"}
    ranked: list[tuple[float, int]] = []
    for repo, rel in s.served_graphs.items():
        root = repos.get(repo)
        if root is None:
            notes.append(f"served arm: {repo} is not a repository this project names; skipped")
            continue
        graph = (Path(root) / rel).resolve()
        if not (graph / "config.yaml").is_file():
            notes.append(f"served arm unavailable for {repo}: no governed graph at {graph}")
            continue
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
        os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
        try:
            from squiddy.config import load_graph
            from squiddy.serve import Verbs

            res = Verbs(load_graph(str(graph))).search(query, k=s.served_k)
        except ImportError as exc:
            notes.append(f"served arm unavailable: squiddy is not importable here ({exc})")
            return [i for _r, i in sorted(ranked)]
        except (Exception, SystemExit) as exc:  # noqa: BLE001 -- NAMED on the Recall block, never dropped
            # Squiddy states a graph it cannot serve as `SystemExit("FATAL: no served export ...")` (a worktree has
            # no gitignored export); uncaught, that would end the registration it is only advising.
            notes.append(f"served arm failed for {repo}: {type(exc).__name__}: {_clip(str(exc), 200)}")
            continue
        if res.get("error"):
            notes.append(f"served arm unavailable for {repo}: {_clip(str(res['error']), 200)}")
            continue
        paths = _manifest_paths(graph)
        for h in res.get("hits") or []:
            i = by_path.get((repo, paths.get(h.get("doc_id"))))
            if i is not None:
                ranked.append((float(h.get("rank") or 0), i))
    seen, out = set(), []
    for _r, i in sorted(ranked):
        if i not in seen:
            seen.add(i)
            out.append(i)
    return out


def _excluded(c: Candidate, stem: str, task_id: Optional[str]) -> bool:
    """The task's own files (itself, its addenda, its RESULT) and its own records are not its history."""
    if task_id and c.task_id == task_id:
        return True
    name = Path(c.path).stem if c.path else c.id.split(":", 1)[-1]
    return bool(stem) and name.startswith(stem)


def _before(c: Candidate, as_of: Optional[str]) -> bool:
    """A candidate the record held on `as_of` (a replay's registration date); every candidate when None. A candidate
    with no date is kept: an undated record cannot be placed, and dropping it would hide it from every replay."""
    return as_of is None or not c.date or c.date[:10] <= as_of


def recall(project_dir: Path, config: dict, task_text: str, *, task_stem: str = "",
           task_id: Optional[str] = None, use_served: Optional[bool] = None, as_of: Optional[str] = None,
           selection: Optional[dict] = None, pool: Optional[list] = None) -> Recall:
    """Retrieve, rank and return the task's history (RECALL-001 Part A step 1; SEL-060 Part B).

    Args:
        project_dir: The registering repository.
        config: Its parsed seldon.yaml (with a `recall:` block).
        task_text: The task file's text.
        task_stem: The task file's stem; its own files are excluded.
        task_id: The task's artifact id, when it has one; its own records are excluded.
        use_served: Override `recall.served.enabled` (the CLI's `--no-served`).
        as_of: `YYYY-MM-DD`: only what the record held that day (a replay, SEL-060 Part C); None for now.
        selection: Override `recall.selection` (a replay of one selection on a project configured for another).
        pool: The candidates, already read (a replay reads them once for many tasks); read here when None.

    Raises:
        RecallError: The project has no `recall:` block, or it is malformed.
    """
    s = settings(config, project_dir)
    if s is None:
        raise RecallError("seldon.yaml has no `recall:` block (RECALL-001)")
    if use_served is not None:
        s = Settings(**{**asdict(s), "served_enabled": bool(use_served)})
    sel = selection_of(selection) if selection is not None else s.selection
    repos = repositories(project_dir, config)
    notes: list[str] = []
    query = query_of(task_text)
    pool = candidates(repos, s, notes) if pool is None else pool
    cands = [c for c in pool if not _excluded(c, task_stem, task_id) and _before(c, as_of)]
    if sel is None or sel["mode"] == "lexical":
        hits = _lexical_hits(query, repos, cands, s, notes)
    else:
        hits = _touch_hits(Path(project_dir), next(iter(repos)), task_text, task_stem, query, cands, s, sel, notes,
                           as_of, frozenset({next(iter(repos)), *_declared(config)}))
    return Recall(query=query, hits=hits, notes=notes, repositories=repos)


def _hit(c: Candidate, score: float, shared: list, arms: list, why: str = "") -> Hit:
    return Hit(kind=c.kind, id=c.id, date=c.date, headline=c.headline, repo=c.repo, path=c.path, status=c.status,
               dead_end=c.dead_end, score=round(score, 6), shared_terms=list(shared)[:12], arms=arms, why=why)


def _lexical_hits(query: str, repos: dict, cands: list, s: Settings, notes: list) -> list:
    """RECALL-001's selection: BM25 above `min_shared_terms`, fused with the served arm by RRF."""
    lexical = bm25(tokens(query), cands, s)
    lex_rank = {i: (r, score, shared) for r, (i, score, shared) in enumerate(lexical, 1)
                if len(shared) >= s.min_shared_terms}
    served_order = served(query, repos, cands, s, notes) if query else []
    fused: dict[int, float] = {}
    arms: dict[int, list] = {}
    for i, (r, _score, _shared) in lex_rank.items():
        fused[i] = fused.get(i, 0.0) + 1.0 / (s.rrf_k + r)
        arms.setdefault(i, []).append("lexical")
    for r, i in enumerate(served_order, 1):
        fused[i] = fused.get(i, 0.0) + 1.0 / (s.rrf_k + r)
        arms.setdefault(i, []).append("served")
    shared_of = {i: sh for i, _sc, sh in lexical}
    order = sorted(fused, key=lambda i: (-fused[i], cands[i].id))[: s.top_n]
    return [_hit(cands[i], fused[i], shared_of.get(i, []), arms[i]) for i in order]


# ====================================================================== SEL-060: hits a session has reason to open

#: A task file's stem carries its code after the date: `2026-11-27_SEL-055_...` -> `SEL-055`, `..._SQ-050R_...`.
TASK_CODE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_([A-Za-z][A-Za-z0-9]*-\d+[A-Za-z]?)_")
#: What a task text cites: a task code or a decision id (`SEL-055`, `RECALL-002R`, `AD-031`, `AD-031-R3`, `R-266`).
CITE_RE = re.compile(r"(?<![\w-])([A-Z][A-Z0-9]*-\d+[A-Za-z]?(?:-R\d+)?)(?![\w-])")
#: A repository-relative file a task text names: at least one directory and an extension, or a bare file name with
#: an extension (resolved only when one tracked file has that name).
PATH_RE = re.compile(r"(?<![\w./@:-])((?:[\w.-]+/)*[\w-][\w.-]*\.[A-Za-z][A-Za-z0-9]{0,6})(?![\w/-])")
#: A note's base file is `<ID>_<slug>.md`; these mark its addenda and errata, which a citation of the note alone
#: does not name.
_NOT_BASE_NOTE_RE = re.compile(r"(?i)_(addendum|erratum)_")


def task_code(stem: str) -> Optional[str]:
    m = TASK_CODE_RE.match(stem or "")
    return m.group(1) if m else None


def cited(task_text: str) -> list[str]:
    """Every task code and decision id the text names, in order of first mention."""
    seen, out = set(), []
    for m in CITE_RE.finditer(task_text or ""):
        if m.group(1) not in seen:
            seen.add(m.group(1))
            out.append(m.group(1))
    return out


def citing_share(root: Path, as_of: Optional[str]) -> dict:
    """`{id: share of this repository's task files that cite it}`, over task files dated on or before `as_of`.

    A citation most tasks carry (a header's `DN-005`, the stop condition's `AD-037-R6`) is the template's, not the
    task's, and says nothing about what it will touch: the IDF argument (Sparck Jones 1972) applied to citations.
    """
    files = [p for p in (Path(root) / "cc_tasks").glob("*.md")
             if "_result" not in p.name.lower() and (as_of is None or _date_of(p.name) <= as_of)]
    df: Counter = Counter()
    for p in files:
        df.update(set(cited(p.read_text(encoding="utf-8", errors="replace"))))
    n = len(files) or 1
    return {k: v / n for k, v in df.items()}


def _git_lines(root: Path, *args: str) -> list[str]:
    import subprocess

    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise RecallError(f"git {' '.join(args[:2])} failed in {root}: {r.stderr.strip()[:200]}")
    # Not `splitlines()`: it also splits at \x1c-\x1e, and the log's record separator is \x1e.
    return r.stdout.split("\n")


def _noise(path: str, globs: tuple) -> bool:
    import fnmatch

    return any(fnmatch.fnmatchcase(path, g) for g in globs)


def changes_by_task(root: Path, codes: set, noise: tuple, as_of: Optional[str]) -> dict:
    """`{task code: {repository-relative file}}`: what each task's commits changed, from `git log` of HEAD.

    A commit belongs to the first known task code in its subject (`SEL-055 Part C: ...`, `feat(SEL-054): ...`):
    the repository's convention, and how a dispatched task's commits reach main. Paths matching `noise` (the event
    store, task files, register records, handoffs) are changed by every task and say nothing about this one.
    """
    args = ["log", "HEAD", "--format=%x1e%s", "--name-only", "--no-renames"]
    if as_of:
        args.append(f"--until={as_of} 23:59:59")
    out: dict = {}
    current = None
    for line in _git_lines(root, *args):
        if line.startswith("\x1e"):
            current = next((m.group(1) for m in CITE_RE.finditer(line[1:]) if m.group(1) in codes), None)
            continue
        line = line.strip()
        if current and line and not _noise(line, noise):
            out.setdefault(current, set()).add(line)
    return out


def touched(root: Path, task_text: str, cites: list, decision_paths: dict) -> dict:
    """`{repository-relative file: why}`: the files the task names, the base note of each note it cites
    (`AD-038` -> `docs/design/AD-038_*.md`), and the note holding each decision record it cites."""
    tracked = [ln for ln in _git_lines(root, "ls-files") if ln]
    tracked_set = set(tracked)
    by_name: dict = {}
    for f in tracked:
        by_name.setdefault(f.rsplit("/", 1)[-1], []).append(f)
    out: dict = {}
    for m in PATH_RE.finditer(task_text or ""):
        tok = m.group(1).lstrip("./")
        if tok in tracked_set:
            out.setdefault(tok, f"the task names {tok}")
        elif "/" not in tok and len(by_name.get(tok, [])) == 1:
            out.setdefault(by_name[tok][0], f"the task names {tok}")
    for c in cites:
        if c in decision_paths and decision_paths[c] in tracked_set:
            out.setdefault(decision_paths[c], f"the task cites {c}")
            continue
        for f in tracked:
            name = f.rsplit("/", 1)[-1]
            if name.startswith(f"{c}_") and name.endswith(".md") and not _NOT_BASE_NOTE_RE.search(name):
                out.setdefault(f, f"the task cites {c}")
    return out


def _code_parts(code: str) -> tuple[str, int]:
    """`SEL-045R` -> (`SEL`, 45): a task code's series and its number (a letter suffix is a re-filing, same number)."""
    prefix, _, rest = code.partition("-")
    return prefix.upper(), int(re.match(r"\d+", rest).group(0))


def _clip_list(items: list, n: int = 2) -> str:
    return ", ".join(items[:n]) + (f" (+{len(items) - n} more)" if len(items) > n else "")


def _touch_hits(root: Path, own_repo: str, task_text: str, task_stem: str, query: str, cands: list, s: Settings,
                sel: dict, notes: list, as_of: Optional[str], history: frozenset) -> list:
    """SEL-060 Part B: hits chosen by what the task will touch and what it cites, before shared words.

    In order, each stage adding only what the earlier ones did not: (0) the RESULT of the latest earlier task of the
    same code prefix in this repository, at most `max_previous_hits` (SEL-061, AD-031-R8; absent is 0); (1) the
    RESULTs, dead ends and decision records the task cites; (2) the RESULTs of earlier tasks whose commits changed a file the task names or a note it cites,
    a file changed by more than `max_tasks_per_file` tasks saying nothing (the event store, the CLI's hub); (3) Issues
    whose text names such a file or a cited id; (4) a kept or superseded task of the same code prefix in the last
    `dead_end_days`, with its reason, when it shares a file or `lexical_min_shared_terms` of its kind; (5) lexical
    hits, only of kinds whose threshold is set and only above it. Fewer when few are strong; none is allowed.
    `history` names this repository and its `decisions.repositories`, whose tasks its commit subjects are read for.
    """
    own_code = task_code(task_stem)
    share = citing_share(root, as_of)
    boiler = sorted(c for c in cited(task_text) if share.get(c, 0.0) > sel["max_citing_share"])
    if boiler:
        notes.append(f"cited by more than {sel['max_citing_share']:.0%} of this repository's tasks, so not a reason: "
                     f"{', '.join(boiler)}")
    cites = [c for c in cited(task_text) if c != own_code and c not in boiler]
    code_of = {i: task_code(Path(c.path).stem if c.path else c.id.split(":", 1)[-1]) for i, c in enumerate(cands)}
    by_code: dict = {}
    for i, code in code_of.items():
        if code and cands[i].kind in ("result", "worktree_kept", "superseded"):
            by_code.setdefault(code, []).append(i)
    for v in by_code.values():
        # This repository's own first, then its declared siblings' (SEL-370): `REVIEW-005` is a task of five
        # repositories, and a citation, or a commit in this one's history, means this one's.
        v.sort(key=lambda i: (cands[i].repo != own_repo, cands[i].repo not in history, cands[i].kind != "result",
                              cands[i].id))
    # Whose tasks this repository's commits are read for: a repository only the shared list names adds candidates, never
    # a count against a file (`max_tasks_per_file`), so stage 2 and stage 4 answer as they did without it (SEL-370).
    known = {code for code, idx in by_code.items() if cands[idx[0]].repo in history}
    decision_by_local = {}
    for i, c in enumerate(cands):
        if c.kind in ("decision", "catch"):
            decision_by_local.setdefault(c.id.split(":", 1)[-1], []).append(i)
    lexical = {i: shared for i, _score, shared in bm25(tokens(query), cands, s)}
    chosen: dict = {}

    def take(i: int, score: float, arm: str, why: str):
        if i not in chosen and len(chosen) < s.top_n:
            chosen[i] = _hit(cands[i], score, lexical.get(i, []), [arm], why)

    # (0) SEL-061 (AD-031-R8): the RESULT of the latest earlier task of the same series in this repository, first.
    # SEL-061 Part B: sessions not handed it opened it 20.6% of the time (n 637), cited hits handed were opened 17.8%
    # (n 3,810) and file-history hits 5.0% (n 398); replayed after the cited stage it got 3 slots in factory's 30
    # tasks, whose OODA lists fill with citations. Only the latest one: the stage does not reach further back. One the
    # task cites is labelled as cited, its stronger reason.
    if own_code and sel["max_previous_hits"]:
        prefix, own_num = _code_parts(own_code)
        series = []
        for code, idx in by_code.items():
            p, n = _code_parts(code)
            if p != prefix or n >= own_num:
                continue
            res = [i for i in idx if cands[i].kind == "result" and cands[i].repo == own_repo]
            if res:
                series.append((n, code, res[0]))
        for _n, code, i in sorted(series, reverse=True)[: sel["max_previous_hits"]]:
            if code in cites:
                take(i, 1.0, "cited", f"the task cites {code}")
            else:
                take(i, 1.0, "previous", f"{code} is the latest earlier {prefix} task with a RESULT")
    # (1) what the task cites
    decision_paths = {}
    for c in cites:
        for i in by_code.get(c, [])[:1]:
            take(i, 1.0, "cited", f"the task cites {c}")
        for i in decision_by_local.get(c, []):
            take(i, 1.0, "cited", f"the task cites {c}")
            if cands[i].path and cands[i].repo == own_repo:
                decision_paths[c] = cands[i].path
    # (2) earlier tasks that changed the same files
    try:
        touch = touched(root, task_text, cites, decision_paths)
        changes = changes_by_task(root, known, tuple(sel["noise_paths"]), as_of) if touch else {}
    except RecallError as exc:
        notes.append(f"file history not read: {exc}")
        touch, changes = {}, {}
    n_tasks = len(changes) or 1
    per_file: dict = {}
    for code, files in changes.items():
        for f in files:
            per_file.setdefault(f, set()).add(code)
    specific = {f for f in touch if 0 < len(per_file.get(f, ())) <= sel["max_tasks_per_file"]}
    scored = []
    for code, files in changes.items():
        if code == own_code or code not in by_code:
            continue
        shared = sorted(files & specific, key=lambda f: len(per_file[f]))
        if shared:
            score = sum(math.log(1.0 + n_tasks / len(per_file[f])) for f in shared)
            scored.append((score, cands[by_code[code][0]].date, code, shared))
    # Most specific first; the newer of two equal ones (a later task supersedes an earlier reading of the file).
    scored.sort(key=lambda r: (-r[0], "".join(chr(0x10FFFF - ord(ch)) for ch in (r[1] or "")), r[2]))
    taken = 0
    for score, _date, code, shared in scored:
        if taken >= sel["max_file_hits"]:
            break
        i = by_code[code][0]
        if i in chosen:
            continue
        take(i, score, "files", f"{code} changed {_clip_list(shared)}")
        taken += 1
    # (3) Issues that name those files or the cited ids
    # A cited note (`AD-038`) is not a needle: dozens of Issues name a governing note in passing. A cited task or
    # record is: an Issue naming it was raised about it.
    names = [(f, f) for f in specific] + [(c, c) for c in cites if c in by_code or c in decision_by_local]
    issue_rows = []
    for i, c in enumerate(cands):
        if c.kind != "issue":
            continue
        found = [label for needle, label in names if needle in c.text]
        if found:
            issue_rows.append((len(found), c.date, i, found))
    # Most names first, then newest.
    issue_rows.sort(key=lambda r: (r[0], r[1] or "", -r[2]), reverse=True)
    for _n, _date, i, found in issue_rows[: sel["max_issue_hits"]]:
        take(i, float(_n), "issue_names", f"names {_clip_list(found)}")
    # (4) a recent dead end of the same kind of task
    if own_code:
        prefix = own_code.split("-", 1)[0]
        floor = _days_before(as_of, sel["dead_end_days"])
        for i, c in enumerate(cands):
            if c.kind not in DEAD_END_KINDS or not c.date or c.date[:10] < floor:
                continue
            code = code_of.get(i)
            if not code or code.split("-", 1)[0] != prefix:
                continue
            shares_file = bool(changes.get(code, set()) & specific) or any(f in c.text for f in specific)
            # Its own kind's threshold (SEL-063, REVIEW-001 F-24): `null` there means shared words are no reason.
            need = sel["lexical_min_shared_terms"].get(c.kind)
            if shares_file or (need and len(lexical.get(i, [])) >= need):
                what = "was kept" if c.kind == "worktree_kept" else "was superseded"
                take(i, 1.0, "dead_end", f"{code} {what} on {c.date}: {_clip(c.reason or 'no reason recorded', 80)}")
    # (5) lexical, above each kind's threshold
    for i, shared in sorted(lexical.items(), key=lambda kv: (-len(kv[1]), cands[kv[0]].id)):
        need = sel["lexical_min_shared_terms"].get(cands[i].kind)
        if need and len(shared) >= need:
            take(i, float(len(shared)), "lexical", f"shares {len(shared)} terms with the task: {', '.join(shared[:4])}")
    return list(chosen.values())


def _days_before(as_of: Optional[str], days: int) -> str:
    from datetime import date, timedelta

    day = date.fromisoformat(as_of) if as_of else date.today()
    return (day - timedelta(days=days)).isoformat()


# ============================================================================================ the outputs

def render(r: Recall) -> str:
    """The registration output's `Recall:` block (Part A step 2)."""
    lines = []
    if not r.hits:
        lines.append("Recall: none (no prior RESULT, issue, decision or dead end in "
                     f"{', '.join(r.repositories) or 'any repository'} matches this task)")
    else:
        lines.append(f"Recall: {len(r.hits)} hit(s) from the history of {', '.join(r.repositories)}:")
        lines.extend(h.line() for h in r.hits)
    lines.extend(f"  (note: {n})" for n in r.notes)
    return "\n".join(lines)


#: The launch prompt's preamble. Protocol text, not a tunable: it states the obligation Part B measures.
PROMPT_HEAD = ("Recall (RECALL-001): registration searched the repositories' own history for this task. Read these "
               "before CLAUDE.md. Your RESULT must carry a line `Recall used: <ids of the hits below that changed "
               "your approach>` or `Recall used: none`; `seldon cc complete` refuses a RESULT without it.")


def prompt_block(payload: Optional[dict]) -> str:
    """The text put ahead of the dispatch line, from a `recall_listed` payload; empty for a task registered without one."""
    if not payload:
        return ""
    hits = [Hit(**h) for h in payload.get("hits") or []]
    body = "\n".join(h.line() for h in hits) if hits else "  Recall: none"
    return f"{PROMPT_HEAD}\n{body}\n\n"


def listed(events: Iterable[dict], task_id: str) -> Optional[dict]:
    """The newest `recall_listed` payload for a task, or None."""
    found = None
    for e in events:
        if e.get("event_type") == EVENT_LISTED and (e.get("payload") or {}).get("task_id") == task_id:
            found = e["payload"]
    return found


def listed_ids(events: Iterable[dict], task_id: str) -> set:
    """Every hit id any `recall_listed` record of the task listed."""
    return {h["id"] for e in events if e.get("event_type") == EVENT_LISTED
            and (e.get("payload") or {}).get("task_id") == task_id
            for h in (e["payload"].get("hits") or [])}


def pushed_ids(events: Iterable[dict], task_id: str) -> set:
    """SEL-249: every lesson id the context manager pushed to the task's sessions, the union of its two pushes
    (SEL-246): the sections at launch (`dispatch_launched.context.source_ids`) and the reader at a failed call
    (`recall_pushed.lessons[].lesson_id`). Empty for a task launched before SEL-246 or with no command set."""
    from seldon.core.dispatch import EVENT_LAUNCHED

    out: set = set()
    for e in events:
        p = e.get("payload") or {}
        if p.get("task_id") != task_id:
            continue
        if e.get("event_type") == EVENT_LAUNCHED:
            out.update(i for i in ((p.get("context") or {}).get("source_ids") or []) if isinstance(i, str) and i)
        elif e.get("event_type") == EVENT_PUSHED:
            out.update(x["lesson_id"] for x in (p.get("lessons") or [])
                       if isinstance(x, dict) and isinstance(x.get("lesson_id"), str) and x["lesson_id"])
    return out


def task_prompt_block(project_dir: Path, task_id: Optional[str], context: Optional[dict] = None) -> str:
    """The launch prompt's Recall block for a task, read from the event store (empty when none was recorded), then
    the context manager's sections from this launch's `context_launch` record (SEL-246; none when it gave none)."""
    from seldon.core.events import read_events

    recall_block = prompt_block(listed(read_events(Path(project_dir)), task_id)) if task_id else ""
    return recall_block + context_block(context)


# ================================================================ SEL-246: the context manager's thin caller

def context_settings(config: dict) -> Optional[dict]:
    """`{command, timeout_s}` from THIS repository's own `recall:` block, or None when it sets no command.

    Read from the block as written, never through a `ref:` (`resolve_block`): DN-029 section 2 sets the command in each
    repository's own seldon.yaml, and the request names the launching repository, so a block that references seldon's
    does not start calling the unit until its own key is filed.

    Raises:
        RecallError: The command is not a string, or its timeout is missing or not a positive number.
    """
    block = (config or {}).get("recall")
    if not isinstance(block, dict) or block.get(CONTEXT_COMMAND_KEY) in (None, ""):
        return None
    command = block[CONTEXT_COMMAND_KEY]
    if not isinstance(command, str) or not command.strip():
        raise RecallError(f"seldon.yaml recall.{CONTEXT_COMMAND_KEY} must be a command line (a string), "
                          f"got {command!r}")
    raw = block.get(CONTEXT_TIMEOUT_KEY)
    try:
        timeout_s = float(raw)
    except (TypeError, ValueError):
        timeout_s = 0.0
    if isinstance(raw, bool) or timeout_s <= 0:
        raise RecallError(f"seldon.yaml recall.{CONTEXT_TIMEOUT_KEY} must be a positive number of seconds beside "
                          f"recall.{CONTEXT_COMMAND_KEY}, got {raw!r}")
    return {"command": command, "timeout_s": timeout_s}


def _first_line(text) -> Optional[str]:
    if isinstance(text, bytes):
        text = text.decode("utf-8", errors="replace")
    for ln in (text or "").splitlines():
        if ln.strip():
            return _clip(ln.strip(), CONTEXT_STDERR_CHARS)
    return None


def _str_list(v) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def _shape_error(out) -> Optional[str]:
    """What is wrong with the unit's printed JSON against FAC-426's shape, or None when it is that shape."""
    if not isinstance(out, dict):
        return "the output is not a JSON object"
    sections = out.get("sections")
    if not isinstance(sections, list):
        return "`sections` is not a list"
    for i, s in enumerate(sections):
        if not isinstance(s, dict) or not isinstance(s.get("heading"), str) or not s["heading"].strip():
            return f"section {i} has no `heading`"
        if not _str_list(s.get("lines")) or not _str_list(s.get("source_ids")):
            return f"section {i}'s `lines` and `source_ids` must be lists of strings"
    reader = out.get("reader_command")
    if reader is not None:
        if not _str_list(reader) or not reader or not all(reader):
            return "`reader_command` is not a non-empty list of arguments"
        if not isinstance(out.get("pushes"), str) or not out["pushes"]:
            return "`reader_command` is given with no `pushes` path to fold after the session"
    return None


def context_launch(config: dict, *, task_file: Path, repository: str, session_log_dir: Path, cwd: Path) -> dict:
    """Run `recall.context_command` once for a launch and return what the launch prints, places and records.

    Unset: `{context_command: unset}`. Run: the command, its `exit`, `wall_s` and either the unit's `sections`,
    `source_ids`, `reader_command`, `index` and `pushes`, or an `error` with the first line of its `stderr`. A command
    that cannot start, times out, exits non-zero or prints what is not the unit's shape gives no section and no reader;
    it never raises and never stops the launch (DN-029 section 1: a sensor, never a stop), and nothing falls back.
    """
    import json
    import shlex
    import subprocess
    import time

    try:
        cs = context_settings(config)
    except RecallError as exc:
        return {"context_command": config["recall"].get(CONTEXT_COMMAND_KEY), "exit": None, "error": str(exc)}
    if cs is None:
        return {"context_command": CONTEXT_UNSET}
    rec = {"context_command": cs["command"], "session_log_dir": str(session_log_dir)}
    request = {"task_file": str(Path(task_file).resolve()), "moment": CONTEXT_MOMENT, "repository": repository,
               "session_log_dir": str(session_log_dir)}
    started = time.monotonic()
    try:
        r = subprocess.run(shlex.split(cs["command"]), input=json.dumps(request), capture_output=True, text=True,
                           timeout=cs["timeout_s"], cwd=str(cwd))
    except subprocess.TimeoutExpired as exc:
        return {**rec, "exit": None, "wall_s": round(time.monotonic() - started, 3),
                "error": f"timed out after {cs['timeout_s']:g} s (recall.{CONTEXT_TIMEOUT_KEY})",
                "stderr": _first_line(exc.stderr)}
    except (OSError, ValueError) as exc:
        return {**rec, "exit": None, "error": f"could not start: {type(exc).__name__}: {exc}"}
    rec.update(exit=r.returncode, wall_s=round(time.monotonic() - started, 3))
    if r.returncode != 0:
        return {**rec, "error": f"exited {r.returncode}", "stderr": _first_line(r.stderr)}
    try:
        out = json.loads(r.stdout)
    except json.JSONDecodeError as exc:
        return {**rec, "error": f"printed what is not the unit's JSON shape: not JSON ({exc})",
                "stderr": _first_line(r.stderr)}
    wrong = _shape_error(out)
    if wrong:
        return {**rec, "error": f"printed what is not the unit's JSON shape: {wrong}", "stderr": _first_line(r.stderr)}
    sections = [{"heading": s["heading"], "lines": s["lines"], "source_ids": s["source_ids"]}
                for s in out["sections"]]
    return {**rec, "sections": sections, "source_ids": [i for s in sections for i in s["source_ids"]],
            "reader_command": out.get("reader_command"), "index": out.get("index"), "pushes": out.get("pushes")}


def context_event_fields(ctx: Optional[dict]) -> dict:
    """What `dispatch_launched.context` records of a launch's call: everything but the sections' lines, which are the
    prompt's (their ids are `source_ids`)."""
    return {k: v for k, v in (ctx or {"context_command": CONTEXT_UNSET}).items() if k != "sections"}


def context_block(ctx: Optional[dict]) -> str:
    """The unit's sections as the launch prompt prints them, each heading then its lines, in the unit's order."""
    out = []
    for s in (ctx or {}).get("sections") or []:
        out.append(s["heading"] + "\n" + "".join(f"  {ln}\n" for ln in s["lines"]) + "\n")
    return "".join(out)


def reader_argv(ctx: Optional[dict]) -> Optional[list]:
    """The unit's `reader_command` when the launch returned one (a hook to place), else None."""
    return list((ctx or {}).get("reader_command") or []) or None


#: The push-file fields `recall_pushed` keeps of each push and each re-hit (FAC-426's reader writes them).
PUSH_FIELDS = ("lesson_id", "at", "hook_event", "key", "session_id", "tool_name", "tool_use_id")
#: The read-failure fields it keeps, grouped under the failure's `what`.
FAILURE_FIELDS = ("at", "path", "detail", "hook_event", "session_id", "tool_use_id")


def fold_pushes(ctx: Optional[dict], *, task_id: str, child_session_id: Optional[str]) -> Optional[dict]:
    """The `recall_pushed` payload for a launch that placed the unit's reader, or None for one that placed none.

    One record per session: the lessons pushed with their times and event, the re-hits (SEL-250: a `record: rehit`
    line, which factory's reader writes at each later match of a key whose lesson it already pushed in the session,
    DN-029 H1) kept with a push's fields as `rehit` and counted as `rehits`, and the reader's failure lines by kind
    (`what`). A push file that does not exist is zero pushes (the reader writes one only when it pushes or fails); a
    line that is not a JSON object is kept as `push_line_unreadable`, an unreadable file as `push_file_unreadable`.
    """
    import json

    if not reader_argv(ctx) or not (ctx or {}).get("pushes"):
        return None
    path = Path(ctx["pushes"])
    lessons, rehits, failures = [], [], {}
    present = path.is_file()
    if present:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            failures.setdefault("push_file_unreadable", []).append({"path": str(path), "detail": str(exc)})
            text = ""
        for ln in text.splitlines():
            if not ln.strip():
                continue
            try:
                row = json.loads(ln)
            except json.JSONDecodeError:
                row = None
            if not isinstance(row, dict):
                failures.setdefault("push_line_unreadable", []).append({"line": _clip(ln, CONTEXT_STDERR_CHARS)})
            elif row.get("record") == "push":
                lessons.append({k: row.get(k) for k in PUSH_FIELDS})
            elif row.get("record") == "rehit":
                rehits.append({k: row.get(k) for k in PUSH_FIELDS})
            elif row.get("record") == "read_failure":
                failures.setdefault(str(row.get("what") or "unnamed"), []).append(
                    {k: row.get(k) for k in FAILURE_FIELDS})
            else:
                failures.setdefault("unknown_record", []).append({"line": _clip(ln, CONTEXT_STDERR_CHARS)})
    return {"task_id": task_id, "child_session_id": child_session_id, "pushes_file": str(path),
            "pushes_file_present": present, "pushed": len(lessons), "lessons": lessons, "rehits": len(rehits), "rehit": rehits,
            "failures": failures}


def record_listed(project_dir: Path, r: Recall, *, task_id: str, source_file: str, actor: str,
                  session_id: Optional[str]) -> dict:
    from seldon.core.events import append_event, make_event

    payload = {"task_id": task_id, "source_file": source_file, **r.as_payload()}
    append_event(Path(project_dir), make_event(EVENT_LISTED, actor, "accepted", payload, session_id=session_id))
    return payload


# ============================================================================================ the measure

def used_value(text: str) -> Optional[str]:
    """The value of the RESULT's last `Recall used:` line, or None when it has none."""
    found = None
    for m in USED_LINE_RE.finditer(text or ""):
        found = m.group("value").strip().strip("*").strip()
    return found


def _named_ids(v: str, ids: set) -> list[str]:
    return sorted(i for i in ids if re.search(r"(?<![\w:.-])" + re.escape(i) + r"(?![\w-])", v))


def parse_used(value: str, allowed: set, pushed: set = frozenset()) -> dict:
    """The fields a `Recall used:` value gives its `recall_used` record: `used`, the listed hit ids it names (`[]`
    for `none`), and, only for a task the context manager pushed lessons to (SEL-249), `used_pushed`, the pushed
    lesson ids it names. An id both listed and pushed is in both. `used` keeps RECALL-001's meaning (listed hits
    only) so its series stays comparable; a task with no pushes gets exactly the record it got before.

    Raises:
        RecallError: The value is empty, or names neither a listed hit nor a pushed lesson and is not `none`.
    """
    v = (value or "").strip()
    if not v:
        raise RecallError("the `Recall used:` line is empty; write the ids of the hits that changed the approach, "
                          "or `none`")
    out: dict = {"used": []}
    if pushed:
        out["used_pushed"] = []
    if re.match(r"(?i)none\b", v):
        return out
    out["used"] = _named_ids(v, allowed)
    if pushed:
        out["used_pushed"] = _named_ids(v, pushed)
    if not out["used"] and not out.get("used_pushed"):
        listed_text = ', '.join(sorted(allowed)) or '(none: write `Recall used: none`)'
        if not pushed:
            raise RecallError(f"`Recall used: {_clip(v, 120)}` names no hit registration listed for this task; "
                              f"the listed ids are: {listed_text}")
        raise RecallError(f"`Recall used: {_clip(v, 120)}` names no hit registration listed for this task and no "
                          f"lesson the context manager pushed to it; the listed ids are: {listed_text}; the pushed "
                          f"ids are: {', '.join(sorted(pushed))}")
    return out


def used_for_completion(project_dir: Path, task_path: Path, task_id: str) -> Optional[dict]:
    """What `seldon cc complete` records for a task that was registered with a Recall list, or None for one without.

    Raises:
        RecallError: The RESULT has no `Recall used:` line, or the line is refused by :func:`parse_used`.
    """
    from seldon.core.events import read_events

    events = read_events(Path(project_dir))
    if listed(events, task_id) is None:
        return None
    sibling = task_path.with_name(f"{task_path.stem}_RESULT.md")
    candidates_ = [sibling] if sibling.is_file() else []
    candidates_.append(task_path)
    value, where = None, None
    for p in candidates_:
        value = used_value(p.read_text(encoding="utf-8", errors="replace"))
        if value is not None:
            where = p
            break
    if value is None:
        raise RecallError(f"the RESULT carries no `Recall used:` line (RECALL-001 Part B). This task was registered "
                          f"with a Recall list; add `Recall used: <ids that changed the approach>` or "
                          f"`Recall used: none` to {sibling.name} (or to the task file's findings)")
    fields = parse_used(value, listed_ids(events, task_id), pushed_ids(events, task_id))
    try:
        rel = where.resolve().relative_to(Path(project_dir).resolve()).as_posix()
    except ValueError:
        rel = str(where)
    return {"task_id": task_id, "used": fields["used"], "result_path": rel, "missing": False,
            **({"used_pushed": fields["used_pushed"]} if "used_pushed" in fields else {})}


def record_used(project_dir: Path, payload: dict, *, actor: str, session_id: Optional[str]) -> None:
    from seldon.core.events import append_event, make_event

    append_event(Path(project_dir), make_event(EVENT_USED, actor, "accepted", payload, session_id=session_id))


def used_at_merge(project_dir: Path, task_id: str, result_rel: str) -> Optional[dict]:
    """The dispatcher's reading of a merged RESULT (it completes worktree tasks, not `cc complete`).

    A merge is never refused on it: the reading is recorded with `missing` or `refused` set, so the chart counts a
    RESULT that skipped the line rather than losing it. None for a task registered without a Recall list.
    """
    from seldon.core.events import read_events

    events = read_events(Path(project_dir))
    if listed(events, task_id) is None:
        return None
    p = Path(project_dir) / result_rel
    value = used_value(p.read_text(encoding="utf-8", errors="replace")) if p.is_file() else None
    row = {"task_id": task_id, "result_path": result_rel, "used": None, "missing": value is None}
    pushed = pushed_ids(events, task_id)
    if pushed:
        row["used_pushed"] = None
    if value is not None:
        try:
            row.update(parse_used(value, listed_ids(events, task_id), pushed))
        except RecallError as exc:
            row["refused"] = str(exc)
    return row


def chart(events: list, catches: list) -> dict:
    """Part B and C's weekly series.

    Rows by the ISO week a task was first listed: `registered` (tasks with a `recall_listed` record), `with_hits`
    (at least one hit), `results_read` (a `recall_used` record exists, from `cc complete` or the merge), `used` (the
    RESULT names at least one listed hit). Catches by the ISO week of the record's date, per class.
    """
    from seldon.core.toil import week_of

    first: dict = {}
    for e in events:
        if e.get("event_type") == EVENT_LISTED:
            p = e.get("payload") or {}
            if p.get("task_id") and p["task_id"] not in first:
                first[p["task_id"]] = (week_of(e["timestamp"]), bool(p.get("hits")))
    used: dict = {}
    for e in events:
        if e.get("event_type") == EVENT_USED:
            p = e.get("payload") or {}
            used[p.get("task_id")] = p.get("used")
    weeks: dict = {}
    for tid, (w, has) in first.items():
        row = weeks.setdefault(w, {"week": w, "registered": 0, "with_hits": 0, "results_read": 0, "used": 0})
        row["registered"] += 1
        row["with_hits"] += int(has)
        if tid in used:
            row["results_read"] += 1
            row["used"] += int(bool(used[tid]))
    cw: dict = {}
    for c in catches:
        w = week_of(f"{c['date']}T00:00:00Z")
        row = cw.setdefault(w, {"week": w, "total": 0, "by_class": {}})
        row["total"] += 1
        row["by_class"][c["class"]] = row["by_class"].get(c["class"], 0) + 1
    return {"weeks": [weeks[w] for w in sorted(weeks)], "catches": [cw[w] for w in sorted(cw)]}


#: A catch's class is the chart's series key, so it is one lowercase identifier (`numerical_instability`).
CATCH_CLASS_RE = re.compile(r"^[a-z][a-z0-9_]*$")
CATCH_PREFIX = "CATCH-"


def resolve_task(project_dir: Path, ref: str) -> tuple[str, str]:
    """`(artifact id, source_file)` of the one ResearchTask `ref` names: its task file's path, its stem, its id or an
    id prefix (eight characters or more), read from the event store.

    Raises:
        RecallError: `ref` names no registered task, or more than one.
    """
    from seldon.core.events import read_events

    ref = (ref or "").strip()
    p = Path(ref)
    rel = ref
    if p.is_absolute():
        try:
            rel = p.resolve().relative_to(Path(project_dir).resolve()).as_posix()
        except ValueError:
            rel = ref
    tasks = {aid: a for aid, a in _fold_artifacts(read_events(Path(project_dir))).items()
             if a["type"] == "ResearchTask"}
    found = [(aid, a["props"].get("source_file") or "") for aid, a in tasks.items()
             if (a["props"].get("source_file") or "") == rel
             or (a["props"].get("source_file") and Path(a["props"]["source_file"]).stem == ref)
             or (len(ref) >= 8 and aid.startswith(ref))]
    if len(found) != 1:
        raise RecallError(f"{ref!r} names {'no' if not found else len(found)} registered ResearchTask(s); name the "
                          f"task by its file, its stem or its id")
    return found[0]


def operator_catch_record(project_dir: Path, config: dict, task_ref: str, catch_class: str, text: str) -> dict:
    """The decision record for one operator catch (Part C): `kind: catch`, bound to the task, binding nothing.

    The source is the task file's title line, so the record carries the task's own bytes (AD-033-R3) and its
    sha256 at the moment of the catch; the rationale is the task file. The statement is what the operator saw.

    Raises:
        RecallError: An empty text, a class that is not one identifier, or a task that does not resolve.
    """
    from seldon.core import decisions as dr

    if not (text or "").strip():
        raise RecallError("an operator catch states what he saw (--text)")
    if not CATCH_CLASS_RE.match(catch_class or ""):
        raise RecallError(f"--class {catch_class!r} must be one lowercase identifier (e.g. numerical_instability): "
                          f"it is the chart's series key")
    s = dr.settings(project_dir, config)
    if s is None:
        raise RecallError("this project declares no decision register (seldon.yaml `decisions:`)")
    task_id, source_file = resolve_task(project_dir, task_ref)
    path = Path(project_dir) / source_file
    if not path.is_file():
        raise RecallError(f"task {task_id[:8]}'s file {source_file} does not exist")
    lines = path.read_text(encoding="utf-8").splitlines()
    n = next((i for i, ln in enumerate(lines, 1) if ln.strip()), None)
    if n is None:
        raise RecallError(f"{source_file} is empty; a catch's source is the task file's title line")
    # SEL-359: the next number over every open checkout, not a count of this one's.
    return {"id": f"{s.repository}:{dr.next_id(dr.Universe(s), CATCH_PREFIX, width=3)}", "kind": "catch", "status": "accepted",
            "statement": " ".join(text.split()), "catch_class": catch_class, "task": task_id,
            "source": {"path": source_file, "lines": [n, n], "text": lines[n - 1]},
            "scope": [s.repository], "rationale": {"path": source_file}, "review_only": "rationale"}


def catches(project_dir: Path, config: dict) -> list[dict]:
    """Every operator catch in this repository's register: `[{id, date, class, task}]`."""
    from seldon.core import decisions as dr

    s = dr.settings(project_dir, config)
    if s is None:
        return []
    reg = dr.Register(s.repository, s.root, s.register_dir)
    if not reg.exists():
        return []
    return [{"id": r.id, "date": str(r.get("date")), "class": r.get("catch_class"), "task": r.get("task")}
            for r in dr.fold(reg.events()).values() if r.get("kind") == "catch"]

