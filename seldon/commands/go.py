from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import click

from seldon.config import load_project_config, get_neo4j_driver
from seldon.core.precedence import chain_lines, render_node
from seldon.domain.loader import load_domain_config
from seldon.paths import resolve_system_standards


_ROLE_SECTION = """\
## Role & Behavioral Contract

You are orienting to a Seldon-managed project.

### If You Are a Desktop Session (Claude Desktop, claude.ai)

- You design, plan, review, and produce CC task specs. You do NOT edit existing project files directly.
- If you are about to **modify** a tracked file (anything in book/, paper/, sections/, or any file registered as a Seldon artifact), STOP. Write a CC task instead.
- The only files you may write directly: CC tasks (in cc_tasks/), handoffs (in handoffs/), and design notes (in docs/).
- CC task files go in `cc_tasks/` with naming convention `YYYY-MM-DD_<descriptive_slug>.md`.
- CC task files are immutable once written. If changes are needed, write a new file or get explicit permission.
- For trivial housekeeping (creating tasks, closing stale items, marking CC tasks complete), use MCP tools directly: `seldon_task_create`, `seldon_task_update`, `seldon_task_close`, `seldon_issue_create`, `seldon_cc_complete`, `seldon_cc_register`, `seldon_query`.
- You do NOT perform prose audits, glossary checks, cross-reference scans, or any compliance verification directly (no grep substitutes, no container-side scripts). These are `seldon verify`, `seldon paper audit`, and `seldon paper sync` responsibilities — CLI tools that run on the user's machine via CC. If an audit is needed, write a CC task whose first step invokes the appropriate Seldon CLI tools. Findings go into the graph as Issues/ResearchTasks, not as prose in chat.

#### A Consumer Thread Reports; It Does Not Fix (AD-036-R17)

- A thread working in a consumer repository (one that uses another repository's tools: squiddy's, seldon's) reports what it experienced to the producer by filing, and does not design, draft or implement the producer's fix. The producer's thread decides what changes, from its own whole view. (The operator, 2026-11-03: "We are consumers of the tools. We can file bug reports or issue reports ... we do not implement or design solutions.")
- File with `seldon_cc_file` (`project_dir` = the producer's root): content headed `**Kind:** filing` and `**Filed by:** <this repo>`, stating the observation, the evidence and what you want to know back. If you need no reply, add `**Reply wanted:** no`: the answer is then recorded here without starting a session, unless it needs a change here (AD-036-R64). One call writes, commits and registers it, so the producer's queue never sees an untracked file. A filing whose headings carry a fix (`Proposed fix`, `Candidate fixes`, ...) is refused at registration (`filing_designs_fix`).
- Write every other task file the same way (`seldon_cc_file`), not by a Filesystem write followed by `seldon_cc_register`.

#### Creation Carve-Out

- Desktop sessions MAY **create** new files and register them as artifacts via Filesystem MCP + `seldon cc register` or `seldon artifact create`. Creation ≠ mutation — a new file has no prior state to corrupt.
- Desktop sessions MUST NOT **edit** existing tracked source files.
- Desktop sessions MAY use `seldon paper fix` for mechanical edits to tracked files (this command handles event capture and build cycle internally).

#### Closing a Desktop Session

- Close with `seldon handoff --slug <s> --summary <s> --next <s>`; a design session must write docs/design first (AD-030-R9).

### If You Are a CC Session (Claude Code)

- Execute the CC task you were given.
- After completing the task, run `seldon cc complete <task-filepath>` to record it in the graph.
- After any edit to section/chapter files, run `seldon verify` before reporting completion.
- `seldon verify --fix` handles automatic fixes (file sync, ontology sync, file registration).
- Report any issues that `--fix` cannot resolve.

### All Sessions

- Start with `seldon go` (this command) to orient.
- End with `seldon closeout` for session handoff, then `seldon verify` before commit.
- Never write literal numbers for research results — use `{{result:NAME:value}}`.
- Never hardcode figure/table numbers — use `{{figure:NAME}}` and `{{table:NAME}}`.
- The graph is the source of truth, not files. Files are projections of graph state.
- Before describing any workflow, process, or pipeline to the user, verify by reading the relevant convention document (docs/conventions/) or querying the graph. Never reconstruct a process from inference. If you don't know, say so.
- Before asserting the state of a task, artifact, or run, query the graph first. Do not rely on memory or handoff text that may be stale."""

#: PRUNE-002 Part B: each command's one-line help is cut to this many characters, so the generated list stays a
#: list (click's own `get_short_help_str` default is 45, which truncates most of seldon's help lines mid-clause).
COMMAND_HELP_LIMIT = 100

#: SEL-253 (filing 8e66065e, AD-021 ADDENDUM 01): the most rows each listing in `seldon go` prints before one line
#: `N more: <the command that prints them all>`. A project overrides any of them in its seldon.yaml
#: `go.listing_bounds`; seldon's own seldon.yaml declares every one. These are the values a project with no `go:`
#: block gets, as `event_store.lock_wait_s` has its default, so that factory's brief, the one the filing measured, is
#: bounded without factory editing its config. Basis: a row is 60 to 170 characters (docs/evidence/go_brief_bound/
#: before.md); at these caps the listings together stay near 25,000 characters, a quarter of `ceiling_chars`, and
#: each keeps the rows a thread acts on (the failed and the newest first). Units: rows (for `chains`, chains; for
#: `last_pass_refusals`, lines of the refusal block).
DEFAULT_LISTING_BOUNDS: dict[str, int] = {
    "handoff_reconciliation": 15,
    "open_tasks": 25,
    "next_ready": 15,
    "chains": 10,
    # A chain is a whole connected component: hazbrief-mcp's ten largest printed 434 lines (27,119 characters,
    # docs/evidence/go_brief_bound/after_listings_only.md), so each chain's own lines (edges, members) are bounded.
    "chain_lines": 12,
    "waits_on_other_projects": 10,
    "stale_artifacts": 15,
    "incomplete_provenance": 10,
    "open_issues": 15,
    "prior_art_notes": 10,
    "prior_art_unanswered": 10,
    "last_pass_refusals": 30,
    "last_dispatch": 15,
    "blocked_by_dispatcher": 15,
    "open_huddles": 10,
}

#: Keys of DEFAULT_LISTING_BOUNDS that bound the lines inside one row of a listing, not a listing: no `--listing`.
ROW_BOUNDS = ("chain_lines",)

#: SEL-253: the brief's size, in characters, above which the brief says so on its second line and names its largest
#: sections. Overridden by `go.ceiling_chars`. Basis: Anthropic, "Writing effective tools for agents" (2025-09-11):
#: Claude Code restricts a tool response to 25,000 tokens by default; at four characters a token, 100,000.
DEFAULT_CEILING_CHARS = 100_000

#: SEL-253 step 7: the most characters of the handoff `seldon go` prints; past it the handoff is cut at a line and one
#: line names the file and `seldon go --listing handoff`, which prints it whole. Overridden by `go.handoff_chars`.
#: Basis (docs/evidence/go_brief_bound/after_listings_only.md): with every listing bounded, factory's brief was
#: 127,221 characters, 59,525 of them its latest handoff; the ceiling (100,000) less factory's CLAUDE.md (32,455), the
#: role contract (4,336) and its bounded listings and state (about 31,000) leaves about 32,000, and 30,000 keeps a
#: margin. A handoff opens with its summary (the convention's "one line" and "what is next"), so the head is kept.
DEFAULT_HANDOFF_CHARS = 30_000

#: SEL-269 (AD-021 ADDENDUM 02): the most characters of the project's own CLAUDE.md the brief embeds on the Desktop
#: path; past it the file is cut at a line and one line names its absolute path and `seldon go --listing claude_md`,
#: which prints it whole. Overridden by `go.claude_md_chars`. Basis: the same arithmetic as DEFAULT_HANDOFF_CHARS
#: (docs/evidence/go_brief_bound/after_listings_only.md) gave the CLAUDE.md about 32,000 of the 100,000 ceiling, and
#: 30,000 keeps the same margin; the largest measured (factory 22,055, hazbrief-mcp 17,698;
#: docs/evidence/sel269/sizes.md) print whole, so only a file that grows past it is cut.
DEFAULT_CLAUDE_MD_CHARS = 30_000

#: The listing key `seldon go --listing` takes for the command and MCP tool reference, which a brief does not print.
COMMANDS_LISTING = "commands"

#: The listing key for the whole handoff, which the brief cuts at `handoff_chars`.
HANDOFF_LISTING = "handoff"

#: The listing key for the whole project CLAUDE.md, which the brief cuts at `claude_md_chars` (SEL-269).
CLAUDE_MD_LISTING = "claude_md"

#: How many of the largest sections the over-ceiling line names.
_CEILING_LARGEST_NAMED = 3


class ListingBounds:
    """The bound each listing gets in one `seldon go` call, and every row each listing had (SEL-253).

    `caps` None is the unbounded form `seldon go --listing` uses: every row is printed and kept in `full`, from
    which the one listing asked for is printed. `problems` are config errors, said in the brief (never raised:
    `seldon go` must render)."""

    def __init__(self, caps: Optional[dict] = None, ceiling_chars: Optional[int] = None,
                 problems: Optional[list] = None, handoff_chars: Optional[int] = None,
                 claude_md_chars: Optional[int] = None):
        self.caps = caps
        self.ceiling_chars = ceiling_chars
        self.handoff_chars = handoff_chars
        self.claude_md_chars = claude_md_chars
        self.problems = problems or []
        self.full: dict[str, list[str]] = {}

    def bound(self, key: str, items: list, shown: Optional[list] = None) -> list[str]:
        """The printed lines of a listing whose `items` (a line, or a list of lines for a multi-line row) are
        already ordered most urgent first: at most the cap's items, then one `N more:` line when any is left.
        `shown`, parallel to `items`, is what to print for each kept row when that differs from the whole row
        (a chain cut by `cut_within`); `full` always keeps the whole rows."""
        if key not in DEFAULT_LISTING_BOUNDS:
            raise KeyError(f"listing {key!r} has no bound in DEFAULT_LISTING_BOUNDS")
        rows = [[i] if isinstance(i, str) else list(i) for i in items]
        self.full[key] = [ln for row in rows for ln in row]
        if shown is not None and self.caps is not None:
            rows = [[i] if isinstance(i, str) else list(i) for i in shown]
        cap = None if self.caps is None else self.caps[key]
        kept = rows if cap is None else rows[:cap]
        out = [ln for row in kept for ln in row]
        if len(rows) > len(kept):
            out.append(more_line(key, len(rows) - len(kept)))
        return out

    def cut_within(self, key: str, lines: list[str], listing: str, indent: str) -> list[str]:
        """The lines of one row of `listing` (a chain's edges and members), at most `key`'s cap of them, then one
        indented line saying how many were left and the command that prints the listing whole. Records nothing in
        `full`: the row is recorded whole by `bound` on its listing."""
        cap = None if self.caps is None else self.caps[key]
        if cap is None or len(lines) <= cap:
            return lines
        return [*lines[:cap], f"{indent}- {len(lines) - cap} more line(s) of this row: `seldon go --listing "
                                f"{listing}` (MCP: `seldon_go(listing=\"{listing}\")`)"]

    def cut_handoff(self, text: str, source: Optional[Path]) -> str:
        """The handoff as printed: whole under `handoff_chars`, else its head to the last line end within the bound
        and one line saying how much was left and where the whole is."""
        return _cut_head(text, self.handoff_chars, "Handoff", "handoff_chars", HANDOFF_LISTING, source)

    def cut_claude_md(self, text: str, source: Optional[Path]) -> str:
        """The project CLAUDE.md as embedded (SEL-269): whole under `claude_md_chars`, else its head to the last line
        end within the bound and one line naming the file and the command that prints it whole."""
        return _cut_head(text, self.claude_md_chars, "Project CLAUDE.md", "claude_md_chars", CLAUDE_MD_LISTING,
                         source)


def _cut_head(text: str, limit: Optional[int], what: str, key: str, listing: str, source: Optional[Path]) -> str:
    """`text` whole when `limit` is None or not exceeded; else its head to the last line end within `limit`, then one
    line saying how much was kept, the `go.<key>` that bounds it, and where the whole is (SEL-253, SEL-269). The head
    is kept verbatim: what is first in a document is what is read ("Lost in the Middle", AD-036-R49)."""
    if limit is None or len(text) <= limit:
        return text
    head = text[:limit]
    if "\n" in head:
        head = head[:head.rindex("\n")]
    where = f"read `{source}` or " if source is not None else ""
    return (f"{head}\n\n**{what} cut at {len(head):,} of {len(text):,} characters (go.{key} {limit:,}).** The rest: "
            f"{where}`seldon go --listing {listing}` (MCP: `seldon_go(listing=\"{listing}\")`).")


def more_line(key: str, n: int) -> str:
    """The line a bounded listing ends with: how many rows it left out and the command that prints them all."""
    return f"- {n} more: `seldon go --listing {key}` (MCP: `seldon_go(listing=\"{key}\")`)"


def listing_bounds(project_dir: str) -> ListingBounds:
    """The project's bounds: `go.listing_bounds`, `go.ceiling_chars`, `go.handoff_chars` and `go.claude_md_chars`
    (SEL-269) in its seldon.yaml over the defaults. A value
    that is not a positive integer, or a key no listing has, is a problem said in the brief and the default used."""
    caps, problems = dict(DEFAULT_LISTING_BOUNDS), []
    sizes = {"ceiling_chars": DEFAULT_CEILING_CHARS, "handoff_chars": DEFAULT_HANDOFF_CHARS,
             "claude_md_chars": DEFAULT_CLAUDE_MD_CHARS}

    def made() -> ListingBounds:
        return ListingBounds(caps, sizes["ceiling_chars"], problems, sizes["handoff_chars"],
                             sizes["claude_md_chars"])
    try:
        config = load_project_config(project_dir)
    except FileNotFoundError:
        return made()
    except Exception as exc:                                        # noqa: BLE001 -- said in the brief
        problems.append(f"seldon.yaml unreadable ({type(exc).__name__}: {exc})")
        return made()
    block = config.get("go") or {}
    if not isinstance(block, dict):
        problems.append(f"go: is {type(block).__name__}, not a mapping")
        return made()
    given = block.get("listing_bounds") or {}
    if not isinstance(given, dict):
        problems.append(f"go.listing_bounds is {type(given).__name__}, not a mapping")
        given = {}
    for key, value in given.items():
        if key not in caps:
            problems.append(f"go.listing_bounds.{key}: no listing has this key (known: {', '.join(sorted(caps))})")
        elif isinstance(value, bool) or not isinstance(value, int) or value < 1:
            problems.append(f"go.listing_bounds.{key}: {value!r} is not a positive integer; "
                            f"{DEFAULT_LISTING_BOUNDS[key]} used")
        else:
            caps[key] = value
    for name, default in list(sizes.items()):
        if name not in block:
            continue
        value = block[name]
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            problems.append(f"go.{name}: {value!r} is not a positive integer; {default} used")
        else:
            sizes[name] = value
    return made()


def registered_commands() -> list[tuple[str, str]]:
    """Every leaf command of the `seldon` click group, as `(path, one-line help)`, sorted by path.

    Read from the group at call time, so the list `seldon go` prints is the set the CLI accepts (PRUNE-002 Part B:
    the hand-written list it replaced had no governed, models, dispatch, decision or prior-art commands).
    """
    import click as _click
    from seldon.cli import main

    def walk(cmd, path):
        # SEL-079: `list_commands`/`get_command`, Click's API for any group, not `.commands`: the top group loads
        # its subcommands on first use (`seldon.cli.LazyGroup`), so `.commands` holds only those loaded so far.
        if isinstance(cmd, _click.Group):
            ctx = _click.Context(cmd)
            return [row for name in sorted(cmd.list_commands(ctx))
                    for row in walk(cmd.get_command(ctx, name), path + [name])]
        return [(" ".join(path), cmd.get_short_help_str(limit=COMMAND_HELP_LIMIT))]
    return walk(main, [])


def registered_mcp_tools() -> list[tuple[str, str]]:
    """Every tool `seldon-mcp` registers, as `(signature, first docstring line)`, sorted by name.

    Read from `seldon.mcp_server.RAW_TOOLS`, the registry `_tool()` fills for every tool it registers.
    """
    import inspect as _inspect
    from seldon.mcp_server import RAW_TOOLS

    rows = []
    for name in sorted(RAW_TOOLS):
        fn = RAW_TOOLS[name]
        params = ", ".join(_inspect.signature(fn).parameters)
        doc = (_inspect.getdoc(fn) or "").strip().splitlines()
        rows.append((f"{name}({params})", doc[0] if doc else ""))
    return rows


def _available_commands_section() -> str:
    """The commands and MCP tools section, generated from the registries (PRUNE-002 Part B)."""
    lines = ["## Available Seldon Commands", "",
             "Generated from the `seldon` click group at call time; `seldon <command> --help` for options.", ""]
    lines += [f"- `seldon {path}` — {help_}" if help_ else f"- `seldon {path}`"
              for path, help_ in registered_commands()]
    lines += ["", "### MCP Tools (Desktop sessions)", "",
              "Generated from the tools `seldon-mcp` registers.", ""]
    lines += [f"- `{sig}` — {doc}" if doc else f"- `{sig}`" for sig, doc in registered_mcp_tools()]
    return "\n".join(lines)


def _commands_pointer() -> str:
    """SEL-253: what a brief prints in place of the command reference: one line naming the command that prints it."""
    return (f"**Commands:** the {len(registered_commands())} `seldon` commands and {len(registered_mcp_tools())} MCP "
            f"tools are printed by `seldon go --listing {COMMANDS_LISTING}` (MCP: "
            f"`seldon_go(listing=\"{COMMANDS_LISTING}\")`); `seldon <command> --help` for one.")


def _read_system_standards() -> Optional[str]:
    """Read the system-wide engineering standards document.

    The location comes from :func:`seldon.paths.resolve_system_standards`, which
    honours ``SELDON_SYSTEM_CLAUDE_MD`` and otherwise derives the path from where
    the ``seldon`` package is installed. The previous hardcoded home-directory
    fallback named a source root that no longer exists.

    Returns:
        Contents of the standards file, or None if no candidate exists.
    """
    path = resolve_system_standards()
    if path is None:
        return None
    return path.read_text()


def _read_project_claude_md(project_dir: str) -> Optional[str]:
    """Read CLAUDE.md from project_dir. Returns None if not found."""
    p = _project_claude_md_path(project_dir)
    if p.exists():
        return p.read_text()
    return None


def _project_claude_md_path(project_dir: str) -> Path:
    """The project CLAUDE.md's absolute path, which the cut line names so a Desktop thread can read the whole."""
    return (Path(project_dir) / "CLAUDE.md").resolve()


def _project_context(project_dir: str, bounds: ListingBounds) -> str:
    """The Project Context section's body on the embedded path: the CLAUDE.md cut at `go.claude_md_chars` (SEL-269),
    or the line saying there is none. One reader for the text and the JSON forms, so they cannot drift."""
    text = _read_project_claude_md(project_dir)
    if text is None:
        return "*No CLAUDE.md found in project directory.*"
    return bounds.cut_claude_md(text, _project_claude_md_path(project_dir))


def _handoff_sort_key(path: Path, times: Optional[dict] = None) -> tuple:
    """The recency key of one handoff: :func:`seldon.core.handoff.handoff_sort_key`, one key for both readers (SEL-270).

    The date in the file name first (AD-028), then the commit that added each handoff, a handoff not yet committed
    above every committed one of its date, and file mtime only when git cannot be read. A plain descending sort on the
    whole file name (before 2026-09-03) let the slug decide between two handoffs of one day; mtime (until SEL-270)
    let the checkout decide, because git keeps no modification time.

    Args:
        path: Handoff file to key.
        times: `{name: commit time}` from :func:`seldon.core.handoff.handoff_commit_times`, or None for mtime.

    Raises:
        OSError: If the file's metadata cannot be read.
    """
    from seldon.core.handoff import handoff_sort_key

    return handoff_sort_key(path, times)


def _find_latest_handoff(project_dir: str) -> Optional[Path]:
    """Return the path of the most recent handoff file, or None if there is none.

    The order is :func:`seldon.core.handoff.handoff_order`, the one `seldon handoff` reads, so the two cannot
    disagree (SEL-270). Dotfiles are ignored so filesystem debris (`.DS_Store`) can never be served as a handoff.

    Args:
        project_dir: Project root containing a `handoffs/` directory.

    Returns:
        Path of the most recent handoff, or None if the directory is absent or holds no candidate files.
    """
    from seldon.core.handoff import handoff_order

    files = handoff_order(Path(project_dir)).files
    return files[0] if files else None


def _handoff_order_note(project_dir: str, handoff_path: Optional[str]) -> str:
    """The line said under the Latest Handoff when mtime, not the record, chose it (SEL-270), else ''."""
    if handoff_path is not None:
        return ""
    from seldon.core.handoff import handoff_order

    problem = handoff_order(Path(project_dir)).problem
    return f"\n\n**⚠ handoff order:** {problem}." if problem else ""


def _read_latest_handoff(project_dir: str) -> Optional[str]:
    """Read the most recent handoff file. Returns None if none found.

    Args:
        project_dir: Project root containing a `handoffs/` directory.

    Returns:
        Text of the most recent handoff, or None if there is none.
    """
    latest = _find_latest_handoff(project_dir)
    if latest is None:
        return None
    return latest.read_text()


def _handoff_source(project_dir: str, handoff_path: Optional[str]) -> Optional[Path]:
    """The absolute path of the handoff `_read_handoff` reads, for the line a cut handoff ends with."""
    if handoff_path is None:
        latest = _find_latest_handoff(project_dir)
        return latest.resolve() if latest is not None else None
    named = Path(handoff_path)
    return (named if named.is_absolute() else Path(project_dir) / named).resolve()


def _read_handoff(project_dir: str, handoff_path: Optional[str]) -> Optional[str]:
    """Read the handoff to orient on: the named one, else the newest.

    Args:
        project_dir: Project root containing a `handoffs/` directory.
        handoff_path: Explicit handoff to read, or None to auto-discover.

    Returns:
        Text of the handoff, or None when there is none to read.
    """
    if handoff_path is None:
        return _read_latest_handoff(project_dir)
    named = Path(handoff_path)
    if not named.is_absolute():
        named = Path(project_dir) / named
    if not named.is_file():
        return None
    return named.read_text()


#: Reported at orient when the previous Desktop session filed tasks and left no
#: design note. AD-030-R9 binds the close; this is the only place a close that
#: already happened can still be called out.
R9_PREVIOUS_SESSION_NOTICE = "Previous Desktop session violated AD-030-R9."


def _get_r9_notice(project_dir: str) -> Optional[str]:
    """Report an AD-030-R9 violation by the session the newest handoff covers.

    Reads only the filesystem and the event log, so it works without Neo4j and
    without a `handoff` config block.

    Args:
        project_dir: Project root.

    Returns:
        The notice line with its evidence, or None when there is no violation,
        no handoff to bound a previous session, or no readable event log. It says
        so when `handoff.code_actors` could not be used and every actor was counted.
    """
    from seldon.core.events import DuplicateEventError
    from seldon.core.handoff import (
        DEFAULT_REQUIRE_DESIGN_NOTE,
        DEFAULT_SESSION_WINDOW_HOURS,
        HandoffSettings,
        check_r9,
        code_actors,
        events_in_window,
        handoff_settings,
        previous_session_window,
    )

    root = Path(project_dir)
    try:
        settings = handoff_settings(load_project_config(root))
    except (FileNotFoundError, ValueError):
        settings = HandoffSettings(
            session_window_hours=DEFAULT_SESSION_WINDOW_HOURS,
            require_design_note=DEFAULT_REQUIRE_DESIGN_NOTE,
        )

    # A bad list exempts nobody, and the notice says so: orientation renders, the close refuses (SEL-400).
    by_code, unused_list = frozenset(), ""
    try:
        by_code = code_actors(load_project_config(root))
    except FileNotFoundError:
        pass  # no seldon.yaml, so no list
    except ValueError as exc:
        unused_list = f" Every actor but `cc` was counted, because {exc}."

    # AD-030 C7: the node form of the check when a graph is reachable, the filesystem form when
    # it is not. `seldon go` degrades rather than failing on an unreachable database everywhere
    # else, and an orientation that refused to render because Neo4j was down would be worse than
    # one that reports the weaker check.
    driver, database = None, None
    try:
        config = load_project_config(root)
        driver = get_neo4j_driver(config)
        database = config["neo4j"]["database"]
    except Exception:
        driver, database = None, None

    try:
        window = previous_session_window(root, settings)
        if window is None:
            return None
        verdict = check_r9(root, window, events_in_window(root, window), driver, database, by_code)
    except (OSError, DuplicateEventError):
        return None
    except Exception:
        # A graph-side failure must not silence the filesystem form of the check.
        try:
            window = previous_session_window(root, settings)
            if window is None:
                return None
            verdict = check_r9(root, window, events_in_window(root, window), code_actors=by_code)
        except (OSError, DuplicateEventError):
            return None
    finally:
        if driver is not None:
            driver.close()

    if not verdict.violated:
        return None

    ids = ", ".join(f"`{tid[:8]}`" for tid in verdict.gated_task_ids)
    left_out = "filings"
    if by_code:
        left_out += " and tasks filed by code (" + ", ".join(f"`{name}`" for name in sorted(by_code)) + ")"
    return (
        f"**⚠ {R9_PREVIOUS_SESSION_NOTICE}** "
        f"It filed {len(verdict.gated_task_ids)} task(s) itself ({ids}), leaving out {left_out}, and wrote "
        "no file under `docs/design/`. The rulings those tasks implement are "
        f"not addressable; establish them before acting on the tasks.{unused_list}"
    )


def _get_handoff_reconciliation(project_dir: str, handoff_text: str,
                                bounds: Optional[ListingBounds] = None) -> Optional[str]:
    """Query completed CC tasks and annotate any mentioned in the handoff.

    Returns a markdown reconciliation section, or None if nothing to annotate.
    """
    try:
        config = load_project_config(project_dir)
        driver = get_neo4j_driver(config)
        database = config["neo4j"]["database"]

        try:
            with driver.session(database=database) as session:
                records = session.run(
                    "MATCH (t:Artifact:ResearchTask) "
                    "WHERE t.source_file STARTS WITH 'cc_tasks/' AND t.state = 'completed' "
                    "RETURN t.source_file AS source_file, t.completed_at AS completed_at, "
                    "t.name AS name"
                ).data()
        finally:
            driver.close()

        matches = []
        for r in records:
            source_file = r.get("source_file", "")
            filename = Path(source_file).name
            if filename in handoff_text or source_file in handoff_text:
                completed_at = r.get("completed_at", "")[:19] if r.get("completed_at") else "?"
                matches.append(f"- ✓ {source_file} — COMPLETED [{completed_at}Z]")

        if not matches:
            return None

        lines = ["### Handoff Reconciliation (from graph)", ""]
        lines.extend((bounds or ListingBounds()).bound("handoff_reconciliation", matches))
        return "\n".join(lines)

    except Exception:
        return None


#: SEL-253: a chain holding a task in one of these states is listed before one that does not, so a bound keeps the
#: chains work is moving or stuck on.
_URGENT_CHAIN_STATES = ("blocked", "in_progress")


def _chain_urgency(chain, states: dict) -> int:
    """0 for a chain with a blocked or running member, 1 for one with any other open member, 2 for the rest."""
    member_states = {states.get(n) for n in getattr(chain, "nodes", [])}
    if member_states & set(_URGENT_CHAIN_STATES):
        return 0
    return 1 if member_states & {"proposed", "accepted"} else 2


def _format_precedence(precedence_data: dict, bounds: Optional[ListingBounds] = None) -> list[str]:
    """Format the AD-029 `precedes` view: what is ready, and what waits on what.

    Placed directly after open tasks because it answers the question an
    orienting agent asks next: of these open tasks, which one may I start?

    Args:
        precedence_data: The `precedence` block of the briefing data, as
            assembled by `seldon.core.precedence.precedence_view`. An empty dict
            (a project whose graph predates AD-029) renders nothing.

    Returns:
        Markdown lines, or an empty list when there is no precedence data.
    """
    if not precedence_data:
        return []
    bounds = bounds or ListingBounds()

    states = precedence_data.get("states", {})
    descriptions = precedence_data.get("descriptions", {})
    ready = precedence_data.get("ready", [])
    chains = precedence_data.get("chains", [])

    lines = ["", f"**Next ready:** {len(ready)}"]
    if ready:
        lines.extend(bounds.bound("next_ready", [
            f"- {render_node(task_id, states)} {(descriptions.get(task_id) or '')[:80]}" for task_id in ready]))
    else:
        lines.append("- (none — every open task waits on a predecessor)")

    lines.append("")
    lines.append(f"**Chains:** {len(chains)}")
    rows, shown = [], []
    for chain in sorted(chains, key=lambda c: _chain_urgency(c, states)):    # stable: the view's order within a rank
        rendered = chain_lines(chain, states, descriptions)
        inner = [f"    - {line}" for line in rendered[1:]]
        rows.append([f"- {rendered[0]}", *inner])
        shown.append([f"- {rendered[0]}", *bounds.cut_within("chain_lines", inner, "chains", "    ")])
    lines.extend(bounds.bound("chains", rows, shown))

    # AD-038-R8: waits on tasks in other projects' graphs, with each target's state as of this call.
    external = precedence_data.get("external") or {}
    if external:
        from seldon.core.cross_project import render
        ext_states = precedence_data.get("external_states") or {}
        lines.append("")
        lines.append(f"**Waits on other projects:** {sum(len(v) for v in external.values())}")
        rows = []
        for task_id, targets in external.items():
            for q in targets:
                st = ext_states.get(q)
                label = (st.name or (st.description or "")[:60]) if st and not st.error and not st.missing else ""
                # A target that could not be read, or is missing, is the one to look at: it sorts first.
                unread = 0 if st is None or getattr(st, "error", None) or getattr(st, "missing", False) else 1
                rows.append((unread, f"- {render_node(task_id, states)} ⇢ {render(q, st)} {label}".rstrip()))
        lines.extend(bounds.bound("waits_on_other_projects", [r for _, r in sorted(rows, key=lambda r: r[0])]))
    return lines


#: SEL-253: open tasks are listed in this order of state, so a bound keeps the stuck and the running first.
_OPEN_TASK_ORDER = {"blocked": 0, "in_progress": 1, "accepted": 2, "proposed": 3}


def _format_project_state(briefing_data: dict, bounds: Optional[ListingBounds] = None) -> str:
    """Format briefing data dict into a markdown project state section. `bounds` None prints every row."""
    bounds = bounds or ListingBounds()
    open_tasks = briefing_data["open_tasks"]
    stale = briefing_data["stale_artifacts"]
    incomplete = briefing_data["incomplete_provenance"]
    docs = briefing_data["docs_health"]
    stats = briefing_data["graph_stats"]

    lines = ["## Project State", ""]
    lines.append(f"**Open Tasks:** {len(open_tasks)}")
    ordered = sorted(open_tasks, key=lambda t: _OPEN_TASK_ORDER.get(t.get("state"), len(_OPEN_TASK_ORDER)))
    lines.extend(bounds.bound("open_tasks", [
        f"- [{t.get('state', '?')}] {(t.get('description') or '')[:80]}" for t in ordered]))

    lines.extend(_format_precedence(briefing_data.get("precedence") or {}, bounds))

    lines.append("")
    # The UNDECIDED set, the same one `seldon verify` warns on and `seldon status` prints —
    # one predicate, in `seldon.core.staleness`. A withdrawal and a supersession that resolves
    # are decisions, counted on their own line so a reader can tell a record from a drift.
    lines.append(f"**Stale Artifacts:** {len(stale)}")
    lines.extend(bounds.bound("stale_artifacts", [
        f"- {r.get('artifact_id', '?')[:8]}...  {r.get('value', '?')} {r.get('units', '')}  "
        f"{r.get('description', '')}  [{r.get('_undecided_reason', '')}]" for r in stale]))
    decided = briefing_data.get("stale_decided") or {"withdrawn": [], "superseded": []}
    if decided["withdrawn"] or decided["superseded"]:
        lines.append(f"**Decided, not drifted:** {len(decided['withdrawn'])} withdrawn, "
                     f"{len(decided['superseded'])} superseded")

    lines.append("")
    lines.append(f"**Incomplete Provenance:** {len(incomplete)}")
    lines.extend(bounds.bound("incomplete_provenance", [
        f"- {r.get('artifact_id', '?')[:8]}...  value={r.get('value', '?')}  {r.get('description', '')}"
        for r in incomplete]))

    total_a = docs.get("total_artifacts", 0)
    fully_a = docs.get("fully_documented", 0)
    doc_pct = int(fully_a / total_a * 100) if total_a else 0
    lines.append("")
    lines.append(f"**Documentation:** {fully_a}/{total_a} artifacts fully documented ({doc_pct}%)")
    sys_total = docs.get("system_total", 0)
    sys_present = docs.get("system_present", 0)
    if sys_total and sys_present < sys_total:
        sys_pct = int(sys_present / sys_total * 100)
        lines.append(f"**⚠ System properties:** {sys_present}/{sys_total} ({sys_pct}%) — run sync commands")

    open_issues = briefing_data.get("open_issues", [])
    do_now = [i for i in open_issues if i.get("importance") == "high" and i.get("urgency") == "high"]
    issue_count = len(open_issues)
    do_now_count = len(do_now)
    lines.append("")
    lines.append(f"**Open Issues:** {issue_count} ({do_now_count} in DO NOW quadrant)")
    lines.extend(bounds.bound("open_issues", [
        f"- ⚡ [{issue.get('state', '?')}] {issue.get('name', '?')}" for issue in do_now]))

    lines.append("")
    lines.append(
        f"**Graph:** {stats.get('total_nodes', 0)} nodes, "
        f"{stats.get('total_relationships', 0)} relationships"
    )

    return "\n".join(lines)


def _get_agent_roles_section(project_dir: str) -> Optional[str]:
    """Return formatted Agent Roles and Workflows section, or None if unavailable."""
    try:
        config = load_project_config(project_dir)
        driver = get_neo4j_driver(config)
        database = config["neo4j"]["database"]

        try:
            with driver.session(database=database) as session:
                role_records = session.run(
                    "MATCH (r:AgentRole {state: 'active'}) RETURN r ORDER BY r.name"
                ).data()
                roles = [dict(r["r"]) for r in role_records]

                workflow_records = session.run(
                    "MATCH (w:Workflow {state: 'active'}) RETURN w ORDER BY w.name"
                ).data()
                workflows = [dict(r["w"]) for r in workflow_records]

                workflow_roles: dict[str, list[str]] = {}
                for wf in workflows:
                    wf_id = wf["artifact_id"]
                    linked = session.run(
                        "MATCH (w:Workflow {artifact_id: $id})-[:INCLUDES_ROLE]->(r:AgentRole) "
                        "RETURN r.display_name as name ORDER BY r.name",
                        id=wf_id,
                    ).data()
                    workflow_roles[wf_id] = [r["name"] for r in linked]
        finally:
            driver.close()

        if not roles and not workflows:
            return None

        lines: list[str] = []

        if roles:
            lines.append("## Agent Roles")
            lines.append("")
            for role in roles:
                display_name = role.get("display_name") or role.get("name", "Unknown")
                lines.append(f"### {display_name}")
                system_prompt = role.get("system_prompt")
                if system_prompt:
                    lines.append(system_prompt)
                    lines.append("")
                responsibilities = role.get("responsibilities")
                if responsibilities:
                    lines.append(f"**Responsibilities:** {responsibilities}")
                retrieval_profile = role.get("retrieval_profile")
                if retrieval_profile:
                    lines.append(f"**Retrieval:** {retrieval_profile}")
                cli_tools = role.get("cli_tools")
                if cli_tools:
                    lines.append(f"**CLI tools:** {cli_tools}")
                does_not_do = role.get("does_not_do")
                if does_not_do:
                    lines.append(f"**Boundaries:** {does_not_do}")
                lines.append("")

        if workflows:
            lines.append("---")
            lines.append("")
            lines.append("## Workflows")
            lines.append("")
            for wf in workflows:
                display_name = wf.get("display_name") or wf.get("name", "Unknown")
                lines.append(f"### {display_name}")
                trigger = wf.get("trigger")
                if trigger:
                    lines.append(f"**Trigger:** {trigger}")
                wf_id = wf["artifact_id"]
                role_names = workflow_roles.get(wf_id, [])
                if role_names:
                    lines.append(f"**Roles:** {', '.join(role_names)}")
                decomposition_strategy = wf.get("decomposition_strategy")
                if decomposition_strategy:
                    lines.append("**Decomposition:**")
                    lines.append(decomposition_strategy)
                success_criteria = wf.get("success_criteria")
                if success_criteria:
                    lines.append(f"**Success criteria:** {success_criteria}")
                lines.append("")

        # Strip trailing blank lines and return
        while lines and lines[-1] == "":
            lines.pop()

        return "\n".join(lines)

    except Exception:
        return None


def _get_project_state_section(project_dir: str, bounds: Optional[ListingBounds] = None) -> str:
    """Return formatted project state section, degrading gracefully on any error."""
    try:
        from seldon.commands.session import get_briefing_data

        config = load_project_config(project_dir)
        driver = get_neo4j_driver(config)
        database = config["neo4j"]["database"]

        domain_name = config["project"].get("domain", "research")
        domain_yaml = Path(__file__).parent.parent / "domain" / f"{domain_name}.yaml"
        domain_config = load_domain_config(domain_yaml)

        try:
            briefing_data = get_briefing_data(driver, database, domain_config,
                                              project_dir=Path(project_dir), config=config)
        finally:
            driver.close()

        return _format_project_state(briefing_data, bounds)

    except FileNotFoundError:
        return "## Project State\n\n*No seldon.yaml found — project state unavailable.*"
    except Exception:
        return "## Project State\n\n*Seldon graph not available. Project may not be initialized.*"


def _get_handoff_recall_section(project_dir: str, handoff_path: Optional[str]) -> Optional[str]:
    """AD-036-R49 (SEL-178R): `## Recall for this handoff`, the records that bear on the handoff a thread opens from,
    at most `recall.top_n` one-line hits with ids, by code and with no model call (`seldon.core.record_recall`).

    None when no handoff is named or the project has no `recall:` block: then `seldon go` prints exactly what it did
    before. A recall that cannot run is printed as one line saying why, never dropped: `seldon go` must render."""
    if not handoff_path:
        return None
    from seldon.core import prior_art as pa
    from seldon.core import record_recall as RR
    from seldon.core.recall import RecallError
    try:
        config = load_project_config(project_dir)
    except FileNotFoundError:
        return None
    if config.get("recall") is None:
        return None
    heading = "## Recall for this handoff (AD-036-R49)"
    try:
        found = RR.for_handoff(Path(project_dir), config, Path(handoff_path))
    except (RecallError, pa.PriorArtError, OSError) as exc:
        return f"{heading}\n\nRecall could not run: {type(exc).__name__}: {exc}"
    c = found.logged or {}
    unlogged = ("" if not found.logged or c.get("committed") or c.get("reason") in ("nothing_to_commit",
                                                                                      "not_a_work_tree")
                else f"\n  (note: the run's log line was NOT committed: {c.get('reason')})")
    return f"{heading}\n\n{RR.render(found, 'Records')}{unlogged}"


def _get_register_notice(project_dir: str) -> Optional[str]:
    """AD-033-R13 (SEL-033): the `## Decision register` section when the project declares no `decisions:` block,
    else None. hazbrief-mcp's `seldon go` reported its state on every session for twenty days and never this.
    Never raises: `seldon go` renders with no seldon.yaml."""
    from seldon.core import decisions as dr
    try:
        config = load_project_config(project_dir)
    except FileNotFoundError:
        return None
    notice = dr.register_notice(config)
    if notice is None:
        return None
    return f"## Decision register\n\n**⚠ {notice}.** To fix: {dr.NO_REGISTER_REMEDY}."


def _get_store_lock_notice(project_dir: str) -> Optional[str]:
    """A notice when the dispatcher pass holding the lease runs store write-path code that is no longer on disk, so it
    appends with older code than AD-034-R43 and R44 describe (SEL-081, REVIEW-005 F-05). The MCP server is not such a
    process: every tool runs in a fresh child on the checkout's code (AD-038-R3, MCP-001), so the server itself
    appends nothing. None when there is no live holder or it is current. Never raises: `seldon go` must render.

    SEL-101 (REVIEW-008 F-14): "no longer on disk" is the digest the lease recorded at acquire (`events.store_code`)
    against a digest of the same files now, not the lease's `acquired_at` against this process's files' mtimes, which
    a checkout touching them, or `go` run from a worktree, made false. A live holder that recorded no digest runs code
    from before SEL-101, so older than this. F-10: the remedy is printed as the operator's step, with what it ends."""
    from seldon.core import dispatch as D
    from seldon.core.events import store_code
    try:
        cfg = D.load_dispatch_config(Path(project_dir))
        lease = D.read_lease(D.config_path(Path(project_dir), cfg["lease_file"]))
        pid, acquired = lease.get("pid"), lease.get("acquired_at")
        if not lease.get("holder") or not isinstance(pid, int) or not acquired:
            return None
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return None
        except PermissionError:
            pass
        recorded = lease.get("store_code")
        if isinstance(recorded, dict) and isinstance(recorded.get("files"), list) and recorded.get("digest"):
            if store_code(recorded["files"])["digest"] == recorded["digest"]:
                return None
            why = "runs event store write-path code that has changed on disk since it started"
        else:
            why = "recorded no digest of its event store write-path code, so it runs code from before SEL-101"
    except Exception as exc:                                        # noqa: BLE001 -- reported in the briefing
        return f"## Event store lock\n\n**⚠ the lease holder could not be checked against the store's code:** {exc}"
    label = cfg.get("launchd_label") or "<dispatch.launchd_label>"
    return (f"## Event store lock\n\n**⚠ The dispatcher pass holding the lease (pid {pid}, since {acquired}) {why}.** "
            f"Until it ends, it and the supervisors it started append with the older code, not under "
            f"AD-034-R43/R44's lock as written now. It ends with its pass; nothing needs doing for that.\n\n"
            f"This is the operator's step, not an agent's: a dispatched or interactive agent reading this must not run "
            f"it. To end the holder sooner, the operator runs `launchctl kickstart -k gui/$(id -u)/{label}`, which "
            f"ends the running pass, the dispatched session it supervises and that session's in-flight work, and "
            f"starts a new pass.")


def _get_own_graph_notice(project_dir: str) -> Optional[str]:
    """AD-036-R27 (SEL-039): the `## Prior-art own graphs` section when the project has a graph of its own that the
    prior-art graph arm cannot read, so its graph searches never reach its own literature; else None. Never
    raises: `seldon go` renders with no seldon.yaml, and a malformed prior_art block is `seldon verify`'s to fail."""
    from seldon.core import prior_art as pa
    try:
        config = load_project_config(project_dir)
    except FileNotFoundError:
        return None
    try:
        notice = pa.own_graph_notice(Path(project_dir), config)
    except pa.PriorArtError as exc:
        return f"## Prior-art own graphs\n\n**⚠ not checked: the prior_art block: {exc}**"
    if notice is None:
        return None
    return (f"## Prior-art own graphs\n\n**⚠ {notice}.** To fix: build and serve the graph's index "
            f"(squiddy `index`), or declare `prior_art.own_graphs` naming the graphs to search (AD-036-R25).")


#: Open task states, for the backlog's list of tasks filed against graph hits with no `**Prior art:**` line.
_OPEN_TASK_STATES = ("proposed", "accepted", "in_progress", "blocked")


def _open_task_ids(project_dir: str, ids: list) -> Optional[set]:
    """Which of `ids` are open tasks in the graph; None when the graph cannot be read (the caller says so)."""
    if not ids:
        return set()
    try:
        config = load_project_config(project_dir)
        driver = get_neo4j_driver(config)
    except Exception:                                               # noqa: BLE001 -- reported in the briefing
        return None
    try:
        q = ("MATCH (t:ResearchTask) WHERE t.artifact_id IN $ids AND t.state IN $states "
             "RETURN t.artifact_id AS id")
        with driver.session(database=config["neo4j"]["database"]) as s:
            return {r["id"] for r in s.run(q, ids=ids, states=list(_OPEN_TASK_STATES))}
    except Exception:                                               # noqa: BLE001 -- reported in the briefing
        return None
    finally:
        driver.close()


def _get_prior_art_backlog_section(project_dir: str, bounds: Optional[ListingBounds] = None) -> Optional[str]:
    """SEL-130 (AD-036-R45, R47): the `## Prior-art backlog` section: the notes without a passing verdict (listed,
    holding nothing; each corrected when next amended or by backlog work) and the open tasks filed against graph hits
    with no `**Prior art:**` line. None when there are neither. Never raises: a read that fails is said in the
    section."""
    from seldon.core import filing_look as FL
    from seldon.core import prior_art as pa
    bounds = bounds or ListingBounds()
    try:
        config = load_project_config(project_dir)
    except FileNotFoundError:
        return None
    lines = []
    try:
        notes = pa.unverified_notes(Path(project_dir), config)
    except (pa.PriorArtError, OSError) as exc:
        lines.append(f"**⚠ the notes were not read:** {exc}")
        notes = []
    if notes:
        lines.append(f"{len(notes)} note famil{'y' if len(notes) == 1 else 'ies'} without a passing prior-art verdict "
                     f"for current bytes. Nothing is held on them (AD-036-R44); each is corrected when next amended, "
                     f"or by backlog work (AD-036-R45):")
        rows = []
        for n in sorted(notes, key=lambda n: 0 if n["recorded"] else 1):    # a recorded FAIL before no verdict
            via = [m for m in n["members"] if m != n["family"]]       # a member with no base is judged as itself
            members = f" (via {', '.join(Path(m).name for m in via)})" if via else ""
            state = "FAIL" if n["recorded"] else "no verdict"
            rows.append(f"- `{n['family']}`{members}: {state}: {' '.join(n['why'].split())[:240]}")
        lines.extend(bounds.bound("prior_art_notes", rows))
    try:
        unanswered = FL.unanswered(Path(project_dir))
    except Exception as exc:                                        # noqa: BLE001 -- reported in the briefing
        lines.append(f"**⚠ the filing looks were not read:** {type(exc).__name__}: {exc}")
        unanswered = []
    if unanswered:
        open_ids = _open_task_ids(project_dir, [u["task_id"] for u in unanswered])
        shown = unanswered if open_ids is None else [u for u in unanswered if u["task_id"] in open_ids]
        if shown:
            lines.append("")
            lines.append(f"{len(shown)} task(s) filed against graph hits with no `**Prior art:**` line saying why "
                         f"they go ahead (AD-036-R47; nothing is refused for it)"
                         + (" (task states not read: the graph is unavailable)" if open_ids is None else "") + ":")
            lines.extend(bounds.bound("prior_art_unanswered", [
                f"- `{u['source_file']}` ({u['task_id'][:8]}): {u['hits']} hit(s)" for u in shown]))
            # SEL-168R (filing 7e62621f): REVIEW-011-F1 gained its line on this listing's advice, by an edit of the
            # registered file, and its merge was refused `spec_modified` at 7,091 s. The listing says the safe route.
            lines.append(f"  {FL.ADD_LATER}")
    if not lines:
        return None
    return "## Prior-art backlog\n\n" + "\n".join(lines)


GATE_PROFILES: dict[str, dict] = {
    "academic_paper": {
        "gates": ["content_audit", "practitioner_stress_test", "bloom_depth_check", "secondary_sweep", "cascade_results", "review_synthesis"],
        "skipped": [],
    },
    "book_chapter": {
        "gates": ["content_audit", "practitioner_stress_test", "bloom_depth_check", "secondary_sweep", "cascade_results", "review_synthesis"],
        "skipped": [],
    },
    "policy_brief": {
        "gates": ["content_audit", "practitioner_stress_test", "secondary_sweep", "cascade_results", "review_synthesis"],
        "skipped": ["bloom_depth_check"],
    },
    "blog_post": {
        "gates": ["content_audit", "practitioner_stress_test", "secondary_sweep", "cascade_results", "review_synthesis"],
        "skipped": ["bloom_depth_check"],
    },
    "course_handout": {
        "gates": ["content_audit", "practitioner_stress_test", "bloom_depth_check", "secondary_sweep", "cascade_results", "review_synthesis"],
        "skipped": [],
    },
}


_VERDICT_SEVERITY = {
    "needs_revision": 0,
    "conditional_pass": 1,
    "conditionally_ready": 2,
    "clean": 3,
    "ready_to_ship": 4,
    "ready_for_submission": 4,
}


def _extract_verdict(manifest: dict) -> str:
    """Extract the run-level verdict from a run_manifest dict.

    Checks in priority order:
    1. Top-level ``verdict`` or ``overall_verdict``
    2. ``paper_status`` (semantic status field used by some runs)
    3. ``delta_summary.verdict`` (overall summary for delta runs)
    4. Worst-case aggregate across ``chapters_audited[N].verdict``
    5. ``"unknown"`` if nothing found
    """
    # 1. Top-level canonical fields
    for key in ("verdict", "overall_verdict"):
        v = manifest.get(key)
        if v and isinstance(v, str):
            return v

    # 2. paper_status (semantic equivalent used by some manifests)
    v = manifest.get("paper_status")
    if v and isinstance(v, str):
        return v

    # 3. delta_summary.verdict
    delta = manifest.get("delta_summary")
    if isinstance(delta, dict):
        v = delta.get("verdict")
        if v and isinstance(v, str):
            return v

    # 4. Aggregate across chapters_audited per-chapter verdicts (worst-case)
    chapters = manifest.get("chapters_audited", [])
    if isinstance(chapters, list) and chapters:
        chapter_verdicts = [
            c.get("verdict") for c in chapters
            if isinstance(c, dict) and c.get("verdict")
        ]
        if chapter_verdicts:
            # Return the worst verdict by severity rank (lowest score = worst)
            return min(
                chapter_verdicts,
                key=lambda v: _VERDICT_SEVERITY.get(v, 99),
            )

    return "unknown"


def _get_pipeline_section(project_dir: str) -> Optional[str]:
    """Return Audit Pipeline section for seldon go output, or None on error."""
    try:
        import yaml

        seldon_yaml = Path(project_dir) / "seldon.yaml"
        if not seldon_yaml.exists():
            return None

        with open(seldon_yaml) as f:
            config = yaml.safe_load(f)

        review_cfg = config.get("review", {}) or {}
        doc_type = review_cfg.get("document_type")

        lines = ["## Audit Pipeline", ""]

        if not doc_type:
            lines.append("**Not configured.** Add `review.document_type` to seldon.yaml to enable.")
            return "\n".join(lines)

        lines.append(f"**Document type:** {doc_type}")

        profile = GATE_PROFILES.get(doc_type)
        if profile:
            lines.append(f"**Gates:** {', '.join(profile['gates'])}")
            if profile["skipped"]:
                lines.append(f"**Skipped gates:** {', '.join(profile['skipped'])} ({doc_type})")
        else:
            lines.append(f"**Gates:** *(unknown profile for '{doc_type}' — update GATE_PROFILES)*")

        # Agent definitions
        agents_dir = Path(project_dir) / ".claude" / "agents"
        auditor_ok = (agents_dir / "auditor.md").exists()
        cascade_ok = (agents_dir / "cascade-checker.md").exists()
        auditor_sym = "✓" if auditor_ok else "✗"
        cascade_sym = "✓" if cascade_ok else "✗"
        agent_line = f"**Agent definitions:** auditor.md {auditor_sym}, cascade-checker.md {cascade_sym}"
        if not auditor_ok or not cascade_ok:
            agent_line += " — see docs/conventions/audit_pipeline.md §7"
        lines.append(agent_line)

        # Latest audit run
        audits_dir = Path(project_dir) / "audits"
        if audits_dir.is_dir():
            run_dirs = sorted(
                [d for d in audits_dir.iterdir() if d.is_dir() and d.name.startswith("run-")],
                key=lambda d: d.name,
            )
            if run_dirs:
                latest = run_dirs[-1]
                manifest_path = latest / "run_manifest.yaml"
                verdict = "unknown"
                if manifest_path.exists():
                    with open(manifest_path) as f:
                        manifest = yaml.safe_load(f) or {}
                    verdict = _extract_verdict(manifest)
                lines.append(f"**Last run:** {latest.name} — verdict: {verdict}")
            else:
                lines.append("**Last run:** *(none)*")
        else:
            lines.append("**Last run:** *(audits/ not found)*")

        return "\n".join(lines)

    except Exception:
        return None


def _dispatch_state(project_dir: str) -> dict:
    """`seldon.core.dispatch.dispatch_state`, never raising: `seldon go` must render when the
    config is broken, and a broken config is itself an `off` with its reason."""
    from seldon.core import dispatch as D
    try:
        return D.dispatch_state(Path(project_dir))
    except Exception as exc:                                        # noqa: BLE001
        return {"on": False, "why": f"dispatch state unreadable: {type(exc).__name__}: {exc}"}


def _get_dispatch_line(project_dir: str) -> str:
    """`dispatch: on|off`, from state, so a Desktop session knows whether a registered task
    launches by itself or needs a pasted line (SEL-005, AD-036 section 6.2)."""
    st = _dispatch_state(project_dir)
    return f"**dispatch: {'on' if st['on'] else 'off'}** ({st['why']})"


#: The dispatched-session protocol's three lines (QC-002 Part D; docs/conventions/dispatched_session_protocol.md),
#: printed by `seldon go` in a Claude Code session, which is where a dispatched session reads its orientation.
SESSION_PROTOCOL_LINES = (
    "1. At each Part boundary: `seldon dispatch part-complete --part <name>` (records tokens and the Part; the "
    "dispatcher runs the Part's `check:` criteria). Exit 3 means a stop is written: write the RESULT and end.",
    "2. After the first unit of a loop the task marks `**First article:**`: `seldon dispatch first-article --loop "
    "<name> --output <path>`, and continue the loop only on exit 0.",
    "3. At every other loop boundary: `seldon dispatch boundary`. Exit 3 means halt: `andon_halted` is written.",
)


def _in_claude_code_session() -> bool:
    """Claude Code sets `CLAUDECODE=1` in every session's environment, dispatched or interactive."""
    return os.environ.get("CLAUDECODE") == "1"


def _open_huddles(project_dir: str) -> list:
    """AD-037-R6 (d): huddles a station, the session or the operator opened and nobody has closed with a cause and
    a gate (FC-29). Read from the event log, like the dispatcher section, so it renders without Neo4j."""
    from seldon.core import stations as S
    from seldon.core.events import read_events
    try:
        return S.open_huddles(read_events(Path(project_dir)))
    except Exception as exc:                                        # noqa: BLE001
        return [{"huddle_id": "?", "task_id": None, "reading": f"huddles unreadable: {type(exc).__name__}: {exc}"}]


def _get_stations_section(project_dir: str, bounds: Optional[ListingBounds] = None) -> Optional[str]:
    """Open huddles, and in a Claude Code session the protocol's three lines. None when there is neither."""
    bounds = bounds or ListingBounds()
    lines = []
    huddles = _open_huddles(project_dir)
    if huddles:
        lines.append(f"**Open huddles ({len(huddles)})** (close: `seldon dispatch huddle <task> --id <id> "
                     f"--cause <c> --gate <g>`):")
        # Newest first: the log's order is oldest first.
        lines.extend(bounds.bound("open_huddles", [
            f"- {str(h.get('huddle_id'))[:8]} task {str(h.get('task_id'))[:8]} "
            f"({h.get('opened_by')}, {h.get('opened_at', '')}): {h.get('reading')}" for h in reversed(huddles)]))
    if _in_claude_code_session():
        if lines:
            lines.append("")
        lines.append("**Dispatched-session protocol** (AD-037-R6):")
        lines.extend(SESSION_PROTOCOL_LINES)
    return "\n".join(lines) if lines else None


#: A task in one of these states has been closed since its finish, so a failed finish of it is history, not urgent.
_CLOSED_TASK_STATES = ("completed", "superseded", "cancelled", "withdrawn", "discarded")


def _dispatch_row_urgency(p: dict, state: str) -> int:
    """0 for a task now blocked or failed, or whose last finish failed and which nobody has closed since; 1 for the
    rest (SEL-253: a bound keeps these first)."""
    if state in ("blocked", "failed"):
        return 0
    failed_finish = not p.get("ok") or not p.get("result_present")
    return 0 if failed_finish and state not in _CLOSED_TASK_STATES else 1


def _get_dispatch_section(project_dir: str, bounds: Optional[ListingBounds] = None) -> Optional[str]:
    """Return the Dispatcher section for `seldon go`, or None when a project has no dispatcher.

    DN-006 decision 8's implementing task, decision 5. This is **operator touchpoint 4** for the
    automated path — incident notification, informational, never an approval step. A launch the
    dispatcher blocked is seen the next time a Desktop thread opens, with its log path beside
    it, and nothing else notifies anyone. That is the whole notification design: no mail, no
    push, no interruption; the next person to look is told.

    Read from the **event log**, not the graph: `seldon go` degrades gracefully when Neo4j is
    down, and a brief that loses the dispatcher's state exactly when the machine is unhealthy
    would be missing at the only moment it mattered. The cadence rows are read from disk for
    the same reason.
    """
    try:
        import yaml

        from seldon.core import cadence as C
        from seldon.core import dispatch as D
        from seldon.core.events import read_events

        bounds = bounds or ListingBounds()
        seldon_yaml = Path(project_dir) / "seldon.yaml"
        if not seldon_yaml.exists():
            return None
        with open(seldon_yaml) as f:
            config = yaml.safe_load(f) or {}
        if not config.get("dispatch"):
            return None
        root = Path(project_dir)
        cfg = D.load_dispatch_config(root, config)

        lines = ["## Dispatcher", ""]
        stop = D.config_path(root, cfg["stop_file"])
        lines.append(
            f"**Enabled:** {cfg['enabled']}"
            + ("  **STOP FILE PRESENT**" if stop.exists() else "")
        )
        lease = D.read_lease(D.config_path(root, cfg["lease_file"]))
        if lease and lease.get("holder"):
            alive = isinstance(lease.get("pid"), int) and D.pid_alive(lease["pid"])
            lines.append(
                f"**Lease:** {lease.get('holder')} (holder "
                f"{'alive' if alive else 'GONE — `seldon dispatch lease reap`'})"
                f"{', task ' + str(lease['task']) if lease.get('task') else ''}"
            )
        else:
            # A lease file with no holder is a lease that was RELEASED, not one whose holder
            # died. Reporting the second would tell the operator to reap a healthy lease after
            # every ordinary pass — twelve times an hour — and an operator trained to reap on
            # sight will reap a real one without looking.
            released = (lease or {}).get("released_at")
            lines.append("**Lease:** free" + (f" (last released {released})" if released else ""))
        # SEL-004 (AD-034): one lease per worktree task. Only HELD ones are listed; a released
        # worktree lease is a finished task, and the finish is on the log.
        for wl in D.worktree_leases(root, cfg):
            if not wl["held"]:
                continue
            b = wl["body"]
            lines.append(
                f"**Worktree:** {wl['stem']} {b.get('worktree')} on {b.get('branch')}, "
                f"supervisor {b.get('holder')} ("
                + ("alive" if wl["alive"]
                   else f"GONE — `seldon dispatch lease reap --task {wl['stem']}`") + ")")

        # SEL-041 (AD-034-R36): the gate's tiers, its last run, and its warnings (never a failure).
        from seldon.core import gate_plan as GP
        gcfg = cfg[GP.CONFIG_KEY]
        gate_events = read_events(root)
        gate_runs = GP.runs(gate_events)
        last_gate = (gate_runs[-1].get("payload") or {}) if gate_runs else None
        # SEL-232 (AD-034-R67, factory filing `c9b931e4`): while the dispatcher is on and main declares neither key, the
        # line is a warning that says what will be blocked and what clears it, not a description.
        no_gate = D.no_merge_gate_line(cfg) if cfg["enabled"] else None
        if no_gate:
            lines.append(f"**Gate: WARNING** {no_gate}")
        lines.append(
            "**Gate:** "
            + (f"{len(gcfg['slices'])} slice(s), full every {gcfg['full_every_s']:g} s" if GP.declared(gcfg)
               else ("full only, no slices" if cfg["gate_command"] else "no gate command"))
            + (f"; last run {last_gate.get('tier')} {last_gate.get('outcome')} in "
               f"{float(last_gate.get('seconds') or 0):.0f} s ({last_gate.get('reason')})" if last_gate
               else "; no gate run recorded yet"))
        for w in GP.warnings(gcfg, cfg["gate_command"], gate_events, lane=cfg.get("coordination_lane")):
            lines.append(f"**Gate warning:** {w}")
        # SEL-055 (AD-034-R39): a red scheduled run on main closes the merges that can change a test; say so here.
        red = GP.main_red(gate_events) if GP.declared(gcfg) else None
        if red is not None:
            rp = red.get("payload") or {}
            lines.append(f"**Main is RED:** the scheduled full gate at {red.get('timestamp')} on "
                         f"{str(rp.get('commit'))[:12]} was {rp.get('outcome')}"
                         + (f" ({', '.join((rp.get('failed_files') or [])[:5])})" if rp.get("failed_files") else "")
                         + "; merges that select a test run these files until a fix passes them (AD-034-R39); "
                           "`seldon gate main` re-runs it")

        # DESK-001 Part B step 5: what the LAST pass refused, by candidate and criterion, with the
        # dirt it named. `Lease: free` alone said nothing while one untracked note held the queue
        # for 14 hours (2026-10-14); a blocked queue is visible at orientation now.
        try:
            last = D.read_last_pass(root, cfg)
        except (OSError, ValueError) as exc:
            lines.append(f"**Last pass:** unreadable ({type(exc).__name__}: {exc})")
        else:
            if last is None:
                lines.append("**Last pass:** *(no pass has recorded its refusals yet)*")
            elif not last.get("refused"):
                lines.append(f"**Last pass:** {last.get('at')}: {last.get('candidates', 0)} "
                             f"candidate(s), none refused")
            else:
                lines.append(f"**Last pass:** {last.get('at')}: {len(last['refused'])} of "
                             f"{last.get('candidates', 0)} candidate(s) refused:")
                lines.append("```")
                lines.extend(bounds.bound("last_pass_refusals",
                                          [line.rstrip() for line in last.get("lines") or []]))
                lines.append("```")

        # One row per task the dispatcher has finished, newest last, with the three facts the
        # finish check turned on: exit code, RESULT present, and the state the graph showed.
        # The row reports the task's CURRENT state, replayed from `artifact_state_changed` on
        # this same log (the graph is a projection of it, so this is the graph's state without
        # needing the graph). `graph_state_observed` is only what the dispatcher saw at finish;
        # another actor may have moved the task since, and a brief that prints the finish-time
        # state lists a completed task as blocked (the `c609b1e1` case,
        # ai-readiness-kg/cc_tasks/2026-09-16_neo4j_fixture_fails_not_skips.md decision 4).
        finished, blocked, current = {}, {}, {}
        for ev in read_events(root):
            t = ev.get("event_type")
            p = ev.get("payload", {})
            if t == "artifact_state_changed":
                current[p.get("artifact_id")] = p.get("to_state")
            elif t == D.EVENT_FINISHED:
                finished[p.get("task_id")] = p
                if not p.get("ok"):
                    blocked[p.get("task_id")] = p
            elif t == D.EVENT_LAUNCHED:
                blocked.pop(p.get("task_id"), None)
        # A failed finish stays on the blocked list unless the log shows the task has since
        # left `blocked`. An unknown state (no transition on the log) is not a resolved one.
        blocked = {tid: p for tid, p in blocked.items()
                   if current.get(tid) in (None, "blocked")}
        if finished:
            lines.append("")
            lines.append(f"**Last dispatch per task:** {len(finished)} (failed first, then newest first)")
            rows = []
            # `finished` is in log order, oldest first; reversed, a stable sort on urgency gives failed-then-newest.
            for tid, p in reversed(list(finished.items())):
                state = current.get(tid) or "unknown"
                observed = p.get("graph_state_observed")
                at_finish = f" (at finish: {observed})" if observed != state else ""
                rows.append((_dispatch_row_urgency(p, state),
                             f"- `{(tid or '?')[:8]}` exit={p.get('exit_code')} "
                             f"result={'yes' if p.get('result_present') else 'NO'} "
                             f"state={state}{at_finish} — `{p.get('log_path')}`"))
            lines.extend(bounds.bound("last_dispatch", [r for _, r in sorted(rows, key=lambda r: r[0])]))
        else:
            lines.append("**Last dispatch per task:** *(the dispatcher has launched nothing)*")
        if blocked:
            lines.append("")
            lines.append("**Blocked by the dispatcher — read the log before re-queueing:**")
            lines.extend(bounds.bound("blocked_by_dispatcher", [
                f"- `{(tid or '?')[:8]}` exit={p.get('exit_code')} state={current.get(tid) or 'unknown'} "
                f"— `{p.get('log_path')}`" for tid, p in reversed(list(blocked.items()))]))

        for entry in cfg.get("cadence") or []:
            row = C.evaluate_entry(root, entry, datetime.now(timezone.utc))
            if row["before_start"]:
                served = f"not due (before start_period {row['start_period']})"
            else:
                served = row["instance"] or (
                    "**DUE, no instance**" if row["due"] else "not due")
            lines.append("")
            lines.append(f"**Cadence `{row['cadence']}`:** period {row['period']}, due "
                         f"{row['due_at']} → {served}")
            lines.append(f"  Next: {', '.join(row['next_due'])}")
        return "\n".join(lines)
    except Exception:
        return None


def _get_moving_line(project_dir: str) -> str:
    """TRIAGE-001 Part B: the `Moving:` line, printed first. Never raises: `seldon go` must render
    when the graph is down, and an unreadable count says so instead of printing a number."""
    from seldon.core.moving import moving_line, project_moving
    try:
        return moving_line(project_moving(project_dir))
    except FileNotFoundError:
        return "Moving: unavailable (no seldon.yaml)."
    except Exception as exc:                                        # noqa: BLE001
        return f"Moving: unavailable ({type(exc).__name__}: {exc})."


def _resolve_project_dir(project_dir: str) -> str:
    """Resolve project_dir, falling back to SELDON_DEFAULT_PROJECT if project_dir is '.'."""
    if project_dir != ".":
        return project_dir
    env_path = os.environ.get("SELDON_DEFAULT_PROJECT")
    if env_path and (Path(env_path) / "seldon.yaml").exists():
        return env_path
    return project_dir


#: PRUNE-002 Part B step 2: the two context paths, named on the first line of `seldon go`'s output.
CONTEXT_PATH_CLAUDE_CODE = "claude_code"
CONTEXT_PATH_EMBEDDED = "embedded"


def _context_path(in_claude_code: Optional[bool]) -> str:
    """Which path `seldon go` takes for the two CLAUDE.md files.

    Inside Claude Code the CLI has already loaded `~/GitHub/CLAUDE.md` and the project's `CLAUDE.md`, so
    embedding them again sends every session the same bytes twice. A Desktop call (the MCP tool) loads
    neither, so there they are embedded. `in_claude_code=None` reads `CLAUDECODE` from the environment.
    """
    if in_claude_code is None:
        in_claude_code = _in_claude_code_session()
    return CONTEXT_PATH_CLAUDE_CODE if in_claude_code else CONTEXT_PATH_EMBEDDED


def _context_line(path: str) -> str:
    """The sentence that names the path taken, appended to the first line of the output."""
    if path == CONTEXT_PATH_CLAUDE_CODE:
        return ("Context: claude_code (CLAUDECODE=1; the CLI already loaded ~/GitHub/CLAUDE.md and the project "
                "CLAUDE.md, so neither is embedded).")
    return "Context: embedded (not a Claude Code session; both CLAUDE.md files are embedded below)."


def assemble_go_context(
    project_dir: str = ".",
    brief: bool = False,
    handoff_path: Optional[str] = None,
    in_claude_code: Optional[bool] = None,
    bounds: Optional[ListingBounds] = None,
) -> str:
    """Assemble full orientation context for an AI consumer.

    Args:
        project_dir: Project root.
        brief: Skip the system-wide engineering standards, and print one line naming the command reference's
            command in place of the reference (SEL-253).
        bounds: The listings' bounds; None reads the project's (`listing_bounds`). `ListingBounds()` (no caps) is
            the unbounded form `seldon go --listing` uses.
        handoff_path: Read this handoff instead of auto-discovering the newest
            one. This is what makes the resume block that `seldon handoff`
            emits — ``seldon go --brief <absolute handoff path>`` — a runnable
            command: the next thread opens on the handoff it was handed, not on
            whichever file happens to sort last.
        in_claude_code: Whether the caller is a Claude Code session, whose CLI already loaded both
            CLAUDE.md files; None reads `CLAUDECODE` (PRUNE-002 Part B).

    Returns:
        The assembled markdown context.
    """
    project_dir = _resolve_project_dir(project_dir)
    path = _context_path(in_claude_code)
    if bounds is None:
        bounds = listing_bounds(project_dir)
    sections = []

    # Section -1: the records that bear on the named handoff (AD-036-R49), before anything else the brief prints:
    # what is first in a context is what is read (ADDENDUM 26 section 2, "Lost in the Middle").
    handoff_recall = _get_handoff_recall_section(project_dir, handoff_path)
    if handoff_recall is not None:
        sections.append(handoff_recall)

    # Section 0 — what is moving (TRIAGE-001 Part B), first so it is the first thing read; the
    # context path (PRUNE-002 Part B) rides on the same first line.
    sections.append(f"{_get_moving_line(project_dir)} {_context_line(path)}")

    # Section 1 — Role Directive (always)
    sections.append(_ROLE_SECTION)

    # Sections 2 and 3 — the two CLAUDE.md files, only where nothing else loaded them.
    if path == CONTEXT_PATH_EMBEDDED:
        # Section 2 — Engineering Standards (skip if brief=True)
        if not brief:
            contents = _read_system_standards()
            if contents is None:
                sections.append("## Engineering Standards\n\n*System CLAUDE.md not found.*")
            else:
                sections.append(f"## Engineering Standards\n\n{contents}")

        # Section 3 — Project Context, cut at `go.claude_md_chars` (SEL-269)
        sections.append(f"## Project Context\n\n{_project_context(project_dir, bounds)}")

    # Section 4 — Latest Handoff, cut at `go.handoff_chars` (SEL-253); the reconciliation reads the whole of it
    handoff = _read_handoff(project_dir, handoff_path)
    r9_notice = _get_r9_notice(project_dir)
    if handoff is None:
        handoff_section = "## Latest Handoff\n\n*No handoffs found.*"
    else:
        handoff_section = (f"## Latest Handoff\n\n"
                           f"{bounds.cut_handoff(handoff, _handoff_source(project_dir, handoff_path))}")
        handoff_section += _handoff_order_note(project_dir, handoff_path)
        reconciliation = _get_handoff_reconciliation(project_dir, handoff, bounds)
        if reconciliation:
            handoff_section += f"\n\n{reconciliation}"
    if r9_notice:
        handoff_section += f"\n\n{r9_notice}"
    sections.append(handoff_section)

    # Section 5 — Project State
    sections.append(_get_project_state_section(project_dir, bounds))

    # Section 5.1 — a missing decision register (AD-033-R13), only when there is none
    register = _get_register_notice(project_dir)
    if register is not None:
        sections.append(register)

    # Section 5.2 — own graphs the prior-art graph arm cannot read (AD-036-R27), only when there are such
    own_graphs = _get_own_graph_notice(project_dir)
    if own_graphs is not None:
        sections.append(own_graphs)

    # Section 5.25 — notes without a passing verdict and tasks filed against graph hits (SEL-130, AD-036-R45, R47)
    backlog = _get_prior_art_backlog_section(project_dir, bounds)
    if backlog is not None:
        sections.append(backlog)

    # Section 5.3 — a lease holder running the store's older write path (SEL-081 F-05), only when there is one
    store_lock = _get_store_lock_notice(project_dir)
    if store_lock is not None:
        sections.append(store_lock)

    # Section 5.5 — Audit Pipeline
    pipeline = _get_pipeline_section(project_dir)
    if pipeline is not None:
        sections.append(pipeline)

    # Section 5.6 — Dispatcher. The `dispatch: on|off` line is always present (SEL-005); the
    # detail below it only for a project with a `dispatch:` block.
    dispatcher = _get_dispatch_section(project_dir, bounds)
    stations = _get_stations_section(project_dir, bounds)
    sections.append(_get_dispatch_line(project_dir)
                    + (f"\n\n{dispatcher}" if dispatcher is not None else "")
                    + (f"\n\n{stations}" if stations is not None else ""))

    # Section 6 — Agent Roles (optional — omit if no roles exist)
    agent_roles = _get_agent_roles_section(project_dir)
    if agent_roles is not None:
        sections.append(agent_roles)

    # Section 7 — Available Commands: the reference in a full orientation, one line naming its command in a brief
    # (SEL-253: 21,079 characters, the same in every repository's brief, every time).
    sections.append(_commands_pointer() if brief else _available_commands_section())

    # The bounds' own config errors, and the brief's size against its ceiling, on the second line (after `Moving:`),
    # where they are read. The size line names the largest sections, so a brief over its ceiling says what holds it.
    notes = [f"**⚠ go.listing_bounds:** {p}" for p in bounds.problems]
    if bounds.caps is not None and bounds.ceiling_chars is not None:
        size = sum(len(s) for s in sections) + len("\n\n---\n\n") * (len(sections) - 1)
        if size > bounds.ceiling_chars:
            largest = sorted(((len(s), _section_title(s)) for s in sections), reverse=True)[:_CEILING_LARGEST_NAMED]
            notes.append(f"**Brief size:** {size:,} characters, above go.ceiling_chars ({bounds.ceiling_chars:,}); "
                         f"the largest sections: " + "; ".join(f"{t} {n:,}" for n, t in largest) + ".")
    if notes:
        at = 2 if handoff_recall is not None else 1
        sections.insert(at, "\n".join(notes))

    return "\n\n---\n\n".join(sections)


def _section_title(section: str) -> str:
    """A section's name for the size line: its heading, or its first bold label, or its first words."""
    first = section.strip().splitlines()[0] if section.strip() else ""
    return first.lstrip("# ").split("**")[1 if first.startswith("**") else 0].strip(" :")[:60] or "(untitled)"


def listing_names() -> list[str]:
    """Every key `seldon go --listing` takes."""
    return sorted([*(set(DEFAULT_LISTING_BOUNDS) - set(ROW_BOUNDS)), COMMANDS_LISTING, HANDOFF_LISTING,
                   CLAUDE_MD_LISTING])


def listing_text(project_dir: str, key: str, handoff_path: Optional[str] = None, offset: int = 0,
                 limit: Optional[int] = None) -> str:
    """`seldon go --listing <key>`: every line of one listing, unbounded (SEL-253), the command each `N more:` line
    names; `handoff` is the whole handoff the brief cut (the named one, else the newest), and `claude_md` the whole
    project CLAUDE.md (SEL-269). A listing the project has
    no lines in prints a line saying so.

    `offset` and `limit` page it by line, for a listing larger than one tool result (factory's `last_dispatch` was
    148,042 characters whole): a page that stops short of the end says the command for the next page.

    Raises:
        KeyError: `key` names no listing.
        ValueError: `offset` is negative or `limit` is not positive.
    """
    if offset < 0 or (limit is not None and limit < 1):
        raise ValueError(f"offset must be 0 or more and limit 1 or more (got offset={offset}, limit={limit})")
    if key == COMMANDS_LISTING:
        rows = _available_commands_section().splitlines()
    else:
        project_dir = _resolve_project_dir(project_dir)
        if key == HANDOFF_LISTING:
            text = _read_handoff(project_dir, handoff_path)
            if text is None:
                return "*No handoffs found.*"
            rows = text.splitlines()
        elif key == CLAUDE_MD_LISTING:
            text = _read_project_claude_md(project_dir)
            if text is None:
                return "*No CLAUDE.md found in project directory.*"
            rows = text.splitlines()
        elif key not in DEFAULT_LISTING_BOUNDS or key in ROW_BOUNDS:
            raise KeyError(key)
        else:
            unbounded = ListingBounds()
            # No handoff is named here: naming one runs the handoff recall, which commits a log line (AD-036-R49),
            # and a listing is a read. `handoff_reconciliation` is therefore the newest handoff's.
            assemble_go_context(project_dir=project_dir, brief=True, in_claude_code=True, bounds=unbounded)
            rows = unbounded.full.get(key) or []
            if not rows:
                return f"*(listing `{key}`: no rows in this project now)*"
    if offset == 0 and limit is None:
        return "\n".join(rows) if key in (COMMANDS_LISTING, HANDOFF_LISTING, CLAUDE_MD_LISTING) else (
            f"**{key}:** {len(rows)} line(s), unbounded\n\n" + "\n".join(rows))
    end = len(rows) if limit is None else min(len(rows), offset + limit)
    page = rows[offset:end]
    head = f"**{key}:** lines {offset + 1 if page else offset}-{offset + len(page)} of {len(rows)}"
    tail = ([f"\n- next: `seldon go --listing {key} --offset {end} --limit {limit}` (MCP: `seldon_go(listing="
             f"\"{key}\", listing_offset={end}, listing_limit={limit})`)"] if end < len(rows) else [])
    return "\n".join([head, "", *page, *tail])


def assemble_go_context_as_dict(
    project_dir: str = ".",
    brief: bool = False,
    handoff_path: Optional[str] = None,
    in_claude_code: Optional[bool] = None,
) -> dict:
    """Assemble orientation context as a structured dict for JSON output.

    Args:
        project_dir: Project root.
        brief: Skip the system-wide engineering standards.
        handoff_path: Read this handoff instead of the newest one.
        in_claude_code: As for :func:`assemble_go_context`; on the Claude Code path both CLAUDE.md keys are None.

    Returns:
        The orientation context, one key per section.
    """
    project_dir = _resolve_project_dir(project_dir)
    path = _context_path(in_claude_code)
    bounds = listing_bounds(project_dir)
    # Role
    role = _ROLE_SECTION

    # Engineering Standards
    if brief or path == CONTEXT_PATH_CLAUDE_CODE:
        system_standards = None
    else:
        contents = _read_system_standards()
        if contents is None:
            system_standards = "*System CLAUDE.md not found.*"
        else:
            system_standards = contents

    # Project Context, cut at `go.claude_md_chars` as in the text form (SEL-269)
    project_context = None if path == CONTEXT_PATH_CLAUDE_CODE else _project_context(project_dir, bounds)

    # Latest Handoff
    handoff = _read_handoff(project_dir, handoff_path)
    if handoff is None:
        latest_handoff = "*No handoffs found.*"
    else:
        latest_handoff = bounds.cut_handoff(handoff, _handoff_source(project_dir, handoff_path))
        latest_handoff += _handoff_order_note(project_dir, handoff_path)

    # Project State
    project_state = _get_project_state_section(project_dir, bounds)

    # Agent Roles
    agent_roles = _get_agent_roles_section(project_dir)

    # Available Commands: in a brief, the line naming the command that prints them (SEL-253)
    available_commands = _commands_pointer() if brief else _available_commands_section()

    # AD-036-R49: the key is present only when the section is (a named handoff, a `recall:` block), so a call without
    # one returns exactly the keys it did before.
    handoff_recall = _get_handoff_recall_section(project_dir, handoff_path)
    return {
        **({"handoff_recall": handoff_recall} if handoff_recall is not None else {}),
        "moving": _get_moving_line(project_dir),
        "context_path": path,
        "role": role,
        "system_standards": system_standards,
        "project_context": project_context,
        "latest_handoff": latest_handoff,
        "r9_notice": _get_r9_notice(project_dir),
        "project_state": project_state,
        "decision_register": _get_register_notice(project_dir),
        "store_lock": _get_store_lock_notice(project_dir),
        "audit_pipeline": _get_pipeline_section(project_dir),
        "dispatch": _get_dispatch_section(project_dir, bounds),
        "dispatch_state": _dispatch_state(project_dir),
        "open_huddles": _open_huddles(project_dir),
        "agent_roles": agent_roles,
        "available_commands": available_commands,
    }


def portfolio_brief(project_dir: str) -> tuple:
    """`(portfolio, text)`: every repository the project's `portfolio.repositories` lists, read and rendered
    (AD-038-R32 to R35, SEL-044). Reads only; writes nothing anywhere.

    Raises:
        PortfolioConfigError: the project declares no usable portfolio.
    """
    from seldon.config import load_project_config
    from seldon.core import portfolio as PF

    project_dir = _resolve_project_dir(project_dir)
    p = PF.read_portfolio(Path(project_dir), load_project_config(Path(project_dir)))
    return p, PF.render_brief(p)


def assemble_portfolio_context(project_dir: str = ".", brief: bool = False, handoff_path: Optional[str] = None,
                               in_claude_code: Optional[bool] = None) -> str:
    """`seldon go --portfolio`: with `brief`, the portfolio brief alone (one screen); without, the brief first and
    then the portfolio project's own orientation (AD-038-R32)."""
    _, text = portfolio_brief(project_dir)
    if brief:
        return text
    return text + "\n---\n\n" + assemble_go_context(project_dir=project_dir, brief=False, handoff_path=handoff_path,
                                                     in_claude_code=in_claude_code)


@click.command("go")
@click.argument("handoff_path", required=False, type=click.Path())
@click.option("--brief", is_flag=True, default=False,
              help="Skip system CLAUDE.md, and name the command reference's command instead of printing it.")
@click.option("--json", "output_json", is_flag=True, default=False, help="JSON output.")
@click.option("--portfolio", is_flag=True, default=False,
              help="Read every repository this project's portfolio.repositories lists (AD-038-R32); with --brief, "
                   "the portfolio brief alone.")
@click.option("--listing", "listing", default=None, metavar="KEY",
              help="Print every row of one listing, unbounded, and nothing else (SEL-253): the command each "
                   "`N more:` line names. `commands` prints the command and MCP tool reference.")
@click.option("--offset", "offset", type=int, default=0, show_default=True,
              help="With --listing: the first line to print (0-based), to page a large listing.")
@click.option("--limit", "limit", type=int, default=None,
              help="With --listing: the most lines to print; a page that stops short names the next one.")
def go_command(handoff_path, output_json, brief, portfolio, listing, offset, limit):
    """Orient an AI agent: engineering standards, project context, open tasks, commands.

    HANDOFF_PATH optionally names the handoff to open on, instead of the newest
    one on disk. `seldon handoff` emits exactly this form in its resume block.

    Every listing is bounded by the project's `go.listing_bounds` (SEL-253, AD-021 ADDENDUM 01); a listing past its
    bound ends with `N more: seldon go --listing <key>`.

    With --portfolio, the project's `portfolio.repositories` are each read (open tasks by state, the running task and
    its phase, the last pass, alarms, completions since the last portfolio handoff, open filings, the median gate wall
    time) and nothing is written to any of them.
    """
    project_dir = str(Path.cwd())

    if listing is not None:
        if handoff_path is not None and not Path(handoff_path).is_file():
            click.echo(f"Error: handoff not found: {handoff_path}", err=True)
            raise SystemExit(1)
        try:
            click.echo(listing_text(project_dir, listing, handoff_path, offset=offset, limit=limit))
        except KeyError:
            click.echo(f"Error: no listing {listing!r}; the listings: {', '.join(listing_names())}", err=True)
            raise SystemExit(2)
        except ValueError as exc:
            click.echo(f"Error: {exc}", err=True)
            raise SystemExit(2)
        return
    if offset or limit is not None:
        click.echo("Error: --offset and --limit page a --listing; give --listing <key>.", err=True)
        raise SystemExit(2)

    if handoff_path is not None and not Path(handoff_path).is_file():
        click.echo(f"Error: handoff not found: {handoff_path}", err=True)
        raise SystemExit(1)

    if portfolio:
        from seldon.core.portfolio import PortfolioConfigError
        try:
            if output_json:
                data, text = portfolio_brief(project_dir)
                click.echo(json.dumps({**data, "brief": text}, indent=2, default=str))
            else:
                click.echo(assemble_portfolio_context(project_dir=project_dir, brief=brief,
                                                      handoff_path=handoff_path))
        except PortfolioConfigError as exc:
            click.echo(f"Error: {exc}", err=True)
            raise SystemExit(1)
        return

    if output_json:
        data = assemble_go_context_as_dict(
            project_dir=project_dir, brief=brief, handoff_path=handoff_path
        )
        click.echo(json.dumps(data, indent=2))
    else:
        output = assemble_go_context(
            project_dir=project_dir, brief=brief, handoff_path=handoff_path
        )
        click.echo(output)
