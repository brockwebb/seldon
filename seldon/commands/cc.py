"""CC task completion tracking — seldon cc complete."""
from __future__ import annotations

import hashlib
import re
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path

import click

from seldon import models
from seldon.config import load_project_config, get_neo4j_driver, get_current_session
from seldon.core.artifacts import (
    create_artifact, ledger_only, plan_artifact, plan_update_artifact, update_artifact, walk_to_completed,
)
from seldon.core.events import make_event
from seldon.core.dispatch import (
    AFTER_GRAMMAR,
    AFTER_UNRESOLVED as _D_AFTER_UNRESOLVED,
    ADDENDUM_CARRIES_HEADER as _D_ADDENDUM_CARRIES_HEADER,
    ANSWERS_UNRESOLVED as _D_ANSWERS_UNRESOLVED,
    HEADER_AFTER,
    after_ref_is_id,
    parse_after,
    _header_value,
)
from seldon.core.filing import FILING_UNADDRESSED
from seldon.core.returns import NO_ADDRESS
from seldon.domain.loader import load_domain_config


def _file_hash(path: Path) -> str:
    """Compute SHA-256 of file content."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


# Where the immutable SPEC ends and the append-only region begins.
#
# A task file has three lifecycles and only one is immutable:
#   spec     — the agreement, frozen at registration; this is what the hash guards
#   ruling   — new INPUT arriving after registration (deciding an already-posed
#              question is not a goalpost move)
#   findings — OUTPUT; cannot be part of the agreement, it does not exist yet
#
# Preferred terminator is the explicit marker; failing that, the first RULING /
# Findings / ADDENDUM heading. Heading match is tolerant of level, case and
# suffixes ("## Findings (2026-07-16, CC)").
_SPEC_END_MARKER_RE = re.compile(r"^\s{0,3}<!--\s*SPEC\s+END\s*-->", re.IGNORECASE)
_APPEND_HEADING_RE = re.compile(
    r"^\s{0,3}#{1,6}\s*(findings|ruling|addendum)\b", re.IGNORECASE
)

# Marks artifacts whose file_hash covers the SPEC ONLY (everything above the
# first Findings heading). Absent on artifacts registered before this scope
# existed — those carry a whole-file hash and are handled as legacy below.
HASH_SCOPE_SPEC = "spec"


def _split_spec(text: str) -> tuple[str, bool]:
    """Split task-file text at the end of the immutable spec region.

    Returns ``(spec_text, had_terminator)``. ``spec_text`` is everything ABOVE
    the terminator, right-stripped so trailing blank lines before it do not
    perturb the hash.

    An explicit ``<!-- SPEC END -->`` marker wins if present, so a task can put
    the boundary exactly where it wants; otherwise the first RULING / Findings /
    ADDENDUM heading terminates the spec.

    Why this exists: every task file in this project ends with "append findings
    under ## Findings", so hashing the whole file guarantees that a *correctly
    executed* task is hash-divergent by the time it is completed, and the
    sanctioned completion path can never succeed. Hashing the spec keeps the
    real invariant — **the spec is immutable, the append region is additive** —
    enforced, instead of abandoning enforcement to make completion possible.
    """
    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if _SPEC_END_MARKER_RE.match(line):
            return "".join(lines[:i]).rstrip(), True
    for i, line in enumerate(lines):
        if _APPEND_HEADING_RE.match(line):
            return "".join(lines[:i]).rstrip(), True
    return text.rstrip(), False


def _spec_hash(path: Path) -> str:
    """SHA-256 of the task file's SPEC section (above the first Findings heading).

    Appending findings does not change this value; editing the spec does.
    """
    text = path.read_text(encoding="utf-8", errors="surrogateescape")
    spec, _ = _split_spec(text)
    return hashlib.sha256(spec.encode("utf-8", errors="surrogateescape")).hexdigest()


def _get_domain_config(config: dict):
    domain_name = config["project"].get("domain", "research")
    domain_yaml = Path(__file__).parent.parent / "domain" / f"{domain_name}.yaml"
    return load_domain_config(domain_yaml)


def _name_from_filepath(filepath: str) -> str:
    """Derive a human-readable name from a CC task filename.

    Strips date prefix (YYYY-MM-DD_), replaces underscores with spaces, drops .md.
    E.g. "cc_tasks/2026-04-03_some_task.md" → "some task"
    """
    stem = Path(filepath).stem  # drop .md
    # Strip leading date prefix YYYY-MM-DD_
    stem = re.sub(r"^\d{4}-\d{2}-\d{2}_", "", stem)
    return stem.replace("_", " ")


# Structural match for any metadata-style line: optional `**`, a capitalized key
# (words, spaces, `_`, `-`), a colon, optional closing `**`, then whitespace or
# end-of-string. Intentionally key-agnostic so new metadata keys (Location,
# Severity, Owner, Depends on, Estimate, …) are recognized without maintenance.
_METADATA_RE = re.compile(
    r"^\*?\*?[A-Z][A-Za-z0-9 _-]{0,40}:\*?\*?(\s|$)",
)

# A line that is entirely bold (`**...**`) is a callout or banner, never the
# task's subject. The canonical offender is the immutability banner every task
# file carries; it survives _METADATA_RE because its first sentence ends in `.`
# rather than `:`, so it needs its own rule.
_BOLD_ONLY_RE = re.compile(r"^\*\*\s*\S.*\S\s*\*\*$")

# ATX H1 (`# <title>`). A markdown header is a single physical line by
# construction, so a title-based description is immune to the hard-wrap
# fragmenting that let prose extraction capture a mid-sentence metadata
# continuation line as the "description".
_H1_RE = re.compile(r"^#\s+(.+?)\s*$")

# Boilerplate that may precede the subject in a task-file H1:
#   "CC Task: <subject>"        "Task: <subject>"
#   "CC Task T4: <subject>"     "CC Task — <subject>"
# The separator may be a colon, an em dash, an en dash, or a hyphen. Only the
# separator forms are stripped; "Task list overhaul" is a title, not boilerplate
# plus a subject, because nothing separates a prefix from a subject there.
_TITLE_BOILERPLATE_RE = re.compile(
    r"^(?:CC\s+)?Task(?:\s+[\w.-]+)?\s*[:—–-]\s*(.+)$", re.IGNORECASE
)

# An H1 that is *only* the boilerplate ("# CC Task", "# Task T4:") names no
# subject, so it must not become the description — fall through to prose.
_TITLE_BOILERPLATE_ONLY_RE = re.compile(
    r"^(?:CC\s+)?Task(?:\s+[\w.-]+)?\s*[:—–-]?\s*$", re.IGNORECASE
)


def _subject_from_h1(title: str) -> str:
    """Reduce an H1's text to the task subject.

    Strips a leading ``CC Task`` / ``Task`` prefix (with an optional task id and
    a colon, em dash, en dash or hyphen separator). A title carrying no such
    prefix is already the subject and is returned unchanged.

    Args:
        title: Text of the H1, with the leading ``#`` and surrounding whitespace
            already removed.

    Returns:
        The subject, or an empty string when the title is pure boilerplate and
        names no subject.
    """
    title = title.strip()
    if _TITLE_BOILERPLATE_ONLY_RE.match(title):
        return ""
    match = _TITLE_BOILERPLATE_RE.match(title)
    if match:
        return match.group(1).strip()
    return title


def _description_looks_like_metadata(text: str) -> bool:
    """Return True if text still looks like metadata or a banner, not a description.

    Used as a defensive second layer after extraction — if the chosen
    description matches the metadata pattern or is an all-bold banner line,
    emit a warning so the user knows auto-extraction went wrong.

    Args:
        text: The extracted description.

    Returns:
        True when the text should be treated as a failed extraction.
    """
    if not text:
        return False
    return bool(_METADATA_RE.match(text)) or bool(_BOLD_ONLY_RE.match(text))


#: How a description was obtained. Callers use this to decide whether the
#: "looks like metadata" warning is meaningful: a colon inside an authored H1
#: title ("Defect sweep: registry contract") is ordinary punctuation, while the
#: same shape found in the body is very likely a metadata key.
DESCRIPTION_SOURCE_TITLE = "h1"
DESCRIPTION_SOURCE_PROSE = "prose"
DESCRIPTION_SOURCE_FILENAME = "filename"


def _extract_description_with_source(filepath: Path) -> tuple[str, str]:
    """Extract a description and report which strategy produced it.

    Strategy, in order:
      1. The first H1's subject — the title with any ``CC Task`` / ``Task``
         boilerplate prefix stripped (see :func:`_subject_from_h1`). The title
         is where a task file states what it is about, and an H1 is a single
         physical line, so this is immune to the hard-wrap fragmenting that
         made prose extraction capture half a sentence. An H1 that is nothing
         but boilerplate names no subject and does not win.
      2. Otherwise, the first substantive PARAGRAPH — consecutive prose lines
         joined — skipping headers, horizontal rules, whole metadata blocks
         (a metadata line AND its hard-wrapped continuation lines), and
         all-bold banner paragraphs such as the immutability notice.
      3. Otherwise, the filename.

    Args:
        filepath: Path to the CC task markdown file.

    Returns:
        ``(description, source)`` where description is truncated to 200
        characters and source is one of :data:`DESCRIPTION_SOURCE_TITLE`,
        :data:`DESCRIPTION_SOURCE_PROSE`, :data:`DESCRIPTION_SOURCE_FILENAME`.

    Raises:
        OSError: If the file cannot be read.
    """
    lines = filepath.read_text().splitlines()

    # 1. Prefer the first H1's subject.
    for line in lines:
        h1 = _H1_RE.match(line.strip())
        if h1:
            subject = _subject_from_h1(h1.group(1))
            if subject:
                return subject[:200], DESCRIPTION_SOURCE_TITLE
            break  # H1 carries no subject → fall through to prose

    # 2. First substantive paragraph, metadata- and banner-aware.
    i, n = 0, len(lines)
    while i < n:
        stripped = lines[i].strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("---"):
            i += 1
            continue
        if _METADATA_RE.match(stripped):
            # Skip the whole metadata value, including hard-wrapped
            # continuation lines, up to the next blank line — otherwise the
            # second physical line of a wrapped **Priority:** becomes the
            # "description" (the original fragment bug).
            i += 1
            while i < n and lines[i].strip():
                i += 1
            continue
        # Candidate prose — collect the wrapped paragraph whole.
        para: list[str] = []
        while i < n:
            t = lines[i].strip()
            if not t or t.startswith("#") or t.startswith("---"):
                break
            para.append(t)
            i += 1
        joined = " ".join(para)
        if _BOLD_ONLY_RE.match(joined):
            # An all-bold paragraph is a banner (e.g. the immutability notice),
            # not the task subject. Keep looking.
            continue
        return joined[:200], DESCRIPTION_SOURCE_PROSE

    return filepath.name, DESCRIPTION_SOURCE_FILENAME


def _extract_description(filepath: Path) -> str:
    """Extract a one-line description from a CC task file.

    Thin wrapper over :func:`_extract_description_with_source` for callers that
    do not care how the description was obtained.

    Args:
        filepath: Path to the CC task markdown file.

    Returns:
        The extracted description, truncated to 200 characters.

    Raises:
        OSError: If the file cannot be read.
    """
    return _extract_description_with_source(filepath)[0]


def _warn_if_description_suspicious(
    filepath: Path,
    description: str,
    source: str = DESCRIPTION_SOURCE_PROSE,
) -> None:
    """Warn on stderr when an auto-extracted description looks wrong.

    A description taken from an authored H1 title is never flagged for metadata
    shape — a colon in a title is punctuation, not a metadata key — but a
    fallback to the filename is always flagged.

    Args:
        filepath: The task file the description came from.
        description: The extracted description.
        source: Which strategy produced it; see ``DESCRIPTION_SOURCE_*``.

    Returns:
        None. This never fails the registration.
    """
    if source == DESCRIPTION_SOURCE_FILENAME:
        looks_bad = True
    elif source == DESCRIPTION_SOURCE_TITLE:
        looks_bad = False
    else:
        looks_bad = _description_looks_like_metadata(description)
    if not looks_bad:
        return
    click.echo(
        "WARNING: extracted description may be metadata, not task description.\n"
        f"  File: {filepath}\n"
        f'  Extracted: "{description[:60]}..."\n'
        "  Consider adding a description section or using --description to override.",
        err=True,
    )


# ---------------------------------------------------------------------------
# The `**After:**` header — ordering the dispatcher can read
# ---------------------------------------------------------------------------
#
# Decision 3 of `ai-readiness-kg/cc_tasks/2026-09-19_seldon_hygiene_superseded_cadence_after.md`.
# The grammar lives beside the other task-file headers in `seldon.core.dispatch`; what lives
# here is the RESOLUTION of a ref to a task, and the write — through `add_chain`, the one
# function `seldon task precede`, `seldon task chain` and `seldon_task_chain` already use, so
# self-loops and cycles are refused by the code that already refuses them.
#
# A refusal writes NOTHING. Resolution runs before `create_artifact`, so an unresolvable ref
# leaves no half-registered task behind — the same standing `network_undeclared` has at the
# dispatcher: refuse with the grammar quoted, change nothing.

#: The refusal reason, so a log and a message speak one word for it.
#: AD-036-R4: the prefix every prior-art registration refusal starts with.
PRIOR_ART_REFUSAL = "AD-036-R4"
#: The dispatcher's word too since SEL-011, so it is defined once, beside the grammar.
AFTER_UNRESOLVED = _D_AFTER_UNRESOLVED
#: SEL-052: an After ref that resolves to a filing, which never runs (`resolve_after_refs`).
AFTER_UNRUNNABLE = "after_unrunnable"

#: Decision 4: SEQUENCING stays prose, and this catches the sentence in it that is trying to
#: be an edge. A WARNING and never a refusal — Seldon does not guess an edge from a sentence,
#: and a task whose SEQUENCING says something the author did not mean as ordering is not a
#: task to refuse. It fires only when there is no `After` header to have said it properly.
_SEQUENCING_LINE_RE = re.compile(r"^.*\*\*SEQUENCING[^*]*\*\*(?P<rest>.*)$",
                                 re.IGNORECASE | re.MULTILINE)
_SEQUENCING_ORDER_RE = re.compile(r"\b(?:not\s+)?(?:launched|run|executed)\s+"
                                  r"(?:before|after|until)\b", re.IGNORECASE)
_SEQUENCING_TASKFILE_RE = re.compile(r"(?:cc_tasks/)?(\d{4}-\d{2}-\d{2}_[A-Za-z0-9._-]+)\.md")


def sequencing_lint(text: str, own_stem: str) -> str | None:
    """The warning decision 4 asks for, or None.

    Args:
        text: The task file.
        own_stem: This file's own stem, so a SEQUENCING line that names only itself does not
            fire.
    """
    if _header_value(text, HEADER_AFTER) is not None:
        return None
    for m in _SEQUENCING_LINE_RE.finditer(text):
        rest = m.group("rest")
        others = [s for s in _SEQUENCING_TASKFILE_RE.findall(rest) if s != own_stem]
        if _SEQUENCING_ORDER_RE.search(rest) or others:
            named = f" It names {', '.join(sorted(set(others)))}." if others else ""
            return (f"Warning: this task's SEQUENCING line states an ordering nothing "
                    f"reads.{named} A dispatcher reads `precedes` edges only; SEQUENCING is "
                    f"prose. Declare it in an `**After:**` header ({AFTER_GRAMMAR}) "
                    f"and `cc register` writes the edge.")
    return None


def resolve_after_refs(driver, database: str, refs, *, refuse_filings: bool = False) -> list:
    """Each ref to exactly one ResearchTask id, in the order given.

    `refuse_filings` (SEL-052, AD-036-R33): set by the `**After:**` readers, never by the `**Answers:**` resolver,
    whose ref must name a filing.

    A ref is tried BOTH ways when it could be either — a stem and an id prefix — and the union
    must be one artifact. Trying one interpretation first would make the answer depend on the
    order of two rules nobody can see from the task file.

    Raises:
        ValueError: A ref that resolves to nothing or to more than one task. The message
            carries `after_unresolved` and the grammar, and the caller writes nothing.
    """
    resolved: list = []
    with driver.session(database=database) as session:
        for ref in refs:
            rows = session.run(
                "MATCH (t:Artifact:ResearchTask) "
                "WHERE t.source_file = $md OR t.source_file = $stem "
                "   OR t.source_file ENDS WITH $suffix "
                "RETURN DISTINCT t.artifact_id AS id, t.source_file AS src, t.task_kind AS kind",
                md=f"cc_tasks/{ref}.md", stem=ref, suffix=f"/{ref}.md",
            ).data()
            ids = {r["id"]: r["src"] for r in rows}
            kinds = {r["id"]: r["kind"] for r in rows}
            if after_ref_is_id(ref):
                by_id = session.run(
                    "MATCH (t:Artifact:ResearchTask) WHERE t.artifact_id STARTS WITH $p "
                    "RETURN t.artifact_id AS id, t.source_file AS src, t.task_kind AS kind", p=ref).data()
                ids.update({r["id"]: r["src"] for r in by_id})
                kinds.update({r["id"]: r["kind"] for r in by_id})
            if not ids:
                raise ValueError(
                    f"{AFTER_UNRESOLVED}: After ref {ref!r} names no registered ResearchTask. "
                    f"Grammar: {AFTER_GRAMMAR}. Nothing was written.")
            if len(ids) > 1:
                shown = ", ".join(f"{i[:8]} ({s})" for i, s in sorted(ids.items()))
                raise ValueError(
                    f"{AFTER_UNRESOLVED}: After ref {ref!r} is ambiguous — it names "
                    f"{len(ids)} tasks: {shown}. Grammar: {AFTER_GRAMMAR}. "
                    f"Nothing was written.")
            only = next(iter(ids))
            if refuse_filings and kinds.get(only) == "filing":
                # SEL-052 (factory's 2026-11-26 filing, item 1): a filing is never a candidate and completes only when
                # another task's return closes it (AD-036-R17), so a wait on it holds this task with nothing saying
                # why (squiddy SQ-143 sat two days behind 750348cb). Wait on the task that answers it instead.
                raise ValueError(
                    f"{AFTER_UNRUNNABLE}: After ref {ref!r} names a filing ({only[:8]}, {ids[only]}), which is never "
                    f"dispatched and completes only when its answer is returned; name the task that answers it. "
                    f"Nothing was written.")
            resolved.append(only)
    return resolved


def read_after(text: str, driver, database: str) -> list:
    """The predecessors this task file declares, resolved. `[]` for `none` or an absent header.

    Raises:
        ValueError: The header does not parse, or a ref does not resolve to exactly one task.
    """
    return [pred for pred, _ in read_after_edges(text, driver, database)]


def read_after_edges(text: str, driver, database: str) -> list:
    """`(predecessor id, kind)` for each local entry of the After header, in the order given (SEL-097).

    `kind` is the entry's `reads`, `writes` or `order` (AD-034-R48), or None for a bare entry, which is written with
    no kind and reads as `order`, as every edge registered before the kind existed.

    Raises:
        ValueError: The header does not parse (an unknown kind included, naming the entry), or a ref does not resolve
            to exactly one task.
    """
    parsed = parse_after(_header_value(text, HEADER_AFTER))
    if parsed["kind"] is None:
        raise ValueError(f"{AFTER_UNRESOLVED}: {parsed['error']} Nothing was written.")
    local = [r for r in parsed["refs"] if ":" not in r]
    if not local:
        return []
    ids = resolve_after_refs(driver, database, local, refuse_filings=True)
    return [(pred, parsed["edge_kinds"].get(ref)) for ref, pred in zip(local, ids)]


def read_after_waits(text: str, project_dir: Path, config: dict) -> list:
    """The cross-project waits this task file declares (`<project>:<ref>` After entries), resolved to their stored
    `<project>:<artifact_id>` form in the OTHER graph, which is read and never written (AD-038-R8).

    Raises:
        ValueError: A ref whose project or task does not resolve, carrying `after_unresolved`; the caller writes
            nothing.
    """
    from seldon.core import cross_project

    parsed = parse_after(_header_value(text, HEADER_AFTER))
    if parsed["kind"] is None:
        raise ValueError(f"{AFTER_UNRESOLVED}: {parsed['error']} Nothing was written.")
    out = []
    for ref in (r for r in parsed["refs"] if ":" in r):
        try:
            out.append(cross_project.resolve_after_ref(ref, project_dir, config))
        except ValueError as exc:
            message = str(exc)
            if not message.startswith(AFTER_UNRESOLVED):
                message = (f"{AFTER_UNRESOLVED}: After ref {ref!r}: {message} Grammar: {AFTER_GRAMMAR}. "
                           f"Nothing was written.")
            raise ValueError(message) from exc
    return out


def write_after_edges(*, project_dir, driver, database, domain_config, session_id,
                      predecessor_ids, task_id, actor, kinds: dict | None = None) -> int:
    """One `precedes` edge per declared predecessor, through `add_chain`.

    Idempotent: `add_chain` skips a pair that already exists, which is what makes
    re-registering a task file a no-op rather than a second edge.

    `kinds` (SEL-097, AD-034-R48) maps a predecessor id to the kind its After entry named; an id it does not name, or
    names as None, is written with no kind, which reads as `order`.
    """
    from seldon.core.precedence import add_chain

    kinds = kinds or {}
    written = 0
    for pred in predecessor_ids:
        result = add_chain(
            project_dir=project_dir, driver=driver, database=database,
            domain_config=domain_config, task_ids=[pred, task_id],
            reason="declared in the task file's **After:** header",
            actor=actor, authority="accepted", session_id=session_id,
            kind=kinds.get(pred))
        written += len(result.created)
    return written


# ---------------------------------------------------------------------------
# Git tracking guard
# ---------------------------------------------------------------------------
#
# Why this exists: 37 of the 50 ResearchTasks in this project's own graph that
# name a source_file point at a file that is on neither disk nor any branch,
# because `cc_tasks/` was gitignored until commit c53b3c9. Each of those nodes
# records that a task existed without recording what it was, and two of them
# cannot be re-derived at all. Registration is the only moment at which that
# outcome is still preventable, so the check lives here.
#
# "Tracked" means git knows the path — in the index or in a commit. A file that
# has been `git add`ed but not yet committed counts, because the normal workflow
# is write spec → add → register → commit the spec and the RESULT together, and
# a guard that demanded a prior commit would make the sanctioned workflow
# impossible.

#: Path is in git's index or a commit — provenance is recoverable.
GIT_TRACKED = "tracked"
#: Path is inside a git work tree but git does not know it.
GIT_UNTRACKED = "untracked"
#: Path is inside a git work tree and matched by a .gitignore rule. This is the
#: exact condition that produced the 37 orphans, so it gets its own diagnostic.
GIT_IGNORED = "ignored"
#: There is no git work tree here at all — nothing can recover the file.
GIT_NO_REPO = "no-repo"
#: git is not installed or not on PATH.
GIT_UNAVAILABLE = "git-unavailable"


def _git(project_dir: Path, *args: str) -> subprocess.CompletedProcess:
    """Run a git command inside ``project_dir`` and return the completed process.

    Args:
        project_dir: Directory to run git in.
        *args: Arguments after ``git``.

    Returns:
        The completed process; the caller inspects ``returncode``.

    Raises:
        FileNotFoundError: If the git executable is not on PATH.
    """
    return subprocess.run(
        ["git", "-C", str(project_dir), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _git_tracking_status(project_dir: Path, task_path: Path) -> str:
    """Classify a task file's git provenance.

    Args:
        project_dir: Project root, used as git's working directory.
        task_path: Absolute path to the task file.

    Returns:
        One of :data:`GIT_TRACKED`, :data:`GIT_IGNORED`, :data:`GIT_UNTRACKED`,
        :data:`GIT_NO_REPO`, :data:`GIT_UNAVAILABLE`.
    """
    try:
        inside = _git(project_dir, "rev-parse", "--is-inside-work-tree")
    except FileNotFoundError:
        return GIT_UNAVAILABLE
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        return GIT_NO_REPO

    listed = _git(project_dir, "ls-files", "--error-unmatch", "--", str(task_path))
    if listed.returncode == 0:
        return GIT_TRACKED

    # Untracked. Distinguish "ignored" because that is the failure mode that
    # actually happened here, and its remediation is different: editing
    # .gitignore, not `git add`.
    ignored = _git(project_dir, "check-ignore", "-q", "--", str(task_path))
    return GIT_IGNORED if ignored.returncode == 0 else GIT_UNTRACKED


#: Human-readable reason per non-tracked status, keyed by status constant.
_UNTRACKED_REASONS = {
    GIT_IGNORED: (
        "the file is matched by a .gitignore rule, so it will never be "
        "committed and its spec cannot be recovered later"
    ),
    GIT_UNTRACKED: (
        "git does not know this path — it is in neither the index nor a commit"
    ),
    GIT_NO_REPO: (
        "there is no git work tree here, so nothing can recover the file "
        "once it is deleted"
    ),
    GIT_UNAVAILABLE: (
        "git is not on PATH, so the file's provenance cannot be established"
    ),
}

#: Remediation per non-tracked status.
_UNTRACKED_REMEDIES = {
    GIT_IGNORED: "Un-ignore the path (edit .gitignore), then `git add`.",
    GIT_UNTRACKED: "Run `git add <file>` first.",
    GIT_NO_REPO: "Initialise a repository, or re-run with --allow-untracked.",
    GIT_UNAVAILABLE: "Install git, or re-run with --allow-untracked.",
}


def _enforce_git_tracking(
    project_dir: Path,
    task_path: Path,
    rel_path: str,
    command: str,
    allow_untracked: bool,
) -> None:
    """Refuse to register a task file git cannot recover, and warn either way.

    A tracked file always proceeds, with a reminder that the file must be
    committed alongside the RESULT — being in the index is not being in history.
    An untracked file is refused unless ``allow_untracked`` is set, in which
    case it proceeds with a loud warning naming the consequence.

    Args:
        project_dir: Project root.
        task_path: Absolute path to the task file.
        rel_path: Path as it will be stored in ``source_file``.
        command: Command name, for the error message ("cc register").
        allow_untracked: Operator override.

    Returns:
        None.

    Raises:
        SystemExit: Exit code 1 when the file is not tracked and no override
            was given.
    """
    status = _git_tracking_status(project_dir, task_path)

    if status == GIT_TRACKED:
        click.echo(
            f"NOTE: commit {rel_path} together with its RESULT. A registered "
            "task whose source file never reaches a commit becomes an "
            "undescribable stub in the graph.",
            err=True,
        )
        return

    reason = _UNTRACKED_REASONS[status]
    if allow_untracked:
        click.echo(
            f"WARNING: registering an untracked task file ({status}) — {reason}.\n"
            f"  File: {rel_path}\n"
            "  Proceeding because --allow-untracked was passed. Commit the file "
            "with its RESULT or this task becomes an undescribable stub.",
            err=True,
        )
        return

    click.echo(
        f"ERROR: refusing to register an untracked task file ({status}).\n"
        f"  File: {rel_path}\n"
        f"  Why: {reason}.\n"
        f"  A ResearchTask whose source_file cannot be recovered records that a\n"
        f"  task existed but not what it was — 37 such stubs already exist in\n"
        f"  this project's graph.\n"
        f"  Fix: {_UNTRACKED_REMEDIES[status]}\n"
        f"  Or override: seldon {command} {rel_path} --allow-untracked",
        err=True,
    )
    raise SystemExit(1)


def _commit_registered_file(
    project_dir: Path, rel_path: str, task_id: str, name: str, wait_s: float | None = None
) -> tuple[str | None, str | None]:
    """Commit exactly one untracked task file, by path, and return ``(sha, failure)``.

    ai-readiness-kg/cc_tasks/2026-09-18_registration_commits.md decision 1. Registration used
    to leave the file untracked for the standing dispatcher's next pass to commit (DN-006
    ADDENDUM_03 §2), and a pass that finds the lease held exits — so a file registered while a
    dispatched session ran stayed untracked for that session's whole life, in the tree the
    session's protected-paths checks read. Committing here closes that window at its source.

    **Why this is safe beside a running session** (decision 2): ``git commit -- <path>`` is
    git's ``--only`` mode — it commits that path's working-tree content and leaves every other
    index entry as it was, so a session's staged, modified or untracked work is neither
    committed nor unstaged. HEAD moves under the session; nothing it holds conflicts with a
    file it never wrote.

    **A failed commit leaves the file untracked again**, not merely staged: the dispatcher's
    fallback sweep (decision 4) keys on ``git ls-files``, which counts the index, so a file
    left staged would read as tracked and never be committed by anyone.

    **A held index is waited for** (SEL-149). Each git write here (the add, the commit, and the
    unstage after a failed commit) that fails only because another process holds ``index.lock``
    is retried for up to ``wait_s`` seconds (``filings.index_lock_wait_s``, default
    ``filing.INDEX_LOCK_WAIT_S_DEFAULT``). factory's REVIEW-016 (2026-12-05T04:07Z) met the
    dispatcher's record commit: the commit failed at once and so did the unstage, so the file was
    left STAGED, which ``ls-files`` counts as tracked, and the reconciler refused the queue for
    "a registered task file edited after registration". Any other failure is not retried.

    Returns:
        ``(full_sha, None)`` on success; ``(None, reason)`` when git refused — a hook, an
        ``index.lock`` still held past the wait — in which case the caller decides: registration
        proceeds with ``source_commit: null``, unless it was asked to ``require_commit``.
    """
    from seldon.core import filing as F
    wait = F.INDEX_LOCK_WAIT_S_DEFAULT if wait_s is None else wait_s

    def run(*args: str):
        # `_git` looked up at call time, so a test's monkeypatch of this module's runner is the one used.
        return F.git_index_waiting(project_dir, *args, wait_s=wait, git=lambda d, *a: _git(d, *a))

    added = run("add", "--", rel_path)
    if added.returncode != 0:
        # A failed add leaves the index as it was: the file is still untracked.
        return None, f"git add failed{F._waited(added)}: {(added.stderr or added.stdout).strip()}"
    message = (f"register: {rel_path} — task {task_id[:8]} ({name}) committed by its "
               f"registration")
    done = run("commit", "-q", "-m", message, "--", rel_path)
    if done.returncode != 0:
        why = (f"git commit failed{F._waited(done)}"
               + (f", the index held past {wait} s" if F.index_lock_held(done) else "")
               + f": {(done.stderr or done.stdout).strip()}")
        undone = run("rm", "--cached", "-q", "--ignore-unmatch", "--", rel_path)
        if undone.returncode != 0:
            why += (f"; and the unstage failed{F._waited(undone)}, so {rel_path} is STAGED: "
                    f"{(undone.stderr or undone.stdout).strip()}")
        return None, why
    head = _git(project_dir, "rev-parse", "HEAD")
    return head.stdout.strip(), None


#: SEL-198 (filing 6414b62a, SEL-152 ruling "Filing 5"): what a registration says when its store is sealed outside the
#: tree (`event_store.placement: common_dir`, SEL-096, AD-040-R1). `_commit_registration_lines` returns
#: `store_not_in_tree` by design there; no store line is in the tree, so c7 has nothing to refuse and the c7 warning
#: would be false. The CLI and MCP replies both print this line.
SEALED_STORE_LINE = "event lines: in the sealed store (AD-040-R1), nothing to commit"


def _commit_registration_lines(project_dir: Path, config: dict, rel_path: str, task_id: str,
                               store_before: dict, own_ids: set) -> dict:
    """Commit the event-store lines this registration wrote, path-scoped, through the hooks (DESK-002 Part B).

    **The defect (Issue 70bf1a21, measured in `docs/evidence/desk002/registration_event_lines.md`).**
    Registration appends `artifact_created` (its actor) and one `link_created` per constraining ruling
    (actor `governed_sync`) to the TRACKED store, and committed none of them. The dispatcher's record step
    committed only `dispatch.COMMITTABLE_ACTORS` (retired by AD-038-R1), and its registration sweep only an `artifact_created` with a
    `source_commit`, i.e. only when registration had committed the task file. So a task file committed
    first (by `seldon_commit_governed`) left `governed_sync` lines that no one would commit, and c7 refused
    every task (squiddy SQ-016R, 2026-10-16).

    **A second commit, not the task's.** The task's `artifact_created` line carries `source_commit`, the sha
    of the commit holding the task file, so it cannot be inside that commit. The lines go in the commit
    right after it, as the dispatcher's sweep has always placed them; only the committer changes.

    **What it will not commit.** Only when the store was clean before this registration began
    (`store_before`) and every line appended since is one this registration appended (`own_ids`, the event ids
    `events.capture_appends` saw it write): anything else in the store is another writer's, and stays c7's
    business. The skip is returned with its reason and the foreign lines' event types, never silent.

    SEL-101 (REVIEW-008 F-11): the filter was by actor (the registering actor and `governed_sync`). Since the
    reconciler registers Desktop task files as actor `dispatcher`, a concurrent dispatcher process's line had the
    registration's actor and was committed under "written by its registration". An event id is the line's own.
    """
    from seldon.core import dispatch as D
    from seldon.core.events import store_relpath

    store = store_relpath(config)
    if store_before.get("reason") == "store_not_in_tree":
        # SEL-096 (AD-040-R1): the store is in git's common directory; registration has no store line to commit.
        return {"committed": False, "reason": "store_not_in_tree"}
    if store_before.get("reason") == "untracked":
        return {"committed": False, "reason": "untracked"}
    if store_before.get("reason") != "clean":
        return {"committed": False, "reason": "store_dirty_before_registration"}
    appended = D.appended_events(project_dir, store)
    if not appended["ok"]:
        return {"committed": False, "reason": appended["reason"]}
    foreign = [e for e in appended["events"] if str(e.get("event_id")) not in own_ids]
    if foreign:
        return {"committed": False, "reason": "foreign_lines",
                "foreign_events": sorted({str(e.get("event_type")) for e in foreign})}
    types = ", ".join(dict.fromkeys(str(e.get("event_type")) for e in appended["events"]))
    message = (f"register: record of {rel_path} ({task_id[:8]}) — {len(appended['events'])} line(s) "
               f"({types}) written by its registration (DESK-002)")
    return {**D.commit_paths(project_dir, [store], message), "message": message}


def _find_existing(driver, database: str, rel_path: str) -> str | None:
    """Return artifact_id of any ResearchTask with matching source_file, or None."""
    with driver.session(database=database) as session:
        record = session.run(
            "MATCH (t:Artifact:ResearchTask {source_file: $sf}) RETURN t.artifact_id AS id",
            sf=rel_path,
        ).single()
    return record["id"] if record else None


def _get_artifact_state(driver, database: str, artifact_id: str) -> str | None:
    """Return the current state of an artifact, or None if not found."""
    with driver.session(database=database) as session:
        record = session.run(
            "MATCH (t:Artifact {artifact_id: $aid}) RETURN t.state AS state",
            aid=artifact_id,
        ).single()
    return record["state"] if record else None


def _get_artifact_file_hash(
    driver, database: str, artifact_id: str
) -> tuple[str | None, str | None]:
    """Return ``(file_hash, hash_scope)`` for an artifact.

    ``hash_scope`` is ``HASH_SCOPE_SPEC`` for artifacts registered with
    spec-scoped hashing, and None for legacy artifacts whose stored hash covers
    the whole file.
    """
    with driver.session(database=database) as session:
        record = session.run(
            "MATCH (t:Artifact {artifact_id: $aid}) "
            "RETURN t.file_hash AS fh, t.hash_scope AS scope",
            aid=artifact_id,
        ).single()
    if not record:
        return None, None
    return record["fh"], record["scope"]


# ---------------------------------------------------------------------------
# AD-030: the rulings a task is constrained by
# ---------------------------------------------------------------------------

#: The refusal reason when a task names a model the lock does not hold (AD-035 R5).
MODEL_REFUSAL = "model_not_in_lock"


def enforce_task_models(task_path: Path) -> str | None:
    """AD-035 R5: None, or the refusal text naming each offending value and quoting the lock.

    Only the `**Model:**` header and fenced code blocks are read; prose citing what a past run
    used is history and is not checked. A task that names no model never reads the lock.
    """
    text = task_path.read_text(encoding="utf-8", errors="surrogateescape")
    try:
        check = models.check_task_models(text)
    except models.ModelsError as exc:
        return f"{MODEL_REFUSAL}: the model lock cannot be read ({exc}); refusing to register."
    if check["ok"]:
        return None
    return f"{MODEL_REFUSAL}: " + "; ".join(check["errors"]) + "."


def registration_static_refusal(task_path: Path, project_dir: Path, config: dict) -> str | None:
    """SEL-011 (AD-038-R12): None, or the refusal text for every static candidacy check the task file fails."""
    from seldon.core import dispatch as D

    return D.static_refusal(registration_static_failures(task_path, project_dir, config))


def registration_static_failures(task_path: Path, project_dir: Path, config: dict) -> list:
    """Every static candidacy check the task file fails, as `static_checks` lists them: `{code, message}` each.

    `seldon.core.returns` asks this about a return not yet written (SEL-335), so an answering session hears the codes
    registration would refuse. A failure carrying `unreadable: True` is one where the check itself could not be made
    (the project's configuration or the model lock): registration refuses on it, and it says nothing of the file.

    The checks are `seldon.core.dispatch.static_checks`, the function the dispatcher's `evaluate` calls, so the two
    cannot drift. A project with a `dispatch:` block is held to the dispatcher's own checks (its
    `candidacy_headers`, `resources`); a project without one is held to the checks registration always applied (the
    Model lock, Parts, the After grammar). A `dispatch:` block that does not load refuses: nothing is known about what
    the dispatcher would accept, so nothing is registered.
    """
    import copy

    from seldon.core import dispatch as D

    cfg = None
    if (config or {}).get("dispatch") is not None:
        try:
            # A copy: the loader normalises the block in place, and the rest of registration reads `config` as written.
            cfg = D.load_dispatch_config(project_dir, copy.deepcopy(config))
        except D.DispatchConfigError as exc:
            return [_config_unreadable(exc, "SEL-011")]
    band = None
    if cfg is not None and task_path.is_file() and D.kind_of_text(
            task_path.read_text(encoding="utf-8", errors="surrogateescape")) != D.KIND_FILING:
        # SEL-140 (AD-038 ADDENDUM 04 section 4a): the band as it resolves now, so a file above it is refused here
        # with both numbers. A band that cannot be resolved stops every pass too, so it refuses as the block does.
        # A filing never reads it: it has no Spend to hold (AD-036-R17).
        try:
            band = D.resolve_standing_band(project_dir, cfg["standing_band_ref"])
        except D.DispatchConfigError as exc:
            return [_config_unreadable(exc, "SEL-011, SEL-140")]
    return D.static_checks(task_path, cfg, project_dir, config, registration=True, band=band)["failures"]


def _config_unreadable(exc: Exception, ruled_by: str) -> dict:
    return {"code": "dispatch_config_unreadable", "unreadable": True,
            "message": f"{exc}; the static candidacy checks cannot run ({ruled_by})"}


def enforce_design_reference(task_path: Path, config: dict, actor: str = "cc") -> str | None:
    """Check AD-030-R9's task half: a filed task names the decision it implements.

    Who is checked is AD-030-R11's allow-list of one: every actor but `cc`. CC executes decisions
    someone else made; anything else filing a task is deciding, and a decision owes a design note.
    An unrecognised actor string is gated, not waved through — that is the whole point of stating
    the rule as what is exempt rather than as what is caught.

    Args:
        task_path: The task file.
        config: Parsed seldon.yaml.
        actor: The actor that will be recorded as `created_by` on the task.

    Returns:
        None when the actor is exempt, when the task names an `AD-` or `DN-` identifier, or when
        the project has set `handoff.require_design_note: false`. Otherwise the refusal text.
    """
    from seldon.core.governed import R9_TASK_MESSAGE, references_a_design_note
    from seldon.core.handoff import actor_is_gated, handoff_settings

    if not actor_is_gated(actor):
        return None
    text = task_path.read_text(encoding="utf-8", errors="replace")
    if references_a_design_note(text):
        return None
    if not handoff_settings(config).require_design_note:
        return f"WARNING: {R9_TASK_MESSAGE} (handoff.require_design_note is false.)"
    return R9_TASK_MESSAGE


def constraining_rulings(
    *,
    project_dir: Path,
    config: dict,
    driver,
    database: str,
    domain_config,
    task_path: Path,
    task_id: str,
    session_id: str | None,
    dry_run: bool = False,
) -> tuple[list, int]:
    """Find the rulings this task is constrained by, and record them (AD-030).

    The whole point of registering a task against the graph: a ruling that was written months ago
    becomes addressable at the moment the task that would violate it is filed. Returning them
    without writing the edges would make the check advice; writing them without returning them
    would make it invisible.

    Args:
        project_dir: Project root.
        config: Parsed seldon.yaml.
        driver: Neo4j driver.
        database: Database name.
        domain_config: Loaded domain configuration.
        task_path: The task file.
        task_id: The registered task's artifact id.
        session_id: Session id stamped on the events.
        dry_run: Find and return the matches, write no edges.

    Returns:
        `(matches, edges_written)`. An empty list when the graph holds no rulings yet, which is
        the state of a project that has not run `seldon governed sync`. A ruling the write path
        refused as non-binding is dropped from the matches too, so what is reported is what was
        written.
    """
    from seldon.core import decisions, governed

    # AD-033-R7: once the repository keeps a decision register, registration binds accepted
    # `Decision` records only (its own and its imports'), labelled advisory until SEL-003 picks
    # the binding mechanism. Positional Rulings stay searchable content and bind nothing here.
    if decisions.register_exists(project_dir, config):
        return bind_decisions(project_dir=project_dir, config=config, driver=driver,
                              database=database, domain_config=domain_config,
                              task_text=task_path.read_text(encoding="utf-8", errors="replace"),
                              task_id=task_id, session_id=session_id, dry_run=dry_run)

    rulings = governed.read_rulings(driver, database)
    if not rulings:
        return [], 0
    matches = governed.match_rulings(
        task_path.read_text(encoding="utf-8", errors="replace"),
        rulings,
        governed.ruling_match_threshold(config),
    )
    if not matches or dry_run:
        return matches, 0
    written, refused = governed.write_constrained_by(
        project_dir=project_dir, driver=driver, database=database,
        domain_config=domain_config, task_id=task_id, task_type="ResearchTask",
        matches=matches, session_id=session_id,
    )
    # A ruling the write path refused no longer binds, so it is not something this task is
    # constrained by and must not be reported as one.
    if refused:
        matches = [m for m in matches if m.artifact_id not in set(refused)]
    return matches, written


def bind_decisions(*, project_dir: Path, config: dict, driver, database: str, domain_config,
                   task_text: str, task_id: str, session_id: str | None,
                   dry_run: bool = False) -> tuple[list, int]:
    """Bind a task to the accepted decision records its text names or overlaps (AD-033-R7).

    The match is :func:`seldon.core.decisions.bind`: identifiers first, across imports (an Arnold
    task naming `R-112` or `squiddy:R-112` resolves to Squiddy's record), then Seldon's overlap
    score unchanged. An edge is written to the record's projected `Decision` node, and only to an
    accepted one: the node's state is read at the moment of the write, so a stale caller cannot
    bind a superseded record (the R-29 case, AD-033 section 1).

    Returns:
        `(matches, edges_written)`. A match whose record is not projected into this graph yet is
        reported with no edge; `seldon decision project` projects it.
    """
    from seldon.core import decisions, governed

    u = decisions.universe(project_dir, config)
    matches = decisions.bind(u, task_text, governed.ruling_match_threshold(config))
    if not matches or dry_run:
        return matches, 0
    with driver.session(database=database) as session:
        nodes = {r["q"]: (r["aid"], r["st"]) for r in session.run(
            "MATCH (d:Artifact:Decision) WHERE d.decision_id IN $ids "
            "RETURN d.decision_id AS q, d.artifact_id AS aid, d.state AS st",
            ids=[m.id for m in matches]).data()}
    written = 0
    kept = decisions.Bound()
    for m in matches:
        aid, state = nodes.get(m.id, (None, None))
        if aid is None:
            m.match_method += " (not projected; run `seldon decision project`)"
            kept.append(m)
            continue
        if state != decisions.BINDING:
            # The register and the graph disagree about this record; the graph's state is what the
            # edge would assert, and it does not bind. Refused, never written.
            continue
        kept.append(m)
        if governed._link_exists(driver, database, task_id, aid, "constrained_by"):
            continue
        props = {"match_method": m.match_method}
        if m.match_score is not None:
            props["match_score"] = m.match_score
        if m.matched_terms:
            props["matched_terms"] = m.matched_terms[:12]
        governed._create_link(project_dir=project_dir, driver=driver, database=database,
                              domain_config=domain_config, from_id=task_id, to_id=aid,
                              from_type="ResearchTask", to_type="Decision", rel_type="constrained_by",
                              session_id=session_id, rel_properties=props)
        written += 1
    return kept, written


def render_rulings(matches: list, written: int) -> str:
    """Render matched rulings for a CLI or MCP response.

    Args:
        matches: The matched rulings.
        written: How many `constrained_by` edges were written.

    Returns:
        Multi-line text, or a one-line note when nothing matched.
    """
    from seldon.core.decisions import Bound, DecisionMatch, render_binding


    if isinstance(matches, Bound) or (matches and isinstance(matches[0], DecisionMatch)):
        return render_binding(matches, written)
    if not matches:
        return ("No ruling in the graph constrains this task. If that is wrong, the ruling is "
                "not ingested — run `seldon governed sync`.")
    lines = [f"Constrained by {len(matches)} ruling(s) ({written} new edge(s)):"]
    lines.extend(match.render() for match in matches)
    return "\n".join(lines)


# AD-034-R41 (SEL-058; REVIEW-001 F-02 to F-04; SEL-062 F-16 and F-21) lives in `seldon.core.completion_gate`, where the
# transition's guard calls it. These names stay for the CLI, the MCP tool and the tests that call them here.
from seldon.core.completion_gate import blocked_since_launch, r41_completion  # noqa: E402,F401


@click.group("cc")
def cc_group():
    """CC task lifecycle commands."""
    pass


@cc_group.command("complete")
@click.argument("filepath")
@click.option("--note", default=None, help="Override auto-extracted description")
@click.option(
    "--allow-untracked",
    is_flag=True,
    default=False,
    help="Commit what registration verified: the untracked task file, and any governing design note "
         "(with its addenda and ruling records) git does not hold, in one commit (SEL-006).",
)
@click.option(
    "--ungated",
    default=None,
    metavar="REASON",
    help="Complete a task the dispatcher blocked with no passing gate on the dispatch branch's tip, recording "
         "REASON on the task (AD-034-R41). The operator's override; the machine never passes it.",
)
def cc_complete(filepath, note, allow_untracked, ungated):
    """Record a CC task as completed in the graph.

    Creates a ResearchTask artifact in 'completed' state linked to the task file.
    Running twice on the same file warns instead of creating a duplicate.

    Refuses a task file git does not track unless --allow-untracked is passed;
    a source_file that never reaches a commit cannot be recovered later.

    FILEPATH is relative to project root or absolute.
    """
    project_dir = Path.cwd()
    config = load_project_config(project_dir)
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]
    domain_config = _get_domain_config(config)
    session_id = get_current_session(project_dir)

    # Resolve path
    task_path = Path(filepath)
    if not task_path.is_absolute():
        task_path = project_dir / task_path

    if not task_path.exists():
        click.echo(f"Error: file not found: {filepath}", err=True)
        driver.close()
        raise SystemExit(1)

    # Relative path for storage (from project root)
    try:
        rel_path = str(task_path.relative_to(project_dir))
    except ValueError:
        rel_path = str(task_path)

    try:
        _enforce_git_tracking(
            project_dir, task_path, rel_path, "cc complete", allow_untracked
        )
    except SystemExit:
        driver.close()
        raise

    # Duplicate guard — state-aware
    existing_id = _find_existing(driver, database, rel_path)
    if existing_id:
        current_state = _get_artifact_state(driver, database, existing_id)

        if current_state == "completed":
            click.echo(
                f"Warning: CC task already completed (id: {existing_id[:8]}...). "
                "No action taken.",
                err=True,
            )
            driver.close()
            raise SystemExit(0)

        # Verify SPEC immutability (hash check).
        #
        # The check is scoped to the spec — everything above the first Findings
        # heading — so that appending findings, which every task file instructs
        # the executor to do, does not make completion impossible. Editing the
        # spec after registration is still refused.
        registered_hash, hash_scope = _get_artifact_file_hash(driver, database, existing_id)
        if registered_hash is not None:
            current_hash = _spec_hash(task_path)
            legacy = hash_scope != HASH_SCOPE_SPEC

            ok = current_hash == registered_hash
            if not ok and legacy:
                # Pre-scope artifacts stored a WHOLE-FILE hash. An untouched
                # legacy file still matches that way; accept it rather than
                # refusing work that was never modified.
                ok = _file_hash(task_path) == registered_hash

            if not ok:
                extra = ""
                if legacy:
                    extra = (
                        "\n  NOTE: this task predates spec-scoped hashing, so its stored\n"
                        "  hash covers the WHOLE file including the Findings placeholder.\n"
                        "  If the spec is genuinely unedited and only findings were appended,\n"
                        "  transition it by UUID instead: seldon task update <uuid> --state ..."
                    )
                click.echo(
                    f"ERROR: Task SPEC has been modified since registration.\n"
                    f"  File: {rel_path}\n"
                    f"  Registered hash: {registered_hash[:16]}...\n"
                    f"  Current spec hash: {current_hash[:16]}...\n"
                    f"  Task immutability violated. Findings may be APPENDED under a\n"
                    f"  '## Findings' heading; the spec above it must not change. If the\n"
                    f"  spec needs changing, create an addendum file or a superseding task."
                    f"{extra}",
                    err=True,
                )
                driver.close()
                raise SystemExit(1)
        else:
            click.echo(
                "WARNING: Task has no registered file_hash. Skipping immutability check.\n"
                "  Legacy tasks registered before hash enforcement are not verified.",
                err=True,
            )

        # RECALL-001 Part B: a task registered with a Recall list owes its RESULT a `Recall used:` line naming
        # which listed hits changed its approach, or `none`. Refused before anything is written.
        from seldon.core import recall as recall_mod
        try:
            used = recall_mod.used_for_completion(project_dir, task_path, existing_id)
        except recall_mod.RecallError as exc:
            click.echo(f"ERROR: {exc}\n  File: {rel_path}", err=True)
            driver.close()
            raise SystemExit(1)

        # SEL-013R (AD-036-R16): a task that answers a filing from another repository is not complete until its
        # return task is registered and committed in that repository's cc_tasks/. Refused before anything is written.
        from seldon.core import returns as returns_mod
        return_refusal = returns_mod.completion_refusal(project_dir, config, task_path, existing_id)
        if return_refusal:
            click.echo(f"ERROR: {return_refusal}\n  File: {rel_path}", err=True)
            driver.close()
            raise SystemExit(1)

        # SEL-058 (AD-034-R41): a task the dispatcher blocked reached main, if it did, by hand. It completes on a
        # passing gate of the tree the dispatch branch holds now, or on the operator's recorded override; never on
        # nothing (hazbrief HB-221: blocked `regate_red`, merged by hand, completed, and its successor released onto a
        # red main). Refused before anything is written.
        # REVIEW-001 F-04: held by the record of the block, not only by the state at call time.
        # SEL-062 (AD-034-R41 as amended): checked here for the early, named refusal; the transition's guard checks
        # again and records what it found.
        _gate_props, gate_refusal = r41_completion(project_dir, config, existing_id, current_state, ungated)
        if gate_refusal:
            click.echo(f"ERROR: {gate_refusal}\n  File: {rel_path}", err=True)
            driver.close()
            raise SystemExit(1)

        # Pre-registered task — walk it to completed
        name = _name_from_filepath(rel_path)
        click.echo(
            f"Found pre-registered task (id: {existing_id[:8]}..., state: {current_state}). "
            "Walking to completed."
        )
        completed_at = datetime.now(timezone.utc).isoformat()
        try:
            # completed_at, the walk and the recall reading go down in one ledger
            # append, and the walk is planned before it: a task in a state with no
            # path to completed is refused with nothing written (SEL-007).
            stamp = plan_update_artifact(
                project_dir=project_dir,
                driver=driver,
                database=database,
                artifact_id=existing_id,
                properties={"completed_at": completed_at},
                actor="cc",
                authority="accepted",
                session_id=session_id,
            )
            reading = [] if used is None else [ledger_only(make_event(
                recall_mod.EVENT_USED, "cc", "accepted", used, session_id=session_id,
            ))]
            try:
                walk_to_completed(
                    project_dir=project_dir,
                    driver=driver,
                    database=database,
                    domain_config=domain_config,
                    artifact_id=existing_id,
                    current_state=current_state,
                    actor="cc",
                    session_id=session_id,
                    before=[stamp],
                    after=reading,
                    # The guard on the move records the evidence's id (`completion_gate`) or the override's reason.
                    completion={"by": "ungated", "reason": ungated} if ungated is not None else None,
                )
            except ValueError as exc:
                click.echo(f"Error: {exc} Nothing was written.", err=True)
                raise SystemExit(1)
            click.echo(f"Completed: {name}")
            click.echo(f"  source_file: {rel_path}")
            click.echo(f"  id: {existing_id[:8]}...")
            click.echo("  state: completed")
            if used is not None:
                click.echo(f"  recall used: {', '.join(used['used']) or 'none'} ({used['result_path']})")
                if "used_pushed" in used:
                    click.echo(f"  recall used (pushed): {', '.join(used['used_pushed']) or 'none'}")
        finally:
            driver.close()
        return

    # SEL-013R (AD-036-R16): an unregistered task has no id for a return to name, so one that answers a filing is
    # refused here rather than recorded complete with no return.
    from seldon.core import returns as returns_mod
    return_refusal = returns_mod.completion_refusal(project_dir, config, task_path, None)
    if return_refusal:
        click.echo(f"ERROR: {return_refusal}\n  File: {rel_path}", err=True)
        driver.close()
        raise SystemExit(1)

    name = _name_from_filepath(rel_path)
    if note:
        description = note
    else:
        description, source = _extract_description_with_source(task_path)
        _warn_if_description_suspicious(task_path, description, source)
    completed_at = datetime.now(timezone.utc).isoformat()

    try:
        # The creation and the walk go down in one ledger append (SEL-007).
        artifact_id, creation = plan_artifact(
            project_dir=project_dir,
            domain_config=domain_config,
            artifact_type="ResearchTask",
            properties={
                "description": description,
                "name": name,
                "source_file": rel_path,
                "completed_at": completed_at,
            },
            actor="cc",
            authority="accepted",
            session_id=session_id,
        )

        walk_to_completed(
            project_dir=project_dir,
            driver=driver,
            database=database,
            domain_config=domain_config,
            artifact_id=artifact_id,
            current_state="proposed",
            actor="cc",
            session_id=session_id,
            before=[creation],
        )

        click.echo(f"Recorded: {name}")
        click.echo(f"  source_file: {rel_path}")
        click.echo(f"  id: {artifact_id[:8]}...")
        click.echo("  state: completed")
    finally:
        driver.close()


def retry_mechanical_refusal(*, project_dir: Path, config: dict, driver, database: str, session_id: str | None,
                             task_path: Path, refusal: str, register, actor: str) -> dict | None:
    """AD-038-R18 (SEL-014R Part C): retry a registration refused for a mechanical cause, once, under its rule.

    None when the refusal has no mechanical cause or no rule applies; the caller then reports the first refusal as
    before. Otherwise the second registration's outcome, with `retried` (the `registration_retried` record), or the
    second refusal raised as `ValueError` naming the retry. `register(path)` is the caller's own registration call, so
    the CLI and the MCP tool each retry through exactly the gates they registered through. The record is appended to
    the event store and committed the way a Desktop's journal line is (`commit_journal_append`)."""
    from seldon.core import dispatch as _D
    from seldon.core import numbering
    from seldon.core import ooda as O
    from seldon.core import stations
    from seldon.core.events import append_event

    try:
        scfg = stations.load_stations_config((config or {}).get("dispatch") or {}, Path(project_dir))
    except stations.StationsConfigError:
        scfg = dict(stations.STATIONS_DEFAULTS)

    def record(payload: dict) -> None:
        append_event(project_dir, make_event(event_type=O.EVENT_REGISTRATION_RETRIED, actor=actor,
                                             authority="accepted", payload=payload, session_id=session_id))
        _D.commit_journal_append(project_dir, config, by="seldon cc register (AD-038-R18 retry)", actor=actor)

    return O.retry_registration(
        Path(project_dir), Path(task_path), refusal, register=register,
        holders=lambda: numbering.graph_holders(driver, database),
        allocate=lambda prefix: numbering.allocate(Path(project_dir), driver, database, prefix)["token"],
        review=lambda pd, text: stations.review_premises(Path(pd), text, scfg, stage="registration"), record=record)


def retry_line(outcome: dict) -> str | None:
    """The one line a retried registration prints (AD-038-R18), or None for one that was not retried."""
    r = outcome.get("retried")
    if not r:
        return None
    moved = f" as {r['file']}" if r["file"] != r["original_file"] else ""
    return (f"Retried under AD-038-R18 ({', '.join(r['rules'])}) after `{r['first_refusal_code']}`; "
            f"registered{moved}. Changes: "
            + "; ".join(f"{c['before']} -> {c['after']}" for c in r["changes"]))


#: The ResearchTask properties registration (and `create_artifact`) sets itself; `register_task_file(properties=)`
#: refuses any of them, so a caller's extra property can never overwrite what registration recorded (SEL-100).
_REGISTRATION_OWNED_PROPERTIES = frozenset({
    "description", "name", "source_file", "file_hash", "hash_scope", "source_commit", "waits_on_external",
    "answers_external", "found_in", "on_behalf_of", "task_kind", "filed_by", "dispatch_mode", "dispatch_launcher",
    "artifact_id", "state", "authority", "created_by", "created_at", "updated_at",
    # SEL-225: the author's Spend, the class median and the departure (`reference_class.registration_spend`).
    "spend_estimate", "spend_class", "spend_class_median", "spend_class_n", "spend_class_stored", "spend_departure",
    "spend_class_error",
    # SEL-232: the merge gate notice (AD-034-R67, `_merge_gate_notice`).
    "merge_gate_notice"})


def register_task_file(
    *,
    project_dir: Path,
    config: dict,
    driver,
    database: str,
    domain_config,
    session_id: str | None,
    task_path: Path,
    description: str | None = None,
    actor: str = "cc",
    allow_untracked: bool = False,
    emit=None,
    on_behalf_of: str | None = None,
    properties: dict | None = None,
    require_commit: bool = False,
) -> dict:
    """Register a task FILE as a proposed ResearchTask, and return what was done.

    Factored out of :func:`cc_register` so the standing dispatcher's cadence
    (DN-006 decision 8: "renders the template, registers it, and lets it flow
    through decisions 2 to 5 like any other task") registers through **this**
    code path rather than a second one that would drift from it. Every gate the
    command applies — git recoverability, AD-030-R9's design-note reference, the
    duplicate check, the spec-scoped hash, the constraining rulings — applies to
    a cadence instance too, because they are the same lines.

    Args:
        project_dir: Project root.
        config: Parsed seldon.yaml.
        driver: Neo4j driver, owned and closed by the caller.
        database: Database name.
        domain_config: Loaded domain configuration.
        session_id: Session id stamped on the events.
        task_path: Absolute path to the task file.
        description: Override the auto-extracted description.
        actor: Recorded as ``created_by``. Every actor but ``cc`` owes a design
            note (AD-030-R11), which is what gates a non-CC caller.
        allow_untracked: Proceed although git cannot recover the file.
        emit: Callable for human-readable progress, or None for silence. The
            cadence runs unattended and has an event log instead.
        on_behalf_of: The writer ``actor`` registers this file for (W3C PROV
            ``actedOnBehalfOf``), recorded as the task's ``on_behalf_of``
            property, so it is in the ``artifact_created`` payload. The
            reconciler registers a Desktop task file as ``dispatcher`` on behalf
            of ``desktop`` (SEL-081, REVIEW-005 F-06). None records nothing.
        properties: Further properties the caller records on the created task,
            in its one ``artifact_created`` line: the dispatcher's verdict work
            records the note family a filing is for (``verdict_work_for``,
            SEL-100), so the filing and its record are one write. A key the
            registration sets itself refuses, before anything is created.
        require_commit: An untracked file this registration cannot commit (after
            waiting ``filings.index_lock_wait_s`` for a held index) refuses
            (``filing.COMMIT_FAILED``) before anything is created, rather than
            registering with ``source_commit: null``. ``seldon cc file`` sets it,
            so a filing is committed or leaves nothing registered (SEL-149).

    Returns:
        ``{"artifact_id", "name", "rel_path", "description", "existing",
        "rulings", "edges_written", "warning", "source_commit", "after",
        "after_edges", "sequencing_warning"}``. ``after`` is the resolved
        predecessor ids the ``**After:**`` header declared and ``after_edges``
        how many ``precedes`` edges this call wrote for them. ``existing`` is
        True when the file was already registered, in which case nothing was
        created. ``source_commit`` is the full sha of the path-scoped commit this
        registration made of an untracked file, else None.

    Raises:
        FileNotFoundError: The task file does not exist.
        ValueError: Git cannot recover the file and ``allow_untracked`` is
            False, the task cites no design note while one is required, or the
            ``**After:**`` header does not parse or names a ref that does not
            resolve to exactly one ResearchTask (``after_unresolved``), or the
            file's number is registered to another file (``number_taken``,
            AD-038-R13). Every
            one of those refuses BEFORE the artifact is created, so a refusal
            writes nothing.
    """
    # SEL-101 (REVIEW-008 F-11): the event ids this registration appends, so its commit of "the lines it wrote" takes
    # those and no other process's (`_commit_registration_lines`).
    from seldon.core.events import capture_appends

    with capture_appends() as own_ids:
        return _register_task_file(
            project_dir=project_dir, config=config, driver=driver, database=database, domain_config=domain_config,
            session_id=session_id, task_path=task_path, description=description, actor=actor,
            allow_untracked=allow_untracked, emit=emit, on_behalf_of=on_behalf_of, properties=properties,
            own_ids=own_ids, require_commit=require_commit)


def _register_task_file(*, project_dir: Path, config: dict, driver, database: str, domain_config,
                        session_id: str | None, task_path: Path, description: str | None, actor: str,
                        allow_untracked: bool, emit, on_behalf_of: str | None, properties: dict | None,
                        own_ids: set, require_commit: bool = False) -> dict:
    """`register_task_file`'s body, inside its `capture_appends` block (`own_ids`)."""
    say = emit or (lambda _msg: None)
    if not task_path.exists():
        raise FileNotFoundError(f"file not found: {task_path}")
    extra_properties = dict(properties or {})
    clash = sorted(set(extra_properties) & _REGISTRATION_OWNED_PROPERTIES)
    if clash:
        raise ValueError(f"properties {clash} are set by registration itself and cannot be passed in "
                         f"(register_task_file properties=, SEL-100). File: {task_path}")
    # DESK-002 Part B: the store as registration found it, so the lines it appends can be committed by it.
    from seldon.core import dispatch as _D
    from seldon.core.events import store_in_tree, store_relpath
    store_before = (_D.appended_events(project_dir, store_relpath(config))
                    if store_in_tree(project_dir, config) else {"ok": False, "reason": "store_not_in_tree"})
    try:
        rel_path = str(task_path.relative_to(project_dir))
    except ValueError:
        rel_path = str(task_path)

    # SEL-029 Part C (AD-038-R24): an addendum carrying a candidacy header is refused before anything is written; the
    # dispatcher reads those headers from the task file only (AD-038-R11), so the addendum's value would be ignored.
    if _D.is_addendum_name(task_path.name):
        header_refusal = _D.addendum_header_refusal(task_path.read_text(encoding="utf-8", errors="surrogateescape"))
        if header_refusal:
            raise ValueError(f"{header_refusal}. File: {rel_path}")

    status = _git_tracking_status(project_dir, task_path)
    if status != GIT_TRACKED and not allow_untracked:
        raise ValueError(
            f"refusing to register {rel_path}: "
            f"{_UNTRACKED_REASONS.get(status, status)}. "
            f"{_UNTRACKED_REMEDIES.get(status, '')}"
        )

    # SEL-023 Part A (AD-036-R17): a `**Kind:** filing` file is a consumer's report. It registers without candidacy
    # headers and without the gates a task to be executed owes (a design-note reference, acceptance criteria,
    # premises, a governing note's verdict, recall, constraining rulings): a report of an experience implements no
    # decision. What it may not carry is the producer's fix (`filing_designs_fix`, the consumer rule).
    from seldon.core import filing as filing_mod
    # SEL-149: how long this registration's commit waits for a held index; a malformed `filings:` block refuses here,
    # before anything is created.
    try:
        index_wait = filing_mod.settings(config)["index_lock_wait_s"]
    except filing_mod.FilingError as exc:
        raise ValueError(f"{exc} File: {rel_path}")
    is_filing = _D.kind_of_text(task_path.read_text(encoding="utf-8", errors="surrogateescape")) == _D.KIND_FILING
    if is_filing:
        fix_refusal = filing_mod.designs_fix_refusal(task_path, config)
        if fix_refusal:
            raise ValueError(f"{fix_refusal} File: {rel_path}")
        # SEL-285 (AD-036-R66, factory filing faa4e17e): nor may it leave out who filed it. One registered before the
        # rule is reported as registered, below: its header is not edited.
        unaddressed = filing_mod.unaddressed_refusal(task_path.read_text(encoding="utf-8", errors="surrogateescape"))
        if unaddressed and not _find_existing(driver, database, rel_path):
            raise ValueError(f"{unaddressed} File: {rel_path}")
    refusal = None if is_filing else enforce_design_reference(task_path, config, actor)
    if refusal and not refusal.startswith("WARNING"):
        raise ValueError(f"{refusal} File: {rel_path}")
    warning = refusal if refusal else None

    # AD-035 R2 and R5: the lock is refreshed (cached for the day) when a task is authored, then
    # a `**Model:**` header or code-block `--model` naming an id outside it is refused, quoting
    # the lock, BEFORE anything is created. A failed refresh keeps the current lock and warns.
    model_note = models.ensure_fresh("register")
    if model_note:
        say(model_note)
    # SEL-011 (AD-038-R12): every static candidacy check the dispatcher applies, by the dispatcher's own function,
    # BEFORE anything is created: the headers, the Framework layer, Spend, the Network grammar, Exclusive/Touches
    # (c10), the Model lock, Parts and the After grammar. A file registration accepts is a file the dispatcher can
    # run; what it refuses is refused with the dispatcher's reason code and grammar, every failure at once.
    static_refusal = registration_static_refusal(task_path, project_dir, config)
    if static_refusal:
        raise ValueError(f"{static_refusal} File: {rel_path}")

    # SEL-006 Part A: a governing note git does not hold (untracked, or edited since its commit) is
    # verified and its rulings planned here, BEFORE anything is created, and committed with the task
    # in one commit below. Registration leaves nothing it read uncommitted: without `allow_untracked`
    # ("commit what registration verified") such a note refuses rather than staying untracked.
    from seldon.core import governing_commit as gc
    task_text = task_path.read_text(encoding="utf-8", errors="surrogateescape")
    pending = [] if is_filing else gc.pending_notes(task_text, project_dir, config)
    plan = None
    if pending and not _find_existing(driver, database, rel_path):
        named = ", ".join(x for pn in pending for x in pn.paths)
        if not allow_untracked:
            raise ValueError(f"{gc.UNCOMMITTED}: the governing note(s) {named} are not committed, and "
                             f"registration commits them only with --allow-untracked (commit what it "
                             f"verified). File: {rel_path}")
        # DESK-001 (AD-036 ADDENDUM 05): a FAIL verdict no longer refuses the registration. A refusal
        # committed nothing, so the note and the task file stayed untracked and the dispatcher refused
        # EVERY task on c7 for hours. The verdict is recorded; the note is committed as a draft with the
        # task; since SEL-130 (AD-036-R44) nothing holds the task, and the note is listed until it passes (R45).
        verdicts, _unverified = gc.verify(project_dir, config, pending)
        records, refusals = gc.plan_records(project_dir, config, pending, rel_path)
        if not refusals:
            ledger, refusal = gc.ledger_paths(project_dir, config, verdicts)
            refusals = [refusal] if refusal else []
        if refusals:
            raise ValueError("; ".join(refusals) + f" File: {rel_path}")
        # DESK-002: a ruling's record Desktop already wrote, uncommitted, goes in the same commit.
        record_paths = gc.uncommitted_record_paths(project_dir, config, pending)
        plan = gc.Plan(pending=pending, records=records, record_paths=record_paths, ledger_paths=ledger,
                       verdicts=verdicts)
        say(f"  governing note(s) to commit with the task: {named}"
            + (f"; {len(records)} ruling record(s) to write" if records else "")
            + (f"; {len(record_paths)} register file(s) already written to commit" if record_paths else ""))

    # AD-036-R4, registration, as amended by ADDENDUM 05 (DESK-001): a governing note of this project
    # with no passing prior-art verdict for its current bytes is reported here (`UNVERIFIED:`) and listed; since
    # SEL-130 (AD-036-R44) it holds nothing at the dispatcher. Baseline notes are grandfathered. A gate that cannot be
    # evaluated still refuses: nothing is known, so nothing is committed (the draft label below reads these rows).
    from seldon.core import prior_art
    try:
        holds = [] if is_filing else prior_art.registration_holds(task_path, project_dir, config)
    except prior_art.PriorArtError as exc:
        raise ValueError(f"{PRIOR_ART_REFUSAL}: the gate cannot be evaluated ({exc}) File: {rel_path}")

    # AD-037-R1, registration: every acceptance criterion is marked `check: <command>` or `judgment: <why no
    # program decides it>`, BEFORE anything is created. Tasks registered before QC-001's merge are baseline
    # (`qc.criteria_baseline` in seldon.yaml).
    from seldon.core import criteria
    criteria_refusal = None if is_filing else criteria.registration_refusal(task_path, project_dir, config)
    if criteria_refusal:
        raise ValueError(f"{criteria_refusal} File: {rel_path}")

    # AD-037-R6 (c), registration (QC-002 Part A): the `**Parts:**` header is checked above, with the dispatcher's
    # other static checks (SEL-011).
    from seldon.core import stations
    # AD-038-R5 (FRICTION-001 Part E): the task's `check:` premises run now, BEFORE anything is created, so a
    # false one reaches its author in the same turn rather than at the dispatcher a day later (SQ-016).
    premise_refusal = None if is_filing else stations.premises_registration_refusal(task_path, project_dir, config)
    if premise_refusal:
        raise ValueError(f"{premise_refusal} File: {rel_path}")

    # RECALL-001: a malformed `recall:` block refuses BEFORE anything is created; no block means recall is off.
    from seldon.core import recall as recall_mod
    try:
        recall_on = recall_mod.settings(config, project_dir) is not None
    except recall_mod.RecallError as exc:
        raise ValueError(f"{exc} File: {rel_path}")
    # SEL-130 (AD-036-R47): a malformed `prior_art.filing_look` block refuses BEFORE anything is created, as recall's.
    from seldon.core import filing_look as look_mod
    try:
        look_mod.settings(config)
    except look_mod.FilingLookConfigError as exc:
        raise ValueError(f"{exc} File: {rel_path}")

    # AD-038-R13 (NUM-001R Part A): a number already registered to another file refuses, BEFORE anything is created;
    # an R re-filing is let through over an open holder, which is named below for superseding once this id exists.
    # An unnumbered file (a cadence instance, `2026-09-10_scan_frame_v5.md`) holds nothing, so the graph is not read.
    from seldon.core import numbering
    number_refusal, refiled = (numbering.registration_refusal(rel_path, numbering.graph_holders(driver, database))
                               if numbering.file_token(rel_path) else (None, []))
    if number_refusal:
        raise ValueError(f"{number_refusal}. File: {rel_path}")
    # SEL-133 Part A (factory filing 35f96767): a `**Plan:** [<repository>:]<path>#<item>` header naming an item a
    # live task of this repository already names refuses, BEFORE anything is created; the second key beside the
    # number. A filing names no plan item of its own (its headers are not read, AD-036-R17).
    if not is_filing:
        try:
            plan_refusal = filing_mod.plan_item_refusal(rel_path, task_path.read_text(
                encoding="utf-8", errors="surrogateescape"), project_dir, config, driver, database)
        except filing_mod.FilingError as exc:
            raise ValueError(f"{exc}. File: {rel_path}")
        if plan_refusal:
            raise ValueError(f"{plan_refusal}. File: {rel_path}")
        # SEL-138 Part A (factory filing 2af9ceb5): two more keys, the kept branch a replay names and the task a file
        # declares it supersedes; an open task other than the branch's own already holding one refuses
        # (`work_taken`), unless this file names that task by number or id.
        try:
            work_refusal = filing_mod.work_refusal(rel_path, task_path.read_text(
                encoding="utf-8", errors="surrogateescape"), project_dir, config, driver, database)
        except filing_mod.FilingError as exc:
            raise ValueError(f"{exc}. File: {rel_path}")
        if work_refusal:
            raise ValueError(f"{work_refusal}. File: {rel_path}")

    existing_id = _find_existing(driver, database, rel_path)
    if existing_id:
        say(f"Warning: CC task already registered (id: {existing_id[:8]}...). "
            "No duplicate created.")
        return {"artifact_id": existing_id, "name": _name_from_filepath(rel_path),
                "rel_path": rel_path, "description": None, "existing": True,
                "rulings": [], "edges_written": 0, "warning": warning,
                "source_commit": None, "after": [], "after_edges": 0,
                "sequencing_warning": None, "holds": holds}

    # The `**After:**` header, resolved BEFORE anything is created: an unresolvable ref is a
    # refusal that writes nothing, the same standing `network_undeclared` has at the
    # dispatcher (decision 3).
    text = task_path.read_text(encoding="utf-8", errors="surrogateescape")
    from seldon.core import returns as returns_mod
    from seldon.core import review_findings as RF
    from seldon.core.dispatch import _header_value
    if is_filing:
        # AD-036-R17: no other header a filing sets is read, so none of them can refuse it or wait it on anything.
        predecessors, external_waits, answered, answered_all = [], [], None, []
        after_kinds: dict = {}
        found_in = {"found_in": None}
    else:
        # SEL-097 (AD-034-R48): each entry's kind rides to its edge; a bare entry writes none.
        after_edges_declared = read_after_edges(text, driver, database)
        predecessors = [pred for pred, _ in after_edges_declared]
        after_kinds = {pred: kind for pred, kind in after_edges_declared if kind}
        # SEL-008: `<project>:<ref>` entries are waits on tasks in other projects' graphs, resolved there now and
        # recorded on the created task in its one `artifact_created` line.
        external_waits = read_after_waits(text, project_dir, config)
        # SEL-013R (AD-036-R16): an `**Answers:**` header names a filing in another repository's graph, resolved
        # there now (read, never written) and recorded on the created task; one that does not resolve refuses here,
        # with nothing created, as an unresolvable After ref does.
        # SEL-074 (AD-036 ADDENDUM 19): every filing the header names, each resolved; the first is the return's address.
        answered_all = returns_mod.resolve_all(text, project_dir, config)
        answered = answered_all[0] if answered_all else None
        # SEL-021 (factory F-011): the optional `**Found in:**` header names the review finding this task fixes. Its
        # grammar was checked by `registration_static_refusal` above (`found_in_unparsable` refuses there, quoting
        # the grammar, before anything is created); the parsed value is recorded on the created task.
        found_in = RF.parse_found_in_header(_header_value(text, RF.HEADER_FOUND_IN))
    # SEL-023: what the file is, who filed it, who launches it; recorded on the created task so the dispatcher reads
    # them from the graph (a retag needs no file edit).
    kind_props = filing_mod.registration_properties(text)
    # SEL-225: the author's Spend beside its class's stored median and their ratio, recorded on the created task's
    # `artifact_created`. Nothing is refused on them (SEL-216's stop condition: factory's templates still write
    # constants). A filing carries no Spend to compare and launches nothing.
    from seldon.core import reference_class as _RC
    spend_props = {} if is_filing else _RC.registration_spend(text, rel_path, config)
    # SEL-232 Part A (AD-034-R67, factory filing `c9b931e4`): a task that will be blocked `ungated` at its merge is told
    # so now, at zero tokens, and the notice is recorded on its `artifact_created`. Refuses nothing (FRICTION-002).
    gate_notice = (None if is_filing or kind_props.get("dispatch_mode") == _D.DISPATCH_HAND
                   else _merge_gate_notice(text, project_dir, config))
    if gate_notice:
        spend_props = {**spend_props, _D.MERGE_GATE_NOTICE_PROPERTY: gate_notice}

    name = _name_from_filepath(rel_path)
    if description is None:
        description, source = _extract_description_with_source(task_path)
        _warn_if_description_suspicious(task_path, description, source)
    # Hash the SPEC only. Findings are appended after execution by convention,
    # so a whole-file hash would guarantee that every correctly-executed task is
    # divergent at completion time.
    content_hash = _spec_hash(task_path)
    # Every refusal is behind us, so a commit made now is never of a file that then fails to
    # register. Only an UNTRACKED file is committed: a tracked or staged one is its author's
    # to commit, an ignored one cannot be added, and outside a work tree there is no commit.
    # `source_commit` is on every registration so that null reads as "registration did not
    # commit this file" rather than as a field an older writer never knew about.
    artifact_id = str(uuid.uuid4())
    source_commit = None
    # SEL-084 (factory filing 1e0c0dea): a governing note held for having NO verdict for its bytes gets one now. A
    # committed addendum reached main with none (the commit gate exempts addenda; a baseline base is never verified),
    # and the first task naming it was refused at the dispatcher and waited for a person. A FAIL is recorded and still
    # holds the task.
    # SEL-100 (REVIEW-008 F-06): this runs after every STATIC refusal but before two that depend on it: the
    # `ledger_paths` refusal below and the registration commit's (`gc.commit`, which must carry the verdict's ledger
    # lines in the same commit as the note, SEL-006). A registration either of those refuses has already recorded the
    # verdict; the lines stay in the working tree and the next pass's `commit_leftovers` commits them. A verdict is a
    # fact about the note's bytes, true whatever became of this registration, so recording it is not undone.
    # SEL-100 (F-07): the verify is bounded by `dispatch.verdict_work.registration_verify_timeout_s`; past it nothing
    # is recorded, the hold stands, and the dispatcher's verdict work (AD-036-R38) files the work for the note.
    pa_before = (prior_art.append_state(project_dir, prior_art.prior_art_paths(project_dir, config))
                 if holds and not is_filing else {})
    verified_now = []
    if holds and not is_filing:
        from seldon.core import verdict_work as _VW
        registration_verify_timeout_s = _VW.load_settings(
            ((config or {}).get("dispatch") or {}).get(_VW.CONFIG_KEY))["registration_verify_timeout_s"]
        verified_now = gc.verify_missing(project_dir, config, holds, timeout_s=registration_verify_timeout_s, say=say)
    if verified_now:
        holds = prior_art.registration_holds(task_path, project_dir, config)
        if plan is not None:
            ledger, refusal = gc.ledger_paths(project_dir, config, verified_now)
            if refusal:
                raise ValueError(f"{refusal} File: {rel_path}")
            plan.ledger_paths = list(dict.fromkeys([*plan.ledger_paths, *ledger]))
    if plan is not None:
        # SEL-006 Part A: the notes, their rulings' records, the verdict and the task file in ONE commit,
        # through the hooks. A refused commit is a refused registration: nothing is created.
        notes = ", ".join(pn.note for pn in plan.pending)
        staged = {x for pn in plan.pending for x in pn.paths}
        # A note without a passing verdict commits only as a declared draft (AD-036 ADDENDUM 05).
        draft = "draft: " if any(h["note"] in staged for h in holds) else ""
        message = (f"register: {draft}{rel_path} with its governing note(s) {notes} — task "
                   f"{artifact_id[:8]} ({name}) committed by its registration (SEL-006, DESK-001)")
        source_commit, refusal = gc.commit(project_dir, config, plan, rel_path,
                                           status == GIT_UNTRACKED, message)
        if refusal:
            raise ValueError(f"{refusal} File: {rel_path}")
        if plan.records:
            say(f"  recorded: {', '.join(r['id'] for r in plan.records)} (decided_by desktop)")
    elif status == GIT_UNTRACKED:
        source_commit, failure = _commit_registered_file(project_dir, rel_path, artifact_id,
                                                         name, wait_s=index_wait)
        if failure and require_commit:
            # SEL-149: nothing is created yet; the caller (`seldon cc file`) removes the file it wrote.
            raise ValueError(f"{filing_mod.COMMIT_FAILED}: {rel_path} could not be committed ({failure}); "
                             f"nothing was registered. File: {rel_path}")
        if failure:
            say(f"Warning: {rel_path} was not committed at registration ({failure}); "
                "the standing dispatcher's next pass commits it.")
    if verified_now and plan is None:
        # The verdict commits as `seldon prior-art verify`'s own does (AD-036-R11): path-scoped, through the hooks,
        # only the lines this run appended. Never silently left dirty: a reason is said, as the CLI says it.
        notes = ", ".join(n for n, _v in verified_now)
        outcome = prior_art.commit_appends(project_dir, config, pa_before,
                                           f"record: prior-art verify {notes} at the registration of {rel_path} "
                                           f"(AD-036-R11, SEL-084)")
        if not outcome.get("committed") and outcome.get("reason") not in ("nothing_to_commit", "not_a_work_tree"):
            say(f"Warning: the verdict for {notes} was NOT committed ({outcome.get('reason')}"
                f"{': ' + outcome['stderr'] if outcome.get('stderr') else ''})"
                + ("; the dispatcher's next pass commits it" if outcome.get("reason") == "lease_held" else ""))
    artifact_id = create_artifact(
        project_dir=project_dir,
        driver=driver,
        database=database,
        domain_config=domain_config,
        artifact_type="ResearchTask",
        properties={
            "description": description,
            "name": name,
            "source_file": rel_path,
            "file_hash": content_hash,
            "hash_scope": HASH_SCOPE_SPEC,
            "source_commit": source_commit,
            **({"waits_on_external": external_waits} if external_waits else {}),
            **({returns_mod.PROPERTY: ", ".join(a.qualified for a in answered_all)} if answered else {}),
            **({"found_in": found_in["found_in"]} if found_in["found_in"] else {}),
            **({"on_behalf_of": on_behalf_of} if on_behalf_of else {}),
            **kind_props,
            **spend_props,
            **extra_properties,
        },
        actor=actor,
        authority="accepted",
        session_id=session_id,
        artifact_id=artifact_id,
    )
    say(f"Registered: {name}")
    say(f"  source_file: {rel_path}")
    say(f"  id: {artifact_id[:8]}...")
    say("  state: proposed")
    if source_commit:
        say(f"  source_commit: {source_commit}")
    spend_line = _RC.registration_line(spend_props)
    if spend_line:
        say(f"  {spend_line}")
    if gate_notice:
        say(f"  {gate_notice}")
    after_edges = write_after_edges(
        project_dir=project_dir, driver=driver, database=database,
        domain_config=domain_config, session_id=session_id,
        predecessor_ids=predecessors, task_id=artifact_id, actor=actor, kinds=after_kinds)
    if predecessors:
        say(f"  after: {', '.join(p[:8] + (f' ({after_kinds[p]})' if p in after_kinds else '') for p in predecessors)} "
            f"({after_edges} precedes edge(s) written)")
    # SEL-142 Part B (factory filing 4584424b item 2): what this task lands, a `lands` edge to each blocked task its
    # `**Lands:**` header names (checked blocked by `work_refusal` above). A kept branch the text only names writes no
    # edge (SEL-274): a line says how to declare it.
    lands = [] if is_filing else filing_mod.lands_targets(text, project_dir, config, driver, database)
    if lands:
        filing_mod.write_lands_edges(project_dir=project_dir, driver=driver, database=database,
                                     domain_config=domain_config, task_id=artifact_id, targets=lands, actor=actor,
                                     session_id=session_id)
        named = ", ".join(t["task_id"][:8] + (f" ({t['branch']})" if t.get("branch") else "") for t in lands)
        say(f"  lands: {named} ({len(lands)} lands edge(s) written; it launches first, AD-034 ADDENDUM 30)")
    for line in ([] if is_filing else filing_mod.undeclared_landings(text, project_dir, config, driver, database)):
        say(line)
    if external_waits:
        from seldon.core.precedence import short
        say(f"  waits on (other projects): {', '.join(short(w) for w in external_waits)}")
    if answered:
        say(f"  answers: {', '.join(f'{a.label} ({a.artifact_id[:8]})' for a in answered_all)}; `seldon cc complete` "
            f"refuses it until its "
            f"return is filed there (`seldon cc return`, AD-036-R16)")
    if is_filing:
        say(f"  kind: filing{' (filed by ' + kind_props['filed_by'] + ')' if kind_props.get('filed_by') else ''}; "
            f"never a candidate, closed by its return (`seldon cc return`) or `seldon task withdraw` (AD-036-R17)")
    elif kind_props.get("dispatch_mode") == _D.DISPATCH_HAND:
        say(f"  dispatch: hand; {_D.hand_message(kind_props.get('dispatch_launcher'))}")
    sequencing_warning = None if is_filing else sequencing_lint(text, Path(rel_path).stem)
    if sequencing_warning:
        say(sequencing_warning)
    name_warning = None if is_filing else stem_room_warning(project_dir, config, Path(rel_path).stem)
    if name_warning:
        say(name_warning)
    # SEL-261 (DIAG-012): a dated launch check whose moment `premise_until` cannot read is named now, not found later by
    # an age watch. A line, not a refusal: the task registers as before.
    for line in ([] if is_filing else stations.undated_wait_lines(text)):
        say(line)
    for h in refiled:
        say(f"  re-files {h.token} ({h.artifact_id[:8]}, {h.state}): supersede it now with "
            f"`seldon task supersede {h.artifact_id[:8]} --superseded-by {artifact_id} --reason \"re-filed as "
            f"{numbering.file_token(rel_path)}\"`")
    # A filing is a report: no ruling constrains how it is executed, because it is never executed.
    matches, written = ([], 0) if is_filing else constraining_rulings(
        project_dir=project_dir, config=config, driver=driver, database=database,
        domain_config=domain_config, task_path=task_path, task_id=artifact_id,
        session_id=session_id,
    )
    # RECALL-001 Part A: the repositories' own history for this task, recorded (`recall_listed`) so the
    # dispatcher can put it ahead of CLAUDE.md in the launch prompt, and so the chart can count it. A filing launches
    # no session, so it has no prompt to put recall in.
    recall_text = ("Recall: not configured (seldon.yaml has no `recall:` block; RECALL-001)"
                   if not recall_on else None)
    if is_filing:
        recall_text = "Recall: not listed (a filing launches no session; AD-036-R17)"
    elif recall_on:
        found = recall_mod.recall(project_dir, config, text, task_stem=Path(rel_path).stem, task_id=artifact_id)
        recall_mod.record_listed(project_dir, found, task_id=artifact_id, source_file=rel_path, actor=actor,
                                 session_id=session_id)
        recall_text = recall_mod.render(found)
    # SEL-130 (AD-036-R47, ADDENDUM 25 ruling 5): the look at filing. The graph arm on the task's subject, bounded
    # (`prior_art.filing_look.timeout_s`), printed beside recall and recorded (`filing_look_listed`) so `seldon go` can
    # list a task filed against hits with no `**Prior art:**` line. Refuses nothing; a timeout is said. A filing is a
    # report that designs and fixes nothing, so it is not looked for, as it gets no recall.
    look_text = None
    if not is_filing:
        looked = look_mod.look(project_dir, config, text)
        if looked is not None:
            look_res, look_text = looked
            look_mod.record(project_dir, look_res, task_id=artifact_id, source_file=rel_path,
                            said_why=look_mod.says_why(text), actor=actor, session_id=session_id)
    record_commit = _commit_registration_lines(project_dir, config, rel_path, artifact_id, store_before, own_ids)
    if record_commit.get("committed"):
        say(f"  event lines committed: {record_commit.get('commit')}")
    elif record_commit.get("reason") == "store_not_in_tree":
        say(f"  {SEALED_STORE_LINE}")
    elif record_commit.get("reason") not in ("untracked", "nothing_to_commit", "clean"):
        say(f"Warning: this registration's event lines were NOT committed ({record_commit.get('reason')}"
            f"{': ' + ', '.join(record_commit['foreign_events']) if record_commit.get('foreign_events') else ''}"
            f"{': ' + record_commit['stderr'] if record_commit.get('stderr') else ''}); "
            f"the dispatcher refuses every task on c7 until they are")
    for note, v in verified_now:
        say(gc.verified_line(note, v["verdict"], v["sha256"]))
    for h in holds:
        say(gc.hold_line(h["note"], h["why"]))
    say("")
    say(render_rulings(matches, written))
    say("")
    say(recall_text)
    if look_text:
        say(look_text)
    # SEL-066 (factory 9ba1d312): the task's reference class beside its own Spend, from the command the project
    # declares; printing only. A filing carries no Spend and launches nothing, so it has none.
    from seldon.core import reference_class as RC
    reference_text = None if is_filing else RC.render(
        project_dir, config, task_path if Path(task_path).is_absolute() else Path(project_dir) / task_path)
    if reference_text:
        say("")
        say(reference_text)
    return {"artifact_id": artifact_id, "name": name, "rel_path": rel_path, "recall": recall_text,
            "graphs_look": look_text, "reference_class": reference_text,
            "description": description, "existing": False, "rulings": matches,
            "edges_written": written, "warning": warning, "source_commit": source_commit,
            "after": predecessors, "after_edges": after_edges, "lands": [t["task_id"] for t in lands],
            "sequencing_warning": sequencing_warning, "holds": holds, "record_commit": record_commit,
            "verified_at_registration": [{"note": n, "verdict": v["verdict"], "sha256": v["sha256"]}
                                         for n, v in verified_now],
            "refiles": [h.artifact_id for h in refiled], "name_warning": name_warning}


def _merge_gate_notice(text: str, project_dir: Path, config: dict) -> str | None:
    """SEL-232 Part A: `dispatch_worktree.merge_gate_notice` against the `dispatch` block the merge round will read:
    the primary checkout's (`worktree.anchor`), never a branch's own, so a registration from a worktree whose
    `seldon.yaml` declares a gate main lacks is still told (AD-034-R26: main's block is the authority). No block, no
    notice. A block that does not load refuses here with its reason, as the dispatcher's static checks would."""
    import copy

    import yaml

    from seldon.commands import dispatch_worktree as W
    from seldon.core import dispatch as D
    from seldon.core import worktree as WT
    root = WT.anchor(Path(project_dir).resolve())
    if root != Path(project_dir).resolve():
        main_yaml = root / "seldon.yaml"
        config = (yaml.safe_load(main_yaml.read_text(encoding="utf-8")) or {}) if main_yaml.is_file() else {}
    if not (config or {}).get("dispatch"):
        return None
    try:
        # A copy: the loader normalises the block in place, and registration reads `config` as written.
        block = D.load_dispatch_config(root, copy.deepcopy(config))
    except D.DispatchConfigError as exc:
        raise ValueError(f"the dispatch block does not load, so the merge gate notice (AD-034-R67) cannot be read: "
                         f"{exc}") from exc
    return W.merge_gate_notice(text, block, cwd=Path(project_dir))


def stem_room_warning(project_dir: Path, config: dict, stem: str) -> str | None:
    """SEL-042 Part E (AD-038-R30): a warning when a task's stem leaves fewer than `filings.addendum_slug_warn_bytes`
    (default 60, a first value) bytes for an addendum's slug under the file system's name limit, or None. A warning,
    not a refusal: the task's own name fits, and only its later addenda would be squeezed."""
    from seldon.core import filing as F
    warn_at = ((config or {}).get(F.CONFIG_BLOCK) or {}).get("addendum_slug_warn_bytes", F.ADDENDUM_SLUG_WARN_BYTES)
    limit = F.name_limit(Path(project_dir) / "cc_tasks")
    room = F.addendum_slug_room(stem, limit)
    if room >= warn_at:
        return None
    return (f"Warning: {NAME_ROOM_WARNING}: this task's stem is {len(stem.encode('utf-8'))} bytes, which leaves "
            f"{max(room, 0)} byte(s) for an addendum's slug under the file system's {limit}-byte name limit (warned "
            f"below {warn_at}); an addendum whose name is longer is refused `{F.NAME_TOO_LONG}`")


#: SEL-042 Part E: the registration warning's name.
NAME_ROOM_WARNING = "addendum_slug_room"


@cc_group.command("register")
@click.argument("filepath")
@click.option("--description", default=None, help="Override auto-extracted description")
@click.option(
    "--actor",
    default="cc",
    show_default=True,
    help="Who is filing this task. Recorded as created_by. Every actor but `cc` owes a "
         "design-note reference (AD-030-R11), so declaring a non-CC caller here is what gates it.",
)
@click.option(
    "--allow-untracked",
    is_flag=True,
    default=False,
    help="Commit what registration verified: the untracked task file, and any governing design note "
         "(with its addenda and ruling records) git does not hold, in one commit (SEL-006).",
)
@click.option(
    "--project",
    "project",
    default=None,
    help="The project to register in (default: the working directory). A filing into another repository's "
         "cc_tasks/ is registered there, and the registration commits it (AD-036-R12).",
)
def cc_register(filepath, description, actor, allow_untracked, project):
    """Register a CC task file as a proposed ResearchTask in the graph.

    Use at task creation time to track the task before execution.
    Running twice on the same file warns instead of creating a duplicate.

    Refuses a task file git does not track unless --allow-untracked is passed;
    a source_file that never reaches a commit cannot be recovered later.

    FILEPATH is relative to project root or absolute.
    """
    from seldon.core import governing_commit as gc
    project_dir = Path(project).expanduser().resolve() if project else Path.cwd()
    config = load_project_config(project_dir)
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]
    domain_config = _get_domain_config(config)
    session_id = get_current_session(project_dir)

    task_path = Path(filepath)
    if not task_path.is_absolute():
        task_path = project_dir / task_path

    if not task_path.exists():
        click.echo(f"Error: file not found: {filepath}", err=True)
        driver.close()
        raise SystemExit(1)

    try:
        rel_path = str(task_path.relative_to(project_dir))
    except ValueError:
        rel_path = str(task_path)

    # The CLI's own gate, kept here rather than inside `register_task_file`: this one WARNS on
    # a tracked file (being in the index is not being in history) and exits the process on an
    # untracked one. The library form raises instead, because a `SystemExit` inside an
    # unattended dispatcher pass would kill the pass rather than report the refusal.
    try:
        _enforce_git_tracking(
            project_dir, task_path, rel_path, "cc register", allow_untracked
        )
    except SystemExit:
        driver.close()
        raise

    def _register(path: Path) -> dict:
        return register_task_file(
            project_dir=project_dir, config=config, driver=driver, database=database,
            domain_config=domain_config, session_id=session_id, task_path=path,
            description=description, actor=actor, allow_untracked=allow_untracked,
            emit=lambda msg: click.echo(msg, err=msg.startswith("Warning:")),
        )

    try:
        try:
            outcome = _register(task_path)
        except ValueError as first:
            # AD-038-R18: a mechanical refusal is retried once under its rule; anything else is reported as before.
            outcome = retry_mechanical_refusal(
                project_dir=project_dir, config=config, driver=driver, database=database, session_id=session_id,
                task_path=task_path, refusal=str(first), register=_register, actor=actor)
            if outcome is None:
                raise
            click.echo(retry_line(outcome))
    except ValueError as exc:
        # AD-030-R9, the task half: a task that cites no decision is refused BEFORE it is
        # registered, so a refusal never leaves a task in the graph the check says should not
        # be there. An `**After:**` refusal reaches here by the same road and needs a
        # different fix line — quoting the design-note remedy for an unresolvable ref would
        # send the reader to the wrong header.
        if str(exc).startswith(PRIOR_ART_REFUSAL):
            click.echo(f"ERROR: {exc}\n"
                       f"  Fix: `seldon prior-art verify <note>` until it passes; a note's "
                       f"prior-art section is completed by an addendum, never by editing it.",
                       err=True)
        elif str(exc).startswith((gc.UNVERIFIED, gc.UNRECORDED, gc.UNCOMMITTED)):
            click.echo(f"ERROR: {exc}\n"
                       f"  Fix: {gc.remedy(str(exc))}", err=True)
        elif str(exc).startswith(AFTER_UNRESOLVED):
            click.echo(f"ERROR: {exc}\n"
                       f"  Fix: name a registered task, or drop the **After:** header.",
                       err=True)
        elif str(exc).startswith(_D_ADDENDUM_CARRIES_HEADER):
            # AD-038-R24: the refusal is the rule and the remedy in one line; the design-note fix below would mislead.
            click.echo(f"ERROR: {exc}", err=True)
        elif str(exc).startswith(FILING_UNADDRESSED) or NO_ADDRESS in str(exc):
            # SEL-285: each refusal shows the line to add; the remedies below are other refusals'.
            click.echo(f"ERROR: {exc}", err=True)
        elif str(exc).startswith(_D_ANSWERS_UNRESOLVED):
            click.echo(f"ERROR: {exc}\n"
                       f"  Fix: name the filing as `<repo>:<task number>` of a task registered in that "
                       f"repository's graph, or drop the **Answers:** header.", err=True)
        else:
            click.echo(
                f"ERROR: {exc}\n"
                f"  Fix: cite the AD or DN this task implements in the task file's header.\n"
                f"  Override for this project: handoff.require_design_note: false in "
                f"seldon.yaml.",
                err=True,
            )
        raise SystemExit(1)
    finally:
        driver.close()
    if outcome["warning"]:
        click.echo(outcome["warning"], err=True)
    if outcome["existing"]:
        raise SystemExit(0)


@cc_group.command("file")
@click.option("--project", "project", default=None,
              help="The repository whose cc_tasks/ the file goes into (default: the working directory).")
@click.option("--content-file", "content_file", required=True, type=click.Path(exists=True, dir_okay=False),
              help="A file holding the task file's text (a draft anywhere outside the project's cc_tasks/).")
@click.option("--name", default=None,
              help="The file name in cc_tasks/ (default: `<today>_<slug of the # title line>.md`).")
@click.option("--actor", default="cc", show_default=True,
              help="Recorded as created_by; every actor but `cc` owes a design-note reference (AD-030-R11).")
def cc_file(project, content_file, name, actor):
    """Write a task file into a repository's cc_tasks/, commit it and register it, in one call (AD-038-R20).

    The write, the commit (through the hooks) and the registration hold the project's filing lock, which the
    dispatcher's pass takes before it reads the tree, so no pass sees an untracked task file. A refused registration
    deletes the file again. A consumer's report carries `**Kind:** filing` and `**Filed by:** <repository>`, the
    repository that filed it, and registers without candidacy headers (AD-036-R17). Without the second line it is
    refused (`filing_unaddressed`, AD-036-R66).
    """
    from seldon.core import filing as F
    project_dir = Path(project).expanduser().resolve() if project else Path.cwd()
    content = Path(content_file).read_text(encoding="utf-8")
    try:
        out = F.file_task(project_dir, content, name=name, actor=actor,
                          session_id=get_current_session(project_dir),
                          emit=lambda msg: click.echo(msg, err=msg.startswith("Warning:")))
    except F.FilingError as exc:
        click.echo(f"ERROR: {exc}", err=True)
        raise SystemExit(1)
    if out.get("addendum"):
        # SEL-040 Part C (AD-038-R26): an addendum is its base task's; nothing new is registered.
        click.echo(f"filed addendum: {project_dir.name}/{out['rel_path']} to task {out['base_task'][:8]} "
                   f"({out['base_file']}), commit {out['source_commit'][:12]}; registers nothing")
        if out["delivery"]["notice"]:
            click.echo(f"  {out['delivery']['notice']}")          # SEL-287: whether a session is due to read it
        return
    if out.get("existing"):
        click.echo(f"already registered: {out['rel_path']} ({out['artifact_id'][:8]})")
    rl = retry_line(out)
    if rl:
        click.echo(rl)
    click.echo(f"filed: {project_dir.name}/{out['rel_path']} (task {out['artifact_id'][:8]}"
               + (f", commit {out['source_commit'][:12]}" if out.get("source_commit") else "") + ")")


@cc_group.command("return")
@click.argument("task")
@click.option("--to", "to", default=None,
              help="The consumer repository; must be the one the task's **Answers:** header names (default: it).")
@click.option("--prefix", default=None,
              help="The consumer's task prefix (default: the answered filing's own, e.g. HB for hazbrief-mcp:HB-37).")
@click.option("--dry-run", is_flag=True, default=False, help="Print the return task; write and register nothing.")
@click.option("--answers", "answers", multiple=True, metavar="<repo>:<ref>",
              help="A filing TASK answers, repeatable: for a task file written with no **Answers:** header (one "
                   "filed before its filing could be registered, SEL-023), or one whose header names fewer filings "
                   "than it answered. Each adds to the header's filings, never replaces them, and all share one "
                   "consumer; a filing named after the return was filed is closed by that same return (SEL-074, "
                   "AD-036 ADDENDUM 19). `<repo>` may be this repository, for a **Kind:** filing registered here "
                   "(AD-036-R18).")
def cc_return(task, to, prefix, dry_run, answers):
    """File TASK's return task in the repository its **Answers:** header names (AD-036-R16).

    TASK is the answering task's file (relative to the project root, or absolute) or its artifact id prefix. The
    return is written from the RESULT's `## For <consumer>` section, numbered by that repository's allocator
    (AD-038-R13), and registered there, which commits it (AD-036-R12). It waits on TASK until TASK finishes, and on
    what the section's `**After:**` names (AD-036-R65). It is closed at once, with no session, when the section says
    `**Nothing to build:**`, or when the filing says `**Reply wanted:** no` and the section names no `**Edit needed:**`
    (AD-036-R64).
    `seldon cc complete` refuses an answering task until this has run; re-running it reports the return it filed.
    """
    from seldon.core import returns as returns_mod
    project_dir = Path.cwd()
    config = load_project_config(project_dir)
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]
    try:
        task_path = Path(task)
        if not task_path.is_absolute():
            task_path = project_dir / task_path
        if task_path.is_file():
            try:
                rel = str(task_path.relative_to(project_dir))
            except ValueError:
                rel = str(task_path)
            task_id = _find_existing(driver, database, rel)
        else:
            from seldon.core.artifacts import resolve_artifact_id
            try:
                task_id = resolve_artifact_id(driver, database, task)
            except ValueError as exc:
                click.echo(f"ERROR: {task} is neither a task file nor a task id: {exc}", err=True)
                raise SystemExit(1)
            with driver.session(database=database) as s:
                row = s.run("MATCH (t:Artifact:ResearchTask {artifact_id: $id}) RETURN t.source_file AS f",
                            id=task_id).single()
            if not row or not row["f"] or not (project_dir / row["f"]).is_file():
                click.echo(f"ERROR: task {task_id[:8]} has no task file on disk to read its Answers header from",
                           err=True)
                raise SystemExit(1)
            task_path = project_dir / row["f"]
        if not task_id:
            click.echo(f"ERROR: {task} is not registered; a return names its answering task by id, so register "
                       f"it first (`seldon cc register {task}`)", err=True)
            raise SystemExit(1)
    finally:
        driver.close()
    try:
        out = returns_mod.write_return(project_dir, config, task_path, task_id, to=to, prefix=prefix,
                                       dry_run=dry_run, emit=lambda m: click.echo(f"  {m}" if m else m),
                                       answers=list(answers) or None)
    except returns_mod.ReturnError as exc:
        click.echo(f"ERROR: {exc}", err=True)
        raise SystemExit(1)
    if out["status"] == "dry_run":
        click.echo(f"would write {out['consumer']}/{out['rel_path']}:\n")
        click.echo(out["text"])
        return
    verb = "already filed" if out["status"] == "existing" else "filed"
    click.echo(f"return {verb}: {out['consumer']}/{out['rel_path']}"
               + (f" (task {out['artifact_id'][:8]})" if out.get("artifact_id") else ""))
    if out.get("problems"):
        click.echo(f"ERROR: the return is not complete: {'; '.join(out['problems'])}", err=True)
        raise SystemExit(1)


@cc_group.command("constrain")
@click.argument("target", required=False)
@click.option("--all", "do_all", is_flag=True, default=False,
              help="Every registered task whose source file is on disk.")
@click.option("--dry-run", is_flag=True, default=False, help="Report; write nothing.")
def cc_constrain(target, do_all, dry_run):
    """Write the `constrained_by` edges for a task that is already registered (AD-030).

    `seldon cc register` does this at registration. This is for the tasks that were registered
    BEFORE the gate shipped, and for one that went through a stale MCP server process: their
    rulings are just as binding, and a task whose constraints exist only in the text of a file is
    the state AD-030 exists to end.

    TARGET is an artifact-id prefix or a task file path. Use --all for every registered task whose
    source file still resolves on disk.
    """
    project_dir = Path.cwd()
    config = load_project_config(project_dir)
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]
    domain_config = _get_domain_config(config)
    session_id = get_current_session(project_dir)

    if bool(target) == bool(do_all):
        click.echo("ERROR: give a TARGET or --all, not both and not neither.", err=True)
        driver.close()
        raise SystemExit(1)

    try:
        tasks = _constrain_targets(driver, database, project_dir, target, do_all)
        if not tasks:
            click.echo("No registered task matches, or none has a source file on disk.", err=True)
            raise SystemExit(1)

        total_edges = 0
        for task_id, rel_path, task_path in tasks:
            matches, written = constraining_rulings(
                project_dir=project_dir, config=config, driver=driver, database=database,
                domain_config=domain_config, task_path=task_path, task_id=task_id,
                session_id=session_id, dry_run=dry_run,
            )
            total_edges += written
            prefix = "[dry-run] " if dry_run else ""
            click.echo(f"\n{prefix}{task_id[:8]}  {rel_path}")
            click.echo(render_rulings(matches, written))
        click.echo(f"\n{len(tasks)} task(s), {total_edges} constrained_by edge(s) "
                   f"{'that would be written' if dry_run else 'written'}.")
    finally:
        driver.close()


def _constrain_targets(
    driver, database: str, project_dir: Path, target: str | None, do_all: bool
) -> list[tuple[str, str, Path]]:
    """Resolve what `cc constrain` should run over.

    Args:
        driver: Neo4j driver.
        database: Database name.
        project_dir: Project root.
        target: Artifact-id prefix or task file path, or None.
        do_all: Take every registered task with a resolvable source file.

    Returns:
        `(artifact_id, source_file, absolute_path)` per task, source files that are not on disk
        dropped — a task whose spec was lost has no text to match against, which is a fact about
        the file rather than an error here.
    """
    with driver.session(database=database) as session:
        if do_all:
            records = session.run(
                "MATCH (t:Artifact:ResearchTask) WHERE t.source_file IS NOT NULL "
                "RETURN t.artifact_id AS id, t.source_file AS sf ORDER BY t.created_at"
            ).data()
        else:
            records = session.run(
                "MATCH (t:Artifact:ResearchTask) "
                "WHERE t.artifact_id STARTS WITH $t OR t.source_file = $t "
                "RETURN t.artifact_id AS id, t.source_file AS sf",
                t=target,
            ).data()

    out = []
    for record in records:
        rel = record["sf"]
        path = project_dir / rel
        if path.is_file():
            out.append((record["id"], rel, path))
    return out


def _find_by_artifact_id_prefix(
    driver, database: str, prefix: str
) -> list[dict]:
    """Return ResearchTasks whose artifact_id starts with ``prefix``.

    A prefix is accepted because every Seldon surface — `seldon go`, the
    briefing, this module's own output — prints artifact ids truncated to eight
    characters, so that is what a caller has to hand.

    Args:
        driver: Neo4j driver.
        database: Project database name.
        prefix: Full or leading portion of an artifact_id.

    Returns:
        Matching records with keys ``artifact_id``, ``source_file`` and
        ``description``. More than one match means the prefix is ambiguous.
    """
    with driver.session(database=database) as session:
        return session.run(
            "MATCH (t:Artifact:ResearchTask) "
            "WHERE t.artifact_id STARTS WITH $prefix "
            "RETURN t.artifact_id AS artifact_id, t.source_file AS source_file, "
            "t.description AS description",
            prefix=prefix,
        ).data()


@cc_group.command("rederive-description")
@click.argument("target")
@click.option(
    "--dry-run",
    is_flag=True,
    help="Show the derived description without writing an event.",
)
def cc_rederive_description(target, dry_run):
    """Re-parse a registered CC task file and update its description.

    TARGET is either an artifact_id (full, or the truncated prefix Seldon
    prints) or the task file's path.

    Descriptions extracted by an older parser stay wrong in the graph forever,
    because nothing re-reads the file after registration. This re-runs the
    current extractor and records the result as an `artifact_updated` EVENT —
    history is appended to, never rewritten.

    Exits non-zero if the target cannot be resolved, is ambiguous, or its
    source file is missing; a description cannot be re-derived from a file that
    is not there, and guessing one would be worse than failing.
    """
    project_dir = Path.cwd()
    config = load_project_config(project_dir)
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]
    session_id = get_current_session(project_dir)

    try:
        candidate_path = Path(target)
        if not candidate_path.is_absolute():
            candidate_path = project_dir / candidate_path
        try:
            rel_path = str(candidate_path.relative_to(project_dir))
        except ValueError:
            rel_path = str(candidate_path)

        artifact_id = _find_existing(driver, database, rel_path)
        if artifact_id is None:
            matches = _find_by_artifact_id_prefix(driver, database, target)
            if len(matches) > 1:
                ids = ", ".join(m["artifact_id"] for m in matches)
                click.echo(
                    f"Error: '{target}' matches {len(matches)} artifacts: {ids}",
                    err=True,
                )
                raise SystemExit(1)
            if not matches:
                click.echo(
                    f"Error: no registered CC task matches '{target}' "
                    "(tried source_file path, then artifact_id prefix).",
                    err=True,
                )
                raise SystemExit(1)
            artifact_id = matches[0]["artifact_id"]
            rel_path = matches[0]["source_file"]

        record = _find_by_artifact_id_prefix(driver, database, artifact_id)[0]
        old_description = record["description"]
        source_file = record["source_file"] or rel_path

        task_path = Path(source_file)
        if not task_path.is_absolute():
            task_path = project_dir / task_path
        if not task_path.is_file():
            click.echo(
                f"Error: source file missing on disk: {source_file}\n"
                f"  Artifact: {artifact_id}\n"
                "  The description is derived from the file; it cannot be "
                "re-derived without it.\n"
                "  Restore the file, or set the description explicitly with "
                "`seldon artifact update`.",
                err=True,
            )
            raise SystemExit(1)

        new_description, source = _extract_description_with_source(task_path)
        _warn_if_description_suspicious(task_path, new_description, source)

        click.echo(f"Artifact: {artifact_id}")
        click.echo(f"  source_file: {source_file}")
        click.echo(f"  before: {old_description!r}")
        click.echo(f"  after:  {new_description!r}")

        if new_description == old_description:
            click.echo("  unchanged — no event written.")
            return

        if dry_run:
            click.echo("  dry run — no event written.")
            return

        update_artifact(
            project_dir=project_dir,
            driver=driver,
            database=database,
            artifact_id=artifact_id,
            properties={"description": new_description},
            actor="cc",
            authority="accepted",
            session_id=session_id,
        )
        click.echo("  updated (artifact_updated event written).")
    finally:
        driver.close()
