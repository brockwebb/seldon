"""Seldon MCP server — tools for Desktop/AI session housekeeping."""
from __future__ import annotations

import functools
import inspect
import os
import re
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("seldon")


# ---------------------------------------------------------------------------
# Every tool runs HEAD's code in a fresh process (AD-038-R3, extended to reads by MCP-001)
# ---------------------------------------------------------------------------
#
# Claude Desktop keeps this server for days while the seldon checkout moves under it, several merges a
# day. SEL-006 made a stale process refuse (`loaded_state`, squiddy DN-046 R-202) rather than answer from
# old code; every merge under `seldon/` then made the operator restart Desktop (four restarts on
# 2026-10-17 alone; AD-038 ADDENDUM 01). Reloading in place cannot follow HEAD: `importlib.reload`
# "does not redefine the objects imported" with `from ... import`, and this server imports that way.
# So every tool, reads included, runs as `<python> -P -m seldon mcp-call <tool>` with the repository
# first on PYTHONPATH (`-P`: the caller's working directory never shadows it), its keyword arguments on
# stdin, and its answer relayed. This process keeps only transport and argument marshalling, so there is
# nothing in it to go stale and no staleness check. The child ends each answer with a `code: <sha>` line
# (`seldon.commands.mcp_call.code_line`) so a transcript shows which code answered. The child keeps the
# server's working directory and environment, so `project_dir="."` and SELDON_DEFAULT_PROJECT mean what
# they meant in process.

#: Every registered tool's undecorated body, by name: what `seldon mcp-call` runs in the child.
RAW_TOOLS: dict = {}

#: Read from `mcp.call_timeout_s` in the repository's seldon.yaml; this is the value when the key is absent.
#: Half an hour: the longest tool, `seldon_cc_register`, runs a prior-art verify (minutes, not hours).
#: NO MEASURED BASIS beyond that; a call that overruns is reported, never retried.
CALL_TIMEOUT_S_DEFAULT = 1800


def _repo() -> Path:
    return Path(__file__).resolve().parent.parent


def _call_timeout_s() -> float:
    import yaml

    path = _repo() / "seldon.yaml"
    try:
        block = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("mcp") or {}
    except (OSError, yaml.YAMLError):
        return CALL_TIMEOUT_S_DEFAULT
    return float(block.get("call_timeout_s", CALL_TIMEOUT_S_DEFAULT))


def _run_in_head(name: str, kwargs: dict) -> str:
    """Run tool `name` in a fresh process on the repository's current code; return its answer.

    Never raises: a child that crashed or timed out is answered with an `Error:` line naming the
    exit and the last of its stderr, which is what a tool says when it cannot do its work.
    """
    import json
    import subprocess
    import sys

    from seldon.commands.mcp_call import CHILD_ENV, RESULT_PREFIX

    repo = str(_repo())
    env = {**os.environ, CHILD_ENV: "1",
           "PYTHONPATH": os.pathsep.join([repo, *filter(None, [os.environ.get("PYTHONPATH")])])}
    timeout = _call_timeout_s()
    try:
        proc = subprocess.run([sys.executable, "-P", "-m", "seldon", "mcp-call", name],
                              input=json.dumps(kwargs, default=str), capture_output=True, text=True,
                              env=env, timeout=timeout)
    except subprocess.TimeoutExpired:
        return f"Error: {name} did not finish within {timeout:g}s (mcp.call_timeout_s); nothing was retried."
    for line in reversed((proc.stdout or "").splitlines()):
        if line.startswith(RESULT_PREFIX):
            answer = json.loads(line[len(RESULT_PREFIX):])
            return answer if isinstance(answer, str) else json.dumps(answer)
    tail = ((proc.stderr or "") + (proc.stdout or "")).strip()[-800:]
    return f"Error: {name} exited {proc.returncode} without an answer: {tail}"


def _runs_head(fn):
    """The tool `fn`, run by `_run_in_head` unless this process is already the child."""
    sig = inspect.signature(fn)

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if os.environ.get("SELDON_MCP_CHILD") == "1":
            return fn(*args, **kwargs)
        bound = sig.bind(*args, **kwargs)
        bound.apply_defaults()
        return _run_in_head(fn.__name__, dict(bound.arguments))
    return wrapper


def _tool(*args, **kwargs):
    """`mcp.tool()`, run in a fresh process on the checkout's current code (AD-038-R3, MCP-001).

    Every tool, read or write: there is no in-process path for a long-lived server to answer from old code.
    """
    register = mcp.tool(*args, **kwargs)

    def decorator(fn):
        RAW_TOOLS[fn.__name__] = fn
        return register(_runs_head(fn))
    return decorator


# ---------------------------------------------------------------------------
# Shared project resolution
# ---------------------------------------------------------------------------

def _resolve_project(project_dir: str):
    """Resolve config, driver, database, and domain_config from project_dir.

    Falls back to SELDON_DEFAULT_PROJECT env var when project_dir is '.'.

    Returns:
        (config, driver, database, domain_config, resolved_project_dir)
    """
    from seldon.config import load_project_config, get_neo4j_driver
    from seldon.domain.loader import load_domain_config

    if project_dir == ".":
        env_path = os.environ.get("SELDON_DEFAULT_PROJECT")
        if env_path and (Path(env_path) / "seldon.yaml").exists():
            project_dir = env_path

    p = Path(project_dir)
    config = load_project_config(p)
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]

    domain_name = config["project"].get("domain", "research")
    domain_yaml = Path(__file__).parent / "domain" / f"{domain_name}.yaml"
    domain_config = load_domain_config(domain_yaml)

    return config, driver, database, domain_config, str(p)


def _written_to(asked: str, resolved: str) -> str:
    """The reply line that names the repository a create tool wrote into (SEL-040 Part E, AD-038-R29).

    hazbrief's Desktop created Issue `0c4232cb` with no `project_dir` on 2026-11-16; `_resolve_project` fell back to
    SELDON_DEFAULT_PROJECT (seldon), the reply did not say so, and the Issue has lived in seldon's graph since, where
    hazbrief's recall correctly lists it as `seldon:issue-0c4232cb`. The reply now says where the write went, and
    says so loudly when the default chose it."""
    where = Path(resolved).resolve()
    line = f"  project: {where.name} ({where})"
    if asked == ".":
        line += (" -- project_dir was not given, so SELDON_DEFAULT_PROJECT chose it; pass project_dir to write into "
                 "another repository")
    return line + "\n"


def _resolve_artifact_id(driver, database: str, id_prefix: str) -> str | None:
    """Return full artifact_id for a UUID or prefix. Returns None if not found or ambiguous."""
    with driver.session(database=database) as session:
        records = session.run(
            "MATCH (a:Artifact) WHERE a.artifact_id STARTS WITH $prefix "
            "RETURN a.artifact_id AS id",
            prefix=id_prefix,
        ).data()
    if len(records) == 1:
        return records[0]["id"]
    return None


# Actor recorded on events written by the MCP tools. The CLI writes 'human'.
MCP_ACTOR = "desktop"


# ---------------------------------------------------------------------------
# A write tool commits the line it appended
# ---------------------------------------------------------------------------
#
# ADDENDUM_01 decision 6a to
# `ai-readiness-kg/cc_tasks/2026-09-19_seldon_hygiene_superseded_cadence_after.md`.
#
# The event store is a TRACKED file in the project this runs against, and the standing
# dispatcher refuses to launch anything while the working tree is dirty (DN-006 decision 2,
# c7 — a fact about the CHECKOUT, not about the task being evaluated). So a Desktop session
# that called one of these tools and then went away left a queue that could not move, with a
# healthy exit code on every pass.
#
# `seldon cc register` has committed its own footprint since `2026-09-18_registration_commits`
# for exactly this reason. Nothing about that argument was special to registration; it is the
# rule for every write to the journal, and this is it applied to the rest of them.
#
# **Deferred while a lease is held**, never forced: see `commit_journal_append`. What the tool
# could not commit, the next dispatcher pass reconciles, whoever wrote it (AD-038-R1).


def _project_path(project_dir: str) -> str:
    """`_resolve_project`'s path resolution alone, with no driver and no config load."""
    if project_dir == ".":
        env_path = os.environ.get("SELDON_DEFAULT_PROJECT")
        if env_path and (Path(env_path) / "seldon.yaml").exists():
            return env_path
    return project_dir


def _commit_append(project_dir: str, tool: str) -> str | None:
    """Commit this tool's append, and return the one line to add to its reply, or None.

    **Never raises and never alters the tool's outcome.** A tool that did its work must not
    report failure because its bookkeeping could not run; what it must not do is stay silent
    about it, which is why the un-committable cases return a line naming the reason.
    """
    from seldon.config import load_project_config
    from seldon.core.dispatch import commit_journal_append

    try:
        p = Path(_project_path(project_dir))
        config = load_project_config(p)
        outcome = commit_journal_append(p, config, by=f"the {tool} MCP tool", actor=MCP_ACTOR)
    except Exception as exc:                                        # noqa: BLE001
        # Reported in the reply, never swallowed and never raised.
        return f"  (event store not committed: {type(exc).__name__}: {exc})"
    if outcome.get("committed"):
        return f"  committed {outcome.get('commit')} — {outcome.get('message')}"
    # SEL-198: `store_not_in_tree` (AD-040-R1) has no line in the tree to commit, so "the next pass commits it" is false.
    if outcome.get("reason") in (None, "clean", "untracked", "nothing_to_commit",
                                 "no_dispatch_block", "store_not_in_tree"):
        return None
    return (f"  event store NOT committed ({outcome['reason']}); "
            f"the standing dispatcher's next pass commits it")


def _commits_its_append(fn):
    """Decorate a write tool so it commits the line it just appended (decision 6a)."""
    signature = inspect.signature(fn)

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        out = fn(*args, **kwargs)
        try:
            bound = signature.bind(*args, **kwargs)
            bound.apply_defaults()
            where = bound.arguments.get("project_dir", ".")
        except TypeError:
            where = "."
        note = _commit_append(where, fn.__name__)
        return f"{out}\n{note}" if note else out

    return wrapper


def _walk_task_to_completed(
    project_dir: Path,
    driver,
    database: str,
    domain_config,
    artifact_id: str,
    current_state: str,
    on_warning=None,
    before=(),
    closing_note=None,
) -> list[str]:
    """Walk a ResearchTask from current_state to completed.

    Thin adapter over :func:`seldon.core.artifacts.walk_to_completed` — the single
    close walk shared with `seldon task close`, so both surfaces emit the same event
    sequence (AD-028). There is deliberately no second walker here.

    Args:
        project_dir: Project root, for the JSONL event store.
        driver: Neo4j driver.
        database: Database name.
        domain_config: Loaded domain configuration.
        artifact_id: Full artifact_id of the ResearchTask.
        current_state: The task's current state in the graph.
        on_warning: Optional sink for advisory `precedes` warnings (AD-029),
            passed straight through to the shared walker.
        before: Planned writes appended in the same ledger write ahead of the
            walk (SEL-007), passed straight through.
        closing_note: Why the task is closed (SEL-354), passed straight through.

    Returns:
        List of 'from → to' transition strings performed.

    Raises:
        ValueError: If current_state has no known path to completed.
    """
    from seldon.core.artifacts import walk_to_completed

    return walk_to_completed(
        project_dir=project_dir,
        driver=driver,
        database=database,
        domain_config=domain_config,
        artifact_id=artifact_id,
        current_state=current_state,
        actor=MCP_ACTOR,
        on_warning=on_warning,
        before=before,
        closing_note=closing_note,
    )


def _mcp_terminal_transition(
    task_id: str,
    new_state: str,
    reason: str,
    superseded_by: str | None,
    project_dir: str,
) -> str:
    """Shared body for seldon_task_withdraw and seldon_task_supersede.

    Args:
        task_id: Artifact ID (full UUID or prefix).
        new_state: Terminal state to move to ('withdrawn' or 'superseded').
        reason: Operator-supplied reason, stored as `terminal_reason`.
        superseded_by: Optional artifact ID that overtook the task, or None.
        project_dir: Path to project root.

    Returns:
        A human-readable result or an "Error: ..." line. Every precondition is
        checked before the first write, so an error means nothing was written.
    """
    from seldon.core.artifacts import transition_task
    from seldon.core.graph import get_artifact
    from seldon.core.state import InvalidStateTransition

    if not reason or not reason.strip():
        return f"Error: '{new_state}' requires a reason."

    config, driver, database, domain_config, project_dir = _resolve_project(project_dir)
    p = Path(project_dir)

    try:
        full_id = _resolve_artifact_id(driver, database, task_id)
        if full_id is None:
            return f"Error: artifact '{task_id}' not found or ambiguous."

        with driver.session(database=database) as session:
            node = get_artifact(session, full_id)
        if node is None:
            return f"Error: artifact '{task_id}' not found."

        current_state = node.get("state", "")
        desc = (node.get("description") or "")[:60]

        warnings = transition_task(
            project_dir=p, driver=driver, database=database,
            domain_config=domain_config, artifact_id=full_id,
            current_state=current_state, new_state=new_state,
            actor=MCP_ACTOR, authority="accepted",
            terminal_reason=reason, superseded_by=superseded_by,
        )

        lines = [
            f"Updated: {full_id[:8]}... — {desc}",
            f"  {current_state} → {new_state}",
            f"  reason: {reason}",
        ]
        if superseded_by:
            lines.append(f"  superseded_by: {superseded_by}")
        lines += [f"  {line}" for line in warnings]
        return "\n".join(lines)
    except (ValueError, InvalidStateTransition) as exc:
        return f"Error: {exc}"
    finally:
        driver.close()


# ---------------------------------------------------------------------------
# seldon_go (existing)
# ---------------------------------------------------------------------------

@_tool()
def seldon_go(project_dir: str = ".", brief: bool = False, portfolio: bool = False, listing: str = "",
              listing_offset: int = 0, listing_limit: int = 0) -> str:
    """Orient to a Seldon-managed project. Returns engineering standards,
    project context, latest handoff, current state, and available commands.

    Every listing (open tasks, chains, incomplete provenance, last dispatch per
    task, ...) is cut at a bound, the project's seldon.yaml `go.listing_bounds`
    (SEL-253, AD-021 ADDENDUM 01); a cut listing ends with a line `N more:`
    naming the `listing` value that returns it whole. A brief over
    `go.ceiling_chars` says so on its second line and names its largest sections.

    Args:
        project_dir: Path to the project root (default: current directory).
            When left as ".", the SELDON_DEFAULT_PROJECT environment variable
            is used if set and contains a valid seldon.yaml.
        brief: If True, leave out the system CLAUDE.md (engineering standards)
            and print one line in place of the Available Seldon Commands
            reference (`listing="commands"` returns it). Either way the project
            CLAUDE.md is cut at `go.claude_md_chars` (`listing="claude_md"`
            returns it whole; SEL-269), the latest handoff at `go.handoff_chars`
            (`listing="handoff"`), and the listings at their bounds.
        portfolio: If True, read every repository the project's
            `portfolio.repositories` lists (AD-038-R32): one row each, then detail
            for those with something wrong. With `brief`, the portfolio brief alone.
            Writes nothing to any repository.
        listing: If given, return every line of that one listing, unbounded, and
            nothing else (the key an `N more:` line names, `commands`, or
            `handoff` for the whole handoff).
        listing_offset: With `listing`, the first line to return (0-based).
        listing_limit: With `listing`, the most lines to return (0: all). A
            listing can be larger than one tool result (factory's whole
            `last_dispatch` was 148,042 characters); a page that stops short
            names the next one.
    """
    if listing:
        from seldon.commands.go import listing_names, listing_text
        try:
            return listing_text(project_dir, listing, offset=listing_offset, limit=listing_limit or None)
        except KeyError:
            return f"Error: no listing {listing!r}; the listings: {', '.join(listing_names())}"
        except ValueError as exc:
            return f"Error: {exc}"
    if portfolio:
        from seldon.commands.go import assemble_portfolio_context
        from seldon.core.portfolio import PortfolioConfigError
        try:
            return assemble_portfolio_context(project_dir=project_dir, brief=brief)
        except PortfolioConfigError as exc:
            return f"Error: {exc}"
    from seldon.commands.go import assemble_go_context
    return assemble_go_context(project_dir=project_dir, brief=brief)


# ---------------------------------------------------------------------------
# Task tools
# ---------------------------------------------------------------------------

@_tool()
@_commits_its_append
def seldon_task_create(
    description: str,
    project_dir: str = ".",
    blocks: str = "",
) -> str:
    """Create a ResearchTask in the project graph.

    All or nothing (SEL-007): the `blocks` target is resolved and the edge
    validated before anything is written, and the task and its link are appended
    in one write. An unresolvable target or an illegal edge returns an error and
    creates nothing.

    Args:
        description: Task description (what needs to be done)
        project_dir: Path to project root (default: current directory or SELDON_DEFAULT_PROJECT)
        blocks: Optional artifact ID (full or prefix) that this task blocks
    """
    from seldon.commands.task import NOTHING_WRITTEN
    from seldon.core.artifacts import create_task

    asked = project_dir
    config, driver, database, domain_config, project_dir = _resolve_project(project_dir)
    links = [("blocks", blocks.strip())] if blocks.strip() else []

    try:
        artifact_id, _ = create_task(
            project_dir=Path(project_dir), driver=driver, database=database,
            domain_config=domain_config, description=description, links=links,
            actor=MCP_ACTOR, authority="accepted",
        )
    except ValueError as exc:
        return f"Error: {exc} {NOTHING_WRITTEN}"
    finally:
        driver.close()

    return (
        f"Created ResearchTask: {artifact_id[:8]}...\n"
        + _written_to(asked, project_dir) +
        f"  description: {description}\n"
        f"  state: proposed"
    )


@_tool()
@_commits_its_append
def seldon_task_update(
    task_id: str,
    state: str,
    project_dir: str = ".",
    note: str = "",
    reason: str = "",
) -> str:
    """Update a ResearchTask's state (single transition).

    Use seldon_task_withdraw or seldon_task_supersede for the two terminal states
    that require a recorded reason — this tool refuses them, because it does not
    store one, and a terminal state with a silently dropped reason is
    indistinguishable from the other terminal states later.

    `blocked` is reachable from proposed, accepted and in_progress, and requires
    `reason`, which IS stored (as `block_reason`, cleared when the task leaves
    `blocked`; AD-038-R7). On a task already blocked, state='blocked' with a reason
    replaces the stored reason. To record a dependency on a task in another
    project, use seldon_task_wait_on as well, so the block can be lifted by rule.

    Args:
        task_id: Artifact ID (full UUID or prefix)
        state: New state (accepted, in_progress, completed, verified, blocked,
            rejected). The accepted → in_progress transition records claimed_by
            ('desktop') and claimed_at.
        project_dir: Path to project root
        note: Optional note. With state='completed' it is stored as `closing_note`; for any
            other state it is not stored, and the answer says so.
        reason: Why the task is blocked. Required for state='blocked', refused
            for any other state.
    """
    from seldon.core.artifacts import REASON_REQUIRED_STATES, set_block_reason, transition_task
    from seldon.core.graph import get_artifact
    from seldon.core.state import InvalidStateTransition

    if state in REASON_REQUIRED_STATES:
        return (
            f"Error: '{state}' requires a recorded reason, which seldon_task_update "
            f"cannot store. Use seldon_task_withdraw or seldon_task_supersede."
        )

    config, driver, database, domain_config, project_dir = _resolve_project(project_dir)
    p = Path(project_dir)

    try:
        full_id = _resolve_artifact_id(driver, database, task_id)
        if full_id is None:
            return f"Error: artifact '{task_id}' not found or ambiguous."

        with driver.session(database=database) as session:
            node = get_artifact(session, full_id)
        if node is None:
            return f"Error: artifact '{task_id}' not found."

        current_state = node.get("state", "")

        if state == "blocked" and current_state == "blocked":
            # Already blocked: the reason is replaced, nothing else moves (AD-038-R7).
            set_block_reason(project_dir=p, driver=driver, database=database, artifact_id=full_id,
                             current_state=current_state, block_reason=reason or None, actor=MCP_ACTOR)
            warnings = []
        else:
            warnings = transition_task(
                project_dir=p, driver=driver, database=database,
                domain_config=domain_config,
                artifact_id=full_id,
                current_state=current_state, new_state=state,
                actor=MCP_ACTOR, authority="accepted",
                # Refused by the transition for any state but `blocked` (AD-038-R7), never silently dropped.
                block_reason=reason or None,
                closing_note=note if state == "completed" else None,
            )

        out = (
            f"Updated: {full_id[:8]}...\n"
            f"  {current_state} → {state}"
            + (f"\n  reason: {reason}" if reason else "")
            + (f"\n  note{'' if state == 'completed' else ' (not stored)'}: {note}" if note else "")
        )
        for line in warnings:
            out += f"\n  {line}"
        return out
    except (ValueError, InvalidStateTransition) as exc:
        return f"Error: {exc}"
    finally:
        driver.close()


@_tool()
@_commits_its_append
def seldon_task_withdraw(
    task_id: str,
    reason: str,
    project_dir: str = ".",
) -> str:
    """Withdraw a ResearchTask: its premise turned out to be false.

    Terminal. Reachable only from an open state (proposed/accepted/in_progress/
    blocked) — never from completed or verified, because relabelling a finished
    task would corrupt the honest completion record. The reason is stored on the
    task as `terminal_reason`.

    Args:
        task_id: Artifact ID (full UUID or prefix)
        reason: Why the task's premise no longer holds. Required.
        project_dir: Path to project root
    """
    return _mcp_terminal_transition(task_id, "withdrawn", reason, None, project_dir)


@_tool()
@_commits_its_append
def seldon_task_supersede(
    task_id: str,
    reason: str,
    project_dir: str = ".",
    superseded_by: str = "",
) -> str:
    """Supersede a ResearchTask: the work was valid but something else overtook it.

    Terminal, with the same reachability as withdrawn. The reason is stored as
    `terminal_reason`. When `superseded_by` is given it is validated (the artifact
    must exist and be a legal endpoint for the edge) and a `superseded_by` edge is
    written; an unknown or illegal id is a hard error that leaves the state unchanged.

    Args:
        task_id: Artifact ID (full UUID or prefix)
        reason: What overtook this task, and why. Required.
        project_dir: Path to project root
        superseded_by: Optional artifact ID (full or prefix) of the ResearchTask,
            ArchitecturalDecision, DesignNote or Result that overtook this task.
    """
    return _mcp_terminal_transition(
        task_id, "superseded", reason, superseded_by or None, project_dir
    )


@_tool()
@_commits_its_append
def seldon_task_close(
    task_id: str,
    project_dir: str = ".",
    note: str = "",
) -> str:
    """Close a ResearchTask by walking it from current state to completed in one call.

    Handles the full state machine path (proposed→accepted→in_progress→completed)
    regardless of current state. Use this instead of multiple seldon_task_update
    calls when bulk-closing tasks.

    Args:
        task_id: Artifact ID (full UUID or prefix)
        project_dir: Path to project root
        note: Optional note explaining why the task is being closed. Stored on the task as
            `closing_note`, also when the task is already completed.
    """
    from seldon.core.artifacts import CLOSING_NOTE_PROPERTY, keep_closing_note
    from seldon.core.graph import get_artifact

    config, driver, database, domain_config, project_dir = _resolve_project(project_dir)
    p = Path(project_dir)

    try:
        full_id = _resolve_artifact_id(driver, database, task_id)
        if full_id is None:
            return f"Error: artifact '{task_id}' not found or ambiguous."

        with driver.session(database=database) as session:
            node = get_artifact(session, full_id)
        if node is None:
            return f"Error: artifact '{task_id}' not found."

        current_state = node.get("state", "")
        desc = (node.get("description") or "")[:60]

        if current_state == "completed":
            kept = keep_closing_note(
                project_dir=p, driver=driver, database=database, artifact_id=full_id,
                stored=node.get(CLOSING_NOTE_PROPERTY), note=note, actor=MCP_ACTOR)
            return "\n  ".join([f"Already completed: {full_id[:8]}... — {desc}", *kept])

        warnings: list[str] = []
        transitions = _walk_task_to_completed(
            project_dir=p, driver=driver, database=database,
            domain_config=domain_config, artifact_id=full_id,
            current_state=current_state, on_warning=warnings.append, closing_note=note,
        )

        result = f"Closed: {full_id[:8]}... — {desc}\n  path: {' → '.join(t.split(' → ')[1] for t in transitions)}"
        if note.strip():    # a blank note is no note, and none is stored
            result += f"\n  note: {note}"
        for line in warnings:
            result += f"\n  {line}"
        return result
    except ValueError as exc:
        return f"Error: {exc}"
    finally:
        driver.close()


@_tool()
def seldon_task_list(
    project_dir: str = ".",
    state_filter: str = "open",
    brief: bool = True,
) -> str:
    """List ResearchTasks filtered by state.

    The default filter, 'open', excludes every terminal state (verified, rejected,
    superseded, withdrawn) and also 'completed'. The open set is derived from the
    domain config's state machine, so a terminal state added to research.yaml drops
    out of this view without a code change. Use 'all' to see everything.

    For in_progress tasks the claim marker (claimed_by / claimed_at) is shown when
    present — advisory only, staleness is never auto-released.

    Args:
        project_dir: Path to project root
        state_filter: 'open' (the default: live work only), 'completed', 'all',
                      or a specific state name
        brief: If True, one-line summaries. If False, full details including IDs.
    """
    from seldon.core.artifacts import open_states
    from seldon.core import precedence

    config, driver, database, domain_config, project_dir = _resolve_project(project_dir)

    open_set = open_states(domain_config, "ResearchTask")
    params: dict[str, Any] = {}
    if state_filter == "open":
        where = "WHERE t.state IN $states"
        params["states"] = open_set
    elif state_filter == "all":
        where = ""
    else:
        where = "WHERE t.state = $state"
        params["state"] = state_filter

    try:
        with driver.session(database=database) as session:
            records = session.run(
                f"MATCH (t:Artifact:ResearchTask) {where} "
                "RETURN t ORDER BY t.created_at",
                **params,
            ).data()
            # Same one-pass view the CLI listing and the briefing read, so a
            # Desktop thread picking work sees the same readiness (AD-029).
            view = precedence.precedence_view(session, open_set)
    finally:
        driver.close()
    from seldon.core import cross_project
    cross_project.overlay(view, Path(project_dir), config)

    if not records:
        return f"No ResearchTasks found (filter: {state_filter})"

    lines = [f"ResearchTasks ({state_filter}): {len(records)}"]
    for r in records:
        t = dict(r["t"])
        tid = t.get("artifact_id", "")
        state = t.get("state", "?")
        desc = (t.get("description") or "")[:80]
        claim = ""
        if state == "in_progress" and t.get("claimed_by"):
            claim = f" (claimed by {t['claimed_by']} at {t.get('claimed_at', '?')})"
        waits = view["waits_on"].get(tid, [])
        marker = "▸" if (state in open_set and not waits) else " "
        if brief:
            lines.append(f"  {marker} [{state}] {desc}{claim}")
        else:
            source = t.get("source_file", "")
            lines.append(f"  {marker} [{state}] {desc}{claim}")
            lines.append(f"    id: {tid[:8]}...")
            if source:
                lines.append(f"    source: {source}")
            if t.get("terminal_reason"):
                lines.append(f"    reason: {t['terminal_reason']}")
            if t.get("closing_note"):
                lines.append(f"    closed: {t['closing_note']}")
        if state == "blocked":
            lines.append(f"    blocked: {t.get('block_reason') or '(no reason recorded)'}")
        if waits:
            lines.append(
                f"    waits_on: {', '.join(precedence.short(w) for w in waits)}"
            )

    lines.append("▸ = ready: open, with no unsatisfied predecessor.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Precedence tools (AD-029)
#
# Argument-for-argument parity with `seldon task precede|unprecede|chain`.
# Every one of them delegates to `seldon.core.precedence`, so the CLI and the
# Desktop thread share one validator, one writer and one set of error strings —
# the same construction that keeps the AD-028 close walk identical across both
# surfaces.
# ---------------------------------------------------------------------------

def _mcp_add_chain(task_ids: list[str], reason: str, project_dir: str, verb: str, kind: str = "") -> str:
    """Shared body for seldon_task_precede and seldon_task_chain.

    Args:
        task_ids: Two or more task ids or prefixes, in execution order.
        reason: Optional free text stored on every edge written.
        project_dir: Path to project root.
        verb: Word used in the result line ('Precedes' or 'Chained').
        kind: AD-034-R48's `reads`, `writes` or `order`; empty stores no kind, which reads as `order`.

    Returns:
        A human-readable result, or an "Error: ..." line. The whole call is
        validated before its first write, so an error means nothing was written.
    """
    from seldon.core import precedence

    config, driver, database, domain_config, project_dir = _resolve_project(project_dir)
    p = Path(project_dir)

    try:
        result = precedence.add_chain(
            project_dir=p, driver=driver, database=database,
            domain_config=domain_config, task_ids=task_ids,
            reason=reason or None, actor=MCP_ACTOR, authority="accepted",
            kind=kind or None,
        )
    except ValueError as exc:
        return f"Error: {exc}"
    finally:
        driver.close()

    lines = [f"{verb}: {precedence.render_path(result.resolved)}"]
    lines.extend(
        f"  + {precedence.short(a)} → {precedence.short(b)}" for a, b in result.created
    )
    lines.extend(
        f"  = {precedence.short(a)} → {precedence.short(b)} (already recorded)"
        for a, b in result.skipped
    )
    if reason and result.created:
        lines.append(f"  reason: {reason}")
    if kind and result.created:
        lines.append(f"  kind: {kind}")
    return "\n".join(lines)


@_tool()
def seldon_task_number(prefix: str, project_dir: str = ".") -> str:
    """The next unused task number for a prefix (AD-038-R13): call it BEFORE writing a task file.

    Reads the graph and `cc_tasks/` in the primary checkout and every open worktree. Name the file
    `<date>_<number>_<slug>.md`; a re-filing of an open, withdrawn or superseded task keeps its number with an `R`
    suffix (`SEL-010R`, `SEL-010R2`) instead. `seldon_cc_register` refuses a number another file holds
    (`number_taken`), so two threads that asked at once learn it at registration.

    Args:
        prefix: The project's task prefix, e.g. `SEL`, `SQ`, `HB`.
        project_dir: Path to project root
    """
    from seldon.core import numbering

    config, driver, database, _domain_config, project_dir = _resolve_project(project_dir)
    try:
        return numbering.render(numbering.allocate(Path(project_dir), driver, database, prefix))
    except numbering.NumberingError as exc:
        return f"Error: {exc}"
    finally:
        driver.close()


@_tool()
def seldon_ooda_pending(project_dir: str = ".") -> str:
    """The Desktop OODA's worklist (AD-038-R17, criterion c18): every open successor an `ooda_blocked` record holds,
    with the question the OODA knowledge source could not answer, the design note that would answer it, the RESULT
    and the successor. The knowledge source reads every other RESULT (AD-038-R16). "ooda: nothing pending" when
    nothing is blocked. How to answer each row: docs/conventions/desktop_ooda.md section 3 (seldon repository), then
    `seldon_ooda_record`.

    Args:
        project_dir: Path to the project root.
    """
    from datetime import datetime, timezone

    from seldon.commands.dispatch import _tasks
    from seldon.core import dispatch as D
    from seldon.core.events import read_events

    config, driver, database, _dc, resolved = _resolve_project(project_dir)
    project_path = Path(resolved)
    try:
        cfg = D.load_dispatch_config(project_path, config)
        tasks = _tasks(driver, database)
    except D.DispatchConfigError as exc:
        return f"Error: {exc}"
    finally:
        driver.close()
    rows = D.ooda_pending(project_path, tasks, cfg, D.ooda_index(read_events(project_path)),
                          datetime.now(timezone.utc))
    return "\n".join(D.ooda_pending_lines(rows))


@_tool()
def seldon_ooda_record(task: str, note: str = "", project_dir: str = ".") -> str:
    """Record that the OODA on completed TASK is done (AD-038-R10): one `ooda_recorded` event, which releases every
    successor criterion c18 holds on it. Write any addendum for the successor, or block it, BEFORE this: the record
    releases it. The file form, `cc_tasks/<stem>_OODA.md`, carries a full reading; this is for "read, no change".

    Args:
        task: Artifact id, unique id prefix, or the task file's stem.
        note: One line: what the OODA found.
        project_dir: Path to the project root.
    """
    from seldon.core import dispatch as D
    from seldon.core.events import append_event, make_event

    config, driver, database, _dc, resolved = _resolve_project(project_dir)
    project_path = Path(resolved)
    try:
        stem = Path(task).stem if task.endswith(".md") else task
        with driver.session(database=database) as s:
            rows = [dict(r) for r in s.run(
                "MATCH (t:ResearchTask) WHERE t.artifact_id STARTS WITH $ref OR t.source_file = $rel "
                "RETURN DISTINCT t.artifact_id AS id, t.state AS state", ref=task, rel=f"cc_tasks/{stem}.md")]
    finally:
        driver.close()
    if len(rows) != 1:
        return f"Error: {task!r} matches {len(rows)} ResearchTasks" + (
            f": {', '.join(r['id'][:8] for r in rows)}" if rows else "")
    try:
        payload = D.ooda_record_event(rows[0]["id"], rows[0]["state"], MCP_ACTOR, note or None)
    except ValueError as exc:
        return f"Error: {exc}"
    append_event(project_path, make_event(event_type=D.EVENT_OODA_RECORDED, actor=MCP_ACTOR, authority="accepted",
                                          payload=payload))
    committed = D.commit_journal_append(project_path, config, by="the seldon_ooda_record MCP tool", actor=MCP_ACTOR)
    return (f"OODA recorded: {rows[0]['id'][:8]}" + (f"\n  committed {committed['commit']}" if committed.get("committed")
                                                     else f"\n  (event store not committed: {committed.get('reason')})"))


@_tool()
def seldon_dispatch_redrive(task: str, project_dir: str = ".") -> str:
    """Put a blocked task back on the dispatcher's queue: blocked -> accepted, claim cleared (AD-038-R2).

    The task keeps its file, id and history; a `dispatch_redrive` event names the stop it answers. Use it
    instead of writing a new task file for the same work. Refuses a task that is not blocked.

    A task whose merge was blocked goes on from its kept branch, and the reply says how: the next pass merges the branch
    on a new gate and no session starts, or a session goes on in the kept tree. File an addendum first only when the
    session has something to do; `seldon dispatch redrive --regate` or `--fresh` names the way by hand.

    Args:
        task: Artifact id, unique id prefix, or the task file's stem.
        project_dir: Path to the project root.
    """
    from seldon.core import dispatch as D
    from seldon.core import redrive as RD

    config, driver, database, domain_config, resolved = _resolve_project(project_dir)
    project_path = Path(resolved)
    try:
        stem = Path(task).stem if task.endswith(".md") else task
        with driver.session(database=database) as s:
            ids = [r["id"] for r in s.run(
                "MATCH (t:ResearchTask) WHERE t.artifact_id STARTS WITH $ref OR t.source_file = $rel "
                "RETURN DISTINCT t.artifact_id AS id", ref=task, rel=f"cc_tasks/{stem}.md")]
        if len(ids) != 1:
            return f"Error: {task!r} matches {len(ids)} ResearchTasks" + (
                f": {', '.join(i[:8] for i in ids)}" if ids else "")
        try:
            out = RD.redrive(project_path, driver, database, domain_config, ids[0], MCP_ACTOR)
        except RD.RedriveRefused as exc:
            return f"Error: redrive refused: {exc}"
    finally:
        driver.close()
    committed = D.commit_journal_append(project_path, config, by="the seldon_dispatch_redrive MCP tool",
                                        actor=MCP_ACTOR)
    line = RD.redriven_line(ids[0], out)
    return line + (f"\n  committed {committed['commit']}" if committed.get("committed")
                   else f"\n  (event store not committed: {committed.get('reason')})")


@_tool()
@_commits_its_append
def seldon_task_precede(
    before_id: str,
    after_id: str,
    project_dir: str = ".",
    reason: str = "",
    kind: str = "",
) -> str:
    """Record that one ResearchTask must finish before another starts.

    Finish-to-start ordering (AD-029). Advisory: nothing is blocked, but the
    successor is reported as waiting until the predecessor is completed,
    verified, superseded or withdrawn. The `precedes` subgraph must stay
    acyclic — an edge that would close a cycle is refused and the error names
    the cycle. Re-recording an existing edge is a no-op.

    Args:
        before_id: Predecessor ResearchTask id (full UUID or prefix)
        after_id: Successor ResearchTask id (full UUID or prefix)
        project_dir: Path to project root
        reason: Optional free text stored on the edge
        kind: AD-034-R48: `reads` or `order` (finish-to-start), or `writes` (never run at once, either first);
            empty stores no kind, which reads as `order`
    """
    return _mcp_add_chain([before_id, after_id], reason, project_dir, "Precedes", kind)


@_tool()
@_commits_its_append
def seldon_task_chain(
    task_ids: list[str],
    project_dir: str = ".",
    reason: str = "",
) -> str:
    """Order a whole sequence of ResearchTasks in one call.

    `[A, B, C]` writes A → B and B → C. All-or-nothing: if any link would be a
    self-loop or close a cycle, nothing at all is written. Existing links are
    left alone, so re-running a chain is safe.

    Args:
        task_ids: Two or more ResearchTask ids or prefixes, in execution order
        project_dir: Path to project root
        reason: Optional free text stored on every edge written
    """
    if len(task_ids) < 2:
        return "Error: a chain needs at least two tasks."
    return _mcp_add_chain(list(task_ids), reason, project_dir, "Chained")


@_tool()
@_commits_its_append
def seldon_task_wait_on(
    task_id: str,
    target: str,
    project_dir: str = ".",
) -> str:
    """Record that a ResearchTask waits on a task in ANOTHER project's graph (AD-038-R8).

    `target` is `<project>:<task-prefix>`, e.g. `squiddy:3f2a1b9c`. The project
    name resolves through this project's seldon.yaml `tasks.projects`, then
    `decisions.repositories`, then `../<project>`. One event is written, in THIS
    project's ledger; the other graph is read, never written. An unknown target
    is refused and nothing is written. The dispatcher holds the task until the
    target is completed or verified (c17), and lifts a declared block on it then.

    Args:
        task_id: The waiting ResearchTask (full UUID or prefix), in this project
        target: `<project>:<task-prefix>` of the task it waits on
        project_dir: Path to project root
    """
    from seldon.core import cross_project, precedence

    config, driver, database, domain_config, project_dir = _resolve_project(project_dir)
    try:
        full_id = _resolve_artifact_id(driver, database, task_id)
        if full_id is None:
            return f"Error: artifact '{task_id}' not found or ambiguous."
        qualified, written = cross_project.add_wait(Path(project_dir), driver, database, full_id, target,
                                                    config, actor=MCP_ACTOR)
    except ValueError as exc:
        return f"Error: {exc}\nNothing was written."
    finally:
        driver.close()
    arrow = f"{precedence.short(full_id)} ⇢ {precedence.short(qualified)}"
    return f"Waits on: {arrow}" if written else f"= {arrow} (already recorded)"


@_tool()
@_commits_its_append
def seldon_task_unwait(
    task_id: str,
    target: str,
    project_dir: str = ".",
) -> str:
    """Remove a ResearchTask's wait on a task in another project (`<project>:<task-prefix>`).

    Args:
        task_id: The waiting ResearchTask (full UUID or prefix)
        target: `<project>:<task-prefix>` of the stored wait; it need not resolve any more
        project_dir: Path to project root
    """
    from seldon.core import cross_project, precedence

    config, driver, database, domain_config, project_dir = _resolve_project(project_dir)
    try:
        full_id = _resolve_artifact_id(driver, database, task_id)
        if full_id is None:
            return f"Error: artifact '{task_id}' not found or ambiguous."
        removed = cross_project.remove_wait(Path(project_dir), driver, database, full_id, target,
                                            actor=MCP_ACTOR)
    except ValueError as exc:
        return f"Error: {exc}"
    finally:
        driver.close()
    return f"Removed: {precedence.short(full_id)} ⇢ {precedence.short(removed)}"


@_tool()
@_commits_its_append
def seldon_task_unprecede(
    before_id: str,
    after_id: str,
    project_dir: str = ".",
) -> str:
    """Remove a `precedes` edge between two ResearchTasks.

    Args:
        before_id: Predecessor ResearchTask id (full UUID or prefix)
        after_id: Successor ResearchTask id (full UUID or prefix)
        project_dir: Path to project root
    """
    from seldon.core import precedence

    config, driver, database, domain_config, project_dir = _resolve_project(project_dir)
    p = Path(project_dir)

    try:
        before, after = precedence.remove_precedence(
            project_dir=p, driver=driver, database=database,
            before_id=before_id, after_id=after_id,
            actor=MCP_ACTOR, authority="accepted",
        )
    except ValueError as exc:
        return f"Error: {exc}"
    finally:
        driver.close()

    return f"Removed: {precedence.short(before)} → {precedence.short(after)}"


# ---------------------------------------------------------------------------
# Issue tools
# ---------------------------------------------------------------------------

@_tool()
@_commits_its_append
def seldon_issue_create(
    name: str,
    description: str,
    issue_type: str = "factual_error",
    detection_method: str = "incidental",
    target: str = "content",
    importance: str = "medium",
    urgency: str = "medium",
    project_dir: str = ".",
    found_in: str = "",
    severity: str = "",
    disposition: str = "",
    disposition_evidence: str = "",
    remediated_by: list[str] | None = None,
    verified_by: list[str] | None = None,
    changes: list[str] | None = None,
) -> str:
    """Create an Issue artifact: a research production quality problem, or a review finding.

    Issues track problems found in research outputs (factual errors, citation gaps, unsupported claims,
    terminology inconsistencies, stale content) and, since SEL-021 (factory F-010), findings of a code or
    design review: `issue_type="review_finding"`, `detection_method="review"`, with `found_in`. A finding is
    filed in the repository where it is fixed, traced to its fix task, its test and any decision it changes.
    Other software bugs and feature requests are CC tasks, not Issues.

    Args:
        name: Short identifier for the issue
        description: The problem statement — what's wrong
        issue_type: Category of problem. Values: factual_error, citation_gap,
            unsupported_claim, terminology_inconsistency, internal_contradiction,
            missing_content, stale_content, structural_flow, style_formatting, review_finding
        detection_method: How found. Values: automated_check, audit, incidental, build_failure, review
        target: What needs to change. Values: content, citation, terminology, data, structure, code
        importance: Eisenhower importance (high, medium, low)
        urgency: Eisenhower urgency (high, medium, low)
        project_dir: Path to project root
        found_in: Where a review finding was raised, `<repo>:<path>#<finding id>`
            (e.g. `factory:reviews/squiddy_code_review_max_findings.md#3`). Required for review_finding.
        severity: The finding's severity as the review states it (free text)
        disposition: fixed, rejected, duplicate or wont_fix; anything but fixed needs disposition_evidence
        disposition_evidence: Why it was not fixed, and where that is recorded
        remediated_by: ResearchTasks that fix it (id, prefix or task name)
        verified_by: Tests that show the fix holds, each `<path>::<node id>` relative to the project root
        changes: Decisions its outcome altered (register id `<repo>:<id>`, or an ArchitecturalDecision name)
    """
    from seldon.core import review_findings as RF
    from seldon.core.artifacts import commit_writes, plan_artifact
    from seldon.core.issue_utils import validate_issue_enum, eisenhower_quadrant

    asked = project_dir
    config, driver, database, domain_config, project_dir = _resolve_project(project_dir)
    p = Path(project_dir)

    try:
        validate_issue_enum("issue_type", issue_type)
        validate_issue_enum("detection_method", detection_method)
        validate_issue_enum("target", target)
        validate_issue_enum("importance", importance)
        validate_issue_enum("urgency", urgency)
        review = RF.review_properties(issue_type=issue_type, found_in=found_in, severity=severity,
                                      disposition=disposition, disposition_evidence=disposition_evidence)
    except ValueError as exc:
        driver.close()
        return f"Error: {exc}"

    try:
        # The Issue and its trace links go down in one ledger append, every link resolved first (SEL-007).
        artifact_id, creation = plan_artifact(
            project_dir=p, domain_config=domain_config, artifact_type="Issue",
            properties={
                "name": name,
                "description": description,
                "issue_type": issue_type,
                "detection_method": detection_method,
                "target": target,
                "importance": importance,
                "urgency": urgency,
                **review,
            },
            actor="desktop", authority="accepted",
        )
        try:
            trace_writes, trace_labels = RF.plan_trace_writes(
                project_dir=p, driver=driver, database=database, domain_config=domain_config,
                issue_id=artifact_id, remediated_by=list(remediated_by or []),
                verified_by=list(verified_by or []), changes=list(changes or []), actor="desktop")
        except ValueError as exc:
            return f"Error: {exc} Nothing was written."
        commit_writes(p, driver, database, [creation, *trace_writes])
        quadrant = eisenhower_quadrant(importance, urgency)
        return (
            f"Created Issue: {artifact_id[:8]}...\n"
            + _written_to(asked, project_dir) +
            f"  name: {name}\n"
            f"  type: {issue_type} / detected: {detection_method} / target: {target}\n"
            f"  priority: {importance}/{urgency} ({quadrant})\n"
            + "".join(f"  {k}: {v}\n" for k, v in review.items())
            + (f"  links: {', '.join(trace_labels)}\n" if trace_labels else "")
            + "  state: open"
        )
    finally:
        driver.close()


def _req_write(project_dir: str, requirement_id: str, create: bool, fields: dict, state: str,
               evidence: str) -> str:
    """Shared body of `seldon_req_add` and `seldon_req_update`: `seldon req add|update` exactly, one core call
    (`requirements.write_one`), so the fields and refusals are the CLI's (SEL-052, factory's filing item 2)."""
    from seldon.core import requirements as RQ

    asked = project_dir
    config, driver, database, domain_config, project_dir = _resolve_project(project_dir)
    given = {k: (v if v.strip() else None) for k, v in fields.items()}
    ids = [e.strip() for e in (evidence or "").replace(",", "\n").split("\n") if e.strip()]
    try:
        plan = RQ.write_one(Path(project_dir), driver, database, domain_config, config, requirement_id,
                            create=create, fields=given, state=state.strip() or None, evidence=ids)
    except (RQ.RequirementsError, ValueError) as exc:
        return f"Error: {exc} Nothing was written."
    finally:
        driver.close()
    verb = "Created" if plan.created else ("Updated" if plan.updated else "Unchanged")
    return (f"{verb} requirement {requirement_id}\n" + _written_to(asked, project_dir)
            + f"  {len(plan.writes)} event(s); {plan.links_added} link(s) added; state "
            + ", ".join(f"{s}" for s in sorted(plan.states)))


@_tool()
@_commits_its_append
def seldon_req_add(requirement_id: str, statement: str, project_dir: str = ".", set_by: str = "",
                   section: str = "", document: str = "", method: str = "", note: str = "", state: str = "",
                   evidence: str = "", disposition: str = "", disposition_reason: str = "",
                   disposition_ends_when: str = "", disposition_task: str = "") -> str:
    """Create one requirement (SRS_Requirement), as `seldon req add` does (SEL-052).

    So a need stated in a Desktop thread enters the graph in that turn (factory F-020, F-034).

    Args:
        requirement_id: Its identifier, unique in the project (e.g. SN-57).
        statement: The requirement, one testable sentence (required).
        project_dir: Project root.
        set_by: Its source, verbatim (e.g. `operator 2026-11-26 08:54`).
        section: The heading it sits under in its document.
        document: The projection file it belongs to.
        method: test, inspection, analysis or demonstration (default test).
        note: Free text; the Status cell is the state's label, then this.
        state: A state to walk it to on the SRS_Requirement machine.
        evidence: Result or Issue ids recording a non-test method's evidence, comma- or line-separated.
        disposition: built, planned, deferred, declined or undecided.
        disposition_reason: Why deferred or declined (required for both).
        disposition_ends_when: The condition that ends a deferral (required for deferred).
        disposition_task: The task carrying a planned requirement (required for planned).
    """
    return _req_write(project_dir, requirement_id, True, {
        "description": statement, "set_by": set_by, "section": section, "document": document,
        "verification_method": method, "note": note, "disposition": disposition,
        "disposition_reason": disposition_reason, "disposition_ends_when": disposition_ends_when,
        "disposition_task": disposition_task}, state, evidence)


@_tool()
@_commits_its_append
def seldon_req_update(requirement_id: str, project_dir: str = ".", statement: str = "", set_by: str = "",
                      section: str = "", document: str = "", method: str = "", note: str = "", state: str = "",
                      evidence: str = "", disposition: str = "", disposition_reason: str = "",
                      disposition_ends_when: str = "", disposition_task: str = "") -> str:
    """Change one requirement's authored fields, state or evidence, as `seldon req update` does (SEL-052).
    An argument left empty keeps the requirement's value.

    Args: as `seldon_req_add`, every field optional.
    """
    return _req_write(project_dir, requirement_id, False, {
        "description": statement, "set_by": set_by, "section": section, "document": document,
        "verification_method": method, "note": note, "disposition": disposition,
        "disposition_reason": disposition_reason, "disposition_ends_when": disposition_ends_when,
        "disposition_task": disposition_task}, state, evidence)


@_tool()
def seldon_issue_orphans(project_dir: str = ".") -> str:
    """List review findings that are traced to neither a finished fix with a test nor an evidenced disposition.

    A `review_finding` Issue passes when it is REMEDIATED_BY a completed (or verified) ResearchTask AND has a
    VERIFIED_BY test, or when its disposition is not `fixed` and its disposition_evidence is not empty
    (SEL-021, factory F-010). The last line is `orphans: <n>`; the CLI `seldon issue orphans` exits 1 when n > 0.

    Args:
        project_dir: Path to project root
    """
    from seldon.core import review_findings as RF

    config, driver, database, domain_config, project_dir = _resolve_project(project_dir)
    try:
        return RF.format_orphans(RF.orphans(driver, database))
    finally:
        driver.close()


@_tool()
@_commits_its_append
def seldon_issue_update(
    issue_id: str,
    project_dir: str = ".",
    state: str = "",
    importance: str = "",
    urgency: str = "",
    found_in: str = "",
    severity: str = "",
    disposition: str = "",
    disposition_evidence: str = "",
    remediated_by: list[str] | None = None,
    verified_by: list[str] | None = None,
    changes: list[str] | None = None,
) -> str:
    """Update an Issue's state or priority dimensions, or a review finding's disposition and trace (SEL-021).

    Args:
        issue_id: Artifact ID (full UUID or prefix)
        project_dir: Path to project root
        state: New state if changing (open, in_progress, resolved, wont_fix, blocked, verified)
        importance: New importance if changing (high, medium, low)
        urgency: New urgency if changing (high, medium, low)
        found_in: Where a review finding was raised, `<repo>:<path>#<finding id>`
        severity: The finding's severity as the review states it
        disposition: fixed, rejected, duplicate or wont_fix; anything but fixed needs disposition_evidence
            (given now or already on the Issue)
        disposition_evidence: Why it was not fixed, and where that is recorded
        remediated_by: ResearchTasks that fix it (id, prefix or task name), linked REMEDIATED_BY
        verified_by: Tests that show the fix holds, `<path>::<node id>`, linked VERIFIED_BY
        changes: Decisions its outcome altered (register id `<repo>:<id>`, or an AD name), linked CHANGES
    """
    from seldon.core import review_findings as RF
    from seldon.core.artifacts import commit_writes, plan_state_change, plan_update_artifact
    from seldon.core.graph import get_artifact
    from seldon.core.issue_utils import validate_issue_enum
    from seldon.core.state import InvalidStateTransition

    config, driver, database, domain_config, project_dir = _resolve_project(project_dir)
    p = Path(project_dir)

    try:
        full_id = _resolve_artifact_id(driver, database, issue_id)
        if full_id is None:
            return f"Error: issue '{issue_id}' not found or ambiguous."

        with driver.session(database=database) as session:
            node = get_artifact(session, full_id)
        if node is None:
            return f"Error: issue '{issue_id}' not found."

        # Planned (and so validated) before the first write, appended in one
        # ledger write: a refused enum no longer strands the state change (SEL-007).
        result_parts = []
        writes = []
        try:
            if state:
                current_state = node.get("state", "")
                writes.append(plan_state_change(
                    domain_config=domain_config,
                    artifact_id=full_id, artifact_type="Issue",
                    current_state=current_state, new_state=state,
                    actor="desktop", authority="accepted",
                ))
                result_parts.append(f"state: {current_state} → {state}")

            props_to_update: dict[str, Any] = {}
            if importance:
                validate_issue_enum("importance", importance)
                props_to_update["importance"] = importance
            if urgency:
                validate_issue_enum("urgency", urgency)
                props_to_update["urgency"] = urgency
            if any((found_in, severity, disposition, disposition_evidence)):
                props_to_update.update(RF.review_properties(
                    issue_type=node.get("issue_type"), found_in=found_in, severity=severity,
                    disposition=disposition, disposition_evidence=disposition_evidence, existing=node))
            trace_writes, trace_labels = RF.plan_trace_writes(
                project_dir=p, driver=driver, database=database, domain_config=domain_config,
                issue_id=full_id, remediated_by=list(remediated_by or []),
                verified_by=list(verified_by or []), changes=list(changes or []), actor="desktop")

            if props_to_update:
                writes.append(plan_update_artifact(
                    project_dir=p, driver=driver, database=database,
                    artifact_id=full_id, properties=props_to_update,
                    actor="desktop", authority="accepted",
                ))
                result_parts.extend(f"{k}: {v}" for k, v in props_to_update.items())
            writes.extend(trace_writes)
            if trace_labels:
                result_parts.append(f"links: {', '.join(trace_labels)}")
        except (ValueError, InvalidStateTransition) as exc:
            return f"Error: {exc} Nothing was written."

        if not result_parts:
            return ("No changes specified (provide state, importance, urgency, or a review-finding field: "
                    "found_in, severity, disposition, disposition_evidence, remediated_by, verified_by, changes).")

        commit_writes(p, driver, database, writes)

        return f"Updated {full_id[:8]}...:\n" + "\n".join(f"  {p}" for p in result_parts)
    finally:
        driver.close()


# ---------------------------------------------------------------------------
# CC task tools
# ---------------------------------------------------------------------------

def _mcp_git_tracking_error(
    project_dir: Path, task_path: Path, rel_path: str,
    tool: str, allow_untracked: bool,
) -> str | None:
    """Return an error string when an untracked task file must be refused.

    MCP mirror of ``seldon.commands.cc._enforce_git_tracking``. That function is
    CLI-shaped — it echoes and raises SystemExit — so a tool that must return a
    string cannot call it. The *decision* is not duplicated here: the status
    predicate and the reason/remedy tables are imported from cc.py, so the rules
    live in one place and the two front ends can only diverge in wording.

    Args:
        project_dir: Project root.
        task_path: Absolute path to the task file.
        rel_path: Path as it will be stored in ``source_file``.
        tool: MCP tool name, used in the override hint.
        allow_untracked: Operator override.

    Returns:
        None when registration may proceed (tracked, or overridden); otherwise
        the error string the tool should return to its caller.

    Raises:
        Nothing.
    """
    from seldon.commands.cc import (
        GIT_TRACKED, _UNTRACKED_REASONS, _UNTRACKED_REMEDIES, _git_tracking_status,
    )

    status = _git_tracking_status(project_dir, task_path)
    if status == GIT_TRACKED or allow_untracked:
        return None

    return (
        f"Error: refusing to register an untracked task file ({status}).\n"
        f"  File: {rel_path}\n"
        f"  Why: {_UNTRACKED_REASONS[status]}.\n"
        f"  A ResearchTask whose source_file cannot be recovered records that a\n"
        f"  task existed but not what it was.\n"
        f"  Fix: {_UNTRACKED_REMEDIES[status]}\n"
        f"  Or override: call {tool} again with allow_untracked=True"
    )


@_tool()
def seldon_cc_complete(
    filepath: str,
    project_dir: str = ".",
    note: str = "",
    allow_untracked: bool = False,
) -> str:
    """Mark a CC task file as completed in the graph.

    Creates a ResearchTask in 'completed' state linked to the CC task file.
    Running twice on the same file warns instead of creating a duplicate.

    Args:
        filepath: Path to the CC task file (relative to project root)
        project_dir: Path to project root
        note: Optional description override (default: auto-extracted from file)
        allow_untracked: Register even though git does not track the file. The
            file must still be committed with its RESULT, or the graph keeps a
            task whose source can never be recovered.
    """
    from seldon.commands.cc import (
        _find_existing, _name_from_filepath, _extract_description,
    )
    from seldon.core.artifacts import plan_artifact, plan_update_artifact
    from datetime import datetime, timezone

    config, driver, database, domain_config, project_dir = _resolve_project(project_dir)
    p = Path(project_dir)

    task_path = Path(filepath)
    if not task_path.is_absolute():
        task_path = p / task_path

    if not task_path.exists():
        driver.close()
        return f"Error: file not found: {filepath}"

    try:
        rel_path = str(task_path.relative_to(p))
    except ValueError:
        rel_path = str(task_path)

    refusal = _mcp_git_tracking_error(
        p, task_path, rel_path, "seldon_cc_complete", allow_untracked
    )
    if refusal is not None:
        driver.close()
        return refusal

    existing_id = _find_existing(driver, database, rel_path)
    # SEL-013R (AD-036-R16): the CLI's gate, by the same function. A task that answers another repository's filing
    # is not complete until its return is registered and committed there.
    from seldon.core.returns import completion_refusal
    if existing_id:
        # State-aware duplicate guard
        from seldon.core.graph import get_artifact
        with driver.session(database=database) as sess:
            node = get_artifact(sess, existing_id)
        current_state = node.get("state") if node else None

        if current_state == "completed":
            driver.close()
            return f"Warning: CC task already completed (id: {existing_id[:8]}...). No action taken."

    return_refusal = completion_refusal(p, config, task_path, existing_id)
    if return_refusal:
        driver.close()
        return f"Error: {return_refusal}\n  File: {rel_path}"

    if existing_id:
        # REVIEW-001 F-02 (AD-034-R41): the CLI's gate, by the same function. A task the dispatcher blocked completes
        # here only on a passing full gate of the branch's tip; the operator's `--ungated` override is the CLI's alone.
        from seldon.commands.cc import r41_completion
        _gate_props, gate_refusal = r41_completion(p, config, existing_id, current_state, None)
        if gate_refusal:
            driver.close()
            return f"Error: {gate_refusal}\n  File: {rel_path}"
        # Pre-registered task — walk it to completed
        name = _name_from_filepath(rel_path)
        completed_at = datetime.now(timezone.utc).isoformat()
        try:
            # completed_at and the walk go down in one ledger append, and the walk
            # is planned before it: a task in a state with no path to completed is
            # refused with nothing written (SEL-007).
            stamp = plan_update_artifact(
                project_dir=p, driver=driver, database=database,
                artifact_id=existing_id,
                properties={"completed_at": completed_at},
                actor="desktop", authority="accepted",
            )
            try:
                transitions = _walk_task_to_completed(
                    project_dir=p, driver=driver, database=database,
                    domain_config=domain_config, artifact_id=existing_id,
                    current_state=current_state, before=[stamp],
                )
            except ValueError as exc:
                return f"Error: {exc} Nothing was written."
            path_str = " → ".join(t.split(" → ")[1] for t in transitions) if transitions else "completed"
            return (
                f"Completed pre-registered task: {name}\n"
                f"  source_file: {rel_path}\n"
                f"  id: {existing_id[:8]}...\n"
                f"  path: {path_str}\n"
                f"  state: completed"
            )
        finally:
            driver.close()

    name = _name_from_filepath(rel_path)
    description = note if note else _extract_description(task_path)
    completed_at = datetime.now(timezone.utc).isoformat()

    try:
        # The creation and the walk go down in one ledger append (SEL-007).
        artifact_id, creation = plan_artifact(
            project_dir=p,
            domain_config=domain_config, artifact_type="ResearchTask",
            properties={
                "description": description,
                "name": name,
                "source_file": rel_path,
                "completed_at": completed_at,
            },
            actor="desktop", authority="accepted",
        )
        _walk_task_to_completed(
            project_dir=p, driver=driver, database=database,
            domain_config=domain_config, artifact_id=artifact_id,
            current_state="proposed", before=[creation],
        )
        return (
            f"Recorded: {name}\n"
            f"  source_file: {rel_path}\n"
            f"  id: {artifact_id[:8]}...\n"
            f"  state: completed"
        )
    finally:
        driver.close()


@_tool()
def seldon_commit_governed(
    paths: list[str],
    project_dir: str = ".",
) -> str:
    """Commit files this Desktop session wrote, so the tree stays clean (DESK-001).

    Call it after writing a design note, addendum, task file, handoff or issue through the
    Filesystem tools: an uncommitted file makes the standing dispatcher refuse EVERY task (c7)
    until someone commits it. Commits exactly these paths through the hooks, as
    `desktop: <kind>: <basename>`; never `git add -A`, never another session's files. A design note
    with no passing prior-art verdict commits as a `draft:`, and tasks governed by it are held at
    registration and dispatch until `seldon prior-art verify <note>` passes.

    A note that labels a new ruling commits with the record `seldon_decision_accept` wrote for it:
    name the note, the `docs/decisions/register/*.yaml` file(s) and `docs/decisions/REGISTER.md`
    in ONE call (DESK-002). A register path alone, or beside a note that does not label it, refuses.

    A verified note commits with the verdict ledger `seldon_prior_art_verify` appended to (the path the commit gate's
    refusal names, e.g. `state/prior_art_verdicts.jsonl`): name the note (or addendum) and the ledger in ONE call
    (SEL-029, AD-036-R20). The ledger alone, or beside files it holds no verdict for, refuses. A cc_tasks/ addendum
    carrying `**Spend:**`, `**Network:**`, `**Framework layer served:**` or `**Exclusive:**` refuses
    `addendum_carries_header`: those headers are read from the task file only, so re-file the task (AD-038-R24).

    Refuses (nothing staged) a path outside docs/design/, cc_tasks/, handoffs/, issues/, ontology/
    (save a register path as above), or, in a project whose seldon.yaml declares `desktop_commit.paths`,
    outside that list (SEL-020); a missing, gitignored or unchanged file; a handoff (with a declared list,
    any path) the secret scan flags; and anything the commit hooks refuse, with the hook's text verbatim.

    Args:
        paths: Project-relative (or absolute) paths of the files to commit.
        project_dir: Path to project root.

    Returns:
        "committed <sha> <message>" plus a line per draft note and per task file registered (or refused
        registration: the file stays committed), or "REFUSED <reason>: <detail>".
    """
    from seldon.core import desktop_commit as DC

    try:
        # SEL-023 Part C (AD-038-R20): a cc_tasks/ task file not yet registered is registered in this same call.
        outcome = DC.commit_governed(Path(_project_path(project_dir)), list(paths or []), register_tasks=True,
                                     actor=MCP_ACTOR)
    except Exception as exc:                                        # noqa: BLE001
        return f"Error: {type(exc).__name__}: {exc}"
    return DC.render(outcome)


@_tool()
def seldon_cc_register(
    filepath: str,
    project_dir: str = ".",
    allow_untracked: bool = False,
) -> str:
    """Register a CC task file as a proposed ResearchTask in the graph.

    Use at task creation time to track the task before execution.
    Running twice on the same file warns instead of creating a duplicate.

    Args:
        filepath: Path to the CC task file (relative to project root)
        project_dir: Path to project root
        allow_untracked: Register even though git does not track the file. The
            file must still be committed with its RESULT, or the graph keeps a
            task whose source can never be recovered.
    """
    # Registration goes through `register_task_file`, the ONE code path `seldon cc register`
    # and the dispatcher's cadence already use. This tool used to carry its own copy, and the
    # copy wrote no `file_hash`, so every Desktop-authored task reached `cc complete` with its
    # immutability check skipped (ai-readiness-kg/cc_tasks/2026-09-17_dispatcher_notifies.md
    # decision 3). `allow_untracked` concerns git recoverability only; the bytes on disk are
    # hashed either way.
    from seldon.commands.cc import _find_existing, register_task_file, render_rulings

    config, driver, database, domain_config, project_dir = _resolve_project(project_dir)
    p = Path(project_dir)

    task_path = Path(filepath)
    if not task_path.is_absolute():
        task_path = p / task_path

    if not task_path.exists():
        driver.close()
        return f"Error: file not found: {filepath}"

    try:
        rel_path = str(task_path.relative_to(p))
    except ValueError:
        rel_path = str(task_path)

    # This tool's own git guard, which returns text rather than raising; having passed it (or
    # been overridden), the library's guard is told the question is settled.
    refusal = _mcp_git_tracking_error(
        p, task_path, rel_path, "seldon_cc_register", allow_untracked
    )
    if refusal is not None:
        driver.close()
        return refusal

    try:
        # Checked before the design-reference gate, as this tool always has: an already
        # registered file is reported as such, whatever its header says.
        existing_id = _find_existing(driver, database, rel_path)
        if existing_id:
            return (f"Warning: CC task already registered (id: {existing_id[:8]}...). "
                    "No duplicate created.")
        def _register(path: Path) -> dict:
            return register_task_file(
                project_dir=p, config=config, driver=driver, database=database,
                domain_config=domain_config, session_id=None, task_path=path,
                actor=MCP_ACTOR, allow_untracked=True,
            )

        try:
            outcome = _register(task_path)
        except ValueError as first:
            # AD-038-R18 (SEL-014R): a mechanical refusal is retried once under its rule, as `cc register` does.
            from seldon.commands.cc import retry_mechanical_refusal
            outcome = retry_mechanical_refusal(
                project_dir=p, config=config, driver=driver, database=database, session_id=None,
                task_path=task_path, refusal=str(first), register=_register, actor=MCP_ACTOR)
            if outcome is None:
                raise
    except ValueError as exc:
        # AD-030-R9, the task half: a task that cites no decision is refused before it is
        # registered. An `**After:**` refusal comes back the same way with its own fix line.
        from seldon.commands.cc import AFTER_UNRESOLVED
        from seldon.core import governing_commit as gc
        if str(exc).startswith((gc.UNVERIFIED, gc.UNRECORDED, gc.UNCOMMITTED)):
            return f"Error: {exc}\n  Fix: {gc.remedy(str(exc))}"
        # DESK-001: a refused registration commits nothing, so the file this session wrote stays
        # untracked and stalls the whole queue on c7. Every refusal says so.
        if str(exc).startswith(AFTER_UNRESOLVED):
            return (f"Error: {exc}\n"
                    f"  Fix: name a registered task, or drop the **After:** header.\n"
                    f"  {gc.DIRTY_LINE}")
        from seldon.core.dispatch import ADDENDUM_CARRIES_HEADER
        if str(exc).startswith(ADDENDUM_CARRIES_HEADER):
            # AD-038-R24: the refusal is the rule and the remedy in one line.
            return f"Error: {exc}\n  {gc.DIRTY_LINE}"
        from seldon.core.filing import FILING_DESIGNS_FIX
        if str(exc).startswith(FILING_DESIGNS_FIX):
            return (f"Error: {exc}\n"
                    f"  Fix: report the observation and drop the fix; the producer designs it (AD-036-R17).\n"
                    f"  {gc.DIRTY_LINE}")
        return (
            f"Error: {exc}\n"
            f"  Fix: cite the AD or DN this task implements in the task file's header.\n"
            f"  {gc.DIRTY_LINE}"
        )
    finally:
        driver.close()

    lines = [
        f"Registered: {outcome['name']}",
        f"  source_file: {outcome['rel_path']}",
        f"  id: {outcome['artifact_id'][:8]}...",
        "  state: proposed",
    ]
    if outcome["source_commit"]:
        lines.append(f"  source_commit: {outcome['source_commit']}")
    # DESK-002 Part B: registration commits its own event lines; a skip says why, never silently.
    rc = outcome.get("record_commit") or {}
    if rc.get("committed"):
        lines.append(f"  event lines committed: {rc.get('commit')}")
    elif rc.get("reason") == "store_not_in_tree":
        from seldon.commands.cc import SEALED_STORE_LINE   # SEL-198: not a c7 risk; the store is sealed (AD-040-R1)
        lines.append(f"  {SEALED_STORE_LINE}")
    elif rc.get("reason") not in (None, "untracked", "nothing_to_commit", "clean"):
        lines.append(f"  event lines NOT committed ({rc['reason']}"
                     f"{': ' + ', '.join(rc['foreign_events']) if rc.get('foreign_events') else ''}); "
                     f"the dispatcher refuses every task on c7 until they are")
    if outcome.get("after"):
        lines.append(f"  after: {', '.join(p[:8] for p in outcome['after'])} "
                     f"({outcome['after_edges']} precedes edge(s) written)")
    if outcome["warning"]:
        lines.append(outcome["warning"])
    from seldon.commands.cc import retry_line
    if retry_line(outcome):
        lines.append(retry_line(outcome))
    if outcome.get("sequencing_warning"):
        lines.append(outcome["sequencing_warning"])
    from seldon.core import governing_commit as gc
    # SEL-084: a verdict registration produced for a governing note that had none.
    for v in outcome.get("verified_at_registration") or []:
        lines.append(gc.verified_line(v["note"], v["verdict"], v["sha256"]))
    for h in outcome.get("holds") or []:
        lines.append(gc.hold_line(h["note"], h["why"]))
    lines.extend(["", render_rulings(outcome["rulings"], outcome["edges_written"])])
    if outcome.get("recall"):
        lines.extend(["", outcome["recall"]])
    if outcome.get("graphs_look"):
        lines.append(outcome["graphs_look"])              # SEL-130 (AD-036-R47): the look at filing
    if outcome.get("reference_class"):
        lines.extend(["", outcome["reference_class"]])     # SEL-066 (factory 9ba1d312)
    return "\n".join(lines)


@_tool()
def seldon_cc_file(
    content: str,
    project_dir: str = ".",
    filename: str = "",
) -> str:
    """Write a task file into a repository's cc_tasks/, commit it and register it, in ONE call (AD-038-R20).

    Use this instead of a Filesystem write followed by `seldon_cc_register`: between those two calls the file is
    untracked, and the standing dispatcher refuses every task in that repository on c7 for as long as it stays so
    (squiddy, 2026-10-30 twice and 2026-11-03). Here the write, the commit (through the hooks) and the registration
    hold the project's filing lock, which the dispatcher's pass takes before it reads the tree. A refused
    registration deletes the file again, so a refusal leaves the tree as it was.

    A consumer's report into a producer carries `**Kind:** filing` and `**Filed by:** <your repo>`: it registers
    without candidacy headers and is never a candidate (AD-036-R17). It reports what you experienced; a filing whose
    headings carry the producer's fix is refused (`filing_designs_fix`), and so is one with no `**Filed by:**` line
    (`filing_unaddressed`, AD-036-R66): the answer goes to the repository it names.

    An ADDENDUM files here too: name it `<task stem>_ADDENDUM_<NN>_<slug>.md`. It is written and committed in the same
    call and registers nothing; its task must be registered, and it may not carry Spend, Network, Framework layer or
    Exclusive (AD-038-R24, R26). A session reads its addenda once, before it starts, so the reply says when no session
    is due to read this one (the task is running or finished) and what would carry it (AD-038-R59).

    Args:
        content: The task file's full text, starting with its `# <title>` line.
        project_dir: The repository to file into (another repository's root for a filing).
        filename: `YYYY-MM-DD_<slug>.md`; default: today's date and a slug of the title line.
    """
    from seldon.commands.cc import retry_line
    from seldon.core import filing as F
    try:
        out = F.file_task(Path(_project_path(project_dir)), content, name=filename or None, actor=MCP_ACTOR)
    except F.FilingError as exc:
        return f"Error: {exc}"
    if out.get("addendum"):
        # SEL-040 Part C (AD-038-R26): `<stem>_ADDENDUM_NN_<slug>.md` is written and committed; nothing is registered.
        # SEL-287: a launch still to come is the only case where "read beside it at launch" is a promise that holds.
        late = out["delivery"]["notice"]
        return "\n".join([f"Filed addendum: {out['rel_path']}",
                          f"  to task: {out['base_task'][:8]}... ({out['base_file']})",
                          f"  source_commit: {out['source_commit']}",
                          *(["  registers nothing", f"  {late}"] if late else
                            ["  registers nothing: an addendum is its task's, read beside it at launch (AD-038-R26)"])])
    lines = [f"Filed: {out['rel_path']}", f"  id: {out['artifact_id'][:8]}...", "  state: proposed"]
    if out.get("source_commit"):
        lines.append(f"  source_commit: {out['source_commit']}")
    if retry_line(out):
        lines.append(retry_line(out))
    if out.get("recall"):
        lines.extend(["", out["recall"]])
    if out.get("graphs_look"):
        lines.append(out["graphs_look"])              # SEL-130 (AD-036-R47): the look at filing
    if out.get("reference_class"):
        lines.extend(["", out["reference_class"]])     # SEL-066 (factory 9ba1d312)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Session closeout
# ---------------------------------------------------------------------------

@_tool()
def seldon_handoff(
    slug: str,
    summary: str,
    next: str,
    project_dir: str = ".",
    force: bool = False,
    portfolio: bool = False,
) -> str:
    """Close this session: write the handoff, return the resume and dispatch blocks.

    The handoff document is generated from the event log, the graph and the
    filesystem — only `summary` and `next` are authored prose (AD-030-R2).

    Refuses when this session created ResearchTasks and wrote no file under
    `docs/design/` (AD-030-R9), unless `handoff.require_design_note` is false in
    seldon.yaml.

    Args:
        slug: Filename slug — the handoff lands at handoffs/<date>_<slug>.md
        summary: One line stating what this session did
        next: The first action for the next session
        project_dir: Path to project root
        force: Replace an existing handoff at the same path
        portfolio: Write the portfolio handoff instead (AD-038-R35): a section per
            repository the project's `portfolio.repositories` lists and one resume
            line, written and committed in this project only.
    """
    from seldon.commands.handoff import r9_refusal_text
    from seldon.core.handoff import R9Violation, build_handoff, write_handoff

    try:
        config, driver, database, domain_config, resolved = _resolve_project(project_dir)
    except Exception as exc:
        return f"Error: cannot resolve project at {project_dir!r}: {exc}"

    if portfolio:
        driver.close()
        return _portfolio_handoff(Path(resolved), config, slug, summary, next, force)

    try:
        document = build_handoff(
            project_dir=Path(resolved),
            config=config,
            driver=driver,
            database=database,
            domain_config=domain_config,
            slug=slug,
            summary=summary,
            next_action=next,
        )
    except R9Violation as violation:
        return r9_refusal_text(violation)
    except ValueError as exc:
        return f"Error: {exc}"
    finally:
        driver.close()

    # DESK-001 Part B step 4: what this Desktop session wrote is committed BEFORE the handoff that
    # cites it, and the handoff itself after it is written, so the session closes on a clean tree.
    from seldon.core.handoff import commit_session_files

    pre = [p for p in document.uncommitted if p != str(document.path.relative_to(Path(resolved)))]
    commit_lines = commit_session_files(Path(resolved), config, pre)
    try:
        written = write_handoff(document, force=force)
    except FileExistsError as exc:
        return "\n".join([*commit_lines, f"Error: {exc}"])
    commit_lines += commit_session_files(
        Path(resolved), config, [str(Path(written).resolve().relative_to(Path(resolved).resolve()))])
    # A session closed by the documented command leaves no live session file behind (decision 3).
    from seldon.config import end_session

    end_session(Path(resolved))

    lines = [*document.warnings, *commit_lines, f"Wrote {written}", ""]
    lines.extend(["## Resume block", "", document.resume, ""])
    lines.extend(["## CC dispatch block", "", document.dispatch])
    return "\n".join(lines)


def _portfolio_handoff(resolved: Path, config: dict, slug: str, summary: str, next_action: str, force: bool) -> str:
    """`seldon_handoff(portfolio=True)`: the portfolio handoff, written and committed in the portfolio project only
    (AD-038-R35), through the same commit path as the project's own handoff (DESK-001)."""
    from seldon.commands.handoff import build_portfolio_handoff
    from seldon.core import portfolio as PF
    from seldon.core.handoff import commit_session_files

    try:
        path, text, resume = build_portfolio_handoff(resolved, config, slug, summary, next_action)
        written = PF.write_handoff(path, text, force=force)
    except (PF.PortfolioConfigError, FileExistsError) as exc:
        return f"Error: {exc}"
    commit_lines = commit_session_files(
        resolved, config, [str(Path(written).resolve().relative_to(resolved.resolve()))])
    return "\n".join([*commit_lines, f"Wrote {written}", "", "## Resume line", "", resume])


# ---------------------------------------------------------------------------
# Audit orchestration (AD-019 + AD-020 pipeline, Desktop entry point)
# ---------------------------------------------------------------------------

_VALID_GATES = (
    "content_audit",
    "practitioner_stress_test",
    "argument_completeness",
    "bloom_depth_check",
    "secondary_sweep",
)


def _resolve_paper_root(project_dir: Path, config: dict) -> Path | None:
    """Return absolute path to the paper root for this project, or None.

    Resolution order:
      1. `paths.paper` from seldon.yaml
      2. `paths.sections` minus trailing 'sections/' segment
      3. Common conventions: `sfv-paper/paper`, `paper`, `book`
    """
    paths = config.get("paths") or {}
    if paths.get("paper"):
        candidate = project_dir / paths["paper"]
        if candidate.exists():
            return candidate.resolve()
    if paths.get("sections"):
        sections = (project_dir / paths["sections"]).resolve()
        if sections.name == "sections" and sections.parent.exists():
            return sections.parent
    for convention in ("sfv-paper/paper", "paper", "book"):
        candidate = project_dir / convention
        if candidate.exists():
            return candidate.resolve()
    return None


def _next_run_id(audits_dir: Path) -> str:
    """Return next sequential run-id (e.g. 'run-007') by scanning audits_dir.

    Looks for any directory named `run-NNN_*` and picks max(NNN) + 1.
    """
    if not audits_dir.exists():
        return "run-001"
    pattern = re.compile(r"^run-(\d{3})(?:_|$)")
    highest = 0
    for child in audits_dir.iterdir():
        if not child.is_dir():
            continue
        m = pattern.match(child.name)
        if m:
            highest = max(highest, int(m.group(1)))
    return f"run-{highest + 1:03d}"


@_tool()
def seldon_audit(
    section: str,
    project_dir: str = ".",
    gates: str = "all",
    audit_model: str = "",
    run_id: str = "",
) -> str:
    """Run AD-020 audit pipeline gates against a paper section.

    Creates an audits/run-NNN_<date>/ directory, dispatches each requested
    gate through the configured AUDIT_MODEL (via litellm), writes the run
    manifest, and returns a findings summary. Wraps seldon.paper.audit_dispatch
    so Desktop threads can trigger audits without authoring a CC task.

    Args:
        section: Path to the section file. Absolute, or relative to project root.
        project_dir: Path to project root (defaults to SELDON_DEFAULT_PROJECT).
        gates: Comma-separated gate names, or "all" for the full sweep.
            Valid gates: content_audit, practitioner_stress_test,
            argument_completeness, bloom_depth_check, secondary_sweep.
        audit_model: Override AUDIT_MODEL env var for this run. Empty = use env
            var or fall back to audit_dispatch.DEFAULT_MODEL.
        run_id: Override the auto-generated run-id (e.g. "run-006"). Empty =
            auto-increment from existing runs in <paper_root>/audits/.
    """
    import datetime as _dt
    import yaml as _yaml

    # Resolve section file
    try:
        config, driver, database, domain_config, resolved_project_dir = _resolve_project(project_dir)
    except Exception as exc:
        return f"Error: cannot resolve project at {project_dir!r}: {exc}"
    driver.close()  # this tool doesn't touch Neo4j

    project_root = Path(resolved_project_dir).resolve()
    section_path = Path(section)
    if not section_path.is_absolute():
        section_path = (project_root / section_path).resolve()
    if not section_path.exists():
        return f"Error: section file not found: {section_path}"

    # Resolve paper root + audits dir
    paper_root = _resolve_paper_root(project_root, config)
    if paper_root is None:
        return (
            "Error: cannot resolve paper root for project. "
            "Set `paths.paper` in seldon.yaml, or place sections under "
            "'paper/', 'sfv-paper/paper/', or 'book/'."
        )
    audits_dir = paper_root / "audits"

    # Resolve gates
    if gates == "all":
        gates_to_run = list(_VALID_GATES)
    else:
        requested = [g.strip() for g in gates.split(",") if g.strip()]
        invalid = [g for g in requested if g not in _VALID_GATES]
        if invalid:
            return f"Error: unknown gate(s): {invalid}. Valid: {list(_VALID_GATES)}"
        gates_to_run = requested

    # Resolve run-id
    today = _dt.date.today().isoformat()
    rid = run_id or _next_run_id(audits_dir)
    run_dir = audits_dir / f"{rid}_{today}"
    section_slug = section_path.stem
    section_run_dir = run_dir / section_slug
    section_run_dir.mkdir(parents=True, exist_ok=True)

    # Import dispatch lazily so server startup doesn't require litellm
    try:
        from seldon.paper.audit_dispatch import dispatch, resolve_audit_model
        from seldon.commands.audit_dispatch import _system_prompt_for, _user_prompt_for
    except ImportError as exc:
        return f"Error: audit dispatch unavailable ({exc}). Install litellm."

    # Apply audit_model override if provided
    original_audit_model_env = os.environ.get("AUDIT_MODEL")
    if audit_model:
        os.environ["AUDIT_MODEL"] = audit_model

    section_text = section_path.read_text(encoding="utf-8")
    gates_succeeded: list[str] = []
    gates_failed: list[dict] = []

    try:
        resolved_model = resolve_audit_model()
        for gate in gates_to_run:
            try:
                system = _system_prompt_for(gate, None)
                user_prompt = _user_prompt_for(gate, section_path, section_text)
                result_text = dispatch(
                    prompt=user_prompt,
                    system=system,
                    temperature=0.2,
                    max_tokens=8192,
                )
                (section_run_dir / f"{gate}.yaml").write_text(result_text, encoding="utf-8")
                gates_succeeded.append(gate)
            except Exception as exc:
                gates_failed.append({"gate": gate, "error": str(exc)})
    finally:
        if audit_model:
            if original_audit_model_env is None:
                os.environ.pop("AUDIT_MODEL", None)
            else:
                os.environ["AUDIT_MODEL"] = original_audit_model_env

    # Best-effort: parse top-level finding counts from each successful YAML
    findings_summary: dict[str, int] = {}
    for gate in gates_succeeded:
        gate_file = section_run_dir / f"{gate}.yaml"
        try:
            parsed = _yaml.safe_load(gate_file.read_text(encoding="utf-8"))
            if isinstance(parsed, dict):
                if "findings_count" in parsed:
                    findings_summary[gate] = int(parsed["findings_count"])
                elif isinstance(parsed.get("findings"), list):
                    findings_summary[gate] = len(parsed["findings"])
                elif isinstance(parsed.get("questions"), list):
                    findings_summary[gate] = len(parsed["questions"])
        except Exception:
            pass  # malformed YAML — leave gate out of summary; raw file still on disk

    # Write run manifest
    document_type = (config.get("project") or {}).get("document_type", "academic_paper")
    manifest = {
        "run_manifest": {
            "run_id": rid,
            "date": today,
            "model": resolved_model,
            "pipeline": "AD-019 + AD-020",
            "document_type": document_type,
            "sections_audited": [section_slug],
            "gates_run": gates_succeeded,
            "gates_failed": gates_failed,
            "findings_summary": findings_summary,
            "produced_by": "seldon_audit MCP tool",
        }
    }
    manifest_path = run_dir / "run_manifest.yaml"
    manifest_path.write_text(_yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8")

    # Build summary text
    rel_run_dir = run_dir.relative_to(project_root) if run_dir.is_relative_to(project_root) else run_dir
    gate_lines = [f"{g} ✓" for g in gates_succeeded]
    for failed in gates_failed:
        gate_lines.append(f"{failed['gate']} ✗ ({failed['error'][:60]})")
    summary_lines = [
        f"Audit {rid} complete: {section_slug}",
        f"  Model: {resolved_model}",
        f"  Gates: {', '.join(gate_lines) if gate_lines else '(none)'}",
        f"  Output: {rel_run_dir}",
    ]
    if findings_summary:
        total = sum(findings_summary.values())
        per_gate = ", ".join(f"{g}={n}" for g, n in findings_summary.items())
        summary_lines.append(f"  Findings: {total} total ({per_gate})")
    return "\n".join(summary_lines)


# ---------------------------------------------------------------------------
# Audit ingest (AD-020 pipeline → graph)
# ---------------------------------------------------------------------------

@_tool()
def seldon_audit_ingest(
    run_dir: str,
    project_dir: str = ".",
    advance_states: bool = False,
) -> str:
    """Ingest an audit run directory into the project's Seldon graph.

    Reads run_manifest.yaml plus per-gate YAML scorecards, creates an
    AuditRun artifact plus AuditFinding artifacts for each parseable
    finding, and wires `audited_in`, `has_finding`, `finding_in` edges.
    Idempotent — re-ingesting the same run-id is a no-op.

    Args:
        run_dir: Path to the run directory (absolute or relative to project_dir).
        project_dir: Path to project root.
        advance_states: If True, advance PaperSection state from
            proposed/draft/review → `audited` for sections that have no
            open blocking/high findings in this run. Default False (safe
            for backfill).
    """
    from seldon.paper import audit_ingest

    try:
        config, driver, database, domain_config, resolved_project_dir = _resolve_project(project_dir)
    except Exception as exc:
        return f"Error: cannot resolve project at {project_dir!r}: {exc}"

    project_root = Path(resolved_project_dir).resolve()
    rd = Path(run_dir)
    if not rd.is_absolute():
        rd = (project_root / rd).resolve()
    if not rd.exists() or not rd.is_dir():
        driver.close()
        return f"Error: run directory not found: {rd}"

    try:
        plan = audit_ingest.plan_ingest(rd)
    except FileNotFoundError as exc:
        driver.close()
        return f"Error: {exc}"

    try:
        summary = audit_ingest.write_ingest(
            plan=plan,
            project_dir=project_root,
            driver=driver,
            database=database,
            domain_config=domain_config,
            actor="desktop",
            advance_states=advance_states,
        )
    finally:
        driver.close()

    if summary["action"] == "already_ingested":
        return (
            f"Run {plan.run_id} already ingested into {database}\n"
            f"  existing artifact: {summary['existing_artifact_id'][:8]}..."
        )

    lines = [
        f"Ingested {plan.run_id} into {database}:",
        f"  AuditRun: {plan.run_id} ({plan.date}, {plan.model})",
        f"  Layout: {plan.layout}",
        f"  Sections in run: {summary['sections_total']} ({summary['sections_linked']} matched to graph)",
        f"  Findings written: {summary['findings_written']}",
    ]
    if summary["sections_missing_in_graph"]:
        miss = summary["sections_missing_in_graph"]
        shown = ", ".join(miss[:5]) + (" ..." if len(miss) > 5 else "")
        lines.append(f"  Sections without PaperSection nodes (no finding_in edges): {shown}")
    if plan.gate_warnings:
        lines.append(f"  Gate warnings: {len(plan.gate_warnings)}")
        for w in plan.gate_warnings[:3]:
            lines.append(f"    - {w}")
    if advance_states:
        advanced = [c for c in summary["state_changes"] if c["action"] == "advanced"]
        skipped = [c for c in summary["state_changes"] if c["action"] == "skipped"]
        lines.append(f"  State changes: {len(advanced)} advanced to audited, {len(skipped)} skipped (high-severity findings)")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Read-only Cypher query
# ---------------------------------------------------------------------------

_WRITE_PATTERN = re.compile(
    r"\b(CREATE|MERGE|SET|DELETE|REMOVE|DETACH)\b",
    re.IGNORECASE,
)


@_tool()
def seldon_query(
    cypher: str,
    project_dir: str = ".",
) -> str:
    """Read-only Cypher query against the project's graph database.

    Results are returned as readable text. Write operations are rejected.

    Args:
        cypher: Cypher query string (SELECT-style only — no CREATE/MERGE/SET/DELETE/REMOVE)
        project_dir: Path to project root
    """
    if _WRITE_PATTERN.search(cypher):
        return (
            "Error: write operations are not allowed via seldon_query. "
            "Use the dedicated MCP tools for mutations."
        )

    config, driver, database, domain_config, project_dir = _resolve_project(project_dir)

    try:
        with driver.session(database=database) as session:
            records = session.run(cypher).data()
    except Exception as exc:
        driver.close()
        return f"Query error: {exc}"
    finally:
        driver.close()

    if not records:
        return "No results."

    lines = []
    for i, row in enumerate(records):
        parts = []
        for key, val in row.items():
            if isinstance(val, dict):
                val_str = ", ".join(f"{k}={v}" for k, v in val.items() if k != "artifact_id" or True)
                parts.append(f"{key}: {{{val_str}}}")
            else:
                parts.append(f"{key}: {val}")
        lines.append(f"  {i + 1}. " + " | ".join(parts))

    return f"{len(records)} result(s):\n" + "\n".join(lines)


def main():
    # Case (c) of the session resolution order: every call this server writes carries one id
    # for the server's lifetime, unless the environment names a root session
    # (ai-readiness-kg/cc_tasks/2026-09-16_session_id_names_the_process.md decision 1).
    from seldon.config import bind_process_session

    bind_process_session()
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------------
# The decision register (AD-033-R2): the MCP form of `seldon decision`
# ---------------------------------------------------------------------------
#
# Desktop registers a design note's decisions in the same session that writes the note (AD-033
# section 4). Every tool below calls the CLI's own `run_write` / `run_read`, so a refusal here is
# the refusal the CLI gives, word for word. A refusal writes nothing.

def _decision_project_path(project_dir: str) -> Path:
    return Path(_project_path(project_dir))


def _decision_write(project_dir: str, action: str, **kwargs) -> str:
    from seldon.commands.decision import run_write
    from seldon.core.decisions import RegisterError

    p = _decision_project_path(project_dir)
    try:
        written = run_write(p, action, **kwargs)
    except RegisterError as exc:
        return f"REFUSED: {exc}"
    lines = []
    for w in written:
        try:
            lines.append(f"wrote {w.relative_to(p)}")
        except ValueError:
            lines.append(f"wrote {w}")
    return "\n".join(lines)


def _yaml_mapping(text: str, what: str) -> dict | None:
    import yaml

    if not text or not text.strip():
        return None
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise ValueError(f"{what} must be a YAML mapping")
    return data


def _receipts(text: str) -> list[str]:
    return [r.strip() for r in (text or "").split("\n") if r.strip()]


@_tool()
def seldon_decision_propose(record_yaml: str, decided_by: str, project_dir: str = ".",
                            date: str = "", reason: str = "", receipts: str = "",
                            operator_stated: bool = False) -> str:
    """Register a new decision record as proposed (AD-033-R2, R4).

    Args:
        record_yaml: YAML mapping of the record's fields (id, kind, statement, source{path, lines,
            text}, scope, rationale{path, anchor}, consumer or review_only, waits_on, ...).
            source.sha256 is computed from the whole file's bytes; a different value given is
            refused, and source.text must be the file's text at source.lines (DESK-002 Part C).
        decided_by: operator, desktop, cc:<task id>, or inherited:<repository>.
        project_dir: Project root.
        date: YYYY-MM-DD; default today.
        reason: Why.
        receipts: One receipt per line.
        operator_stated: The operator stated it in his own words (requires receipts).
    """
    return _decision_write(project_dir, "propose", record=_yaml_mapping(record_yaml, "record_yaml"),
                           decided_by=decided_by, date=date or None, reason=reason or None,
                           receipts=_receipts(receipts), operator_stated=operator_stated)


@_tool()
def seldon_decision_accept(decided_by: str, project_dir: str = ".", record_id: str = "",
                           record_yaml: str = "", date: str = "", reason: str = "",
                           receipts: str = "", operator_stated: bool = False) -> str:
    """Register a new record accepted (record_yaml), or accept a proposed one (record_id).

    Desktop decisions under L4 are accepted when registered (AD-033-R4). source.sha256 is
    computed from the file and checked as in `seldon_decision_propose`.
    """
    return _decision_write(project_dir, "accept", qid=record_id or None,
                           record=_yaml_mapping(record_yaml, "record_yaml"), decided_by=decided_by,
                           date=date or None, reason=reason or None, receipts=_receipts(receipts),
                           operator_stated=operator_stated)


@_tool()
def seldon_decision_operator_catch(task: str, catch_class: str, text: str, project_dir: str = ".",
                                   date: str = "", receipts: str = "") -> str:
    """Record an operator catch (RECALL-001 Part C): what the operator saw that the system did not.

    Args:
        task: The task it was seen in: its file, stem or artifact id.
        catch_class: The error class, one lowercase identifier (e.g. numerical_instability).
        text: What he saw, in a stand-alone sentence.
        project_dir: Project root.
        date: YYYY-MM-DD; default today.
        receipts: One receipt per line (sets operator_stated).
    """
    from seldon.commands.decision import run_operator_catch
    from seldon.core.decisions import RegisterError

    p = _decision_project_path(project_dir)
    try:
        written = run_operator_catch(p, task, catch_class, text, date=date or None, receipts=_receipts(receipts))
    except RegisterError as exc:
        return f"REFUSED: {exc}"
    return "\n".join(f"wrote {w.relative_to(p) if w.is_relative_to(p) else w}" for w in written)


@_tool()
def seldon_decision_reject(record_id: str, decided_by: str, reason: str, project_dir: str = ".",
                           date: str = "", receipts: str = "") -> str:
    """Reject a proposed record."""
    return _decision_write(project_dir, "reject", qid=record_id, decided_by=decided_by,
                           date=date or None, reason=reason, receipts=_receipts(receipts))


@_tool()
def seldon_decision_deprecate(record_id: str, decided_by: str, reason: str, project_dir: str = ".",
                              date: str = "", receipts: str = "") -> str:
    """Withdraw an active record with nothing replacing it."""
    return _decision_write(project_dir, "deprecate", qid=record_id, decided_by=decided_by,
                           date=date or None, reason=reason, receipts=_receipts(receipts))


@_tool()
def seldon_decision_supersede(decided_by: str, project_dir: str = ".", record_yaml: str = "",
                              record_id: str = "", superseded_by: str = "", date: str = "",
                              reason: str = "", receipts: str = "",
                              operator_stated: bool = False) -> str:
    """Register a record that supersedes others (record_yaml naming `supersedes`), or declare
    record_id superseded by an accepted record (superseded_by). A second supersession of a
    superseded record is refused, naming the live head of its chain."""
    return _decision_write(project_dir, "supersede", qid=record_id or None,
                           record=_yaml_mapping(record_yaml, "record_yaml"),
                           superseded_by=superseded_by or None, decided_by=decided_by,
                           date=date or None, reason=reason or None, receipts=_receipts(receipts),
                           operator_stated=operator_stated)


@_tool()
def seldon_decision_amend(record_id: str, decided_by: str, reason: str, project_dir: str = ".",
                          clause: str = "", text: str = "", by: str = "", changes_yaml: str = "",
                          date: str = "", receipts: str = "") -> str:
    """Amend an active record's clause (clause + text, optionally by another record), change its
    amendable fields (changes_yaml), or both. `source: {sha256: <hex>}` in changes_yaml corrects a
    record's digest to the file's current bytes, only while its source.text is still the file's
    text at its lines; every other change to source is refused (DESK-002 Part C)."""
    amendment = {"clause": clause, "text": text, "by": by or None} if (clause or text) else None
    return _decision_write(project_dir, "amend", qid=record_id, decided_by=decided_by,
                           date=date or None, reason=reason, receipts=_receipts(receipts),
                           amendment=amendment, changes=_yaml_mapping(changes_yaml, "changes_yaml"))


@_tool()
def seldon_decision_show(record_id: str, project_dir: str = ".") -> str:
    """One record as its events say it stands now."""
    from seldon.commands.decision import run_read
    from seldon.core.decisions import RegisterError
    try:
        return run_read(_decision_project_path(project_dir), "show", qid=record_id)
    except RegisterError as exc:
        return f"Error: {exc}"


@_tool()
def seldon_decision_list(project_dir: str = ".", status: str = "", repo: str = "") -> str:
    """List records of this repository and its imports, optionally by status or repository."""
    from seldon.commands.decision import run_read
    from seldon.core.decisions import RegisterError
    try:
        return run_read(_decision_project_path(project_dir), "list", status=status or None,
                        repo=repo or None)
    except RegisterError as exc:
        return f"Error: {exc}"


@_tool()
def seldon_decision_check(project_dir: str = ".") -> str:
    """The register checks `seldon verify` fails on: chain, hashes, rationale, unregistered labels."""
    from seldon.commands.decision import run_read
    return run_read(_decision_project_path(project_dir), "check")


def _prior_art_commit_line(out: dict) -> list:
    """The one line a prior-art reply carries when its lines were left uncommitted (AD-036-R11: never silently)."""
    c = out.get("commit") or {}
    if c.get("committed") or c.get("reason") in (None, "nothing_to_commit", "not_a_work_tree"):
        return []
    # hazbrief's filing bbfd478f item 4 (SEL-039): say what commits them. Lines left beside a held lease, or appended
    # to a log that was already dirty, are the `prior_art` class the next pass that takes the lease commits
    # (AD-038-R1), and a merge round commits them before its fast-forward (AD-034-R19).
    then = ("; the dispatcher's next pass commits them (AD-038-R1)"
            if c.get("reason") in ("lease_held", "dirty_before_this_run") else "")
    return [f"(prior-art lines in {out.get('project')} not committed: {c.get('reason')}{then})"]


@_tool()
def seldon_prior_art_search(query: str, arm: str = "both", project_dir: str = ".",
                            top: int = 0, note: str = "", graphs: list[str] | None = None) -> str:
    """Search the prior art BEFORE writing a design note, and get receipts to paste (AD-036).

    `arm` is `internal` (the operator's own repositories: seldon, squiddy, ai-readiness-kg,
    arnold, icsp_notebook, Wintermute, the 2026-10-03 audit, at their HEAD commits), `graphs`
    (the literature in built graph indexes: the project's OWN graphs first, then the shared list; a graph another
    project owns only when `graphs` names it, AD-036-R25; `library` before AD-036-R59, now refused) or `both`. Internal matching is lexical: every
    query word must occur in one paragraph, so search with a few topic words and run several
    queries. Each receipt line goes, verbatim, under `### Internal` or `### External` of the
    note's `## Prior art` section; a query that found nothing is still a receipt (`hits none`),
    and it is the only accepted form of "no prior art". Every query is logged. The receipts are
    also saved (AD-036-R62): the printed `- saved receipt: <id>` line may be cited in their place,
    and for a graph search whose rows were all read and none is on topic, the printed
    `- read-none receipt:` line (AD-036-R63), with the reader filled in.

    Args:
        query: A few topic words. No double quotes.
        arm: internal, graphs or both.
        project_dir: The project whose evidence this search is; its query log gets the line and the commit
            (AD-036-R10). "." means the note's repository when `note` is given, else the default project.
        top: Hits to show per arm (0: the configured top_n).
        note: The note these receipts are for (absolute, or relative to the default project). It is left out of the
            internal search, and the query is logged in its repository.
        graphs: Graph arm only: search exactly these graphs instead of the project's own and the shared list,
            each one of the project's graphs by name or another project's as `<repository>/<graph>`
            (AD-036-R26). Its receipts name the graph.
    """
    from seldon.commands.prior_art import run_search, saved_lines
    from seldon.core.prior_art import GRAPHS_ARM, PriorArtError
    arms = ("internal", GRAPHS_ARM) if arm == "both" else (arm,)
    out = []
    for a in arms:
        try:
            r = run_search(a, query, top=top or None, project_dir=None if project_dir == "." else project_dir,
                           note=note or None, cwd=Path(_project_path(".")),
                           graphs=tuple(graphs or ()) if a == GRAPHS_ARM else ())
        except (PriorArtError, ValueError) as exc:
            out.append(f"## {a}: error\n{exc}")
            continue
        lines = [f"## {a}: {r['total_hits']} hit(s) in {r['seconds']} s"]
        if a == "internal":
            for h in r["top"]:
                lines.append(f"- {h['root']}:{h['cite']} (lines {h['lines']}, score {h['score']})")
        else:
            # AD-036-R21: one block per graph, each with its own release; R25: own first, labelled. A result without
            # `graphs` predates R21, when the one graph was squiddy's `library` (its name, kept).
            for g in r.get("graphs") or [{"graph": "library", **r}]:
                origin = f" ({g['origin']})" if g.get("origin") else ""
                if g.get("error"):
                    lines.append(f"### graph {g['graph']}{origin}: unavailable: {g['error']}")
                    continue
                lines.append(f"### graph {g['graph']}{origin}: {g['total_hits']} row(s)")
                for h in g["top"]:
                    lines.append(f"- {h['doc_id']}: {h['text'][:160]!r}")
            for g in r.get("not_searched") or []:
                lines.append(f"(not searched: {g['graph']}: {g['why']})")
        lines.append("Receipts:")
        lines.extend(r["receipts"])
        # AD-036-R62, R63 (SEL-231): the one line to cite in their place, and the read-none form for a graph search.
        lines.extend(saved_lines(r, a))
        if r.get("record"):
            lines.append("Record-tier receipts:")
            lines.extend(r["record"]["receipts"])
            lines.extend(saved_lines(r["record"], "internal"))
        lines.extend(_prior_art_commit_line(r))
        out.append("\n".join(lines))
    return "\n\n".join(out)


@_tool()
def seldon_prior_art_verify(note: str, project_dir: str = ".", record: bool = True) -> str:
    """Re-run every receipt a design note (and its addenda) carries; record the verdict (AD-036).

    A note outside the AD-036 baseline cannot be committed (`seldon verify`) or govern a
    registered task (`seldon cc register`) without a passing verdict for its current bytes.

    Args:
        note: Path of the note, relative to the project root.
        project_dir: The project the verdict goes to; "." means the repository holding the note (AD-036-R10).
        record: Write the verdict to the governed ledger (default true).
    """
    from seldon.commands.prior_art import run_verify
    from seldon.core.prior_art import PriorArtError
    try:
        v = run_verify(note, record, project_dir=None if project_dir == "." else project_dir,
                       cwd=Path(_project_path(".")))
    except PriorArtError as exc:
        return f"Error: {exc}"
    lines = [f"{v['note']} (sha256 {v['sha256'][:12]}): {v['verdict'].upper()}"]
    lines += [f"- {r['status']} {r['section']} {r['kind']} {r['source']}:{r['line']}"
              for r in v["receipts"]]
    lines += [f"PROBLEM: {p}" for p in v["problems"]]
    if v.get("recorded"):
        lines.append(f"verdict recorded: event {v['recorded']}")
    lines.extend(_prior_art_commit_line(v))
    return "\n".join(lines)
