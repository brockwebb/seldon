"""A task that answers a consumer's filing files its own return task in the consumer's repository (AD-036-R16, SEL-013R).

**Why this exists.** Four hazbrief filings into squiddy were answered by squiddy tasks whose RESULTs ended "For
hazbrief: paste these steps". The answer went back through the operator's clipboard, and a Desktop then wrote
hazbrief HB-63 and HB-64 and ai-readiness-kg's re-pin task by hand. The dispatcher already crossed repositories
(AD-034-R12 pushes there; AD-036-R12 registers a filing there). The return path did not exist as a rule.

**The rule, in three parts, and when a return is a session.**

1. A task that answers a filing from another repository carries ``**Answers:** <repo>:<ref>``. Registration resolves
   the ref in that repository's graph and refuses one that does not resolve (``answers_unresolved``), and records the
   resolved filing on the task (``answers_external``).
2. ``seldon cc complete`` refuses such a task (``return_unfiled``) until a return task exists in the consumer's
   ``cc_tasks/``, registered in its graph and committed in its repository. The return names the answering task in its
   ``**Returns:**`` header, which is how it is found.
3. ``seldon cc return`` writes that file from the RESULT's ``For <consumer>`` section and registers it there through
   the one registrar (``register_task_file``, AD-036-R12), numbered by the consumer's own allocator (AD-038-R13).
   The dispatcher's finish step runs the same writer when the session did not.

SEL-284 (AD-036-R64, R65): a return whose consumer has nothing to do is closed at filing and starts no session (the
section says `Nothing to build`, or every filing answered says `Reply wanted: no` and the section names no `Edit
needed`). A return waits on its producer and on what its section names, never on the consumer's latest open task.

**Prior art.** This is Request-Reply with a Return Address and a Correlation Identifier (Hohpe and Woolf, *Enterprise
Integration Patterns*, 2003, chapters "Request-Reply", "Return Address", "Correlation Identifier"): the request says
where the reply goes, and the reply carries the id of the request it answers so the requester can match it. Here the
``Answers:`` header is the correlation identifier and its qualifier is the return address; the return's ``Returns:``
header is the reply's correlation id, pointing back at the answering task. The departure: the reply is not a message
on a channel but a task file in the requester's own queue, held to the requester's own admission checks, because the
requester's dispatcher is what acts on it. Internal: cross-project waits (AD-038-R8, ``seldon.core.cross_project``)
resolve a ``<project>:<ref>`` in the other graph the same way, and this module uses that resolver.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

# The answering task's header is parsed by the dispatcher's static checks; one grammar, read by both.
from seldon.core import review_findings as RF
from seldon.core.dispatch import (
    AFTER_UNRESOLVED, ANSWERS_GRAMMAR, ANSWERS_UNRESOLVED, DISPATCH_UNPARSABLE, HEADER_AFTER, HEADER_ANSWERS,
    HEADER_DISPATCH, HEADER_KIND, HEADER_LAYER, HEADER_REPLY, KIND_UNPARSABLE, PARTS_UNDECLARED, _header_value,
    header_hits, parse_after, parse_answers, parse_reply,
)

#: The return task's header naming the answering task: `<producer>:<artifact_id> (<token>)`.
HEADER_RETURNS = "Returns"

#: The ResearchTask property registration records the resolved filing in (`seldon/domain/research.yaml`).
PROPERTY = "answers_external"

#: SEL-082 (REVIEW-006 F-02): the properties a filing closed by a return carries, naming what closed it, as W3C PROV-O's
#: `prov:wasInvalidatedBy` names the activity that ended an entity. `closed_by_return` is the return task's file as
#: `<consumer>:<cc_tasks/...md>`; `closed_by_task` is the answering task as `<producer>:<artifact_id>`. A filing named
#: after its return was filed (`seldon cc return --answers`, AD-036-R36) is closed by a return whose text does not
#: mention it, so without these the graph could not say which return closed it.
CLOSED_BY_RETURN = "closed_by_return"
CLOSED_BY_TASK = "closed_by_task"

#: `cc complete`'s refusal code, and the dispatcher's block reason, when no return is filed.
RETURN_UNFILED = "return_unfiled"

#: Candidacy headers a return carries when neither the RESULT's section nor `returns.headers` in the producer's
#: seldon.yaml sets one. Each is the value most returns need: applying a landed change is a small, local task. The
#: section overrides any of them; `returns.headers` overrides these for a project. Order is the header order written.
DEFAULT_HEADERS = {
    "Spend": "est. 0.1M tokens. Basis: applying a change another repository landed; no model calls of its own.",
    "Network": "none beyond git.",
    "Framework layer served (DN-005 §5 rule 1)": "none (machine infrastructure).",
    "Parts": "A 1.00.",
    # SEL-126 (filing 99960d24, factory FAC-158/206/210/223): a return applies a landed change and writes its own
    # RESULT and evidence, so it is not exclusive. Without this line `parse_concurrency` read the return under
    # `dispatch.concurrency: declared` as exclusive (AD-034-R1), and one long task held the consumer's whole queue.
    # Its `Touches` names the return's own evidence directory and needs the return's token, which is allocated after
    # the headers are merged, so `write_return` adds it (`default_touches`) where the token is known.
    "Exclusive": "no",
}

#: SEL-126: the header `write_return` fills from the return's token when nothing set it and the return is not exclusive.
HEADER_TOUCHES = "Touches"

#: SEL-225: what a return's work is, kept in its Spend's Basis when the figure is the class's stored median. The
#: words are `DEFAULT_HEADERS["Spend"]`'s, which `docs/evidence/sel216/stop_condition.py` reads to find a return.
SPEND_WHAT = "applying a change another repository landed; no model calls of its own"


def default_spend(config: dict | None) -> str:
    """The Spend a return carries when neither its RESULT section nor `returns.headers` sets one (SEL-225): the
    `return` class's stored median actual (`qc.spend_points` in the producer's seldon.yaml, which `write_return`
    reads), with a Basis naming the class, its n and the date stored. A `return` class under `min_class_n`, or no
    stored block, keeps `DEFAULT_HEADERS["Spend"]`, and the Basis says why."""
    from seldon.core import qc as QC
    from seldon.core import reference_class as RC
    from seldon.core.stations import CLASS_RETURN
    block = ((config or {}).get("qc") or {}).get(QC.SPEND_POINTS_KEY)
    return RC.machine_spend(block, CLASS_RETURN, DEFAULT_HEADERS["Spend"], what=SPEND_WHAT)


def default_touches(token: str) -> str:
    """The return's own evidence directory, `docs/evidence/<token lower case, no hyphen>/`: the form factory files
    its tasks' Touches by (FAC-200; `docs/evidence/fac206/`, `fac06r/`). A RESULT needs no Touches entry there."""
    return f"docs/evidence/{str(token).lower().replace('-', '')}/"


#: SEL-347 (AD-036 ADDENDUM 37, filing e75d03c7): the key under `returns:` in the RECEIVING repository's seldon.yaml
#: naming what the returns filed there write. (`returns.headers`, beside it, is the ANSWERING repository's, read there.)
RECEIVED_TOUCHES = "received_touches"


def received_touches(config: Optional[dict]) -> list:
    """The paths a repository says the returns it receives write (:data:`RECEIVED_TOUCHES` in its `config`); [] when it
    says none.

    Each entry is one item of a Touches line, read by that line's own grammar (`dispatch.parse_concurrency`), so what
    passes here cannot make the return's line unreadable. A resource the repository declares may be named.

    Raises:
        ValueError: naming the key and the entry that does not read.
    """
    from seldon.core.dispatch import parse_concurrency
    config = config or {}
    block = config.get("returns")
    if block is None:
        return []
    if not isinstance(block, dict):
        raise ValueError(f"`returns` must be a mapping, got {block!r}")
    value = block.get(RECEIVED_TOUCHES)
    if value is None:
        return []
    key = f"`returns.{RECEIVED_TOUCHES}`"
    if not isinstance(value, list):
        raise ValueError(f"{key} must be a list of repository-relative paths, got {value!r}")
    resources = (config.get("dispatch") or {}).get("resources") or {}
    for item in value:
        read = parse_concurrency("no", item, resources) if isinstance(item, str) else {"error": "not a string"}
        if read["error"] or read["paths"] + read["resources"] != [item.removeprefix("./")]:
            raise ValueError(f"{key} entry {item!r} is not one repository-relative path"
                             + (f" ({read['error']})" if read["error"] else ""))
    return list(value)


def _not_exclusive(headers: dict) -> bool:
    from seldon.core.dispatch import _EXCLUSIVE_RE
    m = _EXCLUSIVE_RE.match(str(headers.get("Exclusive", "")))
    return bool(m) and m.group("v").lower() == "no"


def _with_default_touches(headers: dict, token: str, received: Optional[list] = None) -> dict:
    """`headers` with the Touches of a return whose section sets none and whose Exclusive reads `no`: the answering
    repository's own (`returns.headers`), else the return's evidence directory placed right after `Exclusive`, then
    `received`, what the consumer says its returns write (SEL-347).

    An `Exclusive: yes` (a section or `returns.headers`) runs alone and is left naming no write set. The caller passes
    no `received` for a section that sets Touches, which is kept as written."""
    from seldon.core.dispatch import _TOUCHES_NONE_RE
    if not _not_exclusive(headers) or (HEADER_TOUCHES in headers and not received):
        return headers
    own = str(headers.get(HEADER_TOUCHES, default_touches(token))).strip()
    if received:
        # A sentence-ending period closes a Touches line, not an item in the middle of one.
        named = [] if _TOUCHES_NONE_RE.match(own) else [own.removesuffix(".")]
        own = ", ".join(named + received)
    if HEADER_TOUCHES in headers:
        return {**headers, HEADER_TOUCHES: own}
    out = {}
    for k, v in headers.items():
        out[k] = v
        if k == "Exclusive":
            out[HEADER_TOUCHES] = own
    return out


#: SEL-052: a `For <consumer>` section header saying the consumer has nothing to build, with the reason. The return
#: is still written and registered (it is the record that the answer reached the consumer), then walked to
#: `completed` at filing, so no session is launched to read it and say so (critical-thinking-ai CTAI-008's class).
HEADER_NOTHING = "Nothing to build"

#: SEL-284 (AD-036-R64): a `For <consumer>` section header naming the change the consumer must make. It keeps the return
#: a task when every filing it answers says `**Reply wanted:** no`: the filer declined a reply, not work it has to do.
HEADER_EDIT = "Edit needed"

#: SEL-285 (AD-036-R67): the OPTIONAL header of an answering task naming the consumer its return goes to, for a filing
#: registered before AD-036-R66 with no `**Filed by:**` line. It is `--to` written in the task, so every reader of the
#: Answers header (registration, the Stop gate, the merge) finds the same address. A filing's own line always stands.
HEADER_RETURN_TO = "Return to"
#: What the refusal of an answer with no address says first; `seldon cc register` reads it to print no other remedy.
NO_ADDRESS = "names no `**Filed by:**` repository, so its return has no address"

#: Headers the writer owns. A section that sets one is refused: these say who wrote the return, what it answers,
#: and that it is a task: a section that set `Kind: filing` skipped every check a task meets (SEL-341, REVIEW-024 F-02).
OWNED_HEADERS = ("Status", "Author", HEADER_RETURNS, HEADER_ANSWERS, HEADER_KIND)

#: Longest slug a return's filename carries, so a long title does not make an unwieldy path.
SLUG_MAX = 70

_SECTION_HEADING_RE = re.compile(r"^(?P<hashes>#{1,6})\s+For\s+(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)\b(?P<rest>.*)$",
                                 re.IGNORECASE)
_ANY_HEADING_RE = re.compile(r"^(?P<hashes>#{1,6})\s")
_SECTION_HEADER_RE = re.compile(r"^\*\*(?P<name>[A-Za-z][^*\n]*?):\*\*\s*(?P<value>.*)$")
_RETURNS_VALUE_RE = re.compile(r"^[\s`]*(?P<project>[A-Za-z0-9][A-Za-z0-9._-]*):(?P<id>[0-9a-f-]{36})\b")
_TOKEN_REF_RE = re.compile(r"^[A-Z][A-Z0-9]*-\d+[A-Za-z0-9]*$")


class ReturnError(RuntimeError):
    """A return that cannot be written or registered; the message names the cause and the fix."""


class ConsumerUnreadable(ValueError):
    """The repository a filing's answer goes to cannot be opened (`cross_project.ProjectUnreadable`), so whether the
    return is filed is not known. Its message carries `answers_unresolved`, as a header that does not resolve does; the
    type tells the two apart (SEL-331, AD-034 ADDENDUM 59 section 5)."""


@dataclass
class Answered:
    """What a task's `Answers:` header names, resolved.

    `project` and `root` are the CONSUMER, where the return is filed. For a filing in another repository's graph
    (AD-036-R16) that is also where the filing is registered. For a filing registered in the producer's OWN graph
    (AD-036-R17 and R18: a `**Kind:** filing` file a consumer filed into the producer's cc_tasks/), `local` is True,
    `graph` names the producer, and the consumer is the filing's `**Filed by:**` (or `--to`).
    """

    project: str
    ref: str
    root: Path
    artifact_id: str
    source_file: Optional[str]
    local: bool = False
    graph: Optional[str] = None

    @property
    def qualified(self) -> str:
        return f"{self.graph or self.project}:{self.artifact_id}"

    @property
    def token(self) -> Optional[str]:
        from seldon.core.numbering import file_token
        tok = file_token(self.source_file) if self.source_file else None
        return str(tok) if tok else (self.ref if _TOKEN_REF_RE.match(self.ref) else None)

    @property
    def label(self) -> str:
        if self.local:
            # A filing in the producer's own graph carries no consumer number: name it where it is registered.
            return f"{self.graph}:{self.token or self.artifact_id[:8]}"
        return f"{self.project}:{self.token or self.artifact_id[:8]}"


@dataclass
class Found:
    """A return task found in the consumer's cc_tasks/."""

    rel_path: str
    registered: Optional[str] = None
    committed: Optional[str] = None
    problems: list = field(default_factory=list)


# ---------------------------------------------------------------- the header

def answers_of(text: str) -> dict:
    """The task's Answers header, parsed (`seldon.core.dispatch.parse_answers`)."""
    return parse_answers(_header_value(text, HEADER_ANSWERS))


def producer_name(project_dir: Path) -> str:
    """This repository's name as a sibling would qualify it: the primary checkout's directory name."""
    from seldon.core.cross_project import _anchor
    return _anchor(Path(project_dir)).name


def answers_nothing(text: str, config: Optional[dict], task_id: str) -> bool:
    """No `**Answers:**` header and no record of a filing answered (SEL-342). A header that does not parse is there."""
    return answers_of(text)["kind"] == "absent" and not _recorded_answers(config, task_id)


def resolve_answers(text: str, project_dir: Path, config: Optional[dict], *, value: Optional[str] = None,
                    to: Optional[str] = None, task_id: Optional[str] = None) -> Optional[Answered]:
    """The filing the task's Answers header names, resolved (read, never written).

    A task number (`HB-37`) resolves to the one ResearchTask holding it, an exact token first (`HB-37R` names the
    re-filing), else its identity; anything else resolves as an After ref does (a cc_tasks stem or an id prefix).

    AD-036-R18 (SEL-023): when `<repo>` is this repository itself, the ref names a filing a consumer filed INTO this
    repository (`**Kind:** filing`, AD-036-R17), registered in this graph. The return then goes to the filing's
    `**Filed by:**` repository, or, when it names none, to `to` or the answering task's `**Return to:**` header
    (AD-036-R67).

    Args:
        value: Answers values (`seldon cc return --answers`), a string or a list, for an answering task written
            before its filing could be registered, or one whose header names fewer filings than it answered. Since
            SEL-074 they add to the header's filings and never replace them (`resolve_all`).
        to: The consumer, for a filing in this graph that names no `**Filed by:**`.
        task_id: The answering task, to read what its record answers as well (`resolve_all`).

    Returns:
        The first filing the task answers (the header's first); None when the task carries no Answers header and
        no `value` is given. `resolve_all` returns every one.

    Raises:
        ValueError: carrying `answers_unresolved`, when the header does not parse, the repository is not a Seldon
            project (`ConsumerUnreadable`), the ref names no task or more than one, or names a task in this graph that
            is not a filing or has no consumer to return to.
    """
    every = resolve_all(text, project_dir, config, values=value, to=to, task_id=task_id)
    return every[0] if every else None


def resolve_all(text: str, project_dir: Path, config: Optional[dict], *, values=None,
                to: Optional[str] = None, task_id: Optional[str] = None) -> list:
    """Every filing the task answers, resolved: the header's refs, then each `values` ref it does not already name,
    then, when `task_id` is given, what the graph records that task as answering (:data:`PROPERTY`) and neither names.

    SEL-342 (AD-036 ADDENDUM 36): a task answers what its header names and what its record names. The record holds a
    filing a session named with `seldon cc return --answers`, and one carried from a task this one replaced; a reader
    of the header alone loses both.

    SEL-074 (AD-036 ADDENDUM 19; AD-036-R16 and R18 amended). `values` (`seldon cc return --answers`, repeatable; a
    string or a list) ADDS to the header and never replaces it: the header still stands, so R18's reason for refusing
    a value that differs from it (an override) no longer arises. The filings must share one consumer, because a task
    has one return (`find_return` keys it on the answering task) written from one `For <consumer>` section; two
    consumers are refused with `answers_unresolved`. For the same reason the one `**Return to:**` header (AD-036-R67),
    read where `to` is not given, stands for every filing the task answers.

    Returns:
        `[Answered, ...]`, the header's first; empty when the task carries no header and no value is given.
    """
    recorded = _recorded_answers(config, task_id) if task_id else []
    parsed = answers_of(text)
    if parsed["kind"] is None:
        raise ValueError(f"{ANSWERS_UNRESOLVED}: {parsed['error']}")
    refs = list(parsed["refs"])
    stated = _header_value(text, HEADER_RETURN_TO)
    if to is None and stated is not None:
        from seldon.core.filing import repository_named
        to = repository_named(stated)
        if to is None:
            raise ValueError(f"{ANSWERS_UNRESOLVED}: the `**{HEADER_RETURN_TO}:**` header {stated.strip()!r} names no "
                             f"repository; expected `**{HEADER_RETURN_TO}:** <repository>` (AD-036-R67)")
    for v in ([values] if isinstance(values, str) else list(values or [])):
        given = parse_answers(v)
        if given["kind"] != "ref":
            raise ValueError(f"{ANSWERS_UNRESOLVED}: --answers {v!r}: {given['error'] or 'empty'}")
        refs += [r for r in given["refs"] if r not in refs]
    every = [_resolve_one(project, ref, project_dir, config, to) for project, ref in refs]
    named = {a.qualified for a in every}
    every += [_resolve_one(*_as_ref(q), project_dir, config, to) for q in recorded if q not in named]
    wrong = next((a for a in every if stated is not None and to not in (a.project, Path(a.root).name)), None)
    if wrong is not None:
        raise ValueError(f"{ANSWERS_UNRESOLVED}: `**{HEADER_RETURN_TO}:** {to}` is not the repository the answer to "
                         f"{wrong.label} goes to ({wrong.project})")
    roots = {Path(a.root).resolve() for a in every}
    if len(roots) > 1:
        raise ValueError(f"{ANSWERS_UNRESOLVED}: the filings this task answers ({', '.join(a.label for a in every)}) "
                         f"return to {len(roots)} repositories; a task has one return, so the filings it answers "
                         f"share one consumer (AD-036-R16 as amended by AD-036 ADDENDUM 19). Answer the others in a "
                         f"task of their own")
    seen, out = set(), []
    for a in every:                      # one filing named twice (a number and its stem) is answered once
        if a.artifact_id not in seen:
            seen.add(a.artifact_id)
            out.append(a)
    return out


def _resolve_one(project: str, ref: str, project_dir: Path, config: Optional[dict],
                 to: Optional[str]) -> Answered:
    """One `<repo>:<ref>`, resolved as `resolve_answers` describes."""
    from seldon.core import cross_project as X

    try:
        driver, database, root = X._open(project, project_dir, config)
    except X.ProjectUnreadable as exc:
        raise ConsumerUnreadable(f"{ANSWERS_UNRESOLVED}: Answers {project}:{ref}: {exc}") from exc
    except ValueError as exc:
        raise ValueError(f"{ANSWERS_UNRESOLVED}: Answers {project}:{ref}: {exc}") from exc
    try:
        aid, src, kind, filed_by = _resolve_in(driver, database, ref)
    except ValueError as exc:
        raise ValueError(f"{ANSWERS_UNRESOLVED}: Answers {project}:{ref}: {exc} (in {root}). "
                         f"Grammar: {ANSWERS_GRAMMAR}.") from exc
    finally:
        driver.close()
    if Path(root).resolve() != X._anchor(Path(project_dir)).resolve():
        return Answered(project=project, ref=ref, root=root, artifact_id=aid, source_file=src)
    # AD-036-R18: a filing registered in this repository's own graph. Its consumer is where the return goes.
    from seldon.core.dispatch import KIND_FILING
    if kind != KIND_FILING:
        raise ValueError(f"{ANSWERS_UNRESOLVED}: Answers {project}:{ref} names {aid[:8]}, a task in this repository's "
                         f"own graph that is not a filing (`**Kind:** filing`, AD-036-R17); a task answers a filing, "
                         f"never another task of its own repository")
    consumer = to or filed_by
    if not consumer:
        raise ValueError(f"{ANSWERS_UNRESOLVED}: the filing {aid[:8]} {NO_ADDRESS}. Name the repository that filed it: "
                         f"in a task not yet registered, by the line `**{HEADER_RETURN_TO}:** <consumer>` under its "
                         f"**{HEADER_ANSWERS}:** header; for a registered task, once it is merged, by "
                         f"`seldon cc return <task file> --answers {project}:{ref} --to <consumer>` (AD-036-R67)")
    if filed_by and to and to != filed_by:
        raise ValueError(f"{ANSWERS_UNRESOLVED}: {to} (`--to`, or the task's `**{HEADER_RETURN_TO}:**` header) is not "
                         f"the repository the filing {aid[:8]} was filed by ({filed_by})")
    try:
        consumer_root = X.project_root(consumer, project_dir, config)
    except X.ProjectUnreadable as exc:
        raise ConsumerUnreadable(f"{ANSWERS_UNRESOLVED}: the filing {aid[:8]}'s consumer {consumer}: {exc}") from exc
    return Answered(project=consumer, ref=ref, root=consumer_root, artifact_id=aid, source_file=src, local=True,
                    graph=project)


def _resolve_in(driver, database: str, ref: str) -> tuple:
    from seldon.commands.cc import resolve_after_refs
    from seldon.core import numbering as N

    aid = None
    if _TOKEN_REF_RE.match(ref):
        holders = N.graph_holders(driver, database)
        exact = [h for h in holders if str(h.token) == ref]
        same = exact or [h for h in holders if h.token.identity == ref]
        if len(same) == 1:
            aid = same[0].artifact_id
        if len(same) > 1:
            raise ValueError(f"task number {ref} is held by {len(same)} tasks: "
                             f"{'; '.join(h.describe() for h in same)}; name one by its id prefix")
    if aid is None:
        (aid,) = resolve_after_refs(driver, database, [ref])
    # SEL-023: the kind and the consumer are read with the file, for AD-036-R18's filing in this repository's graph.
    with driver.session(database=database) as s:
        row = s.run("MATCH (t:Artifact:ResearchTask {artifact_id: $id}) RETURN t.source_file AS f, t.task_kind AS k, "
                    "t.filed_by AS b", id=aid).single()
    return aid, (row["f"] if row else None), (row["k"] if row else None), (row["b"] if row else None)


# ---------------------------------------------------------------- finding a return

def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)


def returns_value(text: str) -> Optional[tuple]:
    """`(producer, artifact_id)` from a task file's Returns header, or None."""
    value = _header_value(text, HEADER_RETURNS)
    m = _RETURNS_VALUE_RE.match(value or "")
    return (m["project"], m["id"]) if m else None


#: SEL-132: the graph state of a return task that is no longer the return. The consumer superseded it and re-filed its
#: text (factory FAC-241 and FAC-243, superseded by FAC-241R and FAC-243R for a concurrency header); the re-filing is
#: the return. A superseded file's text is not edited (its registered spec is immutable), so only the graph says so.
SUPERSEDED_RETURN_STATE = "superseded"


def find_return(consumer_root: Path, producer: str, task_id: str) -> Optional[Found]:
    """The return task in the consumer's cc_tasks/ whose Returns header names `<producer>:<task_id>`, with whether
    the consumer's graph registers it and its repository has it committed. None when there is no such file.

    SEL-132: a file whose registered task the consumer's graph records `superseded` is skipped, so a return re-filed
    under a new name is the one return, not the second of two (`return_unfiled: 2 files return this task`). Two live
    files are still refused, and a task whose only return was superseded has none."""
    from seldon.config import get_neo4j_driver, load_project_config

    task_dir = Path(consumer_root) / "cc_tasks"
    hits = []
    for p in sorted(task_dir.glob("*.md")) if task_dir.is_dir() else []:
        if p.stem.endswith("_RESULT") or "_ADDENDUM" in p.stem:
            continue
        if returns_value(p.read_text(encoding="utf-8", errors="replace")) == (producer, task_id):
            hits.append(p)
    if not hits:
        return None
    cfg = load_project_config(Path(consumer_root))
    driver = get_neo4j_driver(cfg)
    try:
        with driver.session(database=cfg["neo4j"]["database"]) as s:
            rows = {r["f"]: (r["id"], r["state"]) for r in s.run(
                "MATCH (t:Artifact:ResearchTask) WHERE t.source_file IN $fs "
                "RETURN t.source_file AS f, t.artifact_id AS id, t.state AS state",
                fs=[str(h.relative_to(consumer_root)) for h in hits])}
    finally:
        driver.close()
    hits = [h for h in hits
            if (rows.get(str(h.relative_to(consumer_root))) or (None, None))[1] != SUPERSEDED_RETURN_STATE]
    if not hits:
        return None
    path = hits[-1]
    rel = str(path.relative_to(consumer_root))
    found = Found(rel_path=rel)
    if len(hits) > 1:
        found.problems.append(f"{len(hits)} files return this task ({', '.join(h.name for h in hits)})")
    found.registered = (rows.get(rel) or (None, None))[0]
    if not found.registered:
        found.problems.append(f"{rel} is not registered in {Path(consumer_root).name}'s graph")
    last = _git(Path(consumer_root), "log", "-1", "--format=%H", "--", rel)
    dirty = _git(Path(consumer_root), "status", "--porcelain", "--", rel)
    if last.returncode == 0 and last.stdout.strip() and not dirty.stdout.strip():
        found.committed = last.stdout.strip()
    else:
        found.problems.append(f"{rel} is not committed in {Path(consumer_root).name}"
                              + (f" ({dirty.stdout.strip()})" if dirty.stdout.strip() else ""))
    return found


def completion_refusal(project_dir: Path, config: Optional[dict], task_path: Path, task_id: Optional[str], *,
                       raise_unreadable: bool = False) -> Optional[str]:
    """`cc complete`'s gate: None for a task that answers nothing (`resolve_all`), or whose return is registered and
    committed in the consumer's repository; otherwise the `return_unfiled` refusal naming what is missing and the one
    command.

    A consumer whose checkout is not there is a refusal too, for a command that must answer now. A caller that asks
    again later (`dispatch_worktree.complete_returned`) passes `raise_unreadable` and gets `ConsumerUnreadable`
    instead: that text says nothing of what the task owes, so it must not become the block's reason (SEL-331)."""
    text = Path(task_path).read_text(encoding="utf-8", errors="replace")
    try:
        every = resolve_all(text, project_dir, config, task_id=task_id)
    except ValueError as exc:
        if raise_unreadable and isinstance(exc, ConsumerUnreadable):
            raise
        return f"{RETURN_UNFILED}: {exc}"
    if not every:
        return None
    answered = every[0]
    fix = f"`seldon cc return {_rel(project_dir, task_path)} --to {answered.project}`"
    if task_id is None:
        return (f"{RETURN_UNFILED}: this task answers {answered.label} and is not registered, so no return can name "
                f"it; register it, then run {fix}")
    found = find_return(answered.root, producer_name(project_dir), task_id)
    if found is None:
        return (f"{RETURN_UNFILED}: this task answers {answered.label}, and no task in {answered.root}/cc_tasks/ "
                f"returns it (a `**{HEADER_RETURNS}:** {producer_name(project_dir)}:{task_id}` header). Run {fix}")
    if found.problems:
        return f"{RETURN_UNFILED}: the return {found.rel_path} for {answered.label}: {'; '.join(found.problems)}"
    return None


def _rel(project_dir: Path, path: Path) -> str:
    try:
        return str(Path(path).resolve().relative_to(Path(project_dir).resolve()))
    except ValueError:
        return str(path)


# ---------------------------------------------------------------- the RESULT's section

def consumer_names(answered: Answered) -> set:
    """Every name a RESULT's `For <name>` heading may use for the consumer: its directory, project name and slug."""
    from seldon.config import load_project_config
    names = {answered.project.lower(), Path(answered.root).name.lower()}
    project = (load_project_config(Path(answered.root)).get("project") or {})
    names |= {str(project.get(k)).lower() for k in ("name", "slug") if project.get(k)}
    return names


def consumer_section(result_text: str, names: set) -> Optional[dict]:
    """The RESULT's `For <consumer>` section: `{heading, headers, body}`, or None when it has none.

    The heading is any level, `For <name>` with anything after the name (`## For hazbrief: what it does`). The
    section runs to the next heading of the same or a higher level. Bold header lines at its top (`**Spend:** ...`)
    set the return's headers; the rest, verbatim, is what the consumer does.
    """
    lines = result_text.splitlines()
    for i, line in enumerate(lines):
        m = _SECTION_HEADING_RE.match(line)
        if not m or m["name"].lower() not in names:
            continue
        level = len(m["hashes"])
        end = len(lines)
        for j in range(i + 1, len(lines)):
            h = _ANY_HEADING_RE.match(lines[j])
            if h and len(h["hashes"]) <= level:
                end = j
                break
        rest = lines[i + 1:end]
        headers, k = {}, 0
        while k < len(rest) and not rest[k].strip():
            k += 1
        while k < len(rest):
            hm = _SECTION_HEADER_RE.match(rest[k].strip())
            if not hm:
                break
            headers[hm["name"].strip()] = hm["value"].strip()
            k += 1
        body = "\n".join(rest[k:]).strip()
        return {"heading": line.strip(), "headers": headers, "body": body}
    return None


#: SEL-124 (AD-036 ADDENDUM 25): where the rule a refused section breaks is written, named in the Stop gate's message.
PROTOCOL_LINE = "docs/conventions/dispatched_session_protocol.md, \"The RESULT's section\""


def section_refusal(section: Optional[dict], consumer: str) -> Optional[str]:
    """Why a RESULT's `For <consumer>` section (`consumer_section`'s reading) cannot be written into a return, or None.

    The first step of the one judgment (`judge_return`) the merged finish and the Stop gate (SEL-124) both apply. The text reads after the RESULT's path."""
    if section is None or not section["body"]:
        return (f"has no `## For {consumer}` section with a body; it states what {consumer} does with what landed, "
                f"and the return is written from it")
    # Read as registration reads the return: `**Kind (x):**`, or a field later on another header's line, sets it too.
    block = "\n".join(f"**{k}:** {v}" for k, v in section["headers"].items())
    owned = [k for k in OWNED_HEADERS if header_hits(block, k)]
    if owned:
        return (f"has a `For {consumer}` section that sets {', '.join(owned)}, which the writer owns (who wrote the "
                f"return, what it returns, and that it is a task)")
    after = parse_after(section["headers"].get(HEADER_AFTER))
    if after["error"]:
        return f"has a `For {consumer}` section whose `**{HEADER_AFTER}:**` header does not parse: {after['error']}"
    if HEADER_EDIT in section["headers"]:
        if HEADER_NOTHING in section["headers"]:
            return (f"has a `For {consumer}` section that sets both `**{HEADER_EDIT}:**` and `**{HEADER_NOTHING}:**`; "
                    f"keep the one that is true")
        if not str(section["headers"][HEADER_EDIT]).strip():
            return (f"has a `For {consumer}` section whose `**{HEADER_EDIT}:**` header names no edit; say what "
                    f"{consumer} changes")
    if HEADER_NOTHING in section["headers"] and not str(section["headers"][HEADER_NOTHING]).strip():
        return (f"has a `For {consumer}` section whose `**{HEADER_NOTHING}:**` header has no reason; say why "
                f"{consumer} has nothing to build")
    return None


def after_refusal(section: dict, answered: Answered) -> Optional[str]:
    """SEL-284: why the predecessors a section's `**After:**` names cannot be waited on, or None. They are resolved in
    the consumer's graph by the resolver its registration uses, so a session hears the refusal before it ends rather
    than its merged finish. A cross-project ref is left to that registration."""
    local = [r for r in parse_after(section["headers"].get(HEADER_AFTER))["refs"] if ":" not in r]
    if not local:
        return None
    from seldon.commands.cc import resolve_after_refs
    from seldon.config import get_neo4j_driver, load_project_config
    ccfg = load_project_config(Path(answered.root))
    driver = get_neo4j_driver(ccfg)
    try:
        resolve_after_refs(driver, ccfg["neo4j"]["database"], local, refuse_filings=True)
    except ValueError as exc:
        return (f"has a `For {answered.project}` section whose `**{HEADER_AFTER}:**` header cannot be used in "
                f"{answered.project}: {exc}")
    finally:
        driver.close()
    return None


def reply_unwanted(project_dir: Path, every: list) -> Optional[str]:
    """SEL-284 (AD-036-R64): the reason a return is closed at filing when every filing it answers says
    `**Reply wanted:** no`, else None. One filing that wants a reply keeps the return a task.

    The header is read from the filing's own file: in this repository for a filing in its graph, else in the
    consumer's. A filing whose file cannot be read, or whose header does not parse (registration refuses that, so it
    was edited since), wants a reply: a session too many costs less than a reply lost."""
    for a in every:
        path = (Path(project_dir) if a.local else Path(a.root)) / (a.source_file or "")
        if not path.is_file():
            return None
        text = path.read_text(encoding="utf-8", errors="replace")
        if parse_reply(_header_value(text, HEADER_REPLY))["wanted"] is not False:
            return None
    if not every:
        return None
    return (f"the filer wants no reply (`**{HEADER_REPLY}:** no` in {' and '.join(a.label for a in every)}), and the "
            f"answer names no edit here (AD-036-R64).")


def answering_section(project_dir: Path, config: Optional[dict], task_text: str, result_path: Path, *,
                      task_rel: str, task_id: str) -> Optional[dict]:
    """SEL-124: the answering task's `For <consumer>` section, judged as the merged finish will judge it.

    None when the check does not apply: the task answers nothing (`resolve_all`), or its RESULT is not written yet
    (whatever requires the RESULT fails then, not this). Otherwise `{consumer, refusal}`, `refusal` None when
    `write_return` would file the return. The consumer is resolved by the finish's own resolver (`resolve_all`,
    `consumer_names`) and the return judged by its own judgment (`judge_return`), so the two cannot disagree. A return
    the session has filed already is the one the finish will report, so only its section is read, not judged again.

    Raises:
        ValueError: carrying `answers_unresolved`, when the Answers header does not resolve.
        ReturnError: when the reading cannot be made (`judge_return`).
    """
    if not Path(result_path).is_file():
        return None
    every = resolve_all(task_text, project_dir, config, task_id=task_id)
    if not every:
        return None
    answered = every[0]
    section = consumer_section(Path(result_path).read_text(encoding="utf-8", errors="replace"),
                               consumer_names(answered))
    refusal = section_refusal(section, answered.project) or after_refusal(section, answered)
    if refusal is None and find_return(answered.root, producer_name(project_dir), task_id) is None:
        rel = Path(task_rel)
        refusal = judge_return(project_dir, config, every, section, task_text=task_text, task_rel=task_rel,
                               task_id=task_id,
                               result_rel=rel.with_name(f"{rel.stem}_RESULT.md").as_posix())["refusal"]
    return {"consumer": answered.project, "refusal": refusal}


# ---------------------------------------------------------------- writing one

def _title_of(task_text: str) -> str:
    from seldon.commands.cc import _H1_RE, _subject_from_h1
    for line in task_text.splitlines():
        m = _H1_RE.match(line)
        if m:
            subject = _subject_from_h1(m.group(1))
            # A leading `<TOKEN>:` names the producer's task, not the return's subject.
            return re.sub(r"^[A-Z][A-Z0-9]*-\d+[A-Za-z0-9]*\s*:\s*", "", subject).strip()
    return ""


def slug(title: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")
    return s[:SLUG_MAX].rstrip("_") or "return"


def producer_state(project_dir: Path, config: Optional[dict], task_id: str) -> Optional[str]:
    """The answering task's state in the producer's own graph, or None when it cannot be read (no config, no node)."""
    if not (config or {}).get("neo4j"):
        return None
    from seldon.config import get_neo4j_driver
    driver = get_neo4j_driver(config)
    try:
        with driver.session(database=config["neo4j"]["database"]) as s:
            row = s.run("MATCH (t:Artifact:ResearchTask {artifact_id: $id}) RETURN t.state AS st", id=task_id).single()
        return row["st"] if row else None
    finally:
        driver.close()


def _with_producer_wait(after: Optional[str], producer: str, task_id: str, state: Optional[str]) -> Optional[str]:
    """SEL-065 (factory 294f6326 item 1, AD-036-R35): a return filed while its answering task is not yet finished also
    waits on that task, `<producer>:<id8>`, a cross-project wait (AD-038-R8) released when the producer's graph says it
    finished. SEL-060 filed four returns from its worktree before it merged; aacps AP-08 launched at once and found the
    code it applied absent. A task already in a satisfying state (or unreadable, as None: the return is filed as
    before) adds nothing."""
    from seldon.core.cross_project import SATISFIED_STATES
    if state is None or state in SATISFIED_STATES:
        return after
    ref = f"{producer}:{task_id[:8]}"
    return f"{after}, {ref}" if after else ref


def _prefix_for(answered: Answered, prefix: Optional[str], driver=None, database: Optional[str] = None) -> str:
    if prefix:
        return prefix.strip().upper()
    if answered.local:
        # AD-036-R18: a filing in the producer's graph carries the producer's naming, never the consumer's, so the
        # consumer's own prefix is read from its graph: the one most of its numbered tasks carry.
        return _consumer_prefix(answered, driver, database)
    from seldon.core.numbering import file_token
    tok = file_token(answered.source_file) if answered.source_file else None
    if tok is None and _TOKEN_REF_RE.match(answered.ref):
        return answered.ref.split("-", 1)[0]
    if tok is None:
        raise ReturnError(f"{answered.label} carries no task number, so the consumer's prefix is unknown; pass "
                          f"--prefix (the prefix {answered.project}'s task files use)")
    return tok.prefix


def _consumer_lane(answered: Answered) -> Optional[dict]:
    """The consumer's `dispatch.coordination_lane`, loaded as its dispatcher loads it; None when it declares none.

    A malformed lane is refused, not read as no lane: the consumer's dispatcher refuses the same block, and reading it
    as absent would put the vote back on the prefix this rule exists to skip (SEL-197)."""
    from seldon.config import load_project_config
    from seldon.core import lane as L
    cfg = load_project_config(Path(answered.root))
    try:
        return L.load_lane(((cfg or {}).get("dispatch") or {}).get(L.LANE_KEY))
    except L.LaneConfigError as exc:
        raise ReturnError(f"{answered.project}'s seldon.yaml: {exc}; fix it or pass --prefix") from exc


def _consumer_prefix(answered: Answered, driver, database: Optional[str]) -> str:
    """The prefix most of the consumer's numbered tasks carry, among those its coordination lane does not match.

    AD-036-R58 (SEL-197, filing ccb65b31): a return is build work, and a lane task's branch may change only the lane's
    `writes` (AD-038-R41), so a return numbered into the lane is refused `lane_wrote_outside` at its merge. factory's
    check-ins (`OODA-`, its lane `^OODA-\\d+`) come to outnumber its build tasks (`FAC-`), and OODA-306's return did all
    its work and was refused. A prefix is in the lane when the pattern matches `<PREFIX>-1`, the name a task of that
    prefix carries (`lane.is_lane` reads the graph name the same way)."""
    from collections import Counter

    from seldon.core import lane as L
    from seldon.core.numbering import graph_holders
    counts = Counter(h.token.prefix for h in graph_holders(driver, database)) if driver is not None else Counter()
    if not counts:
        raise ReturnError(f"{answered.project}'s graph holds no numbered task to read its prefix from; pass --prefix")
    lane = _consumer_lane(answered)
    voted = [p for p, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])) if not L.is_lane(f"{p}-1", lane)]
    if not voted:
        raise ReturnError(f"every prefix {answered.project}'s numbered tasks carry ({', '.join(sorted(counts))}) is in "
                          f"its coordination lane ({lane['name_pattern']}), whose branches may change only "
                          f"{lane['writes']}; pass --prefix with the prefix its build tasks use (AD-036-R58)")
    return voted[0]


def close_filing(project_dir: Path, config: Optional[dict], answered: Answered, rel_path: str,
                 actor: str = "cc", *, task_id: str) -> Optional[str]:
    """AD-036-R17: a filing in this repository's graph closes when its return is filed. Returns the state it walked
    from, or None when it was already closed (a re-run, or a withdrawn filing).

    The walk's ledger append also records what closed it (SEL-082, REVIEW-006 F-02): `rel_path`, the return's file in
    the consumer, as :data:`CLOSED_BY_RETURN`, and the answering task `task_id` as :data:`CLOSED_BY_TASK`. One append,
    so a filing is never `completed` by a return without them."""
    from seldon.commands.cc import _get_domain_config
    from seldon.config import get_neo4j_driver
    from seldon.core.artifacts import plan_update_artifact, terminal_states, walk_to_completed

    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]
    domain_config = _get_domain_config(config)
    try:
        with driver.session(database=database) as s:
            row = s.run("MATCH (t:Artifact:ResearchTask {artifact_id: $id}) RETURN t.state AS st",
                        id=answered.artifact_id).single()
        state = row["st"] if row else None
        # SEL-074: `completed` is not terminal (`verified` follows it) but is closed; walking it again only reported a
        # "completed -> completed" closure that changed nothing (aacps AP-10's re-run).
        if state is None or state == "completed" or state in terminal_states(domain_config, "ResearchTask"):
            return None
        provenance = plan_update_artifact(
            project_dir=project_dir, driver=driver, database=database, artifact_id=answered.artifact_id,
            properties={CLOSED_BY_RETURN: f"{answered.project}:{rel_path}",
                        CLOSED_BY_TASK: f"{producer_name(project_dir)}:{task_id}"},
            actor=actor, authority="accepted")
        walk_to_completed(project_dir=project_dir, driver=driver, database=database, domain_config=domain_config,
                          artifact_id=answered.artifact_id, current_state=state, actor=actor, session_id=None,
                          after=[provenance])
        return state
    finally:
        driver.close()


def merge_answers(existing: Optional[str], qualified: list) -> tuple:
    """`answers_external`'s value with `qualified` appended, in order, none twice. Returns `(value, added)`."""
    have = _split(existing)
    added = [q for q in dict.fromkeys(qualified) if q not in have]
    return ", ".join(have + added), added


def record_answers(project_dir: Path, config: Optional[dict], task_id: str, every: list, actor: str = "cc") -> list:
    """SEL-082 (REVIEW-006 F-02): the answering task's :data:`PROPERTY` names every filing its one return answers.

    Registration records the header's filings. A filing `seldon cc return --answers` adds (a task written before its
    filing was registered, SEL-023, or one whose header named fewer, AD-036-R36) was closed by the return but left off
    the task. Returns the qualified ids added; nothing is written when none is."""
    from seldon.config import get_neo4j_driver
    from seldon.core.artifacts import update_artifact

    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]
    try:
        with driver.session(database=database) as s:
            row = s.run(f"MATCH (t:Artifact:ResearchTask {{artifact_id: $id}}) RETURN t.{PROPERTY} AS v",
                        id=task_id).single()
        if row is None:
            raise ReturnError(f"the answering task {task_id[:8]} is not in this repository's graph, so the filings "
                              f"its return answers cannot be recorded on it")
        value, added = merge_answers(row["v"], [a.qualified for a in every])
        if added:
            update_artifact(project_dir=project_dir, driver=driver, database=database, artifact_id=task_id,
                            properties={PROPERTY: value}, actor=actor, authority="accepted")
        return added
    finally:
        driver.close()


def render(*, token: str, title: str, producer: str, task_id: str, task_token: Optional[str], task_rel: str,
           result_rel: str, commit: Optional[str], where: str, answered: Answered, after: Optional[str],
           headers: dict, body: str, date: str, task_file_stem: str = "", also: Optional[list] = None) -> str:
    """The return task file's text. `task_file_stem` is the return's own file stem, which its check names; `also`
    is every other filing the one return answers (SEL-074, AD-036 ADDENDUM 19)."""
    named = task_token or task_id[:8]
    labels = " and ".join([answered.label] + [a.label for a in also or []])
    filed = " and ".join(f"{a.label} ({a.artifact_id[:8]})" for a in [answered, *(also or [])])
    were = "were" if also else "was"
    out = [f"# {token}: {title}", "",
           "**Status:** proposed",
           f"**Author:** `seldon cc return`, {date}, for {producer} {named} ({task_id[:8]}), which answered "
           f"{labels} (AD-036-R16).",
           f"**{HEADER_RETURNS}:** {producer}:{task_id} ({named})",
           f"**After:** {after or 'none'}"]
    out += [f"**{k}:** {v}" for k, v in headers.items()]
    out += ["", f"{filed} {were} filed into {producer}; {producer} task {named} "
                f"({task_id[:8]}) answered {'them' if also else 'it'}. This task is that answer's return, filed by the answering task "
                f"rather than pasted by hand (AD-036-R16).", "",
            "## What landed, and where", "",
            f"- The answering task: `{producer}/{task_rel}`.",
            f"- Its RESULT: `{producer}/{result_rel}`. Read it in full before starting.",
            f"- The commit: {producer}@{commit or 'unknown'} ({where}).", "",
            f"## What {answered.project} does with it", "",
            body, ""]
    if HEADER_NOTHING not in headers:
        # SEL-052 wrote `check: test -f <this return's own RESULT>` here so a return in a project with no gate command
        # would merge. SEL-062 (AD-034-R26 as amended by ADDENDUM 15, REVIEW-001 F-08): the finish already requires the
        # RESULT, so that check could not fail and proved nothing. A return is gated like any task: by the consumer's
        # own `dispatch.gate_command`, or blocked `ungated` where there is none.
        out += ["## Part A: apply it", "",
                "The RESULT says what was applied, and what was not. The merge's evidence is this project's own gate "
                "(AD-034-R26), not a check of the RESULT's presence.", "",
                "If applying it shows something wrong, missing or not as the answer says, file the task or issue that "
                "carries the finding, or name the one that already does, under a `## Filed` heading in the RESULT. A "
                "finding left only in a RESULT is read by no one (SEL-284).", ""]
    return "\n".join(out)


def _complete_at_filing(consumer: Path, ccfg: dict, driver, database: str, artifact_id: str, actor: str, say,
                        reason: str) -> dict:
    """SEL-052: walk a nothing-to-build return to `completed` in the consumer's graph, and record the walk's lines
    there path-scoped as registration records its own (`cc._commit_registration_lines`, DESK-002 Part B): only when
    every line appended since the registration's commit is this writer's; anything else is left for the consumer's
    next pass (AD-038-R1). Under the consumer's filing lock, so its dispatcher never reads the return open."""
    from seldon.commands.cc import _get_domain_config
    from seldon.core import dispatch as D
    from seldon.core.artifacts import walk_to_completed

    with driver.session(database=database) as s:
        row = s.run("MATCH (t:Artifact:ResearchTask {artifact_id: $id}) RETURN t.state AS st", id=artifact_id).single()
    walk_to_completed(project_dir=consumer, driver=driver, database=database, domain_config=_get_domain_config(ccfg),
                      artifact_id=artifact_id, current_state=row["st"] if row else "proposed", actor=actor,
                      session_id=None)
    from seldon.core.events import store_in_tree, store_relpath
    store = store_relpath(ccfg)
    appended = D.appended_events(consumer, store) if store_in_tree(consumer, ccfg) else None
    if appended is None:
        # SEL-096 (AD-040-R1): the consumer's store is in its common directory; there is nothing to commit.
        done = {"committed": False, "reason": "store_not_in_tree"}
    elif not appended["ok"]:
        done = {"committed": False, "reason": appended["reason"]}
    elif {str(e.get("actor")) for e in appended["events"]} - {actor}:
        done = {"committed": False, "reason": "foreign_lines"}
    else:
        done = D.commit_paths(consumer, [store], f"return: {artifact_id[:8]} completed at filing, nothing to build "
                                                 f"({len(appended['events'])} line(s), SEL-052)")
    say(f"return {artifact_id[:8]} completed at filing: nothing to build ({reason}); its lines "
        + ("recorded" if done.get("committed") else f"left for the next pass ({done.get('reason')})"))
    return {"completed": True, "reason": reason, "committed": bool(done.get("committed"))}


#: SEL-335: the headers each of registration's reason codes is about, so a refusal names the line to correct. A code
#: that carries its headers after a colon (`no_header:Spend`, `header_repeated:Model`) names them itself; one in
#: neither place is about the section's text (`check_needs_shell`), and its words say where.
REFUSED_HEADERS = {
    "concurrency_undeclared": ("Exclusive", HEADER_TOUCHES),
    "spend_unreadable": ("Spend",),
    "above_band": ("Spend",),
    "network_undeclared": ("Network",),
    "framework_layer_names_no_layer": (HEADER_LAYER,),
    "model_not_in_lock": ("Model",),
    PARTS_UNDECLARED: ("Parts",),
    RF.FOUND_IN_UNPARSABLE: (RF.HEADER_FOUND_IN,),
    DISPATCH_UNPARSABLE: (HEADER_DISPATCH,),
    KIND_UNPARSABLE: (HEADER_KIND,),
    AFTER_UNRESOLVED: (HEADER_AFTER,),
}


def _refused_lines(code: str, headers: dict) -> list:
    """The return's own lines a reason code is about, `**<header>:** <value>`: those of `headers` the code names,
    matched as the static checks match a label (a parenthesis after the name is part of it). A missing header is
    shown with no value."""
    kind, _, named = code.partition(":")
    out = []
    for name in ([n for n in named.split(",") if n] or REFUSED_HEADERS.get(kind, ())):
        lines = [f"`**{k}:** {v}`" for k, v in headers.items() if k == name or k.startswith(f"{name} (")]
        out += lines or ([f"`**{name}:**`"] if named else [])
    return out


def consumer_refusal(answered: Answered, ccfg: dict, text: str, headers: dict) -> Optional[str]:
    """SEL-335 (AD-036 ADDENDUM 35): why the consumer's registration would refuse a return reading `text`, or None.

    The checks and the configuration are the consumer's (`cc.registration_static_failures`), over a copy in the
    temporary directory: nothing is written there. Each failure is given as the return's line, the reason code and the
    consumer's words. The refusal reads after the RESULT's path, as `section_refusal`'s does.

    Raises:
        ReturnError: every failure is one where a check could not be made (the consumer's configuration or the model
            lock cannot be read), which says nothing of the section.
    """
    import tempfile

    from seldon.commands.cc import registration_static_failures
    with tempfile.TemporaryDirectory(prefix="seldon_return_") as tmp:
        path = Path(tmp) / "return.md"
        path.write_text(text, encoding="utf-8")
        failures = registration_static_failures(path, Path(answered.root), ccfg)
    judged = [f for f in failures if not f.get("unreadable")]
    if failures and not judged:
        raise ReturnError(f"{answered.project}'s registration checks cannot be read: "
                          + "; ".join(f"{f['code']}: {f['message']}" for f in failures))
    if not judged:
        return None
    said = []
    for f in judged:
        lines = _refused_lines(f["code"], headers)
        said.append((f"{' and '.join(lines)}: " if lines else "") + f"{f['code']}: {f['message']}")
    return (f"has a `For {answered.project}` section whose return {answered.project}'s registration refuses. "
            + "; ".join(said))


def judge_return(project_dir: Path, config: Optional[dict], every: list, section: Optional[dict], *, task_text: str,
                 task_rel: str, task_id: str, result_rel: str, prefix: Optional[str] = None) -> dict:
    """SEL-335 (AD-036 ADDENDUM 35): the return as it would be written now, and why it could not be filed.

    The one reading the Stop gate (`answering_section`), `seldon cc return --dry-run` and the real run share: the
    section (`section_refusal`), its After (`after_refusal`), then the rendered file under the consumer's own static
    registration checks (`consumer_refusal`). It reads the consumer's graph and tree and writes nothing: the number is
    the next free one, and a reading does not take it.

    Returns:
        `{refusal, rel_path, token, text, nothing}`; on a `refusal` of the section itself, or of what the consumer says
        its returns write (`received_touches`), the rest is None.

    Raises:
        ReturnError: the return cannot be rendered or judged (no prefix, a name too long, an unreadable configuration).
    """
    from seldon.config import get_neo4j_driver, load_project_config
    from seldon.core import filing as F
    from seldon.core import numbering as N

    answered = every[0]
    out = {"refusal": section_refusal(section, answered.project) or after_refusal(section, answered),
           "rel_path": None, "token": None, "text": None, "nothing": None}
    if out["refusal"]:
        return out
    chosen = dict(section["headers"])
    title = chosen.pop("Title", None) or _title_of(task_text) or f"the return of {answered.label}"
    # SEL-284 (AD-036-R65): the section's own predecessors, or none. Never the consumer's latest open task.
    named = parse_after(chosen.pop(HEADER_AFTER, None))
    after = ", ".join(f"{r} ({named['edge_kinds'][r]})" if named["edge_kinds"][r] else r for r in named["refs"]) or None
    if HEADER_EDIT not in chosen and HEADER_NOTHING not in chosen:
        unwanted = reply_unwanted(project_dir, every)
        if unwanted:
            chosen[HEADER_NOTHING] = unwanted
    # SEL-225: the default Spend is the `return` class's stored median (`default_spend`); a `returns.headers` Spend or
    # the section's own still overrides it, as they override every default.
    headers = {**DEFAULT_HEADERS, "Spend": default_spend(config),
               **(((config or {}).get("returns") or {}).get("headers") or {}), **chosen}
    nothing = str(headers.get(HEADER_NOTHING) or "").strip() or None
    if HEADER_NOTHING in headers and not nothing:
        raise ReturnError(f"the `For {answered.project}` section's `**{HEADER_NOTHING}:**` header has no reason; "
                          f"say why {answered.project} has nothing to build")

    task_token = N.file_token(task_rel)
    head = _git(project_dir, "rev-parse", "HEAD")
    branch = _git(project_dir, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    commit = head.stdout.strip() if head.returncode == 0 else None
    main = ((config or {}).get("dispatch") or {}).get("branch", "main")
    where = (f"on {main}" if branch == main
             else f"on branch {branch}, which the dispatcher merges to {main}")

    producer = producer_name(project_dir)
    ccfg = load_project_config(answered.root)
    # SEL-347 (AD-036 ADDENDUM 37): what the consumer says its returns write, unless the section says it, or the return
    # writes nothing or runs alone. A value that does not read is refused, not passed over: the return would run beside
    # what the consumer meant to keep it from. The session has a way on that needs nobody: the section's own line.
    received = []
    if not nothing and HEADER_TOUCHES not in chosen and _not_exclusive(headers):
        try:
            received = received_touches(ccfg)
        except ValueError as exc:
            out["refusal"] = (f"has a `For {answered.project}` section that sets no `**{HEADER_TOUCHES}:**`, and what "
                              f"{answered.project}'s seldon.yaml says its returns write cannot be used: {exc}. Set "
                              f"`**{HEADER_TOUCHES}:**` in the section to the paths this return writes there")
            return out
    driver = get_neo4j_driver(ccfg)
    try:
        database = ccfg["neo4j"]["database"]
        token = N.allocate(answered.root, driver, database, _prefix_for(answered, prefix, driver, database))["token"]
    finally:
        driver.close()
    # SEL-126: the token is known only now, so the default Touches (its own evidence directory) is added here.
    headers = _with_default_touches(headers, token, received)
    date = datetime.now(timezone.utc).date().isoformat()
    rel = f"cc_tasks/{date}_{token}_{slug(title)}.md"
    # A return closed at filing waits on nothing.
    after = None if nothing else _with_producer_wait(after, producer, task_id,
                                                     producer_state(project_dir, config, task_id))
    text = render(token=token, title=title, producer=producer, task_id=task_id,
                  task_token=str(task_token) if task_token else None, task_rel=task_rel, result_rel=result_rel,
                  commit=commit, where=where, answered=answered, after=after, headers=headers, body=section["body"],
                  date=date, task_file_stem=Path(rel).stem, also=every[1:])
    # SEL-042 Part E (AD-038-R30): refused before anything is written, the dry run included.
    too_long = F.name_refusal(answered.root / "cc_tasks", Path(rel).name)
    if too_long:
        raise ReturnError(f"the return {rel} was not written: {too_long}")
    out.update(refusal=consumer_refusal(answered, ccfg, text, headers), rel_path=rel, token=token, text=text,
               nothing=nothing)
    return out


def write_return(project_dir: Path, config: Optional[dict], task_path: Path, task_id: str, *,
                 to: Optional[str] = None, prefix: Optional[str] = None, dry_run: bool = False,
                 result_path: Optional[Path] = None, actor: str = "cc", emit=None,
                 answers: Optional[str] = None) -> dict:
    """Write and register the return of the task at `task_path` (registered as `task_id`) in its consumer.

    The file is written into the consumer's primary checkout and registered there by `register_task_file`, which
    commits it (AD-036-R12) and applies every gate the consumer's registration applies (the candidacy headers, the
    number, the After ref). An existing return is reported, not written twice.

    Returns:
        `{status, rel_path, consumer, artifact_id, token, text}`; `status` is `existing`, `written` or `dry_run`.

    Raises:
        ReturnError: the task answers nothing, `to` names another repository, no RESULT or no `For <consumer>` section in
            it, a section that sets a header the writer owns or one the consumer's registration refuses (SEL-335; the
            dry run refuses it too), or a registration the consumer refused for what only it reads (the file is
            removed again, so a refusal leaves the consumer's tree as it was).

    `answers` stands in for a task file with no Answers header (`seldon cc return --answers`, SEL-023). When the
    answered filing is registered in THIS repository's graph (AD-036-R18), it is walked to `completed` once its
    return is registered (AD-036-R17: a filing closes with its return), if the answering task's work is on main
    (`work_on_main`). SEL-111 (AD-036 ADDENDUM 24): otherwise the result carries `filings_close_at_merge` and the
    filings are closed by the task's merge (`close_at_merge`).
    """
    from seldon.commands.cc import _get_domain_config, register_task_file
    from seldon.config import get_neo4j_driver, load_project_config

    say = emit or (lambda _m: None)
    project_dir = Path(project_dir)
    task_path = Path(task_path)
    text = task_path.read_text(encoding="utf-8", errors="replace")
    try:
        every = resolve_all(text, project_dir, config, values=answers, to=to, task_id=task_id)
    except ValueError as exc:
        raise ReturnError(str(exc)) from exc
    if not every:
        raise ReturnError(f"{_rel(project_dir, task_path)} carries no `**{HEADER_ANSWERS}:**` header and "
                          f"nothing is recorded as its answer, so it answers no filing and has no consumer to return "
                          f"to. Grammar: {ANSWERS_GRAMMAR}.")
    answered = every[0]
    if to and to not in (answered.project, Path(answered.root).name):
        raise ReturnError(f"--to {to} is not the repository the task answers ({answered.label})")
    producer = producer_name(project_dir)
    existing = find_return(answered.root, producer, task_id)
    if existing is not None:
        out = {"status": "existing", "rel_path": existing.rel_path, "consumer": str(answered.root),
               "artifact_id": existing.registered, "problems": existing.problems, "token": None, "text": None}
        if not existing.problems and not dry_run:
            # A re-run after a return whose filing was not closed (the close failed, or predates AD-036-R17), or,
            # since SEL-074, one naming a filing the task answered that its first run did not: the one return the
            # task has answers it too (AD-036 ADDENDUM 19), so no second return is written.
            out.update(_close_or_defer(project_dir, config, every, existing.rel_path, actor, say, task_id))
        return out

    task_rel = _rel(project_dir, task_path)
    result_path = result_path or task_path.with_name(f"{task_path.stem}_RESULT.md")
    if not result_path.is_file():
        raise ReturnError(f"no RESULT at {_rel(project_dir, result_path)}: the return is written from its "
                          f"`## For {answered.project}` section")
    section = consumer_section(result_path.read_text(encoding="utf-8", errors="replace"), consumer_names(answered))
    # SEL-335: the judgment the Stop gate applies before the session ends (`judge_return`), the dry run's too.
    draft = judge_return(project_dir, config, every, section, task_text=text, task_rel=task_rel, task_id=task_id,
                         result_rel=_rel(project_dir, result_path), prefix=prefix)
    if draft["refusal"]:
        raise ReturnError(f"{_rel(project_dir, result_path)} {draft['refusal']}")
    rel, body, nothing = draft["rel_path"], draft["text"], draft["nothing"]
    out = {"status": "dry_run", "rel_path": rel, "consumer": str(answered.root), "artifact_id": None,
           "token": draft["token"], "text": body}
    if dry_run:
        return out

    ccfg = load_project_config(answered.root)
    driver = get_neo4j_driver(ccfg)
    database = ccfg["neo4j"]["database"]
    try:
        path = answered.root / rel
        if path.exists():
            raise ReturnError(f"{path} already exists and does not return this task; nothing was written")
        # AD-038-R20: the write and the registration (which commits it) hold the consumer's filing lock, so the
        # consumer's dispatcher never reads its tree with the return on disk and unregistered.
        from seldon.core import filing as F
        try:
            with F.filing_lock(answered.root, ccfg, holder=f"seldon cc return {rel}"):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(body, encoding="utf-8")
                try:
                    reg = register_task_file(project_dir=answered.root, config=ccfg, driver=driver,
                                             database=database, domain_config=_get_domain_config(ccfg),
                                             session_id=None, task_path=path, actor=actor, allow_untracked=True,
                                             emit=say)
                except (ValueError, FileNotFoundError) as exc:
                    # Refused before anything was created there (every registration refusal is), so the file goes
                    # too: a refused return left on disk would dirty the consumer's tree and its dispatcher would
                    # refuse c7.
                    path.unlink(missing_ok=True)
                    raise ReturnError(f"{answered.project} refused the return {rel}: {exc}") from exc
                if nothing:
                    out["completed_at_filing"] = _complete_at_filing(answered.root, ccfg, driver, database,
                                                                     reg["artifact_id"], actor, say, nothing)
        except F.FilingError as exc:
            raise ReturnError(f"the return {rel} was not written: {exc}") from exc
    finally:
        driver.close()
    found = find_return(answered.root, producer, task_id)
    out.update(status="written", artifact_id=reg["artifact_id"],
               problems=found.problems if found else [f"{rel} was written but is not found as a return"])
    if found and not found.problems:
        out.update(_close_or_defer(project_dir, config, every, rel, actor, say, task_id))
    return out


#: SEL-111 Part B (AD-036-R17 as amended by AD-036 ADDENDUM 24): a return written while its answering task's work is
#: not on main is written and registered, and the filings it answers are closed by the merge, not by the return. The
#: key `write_return`'s result carries, and the word its output says, when the closing waits.
FILINGS_CLOSE_AT_MERGE = "filings_close_at_merge"


def work_on_main(project_dir: Path, config: Optional[dict], task_id: str) -> bool:
    """SEL-111 Part B: does the answering task's state say its work is on main?

    Yes when the return is written from the producer's main branch itself (an in-place task, or the dispatcher's own
    finish in the primary checkout after the fast-forward), when the task is `completed` or `verified`
    (`cross_project.SATISFIED_STATES`), or when it is `in_progress` and its last `dispatch_finished` says `merged` (the
    merge landed and the walk has not run yet), or, SEL-328, `blocked` by a finish that merged and owed only this return
    (`return_unfiled`): no later merge would close its filings. No otherwise: a worktree session's `seldon cc return`
    runs on its own branch, which may be kept and never merged (hazbrief-mcp HB-246 round one)."""
    from seldon.core.cross_project import SATISFIED_STATES
    from seldon.core.events import read_events
    main = ((config or {}).get("dispatch") or {}).get("branch", "main")
    if _git(project_dir, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() == main:
        return True
    state = producer_state(project_dir, config, task_id)
    if state in SATISFIED_STATES:
        return True
    landed = {"in_progress": "merged", "blocked": RETURN_UNFILED}.get(state)
    if landed is None:
        return False
    finishes = [(e.get("payload") or {}) for e in read_events(project_dir)
                if e.get("event_type") == "dispatch_finished" and (e.get("payload") or {}).get("task_id") == task_id]
    return bool(finishes) and finishes[-1].get("outcome") == landed


def _close_or_defer(project_dir: Path, config: Optional[dict], every: list, rel_path: str, actor: str, say,
                    task_id: str) -> dict:
    """Close the filings now (`_close_each`) when the work is on main; otherwise record on the answering task what
    its return answers (SEL-082's `answers_external`, which the merge reads back) and close nothing."""
    if work_on_main(project_dir, config, task_id):
        closed = _close_each(project_dir, config, every, rel_path, actor, say, task_id)
        return {"filings_closed": closed, "filing_closed": bool(closed)}
    added = record_answers(project_dir, config, task_id, every, actor=actor)
    if added:
        say(f"task {task_id[:8]} now answers {', '.join(added)} ({PROPERTY}, SEL-082)")
    local = [a.artifact_id[:8] for a in every if a.local]
    if local:
        say(f"{FILINGS_CLOSE_AT_MERGE}: filing(s) {', '.join(local)} stay open until task {task_id[:8]} merges; "
            f"its work is not on main yet (SEL-111, AD-036-R17 as amended)")
    return {"filings_closed": [], "filing_closed": False, FILINGS_CLOSE_AT_MERGE: True}


def close_at_merge(project_dir: Path, config: Optional[dict], task_path: Path, task_id: str, *, actor: str = "cc",
                   emit=None) -> list:
    """SEL-111 Part B: at the answering task's merge, close the filings the return its session filed answers.

    The filings are the task's Answers header and what its `answers_external` records (a filing a session added by
    `seldon cc return --answers`, recorded when the closing was deferred). Idempotent: `_close_each` reports a filing
    already closed and walks nothing. Returns the ids walked.

    Raises:
        ReturnError: the filings do not resolve, or no committed return answers the task."""
    say = emit or (lambda _m: None)
    text = Path(task_path).read_text(encoding="utf-8", errors="replace")
    try:
        every = resolve_all(text, project_dir, config, task_id=task_id)
    except ValueError as exc:
        raise ReturnError(str(exc)) from exc
    if not every:
        return []
    found = find_return(every[0].root, producer_name(project_dir), task_id)
    if found is None or found.problems:
        raise ReturnError(f"no committed return answers {task_id[:8]} in {every[0].root}"
                          + (f": {'; '.join(found.problems)}" if found is not None else ""))
    return _close_each(project_dir, config, every, found.rel_path, actor, say, task_id)


def _split(value: Optional[str]) -> list:
    """The qualified ids a stored :data:`PROPERTY` holds."""
    return [q.strip() for q in (value or "").split(",") if q.strip()]


def _as_ref(qualified: str) -> tuple:
    """A stored `<repo>:<uuid>` as `(repo, ref)`. An Answers ref is a stem, a task number or a hyphen-free id prefix
    (`dispatch._AFTER_ID_RE`), so the id is given by its first group, eight hex digits. A prefix two tasks share is
    refused `after_unresolved` by the resolver, never guessed."""
    repo, _, aid = qualified.partition(":")
    return repo, aid.split("-", 1)[0]


def _recorded_answers(config: Optional[dict], task_id: str) -> list:
    """The task's `answers_external`, one `<repo>:<id>` each; empty when the project names no graph."""
    if not (config or {}).get("neo4j"):
        return []
    from seldon.config import get_neo4j_driver
    driver = get_neo4j_driver(config)
    try:
        with driver.session(database=config["neo4j"]["database"]) as s:
            row = s.run(f"MATCH (t:Artifact:ResearchTask {{artifact_id: $id}}) RETURN t.{PROPERTY} AS v",
                        id=task_id).single()
    finally:
        driver.close()
    return _split(row["v"] if row else None)


def _close_each(project_dir: Path, config: Optional[dict], every: list, rel_path: str, actor: str, say,
                task_id: str) -> list:
    """AD-036-R17 for every filing in this graph the one return answers: each still open is walked to `completed`,
    recording `rel_path` and `task_id` as what closed it. Returns the ids walked. A filing in the consumer's own graph
    is the consumer's to close (R16), so it is skipped. The answering task then names every filing the return answers
    (:func:`record_answers`, SEL-082)."""
    walked_ids = []
    for a in every:
        if not a.local:
            continue
        walked = close_filing(project_dir, config, a, rel_path, actor=actor, task_id=task_id)
        if walked:
            walked_ids.append(a.artifact_id)
        say(f"filing {a.artifact_id[:8]} closed by its return {rel_path} ({walked} -> completed; AD-036-R17)"
            if walked else f"filing {a.artifact_id[:8]} was already closed")
    added = record_answers(project_dir, config, task_id, every, actor=actor)
    if added:
        say(f"task {task_id[:8]} now answers {', '.join(added)} ({PROPERTY}, SEL-082)")
    return walked_ids


# ---------------------------------------------------------------- a replaced task's answers (SEL-342)

@dataclass
class Carried:
    """What a superseded task's filings become: the replacing task's new :data:`PROPERTY` (None: nothing to write),
    the filings added, whether that task is already finished, its file, and the lines the command prints."""

    value: Optional[str] = None
    added: list = field(default_factory=list)
    finished: bool = False
    source_file: Optional[str] = None
    lines: list = field(default_factory=list)


def _short(qualified: list) -> str:
    return ", ".join(":".join(_as_ref(q)) for q in qualified)


def _task_text(project_dir: Path, node: dict) -> str:
    path = Path(project_dir) / (node.get("source_file") or "")
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""


def plan_carry(project_dir: Path, old: dict, new: Optional[dict]) -> Optional[Carried]:
    """What superseding `old` by `new` (graph nodes; `new` None when nothing is named) does to the filings `old` was
    to answer. Reads, never writes: `artifacts.transition_task` writes the value in the supersede's own append.

    SEL-342 (filing c5d8f1b8, AD-036 ADDENDUM 36). The filings are `old`'s record and what its file's header resolves
    to. One already closed is answered, so it is not carried. The rest go to `new` when it can still answer them: a
    live or finished task whose own answers, if any, go to the same repository (a task has one return). Otherwise they
    stay open and the line says so. Nothing here refuses the supersede; what could not be read is said."""
    from seldon.config import load_project_config
    from seldon.core.cross_project import DEAD_END_STATES, SATISFIED_STATES, read_targets

    text, recorded = _task_text(project_dir, old), _split(old.get(PROPERTY))
    if not recorded and answers_of(text)["kind"] == "absent":
        return None
    config, out, old8 = load_project_config(Path(project_dir)), Carried(), old["artifact_id"][:8]
    header = []
    try:
        header = resolve_all(text, project_dir, config)
    except Exception as exc:                                        # noqa: BLE001  (said; the record is carried)
        out.lines.append(f"what {old8}'s `**{HEADER_ANSWERS}:**` header names could not be read "
                         f"({type(exc).__name__}: {str(exc)[:300]}); only its recorded filings are looked at")
    named = merge_answers(", ".join(recorded), [a.qualified for a in header])[0]
    states = read_targets(_split(named), project_dir, config)
    waiting = [q for q, t in states.items() if t.state not in SATISFIED_STATES | DEAD_END_STATES]
    if not waiting:
        return out
    left = f"still open, with no task to answer: {_short(waiting)}, which {old8} was to answer"
    remedy = f"Answer in a task that carries `**{HEADER_ANSWERS}:** {_short(waiting)}`"
    if new is None:
        out.lines.append(f"{left}. {remedy}")
        return out
    new8, state = new["artifact_id"][:8], new.get("state")
    if new.get("artifact_type") != "ResearchTask" or state in DEAD_END_STATES:
        out.lines.append(f"{left}; {new8} is a {new.get('artifact_type')} in state {state}. {remedy}")
        return out
    out.value, out.added = merge_answers(new.get(PROPERTY), waiting)
    if not out.added:
        out.value = None
        return out
    try:
        every = resolve_all(_task_text(project_dir, new), project_dir, config,
                            values=[":".join(_as_ref(q)) for q in _split(out.value)])
    except Exception as exc:                                        # noqa: BLE001  (said; the supersede stands)
        out.value, out.added = None, []
        out.lines.append(f"{left}; {new8} cannot carry it ({type(exc).__name__}: {str(exc)[:300]}). {remedy}")
        return out
    out.finished, out.source_file = state in SATISFIED_STATES, new.get("source_file")
    out.lines.append(f"{new8} now answers {_short(out.added)}, carried from {old8}")
    try:
        found = find_return(every[0].root, producer_name(project_dir), old["artifact_id"])
    except Exception as exc:                                        # noqa: BLE001  (said)
        found = None
        out.lines.append(f"whether {old8} had filed a return could not be read ({type(exc).__name__}: "
                         f"{str(exc)[:200]})")
    if found is not None:
        out.lines.append(f"{old8} had filed the return {found.rel_path}, which waits on {old8} and is left over: "
                         f"{new8}'s own return replaces it")
    return out


def settle_carry(project_dir: Path, new_id: str, carried: Carried, actor: str) -> list:
    """After the supersede: a finished replacing task has no merge to come, so the filings it now answers close by the
    return it has filed, or the line names the command that files one. Returns the lines to print."""
    from seldon.config import load_project_config

    if not (carried.added and carried.finished):
        return []
    file = carried.source_file or new_id
    command = f"`seldon cc return {file}` on main"
    path = Path(project_dir) / (carried.source_file or "")
    if not path.is_file():
        return [f"{new_id[:8]} is finished and its task file is not here, so its filings stay open; run {command}"]
    said: list = []
    try:
        config = load_project_config(Path(project_dir))
        if completion_refusal(project_dir, config, path, new_id) is None:
            close_at_merge(project_dir, config, path, new_id, actor=actor, emit=said.append)
            return said
    except Exception as exc:                                        # noqa: BLE001  (said, with the command)
        return said + [f"{new_id[:8]} is finished, but its filings did not close ({type(exc).__name__}: "
                       f"{str(exc)[:300]}); run {command}"]
    return [f"{new_id[:8]} is finished and has filed no return, so its filings stay open until you run {command}; its "
            f"RESULT needs the consumer's section"]
