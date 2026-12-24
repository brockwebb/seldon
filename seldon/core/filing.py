"""A consumer's filing, and the one call that writes, commits and registers a task file (SEL-023, AD-036-R17, AD-038-R20).

**Why this exists.** AD-036-R12 says a consumer files into the producer's `cc_tasks/` and registers there; AD-038-R11
refuses any file without candidacy headers. Both were in force, so a filing that followed R12 could not register
(ai-readiness-kg AR-7 into squiddy, 2026-11-03), and two header-less filings registered before R11 (squiddy 6ffde0f7,
18001e38) showed as `no_source_file` or `no_header` on every pass. Between a Desktop's write and its register, the
untracked file failed c7 for the producer's whole queue (squiddy twice on 2026-10-30, once on 2026-11-03).

**What it holds.**

- :func:`designs_fix_refusal`: the consumer rule's registration half. A filing reports what the consumer experienced;
  one whose headings or labels carry a fix for the producer is refused (`filing_designs_fix`). The operator's rule,
  2026-11-03: consumers report and never design or implement the producer's fix.
- :func:`unaddressed_refusal`: a filing that does not say who filed it is refused (`filing_unaddressed`, AD-036-R66).
- :func:`registration_properties`: what registration records from the `Kind`, `Filed by` and `Dispatch` headers.
- :func:`filing_lock`: an `fcntl.flock` the filer holds over write, commit and register, and the dispatcher's pass
  holds while it reads the tree (reconcile, c7, candidacy). Neither sees the other's half-state, so no pass can see an
  untracked task file between its write and its registration.
- :func:`file_task`: `seldon cc file` and `seldon_cc_file`.

**Prior art.** The write-and-register-in-one-call is an atomic publish under a mutual-exclusion lock: the write
becomes visible to the reader only in its finished state, the same contract as a database transaction's isolation
(Gray and Reuter, *Transaction Processing*, 1993, ch. 7: a reader never observes another writer's uncommitted
state) and as `flock(2)` advisory locking between cooperating processes. The lock is the dispatcher's own lease
primitive (`seldon.core.dispatch.Lease`, DD-019), reused rather than re-invented, with `acquire_waiting` for both
sides because both hold it for seconds. The draft-fix refusal is a lint over headings (the pattern list is config).
"""
from __future__ import annotations

import os
import re
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from seldon.core import dispatch as D

#: The `seldon.yaml` block these settings come from. Top-level, not under `dispatch:`: a project with no dispatcher
#: still files and registers, and the lock is the filer's as much as the pass's.
CONFIG_BLOCK = "filings"
#: Where the lock lives. Under `.seldon/` (gitignored runtime state, beside the dispatcher's lease).
LOCK_FILE_DEFAULT = ".seldon/filing.lock"
#: How long either side waits for the other. NO MEASURED BASIS beyond this: a registration takes seconds (premises,
#: recall) and a pass's tree-reading half takes seconds; two minutes is far past both and short of the 5-minute poll.
LOCK_WAIT_S_DEFAULT = 120
#: SEL-149: how long a filing's own git write (the task file's add, commit and unstage) waits for an index another git
#: writer holds. The filing lock keeps the dispatcher's pass from READING the tree mid-filing, but the pass releases it
#: before it launches, and its launch and finish record commits run beside a filing (factory, 2026-12-05T04:07:29Z,
#: `e7672ba0`). Basis: that record commit, of a 26 MB store through the hooks, held the index for under three seconds
#: (the dispatcher's lines at 04:07:27.4Z, its commit at 04:07:29Z); a read-only `git status` there takes 0.2 s. Thirty
#: seconds is ten times the longest seen, and short of the dispatcher's 120 s wait on this lock. Overridden by
#: `filings.index_lock_wait_s`.
INDEX_LOCK_WAIT_S_DEFAULT = 30
#: The retry's backoff: the first wait and the cap on any one wait, doubling between them. git's own lockfile API waits
#: the same way for a contended lock it is told to wait for (`lockfile.c` `lock_file_timeout`: a backoff that grows
#: from 1 ms, used by `core.filesRefLockTimeout`); git gives the index no such setting, so the caller retries.
INDEX_LOCK_FIRST_DELAY_S = 0.05
INDEX_LOCK_MAX_DELAY_S = 1.0
#: What git prints when another process holds the index: "Unable to create '<git dir>/index.lock': File exists." The
#: lock file's name is matched, the one part of the message git does not translate.
INDEX_LOCK_MARK = "index.lock"
#: SEL-149: a filing whose task file could not be committed; it is removed and nothing is registered.
COMMIT_FAILED = "filing_not_committed"

#: Headings or bold labels that carry a fix rather than a report (`filing_designs_fix`). Case-insensitive, matched
#: against a markdown heading's text or a line-leading `**<label>:**`. Overridden by `filings.fix_headings`.
FIX_HEADINGS_DEFAULT = (
    r"\b(?:proposed|suggested|candidate|recommended|possible)\s+(?:fix|fixes|solution|solutions|design|designs|"
    r"change|changes|remedy|remedies|implementation)\b",
    r"^(?:the\s+)?(?:fix|fixes)\b",
    r"^(?:how\s+to\s+fix|remedy|remedies|patch|implementation\s+plan)\b",
)
FILING_DESIGNS_FIX = "filing_designs_fix"
#: SEL-285 (AD-036-R66): a filing with no readable `**Filed by:**` line, so its answer has nowhere to go.
FILING_UNADDRESSED = "filing_unaddressed"
LOCK_TIMEOUT = "filing_lock_timeout"
FILE_EXISTS = "file_exists"
#: SEL-040 Part C (AD-038-R26): an addendum whose base task file is absent or unregistered.
ADDENDUM_ORPHAN = "addendum_without_task"

#: `<stem>_ADDENDUM_<NN>[_<slug>].md` (DN-006 decision 3's pattern, as `dispatch.is_addendum_name` reads it), with the
#: base task's stem captured.
_ADDENDUM_BASE_RE = re.compile(r"^(?P<stem>.+?)_ADDENDUM[_-]?(?P<nn>\d+)(?:[_-][^/]*)?\.md$")

_HEADING_RE = re.compile(r"^#{1,6}\s+(?P<text>.+?)\s*#*\s*$")
_LABEL_RE = re.compile(r"^\s*(?:[-*+]\s+)?\*\*(?P<text>[^*\n]+?):?\*\*")


class FilingError(RuntimeError):
    """A filing that cannot be written or registered; the message names the cause and the fix."""


# ------------------------------------------------------------ the file system's name limit (SEL-042 Part E)

#: SEL-042 (AD-038-R30): a name longer than the file system takes, refused before anything is written.
NAME_TOO_LONG = "name_too_long"
#: The limit when `pathconf` cannot say: POSIX NAME_MAX on APFS, HFS+, ext4 and NTFS's UTF-16 units alike.
NAME_MAX_FALLBACK = 255
#: The fixed bytes an addendum adds to its task's stem: `_ADDENDUM_NN_` and `.md`.
ADDENDUM_FIXED_BYTES = len("_ADDENDUM_01_") + len(".md")
#: The slug room below which registration warns that the task's stem leaves too little for an addendum's slug. A
#: FIRST VALUE, not a measurement: hazbrief HB-207's stem left 86 bytes and its filer saw "about 50" as tight; 60
#: is room for a ten-word slug. Overridden by `filings.addendum_slug_warn_bytes`.
ADDENDUM_SLUG_WARN_BYTES = 60


def name_limit(directory: Path) -> int:
    """The longest file name, in bytes, the file system holding `directory` takes (`pathconf(PC_NAME_MAX)`, on the
    nearest existing ancestor). Falls back to `NAME_MAX_FALLBACK` where the platform cannot say."""
    q = Path(directory)
    while not q.exists() and q != q.parent:
        q = q.parent
    try:
        return int(os.pathconf(q, "PC_NAME_MAX"))
    except (OSError, ValueError, AttributeError):
        return NAME_MAX_FALLBACK


def addendum_slug_room(stem: str, limit: int) -> int:
    """Bytes left for an addendum's slug under task stem `stem`: `limit` less the stem and `_ADDENDUM_NN_` + `.md`."""
    return limit - len(stem.encode("utf-8")) - ADDENDUM_FIXED_BYTES


def name_refusal(directory: Path, name: str) -> Optional[str]:
    """`name_too_long: ...` when `name` (UTF-8 bytes, as the file system counts) exceeds the limit of the volume
    holding `directory`, stating the limit and the bytes left for the slug; None when it fits."""
    limit = name_limit(directory)
    used = len(name.encode("utf-8"))
    if used <= limit:
        return None
    stem = addendum_base_stem(name)
    if stem is not None:
        room = addendum_slug_room(stem, limit)
        where = (f"its task's stem ({len(stem.encode('utf-8'))} bytes) leaves {max(room, 0)} byte(s) for the "
                 f"addendum's slug after `_ADDENDUM_NN_` and `.md`")
    else:
        m = re.match(r"^(\d{4}-\d{2}-\d{2}_)", name)
        fixed = len(m.group(1)) if m else 0
        where = f"{max(limit - fixed - len('.md'), 0)} byte(s) are left for the slug after the date and `.md`"
    return (f"{NAME_TOO_LONG}: {name!r} is {used} bytes and the file system takes at most {limit}; {where}. Shorten "
            f"the slug by {used - limit} byte(s). Nothing was written.")


def settings(config: Optional[dict]) -> dict:
    """The `filings:` block with defaults. Raises FilingError on a malformed one."""
    block = (config or {}).get(CONFIG_BLOCK) or {}
    if not isinstance(block, dict):
        raise FilingError(f"seldon.yaml `{CONFIG_BLOCK}:` must be a mapping, got {block!r}")
    wait = block.get("lock_wait_s", LOCK_WAIT_S_DEFAULT)
    if isinstance(wait, bool) or not isinstance(wait, (int, float)) or wait < 0:
        raise FilingError(f"{CONFIG_BLOCK}.lock_wait_s must be a number of seconds, 0 or more, got {wait!r}")
    index_wait = block.get("index_lock_wait_s", INDEX_LOCK_WAIT_S_DEFAULT)
    if isinstance(index_wait, bool) or not isinstance(index_wait, (int, float)) or index_wait < 0:
        raise FilingError(f"{CONFIG_BLOCK}.index_lock_wait_s must be a number of seconds, 0 or more, "
                          f"got {index_wait!r}")
    lock = block.get("lock_file", LOCK_FILE_DEFAULT)
    if not isinstance(lock, str) or not lock.strip():
        raise FilingError(f"{CONFIG_BLOCK}.lock_file must be a path, got {lock!r}")
    heads = block.get("fix_headings", list(FIX_HEADINGS_DEFAULT))
    if not isinstance(heads, list) or not all(isinstance(h, str) and h for h in heads):
        raise FilingError(f"{CONFIG_BLOCK}.fix_headings must be a list of regular expressions, got {heads!r}")
    try:
        compiled = [re.compile(h, re.IGNORECASE) for h in heads]
    except re.error as exc:
        raise FilingError(f"{CONFIG_BLOCK}.fix_headings holds a pattern that does not compile: {exc}") from exc
    return {"lock_file": lock, "lock_wait_s": wait, "fix_headings": compiled, "index_lock_wait_s": index_wait}


# ---------------------------------------------------------------- the consumer rule, at registration

def designs_fix_refusal(task_path: Path, config: Optional[dict]) -> Optional[str]:
    """None, or the `filing_designs_fix` refusal for a filing whose headings or labels carry the producer's fix.

    A filing reports what the consumer experienced; the producer's thread designs the fix "from a holistic ...
    solution" (the operator, 2026-11-03). The check reads structure (headings and line-leading bold labels) and not
    prose, so "this filing proposes no fix" in a sentence is not a hit. Fenced code is skipped.
    """
    try:
        s = settings(config)
    except FilingError as exc:
        return f"{FILING_DESIGNS_FIX}: the check cannot run ({exc})"
    hits, fenced = [], False
    lines = Path(task_path).read_text(encoding="utf-8", errors="replace").splitlines()
    for n, line in enumerate(lines, 1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if fenced:
            continue
        m = _HEADING_RE.match(line) or _LABEL_RE.match(line)
        if not m:
            continue
        label = m.group("text").strip()
        if any(p.search(label) for p in s["fix_headings"]):
            hits.append(f"line {n}: {label!r}")
    if not hits:
        return None
    return (f"{FILING_DESIGNS_FIX}: this filing carries a fix for the producer ({'; '.join(hits[:5])}). A filing "
            f"reports what the consumer experienced; the producer designs and implements the fix (AD-036-R17, the "
            f"operator's rule of 2026-11-03). Drop the section and state the observation, the evidence and what the "
            f"consumer wants to know back.")


#: A repository's name at the head of a header's value, past any markup: `consumer`, `` `consumer`. ``, `consumer CTAI-1`.
_REPOSITORY_RE = re.compile(r"^[\s`*_]*(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)")


def repository_named(value: Optional[str]) -> Optional[str]:
    """The repository a header's value names first, or None when it names none (absent, empty, or a `<placeholder>`)."""
    m = _REPOSITORY_RE.match(value or "")
    return (m.group("name").rstrip("._-") or None) if m else None


def unaddressed_refusal(text: str) -> Optional[str]:
    """None, or the `filing_unaddressed` refusal for a filing with no readable `**Filed by:**` line (AD-036-R66).

    SEL-285 (factory filing faa4e17e): the answer's return goes to the repository that line names (AD-036-R18), and a
    registered file's header is never edited, so an absent line is refused while its author can still add it. The
    line's name is not looked up: whether it is a repository this machine holds is the answering task's to find."""
    if D.kind_of_text(text) != D.KIND_FILING or repository_named(D._header_value(text, D.HEADER_FILED_BY)):
        return None
    return (f"{FILING_UNADDRESSED}: this filing does not say which repository filed it, so its answer has nowhere to "
            f"go. Add this line to its header block, under `**{D.HEADER_KIND}:** {D.KIND_FILING}`, with your "
            f"repository's directory name, and file it again: `**{D.HEADER_FILED_BY}:** <repository>` (AD-036-R66).")


def registration_properties(text: str) -> dict:
    """The properties registration records from a task file's `Kind`, `Filed by` and `Dispatch` headers.

    Absent headers record nothing, so a task file without them is created exactly as before.
    """
    out = {}
    if D.kind_of_text(text) == D.KIND_FILING:
        out["task_kind"] = D.KIND_FILING
        name = repository_named(D._header_value(text, D.HEADER_FILED_BY))
        if name:
            out["filed_by"] = name
        return out
    mode = D.parse_dispatch(D._header_value(text, D.HEADER_DISPATCH))
    if mode["mode"] == D.DISPATCH_HAND:
        out["dispatch_mode"] = D.DISPATCH_HAND
        if mode["launcher"]:
            out["dispatch_launcher"] = mode["launcher"]
    return out


# ---------------------------------------------------------------- one plan item, one task (SEL-133 Part A)
#
# Factory filing 35f96767: a task filed from a plan carries `**Plan:** [<repository>:]<path>#<item>` in its header
# block (factory DN-017 D2, the form FAC-178's `scripts/plans.py` reads). Registration keyed a task by number and file
# only, so a second task for one item registered (SEL-090 and SEL-091). The check is AD-038-R13's (`number_taken`)
# applied to a second key, and it is an idempotency key in the usual sense (one request key, one effect; Stripe's
# `Idempotency-Key`, the IETF httpapi draft): the item reference is the key, and a second registration under a key a
# live task holds is refused by name. Nothing about plans beyond the header is read here (AD-029 ADDENDUM, plan items).

PLAN_ITEM_TAKEN = "plan_item_taken"
PLAN_HEADER_UNPARSABLE = "plan_header_unparsable"
PLAN_HEADER_LABEL = "**Plan:**"
#: The grammar of the header line. Groups: project, path, item. Wider than factory's `plans.yaml`
#: `plan_header_pattern` (which pins `cc_tasks/plans/` and `W<n>`) so another repository's plan layout is not refused
#: here; the key compared is the same. Overridden by `filings.plan_header_pattern`.
PLAN_HEADER_PATTERN_DEFAULT = (r"^\*\*Plan:\*\*[ \t]*(?:(?P<project>[A-Za-z0-9._-]+):)?(?P<path>[^\s#:]+)"
                               r"#(?P<item>[A-Za-z0-9._-]+)[ \t]*$")
#: How much of a file is the header block: everything before the first `## ` heading, at most this many characters.
#: factory's `plans.yaml` `header_chars` (4,000: every header block FAC-166 read sits in its first 1,500 characters).
#: Overridden by `filings.plan_header_chars`.
PLAN_HEADER_CHARS_DEFAULT = 4000
#: A holder in one of these states no longer holds its item: its work was replaced or retracted (AD-028). The task's
#: own words (SEL-133 step 1); `rejected` still holds, as AD-029 section 3 keeps a rejected predecessor unsatisfied.
PLAN_FREE_STATES = ("superseded", "withdrawn")
_RESULT_NAME_RE = re.compile(r"_(?:SUB)?RESULT(?:_[^/]*)?\.md$")


@dataclass(frozen=True)
class PlanItem:
    """One plan item, as a header names it. `project` is None for a plan in the task's own repository."""
    project: Optional[str]
    path: str
    item: str

    def __str__(self) -> str:
        return f"{self.project + ':' if self.project else ''}{self.path}#{self.item}"


def _plan_settings(config: Optional[dict]) -> tuple[re.Pattern, int]:
    block = (config or {}).get(CONFIG_BLOCK) or {}
    if not isinstance(block, dict):
        raise FilingError(f"seldon.yaml `{CONFIG_BLOCK}:` must be a mapping, got {block!r}")
    pat = block.get("plan_header_pattern", PLAN_HEADER_PATTERN_DEFAULT)
    chars = block.get("plan_header_chars", PLAN_HEADER_CHARS_DEFAULT)
    if isinstance(chars, bool) or not isinstance(chars, int) or chars <= 0:
        raise FilingError(f"{CONFIG_BLOCK}.plan_header_chars must be a positive number of characters, got {chars!r}")
    try:
        compiled = re.compile(pat)
    except (re.error, TypeError) as exc:
        raise FilingError(f"{CONFIG_BLOCK}.plan_header_pattern does not compile: {exc}") from exc
    missing = {"path", "item"} - set(compiled.groupindex)
    if missing:
        raise FilingError(f"{CONFIG_BLOCK}.plan_header_pattern lacks the named group(s) {sorted(missing)}")
    return compiled, chars


def plan_item_of(text: str, config: Optional[dict], home: str) -> Optional[PlanItem]:
    """The plan item a task file's header block names, or None when it names none.

    `home` is this repository's name: a header naming it (`seldon:<path>#<item>` in seldon) is the bare reference.

    Raises:
        FilingError: a `**Plan:**` line in the header block that does not parse (`plan_header_unparsable`).
    """
    pat, chars = _plan_settings(config)
    head = text[:chars].split("\n## ", 1)[0]
    lines = [ln for ln in head.splitlines() if ln.lstrip().startswith(PLAN_HEADER_LABEL)]
    if not lines:
        return None
    m = pat.match(lines[0].strip())
    if not m:
        raise FilingError(f"{PLAN_HEADER_UNPARSABLE}: {lines[0].strip()!r} is not of the form "
                          f"`**Plan:** [<repository>:]<path>#<item>` (factory DN-017 D2)")
    project = m.groupdict().get("project")
    return PlanItem(None if project in (None, home) else project, m["path"], m["item"])


def home_name(project_dir: Path) -> str:
    """This repository's name as other repositories write it before `:`: its primary checkout's directory name (the
    portfolio registry's key, which factory's plan parser reads `<project>:` against)."""
    from seldon.core import worktree as WT
    try:
        return WT.primary_checkout(Path(project_dir)).name
    except WT.WorktreeError:
        return Path(project_dir).resolve().name


def plan_item_refusal(rel_path: str, text: str, project_dir: Path, config: Optional[dict], driver,
                      database: str) -> Optional[str]:
    """`plan_item_taken: ...` when the file's `**Plan:**` header names an item a registered task of this repository
    already names, and that task is neither superseded nor withdrawn; None otherwise.

    The file's own registration is not a holder of its item, nor is a filing (`task_kind: filing`): its headers are
    not read (AD-036-R17), so a `**Plan:**` line it quotes names no item it holds (SEL-148). An addendum or a RESULT is never read as a holder, nor
    checked as a filer (it carries its task's header, not a filing of its own). An R re-filing (`SEL-010R`) over an
    open holder of the same number registers, as AD-038-R13 lets it: the holder is superseded by it afterwards.
    Holders are read from their files in `project_dir`, the checkout registering; a holder whose file is not there
    carries no header to read (as factory's `header_filings` reads it).

    Raises:
        FilingError: the file's own header does not parse (`plan_header_unparsable`), or the settings are malformed.
    """
    name = Path(rel_path).name
    if D.is_addendum_name(name) or _RESULT_NAME_RE.search(name):
        return None
    home = home_name(project_dir)
    mine = plan_item_of(text, config, home)
    if mine is None:
        return None
    _pat, chars = _plan_settings(config)
    from seldon.core import numbering as N
    with driver.session(database=database) as s:
        rows = s.run("MATCH (t:Artifact:ResearchTask) WHERE t.source_file IS NOT NULL AND t.source_file <> $own "
                     "AND NOT coalesce(t.state, '') IN $free AND coalesce(t.task_kind, 'task') <> $filing "
                     "RETURN t.artifact_id AS id, t.source_file AS f, t.state AS st",
                     own=rel_path, free=list(PLAN_FREE_STATES), filing=D.KIND_FILING).data()
    own_tok = N.file_token(rel_path)
    holders = []
    for r in rows:
        f = r["f"]
        if D.is_addendum_name(Path(f).name) or _RESULT_NAME_RE.search(Path(f).name):
            continue
        p = Path(project_dir) / f
        try:
            with p.open(encoding="utf-8", errors="replace") as fh:
                head = fh.read(chars)
        except OSError:
            continue
        if PLAN_HEADER_LABEL not in head:
            continue
        try:
            theirs = plan_item_of(head, config, home)
        except FilingError:
            continue        # a registered file's malformed header names no item; it cannot be refused after the fact
        if theirs != mine:
            continue
        tok = N.file_token(f)
        if (own_tok and own_tok.refile and tok and tok.identity == own_tok.identity
                and r["st"] not in N.HELD_STATES):
            continue        # AD-038-R13's re-filing, over an open holder it will supersede
        holders.append((tok, r))
    if not holders:
        return None
    named = "; ".join(f"{tok or 'unnumbered'} {r['id'][:8]} ({r['st']}, {r['f']})" for tok, r in holders)
    refile = next((f"re-file it as {tok.identity}R<n>, " for tok, _r in holders if tok), "")
    return (f"{PLAN_ITEM_TAKEN}: plan item {mine} is already filed as {named}. One plan item is one task: supersede "
            f"or withdraw that task first, {refile}or amend the plan with a new item for this work")


# ------------------------------------------------- one kept branch, one superseded task, one task (SEL-138 Part A)
#
# Factory filing 2af9ceb5: one piece of work was filed twice because nothing compared the kept branch or superseded
# task a new file names with the open tasks that already name it (SEL-090 and SEL-091 both replayed SEL-076's kept
# branch; hazbrief HB-261/HB-262; factory FAC-180/FAC-181). SEL-133's `plan_item_taken` cannot catch them: replays carry
# no plan header. These are two more idempotency keys beside the number (AD-038-R13) and the plan item (SEL-133): a
# kept branch, and a superseded task. Factory's `duplicate_replay` (`scripts/silent_intervals.py`, FAC-163) counted the
# branch pair after the fact with the same reading (a branch is kept when a `worktree_kept` record names it; its own
# task is the one that record names; any other open task naming it in its text replays it); this refuses the second
# when it is filed. A file that names the holder by its number or id registers: the split is then deliberate (SEL-091
# ADDENDUM 01's narrowing), and the author has seen the other task, which is all an idempotency key protects.

WORK_TAKEN = "work_taken"
#: A kept branch as a task's text names it: the Claude Code CLI's worktree branch, `worktree-<adjective>-<...>-<name>`.
#: Factory's `BRANCH_RE` (`scripts/silent_intervals.py`), so the refusal and factory's count read one set of names.
#: Overridden by `filings.kept_branch_pattern`.
KEPT_BRANCH_PATTERN_DEFAULT = r"\bworktree-[a-z]+(?:-[a-z]+){1,4}\b"
#: SEL-142 Part B (factory filing 4584424b item 2; SEL-142 ADDENDUM 01 amendment 1(b)): the header by which a replay
#: says which blocked task's kept branch it lands, `**Lands:** <task number, 8-hex id or stem>`. It is one of the work keys
#: below, so two open tasks landing one blocked task are refused `work_taken` as two replays are; unlike `Replays`, it
#: must name a blocked task (`lands_not_blocked`), and registration turns it into a `lands` edge (`lands_targets`).
#: Always read, even where `filings.supersedes_headers` names other labels: the edge and the key are one fact.
LANDS_HEADER = "Lands"
#: The refusal of a lands header naming no blocked task (SEL-142 Part B).
LANDS_NOT_BLOCKED = "lands_not_blocked"
#: The graph relationship registration writes from a landing task to the blocked task it lands (`research.yaml`).
LANDS_REL = "lands"
#: The graph state a lands target must be in.
BLOCKED_STATE = "blocked"
#: The header-block labels by which a task declares the task it supersedes or replays. `Supersedes` is the form
#: DESK-002R used; `Replays` is the filing's word; `Lands` is SEL-142's. Overridden by `filings.supersedes_headers`.
SUPERSEDES_HEADERS_DEFAULT = ("Supersedes", "Replays", LANDS_HEADER)
#: A holder in one of these states no longer holds its key: its work landed, was replaced, or was retracted (the
#: task's words, "not completed, superseded or withdrawn"; `verified` follows `completed`). `rejected` still holds, as
#: in `PLAN_FREE_STATES`. Overridden by `filings.work_free_states`.
WORK_FREE_STATES_DEFAULT = ("completed", "verified", "superseded", "withdrawn")
#: A task ref inside a supersedes header: a task number, an artifact id prefix (AD-038's 8 hex), or a cc_tasks stem.
_REF_TOKEN_RE = re.compile(r"^[A-Z][A-Z0-9]*-\d+[A-Za-z0-9]*$")
_REF_ID_RE = re.compile(r"^[0-9a-f]{%d,}$" % D.AFTER_ID_MIN_HEX)
_REF_STEM_RE = re.compile(r"^(?:cc_tasks/)?(?P<stem>\d{4}-\d{2}-\d{2}_[A-Za-z0-9._-]+?)(?:\.md)?$")
_REF_SPLIT_RE = re.compile(r"[\s,;()`*]+")


def _work_settings(config: Optional[dict]) -> tuple[re.Pattern, tuple, tuple]:
    block = (config or {}).get(CONFIG_BLOCK) or {}
    if not isinstance(block, dict):
        raise FilingError(f"seldon.yaml `{CONFIG_BLOCK}:` must be a mapping, got {block!r}")
    pat = block.get("kept_branch_pattern", KEPT_BRANCH_PATTERN_DEFAULT)
    try:
        compiled = re.compile(pat)
    except (re.error, TypeError) as exc:
        raise FilingError(f"{CONFIG_BLOCK}.kept_branch_pattern does not compile: {exc}") from exc
    out = [compiled]
    for key, default in (("supersedes_headers", SUPERSEDES_HEADERS_DEFAULT),
                         ("work_free_states", WORK_FREE_STATES_DEFAULT)):
        val = block.get(key, default)
        if isinstance(val, str) or not all(isinstance(v, str) and v for v in val or ()) or not val:
            raise FilingError(f"{CONFIG_BLOCK}.{key} must be a non-empty list of names, got {val!r}")
        out.append(tuple(val))
    return tuple(out)


def branches_named(text: str, config: Optional[dict]) -> set:
    """Every branch name of the kept-branch form in `text`, anywhere in it (a replay names its branch in prose)."""
    return set(_work_settings(config)[0].findall(text))


def superseded_refs(text: str, config: Optional[dict]) -> list:
    """The task refs a file's header block declares it supersedes or replays, in order: numbers (`SEL-076`), id
    prefixes (`9b6db42b`) and cc_tasks stems. Words that are none of these (`task`, a reason) are not refs."""
    _pat, labels, _free = _work_settings(config)
    return _refs_under(text, tuple(labels) + (() if LANDS_HEADER in labels else (LANDS_HEADER,)))


def lands_refs(text: str) -> list:
    """The task refs a file's `**Lands:**` header names (SEL-142 Part B), in `superseded_refs`' grammar."""
    return _refs_under(text, (LANDS_HEADER,))


def _refs_under(text: str, labels: tuple) -> list:
    out: list = []
    for label in labels:
        for _line, value in D.header_hits(text, label):
            for word in _REF_SPLIT_RE.split(value or ""):
                m = _REF_STEM_RE.match(word)
                ref = (m["stem"] if m else word) if (m or _REF_TOKEN_RE.match(word) or _REF_ID_RE.match(word)) \
                    else None
                if ref and ref not in out:
                    out.append(ref)
    return out


def _names(text: str, token, artifact_id: str) -> bool:
    """Whether `text` names a task by its number (`SEL-090`, `SEL-090R`, not `SEL-0901`) or its 8-hex id prefix."""
    if artifact_id and artifact_id[:D.AFTER_ID_MIN_HEX] in text:
        return True
    return bool(token and re.search(rf"(?<![A-Za-z0-9-]){re.escape(token.identity)}(?!\d)", text))


def work_refusal(rel_path: str, text: str, project_dir: Path, config: Optional[dict], driver,
                 database: str) -> Optional[str]:
    """`work_taken: ...` when the file names a kept branch, or declares it supersedes a task, that an open registered
    task of this repository already names or declares; None otherwise.

    A branch is kept when a `worktree_kept` record names it, and that record's task is the branch's own: it is never a
    holder. A holder in `filings.work_free_states` does not refuse. A file already registered is not checked. An
    addendum or a RESULT is never read as a holder, nor checked as a filer. A file that names a holder by its number or
    8-hex id registers over it (a deliberate second step), and so does an R re-filing of a holder (its name carries
    the holder's number; AD-038-R13). Holders are read from their files in `project_dir`.

    Raises:
        FilingError: the settings are malformed.
    """
    name = Path(rel_path).name
    if D.is_addendum_name(name) or _RESULT_NAME_RE.search(name):
        return None
    _pat, _labels, free = _work_settings(config)
    mine_branches = branches_named(text, config)
    mine_refs = superseded_refs(text, config)
    if not mine_branches and not mine_refs:
        return None
    from seldon.core import numbering as N
    with driver.session(database=database) as s:
        rows = s.run("MATCH (t:Artifact:ResearchTask) WHERE t.source_file IS NOT NULL "
                     "RETURN t.artifact_id AS id, t.source_file AS f, t.state AS st").data()
    if any(r["f"] == rel_path for r in rows):
        return None         # already registered: the key guards a new registration, which this is not
    rows = [r for r in rows if not (D.is_addendum_name(Path(r["f"]).name) or _RESULT_NAME_RE.search(Path(r["f"]).name))]
    own_tok = N.file_token(rel_path)

    own_of: dict = {}
    if mine_branches:
        from seldon.core.events import read_events
        for e in read_events(Path(project_dir)):
            if e.get("event_type") == D.EVENT_WORKTREE_KEPT:
                p = e.get("payload") or {}
                if p.get("branch") in mine_branches and p.get("task_id"):
                    own_of.setdefault(p["branch"], set()).add(p["task_id"])

    def key_of(ref: str) -> str:
        return resolve_ref(ref, rows)

    def label_of(ref: str) -> str:
        """A resolved ref as `<number> <id8>`, so the refusal names the task whichever name the file used."""
        k = key_of(ref)
        row = next((r for r in rows if r["id"] == k), None)
        return f"{N.file_token(row['f']) or 'unnumbered'} {k[:8]}" if row else ref

    # SEL-142 Part B: a `**Lands:**` header names a blocked task, or the file is refused before anything is created.
    not_blocked = []
    for ref in lands_refs(text):
        row = next((r for r in rows if r["id"] == key_of(ref)), None)
        if row is None:
            not_blocked.append(f"{ref} (no registered task answers it)")
        elif row["st"] != BLOCKED_STATE:
            not_blocked.append(f"{ref} ({label_of(ref)} is {row['st']})")
    if not_blocked:
        return (f"{LANDS_NOT_BLOCKED}: the **{LANDS_HEADER}:** header names {'; '.join(not_blocked)}. A task lands "
                f"the kept branch of a blocked task: name the blocked task by its number, 8-hex id or stem, or use "
                f"**Supersedes:** or **Replays:** for a task that is not blocked")

    mine_keys = {key_of(r): label_of(r) for r in mine_refs}
    taken: list = []
    for r in rows:
        if r["st"] in free:
            continue
        tok = N.file_token(r["f"])
        if _names(text, tok, r["id"]):
            continue        # the file names this task: a deliberate second step, not a second filing
        if own_tok and own_tok.refile and tok and tok.identity == own_tok.identity:
            continue        # AD-038-R13's re-filing, over a holder it will supersede
        try:
            theirs = (Path(project_dir) / r["f"]).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue        # no file here carries no text to read (as `plan_item_refusal`)
        for b in sorted(mine_branches & branches_named(theirs, config)):
            if b in own_of and r["id"] not in own_of[b]:
                taken.append((f"kept branch {b}", tok, r))
        for k in sorted(set(mine_keys) & {key_of(x) for x in superseded_refs(theirs, config)}):
            taken.append((f"superseded task {mine_keys[k]}", tok, r))
    if not taken:
        return None
    named = "; ".join(f"{what} is already named by {tok or 'unnumbered'} {r['id'][:8]} ({r['st']}, {r['f']})"
                      for what, tok, r in taken)
    return (f"{WORK_TAKEN}: {named}. One piece of work is one task: supersede or withdraw that task first, or name it "
            f"by its number or id in this file if this is a deliberate second step")


def resolve_ref(ref: str, rows: list) -> str:
    """A task ref (number, 8-hex id prefix or cc_tasks stem) as the id of the one registered task in `rows` (`{id, f}`
    each) it names, or the ref itself when none or several do. SEL-138's resolver; SEL-142 reuses it (ADDENDUM 01
    amendment 2)."""
    from seldon.core import numbering as N
    if _REF_ID_RE.match(ref):
        hits = [r["id"] for r in rows if r["id"].startswith(ref)]
    elif _REF_TOKEN_RE.match(ref):
        hits = [r["id"] for r in rows if str(N.file_token(r["f"]) or "") == ref]
    else:
        hits = [r["id"] for r in rows if Path(r["f"]).stem == ref]
    return hits[0] if len(hits) == 1 else ref


# ------------------------------------------------- what a replay lands (SEL-142 Part B)
#
# Factory filing 4584424b item 2: nothing in the record said a task lands another task's kept branch until someone
# superseded the blocked one (REVIEW-006-F1's edge came 5.3 h after its replay was registered), so factory read it from
# names (`scripts/silent_intervals.py` `names_kept_branch`). Registration now writes the fact as an edge, from the
# landing task to the blocked task, carrying the branch: the launch order (Part A), the held notice and a consumer read
# it from the graph.

#
# SEL-274 (REVIEW-016 F-20): only the header writes it. SEL-142 also wrote one for a kept branch the text merely named
# (SEL-138's rule for a second filing of one piece of work), so a read-only diagnosis that quoted the branch was ordered
# as finished work, and the held notice told the coordinator to supersede the task it diagnosed. Prose cannot tell "land
# X" from "do not land X" or "why was X kept", so registration says how to declare a landing and writes nothing.

def lands_targets(text: str, project_dir: Path, config: Optional[dict], driver, database: str) -> list:
    """`[{"task_id", "branch", "via"}]`: the blocked tasks a task file's `**Lands:**` header names (already checked
    blocked by `work_refusal`), each once, `via` always `header`. `branch` is the task's newest kept branch, or None."""
    return [t for t in _kept_work_named(text, project_dir, config, driver, database) if t["via"] == "header"]


def undeclared_landings(text: str, project_dir: Path, config: Optional[dict], driver, database: str) -> list:
    """SEL-274: one line per blocked task whose kept branch the text names without a `**Lands:**` header for it, saying
    how to declare the landing if this task is one. A line, never an edge."""
    return [f"  names kept branch {t['branch']} of blocked task {t['task_id'][:8]}, and declares no landing: if this "
            f"task lands it, write `**{LANDS_HEADER}:** {t['task_id'][:8]}` in the header block"
            for t in _kept_work_named(text, project_dir, config, driver, database) if t["via"] == "branch"]


def _kept_work_named(text: str, project_dir: Path, config: Optional[dict], driver, database: str) -> list:
    """The blocked tasks a task file names, by its `**Lands:**` header (`via` `header`) or by the kept branch of the
    task's own `worktree_kept` record (`via` `branch`), each task once, the header first."""
    refs = lands_refs(text)
    named = branches_named(text, config)
    if not refs and not named:
        return []
    from seldon.core.events import read_events
    kept: dict = {}          # task id -> its newest kept branch
    own_of: dict = {}        # branch -> its own task ids
    for e in read_events(Path(project_dir)):
        if e.get("event_type") == D.EVENT_WORKTREE_KEPT:
            p = e.get("payload") or {}
            if p.get("task_id") and p.get("branch"):
                kept[p["task_id"]] = p["branch"]
                own_of.setdefault(p["branch"], set()).add(p["task_id"])
    with driver.session(database=database) as s:
        rows = s.run("MATCH (t:Artifact:ResearchTask) WHERE t.source_file IS NOT NULL "
                     "RETURN t.artifact_id AS id, t.source_file AS f, t.state AS st").data()
    rows = [r for r in rows if not (D.is_addendum_name(Path(r["f"]).name) or _RESULT_NAME_RE.search(Path(r["f"]).name))]
    state = {r["id"]: r["st"] for r in rows}
    out: dict = {}
    for ref in refs:
        tid = resolve_ref(ref, rows)
        if state.get(tid) == BLOCKED_STATE:
            out.setdefault(tid, {"task_id": tid, "branch": kept.get(tid), "via": "header"})
    for b in sorted(named):
        for tid in sorted(own_of.get(b, ())):
            if state.get(tid) == BLOCKED_STATE:
                out.setdefault(tid, {"task_id": tid, "branch": b, "via": "branch"})
    return list(out.values())


def write_lands_edges(*, project_dir: Path, driver, database: str, domain_config, task_id: str, targets: list,
                      actor: str, session_id: Optional[str]) -> int:
    """One `lands` edge from `task_id` to each target (`lands_targets`), its branch and `via` on the edge. Returns how
    many were written. Called by registration after the task is created, inside its capture, so the lines commit with
    the registration's own."""
    from seldon.core.artifacts import create_link
    for t in targets:
        props = {"via": t["via"], **({"branch": t["branch"]} if t.get("branch") else {})}
        create_link(project_dir=project_dir, driver=driver, database=database, domain_config=domain_config,
                    from_id=task_id, to_id=t["task_id"], from_type="ResearchTask", to_type="ResearchTask",
                    rel_type=LANDS_REL, actor=actor, authority="accepted", session_id=session_id,
                    rel_properties=props)
    return len(targets)


#: A task that lands another no longer goes first, nor is named by a held notice, once it is in one of these states.
LANDING_ENDED_STATES = ("completed", "verified", "superseded", "withdrawn", "rejected")


def landing_tasks(driver, database: str) -> set:
    """The ids of open tasks carrying a `lands` edge (SEL-142 Part A's second class of finished work)."""
    with driver.session(database=database) as s:
        return {r["id"] for r in s.run(
            f"MATCH (t:ResearchTask)-[:{LANDS_REL.upper()}]->(:ResearchTask) "
            "WHERE NOT coalesce(t.state, '') IN $ended RETURN DISTINCT t.artifact_id AS id",
            ended=list(LANDING_ENDED_STATES))}


def landed_by(driver, database: str, task_ids) -> dict:
    """`{blocked task id: [{"task_id", "name", "source_file", "branch"}]}`: the open tasks that land each of
    `task_ids` (SEL-142 Part B, the held notice's reading)."""
    ids = list(task_ids or ())
    if not ids:
        return {}
    with driver.session(database=database) as s:
        rows = s.run(f"MATCH (r:ResearchTask)-[e:{LANDS_REL.upper()}]->(b:ResearchTask) "
                     "WHERE b.artifact_id IN $ids AND NOT coalesce(r.state, '') IN $ended "
                     "RETURN b.artifact_id AS blocked, r.artifact_id AS id, r.name AS name, "
                     "r.source_file AS source_file, e.branch AS branch ORDER BY r.created_at, r.artifact_id",
                     ids=ids, ended=list(LANDING_ENDED_STATES)).data()
    out: dict = {}
    for r in rows:
        out.setdefault(r["blocked"], []).append({"task_id": r["id"], "name": r["name"],
                                                 "source_file": r["source_file"], "branch": r["branch"]})
    return out


# ---------------------------------------------------------------- the lock

def lock_path(project_dir: Path, config: Optional[dict]) -> Path:
    return Path(project_dir) / settings(config)["lock_file"]


@contextmanager
def filing_lock(project_dir: Path, config: Optional[dict], timeout_s: Optional[float] = None, holder: str = ""):
    """Hold the project's filing lock, waiting up to `timeout_s` (default `filings.lock_wait_s`).

    Raises:
        FilingError: carrying `filing_lock_timeout` and the holder's record, when it is still held at the deadline.
    """
    s = settings(config)
    wait = s["lock_wait_s"] if timeout_s is None else timeout_s
    path = Path(project_dir) / s["lock_file"]
    try:
        lease = D.acquire_waiting(path, wait, extra={"purpose": holder} if holder else None)
    except D.LeaseHeld as held:
        raise FilingError(f"{LOCK_TIMEOUT}: {path} is held by {held.body.get('holder')} "
                          f"({held.body.get('purpose') or 'unnamed'}) past {wait}s") from held
    try:
        yield lease
    finally:
        lease.__exit__(None, None, None)


# ---------------------------------------------------------------- a git write that waits for a held index (SEL-149)

def index_lock_held(result) -> bool:
    """True when a git command failed because another process holds the index (`index.lock` exists)."""
    return result.returncode != 0 and INDEX_LOCK_MARK in f"{result.stderr or ''}{result.stdout or ''}"


def git_index_waiting(project_dir: Path, *args: str, wait_s: float, git=None, sleep=time.sleep,
                      clock=time.monotonic):
    """Run `git <args>` in `project_dir`; while it fails only because another process holds the index, wait and run
    it again, up to `wait_s` seconds in all, backing off from `INDEX_LOCK_FIRST_DELAY_S` to `INDEX_LOCK_MAX_DELAY_S`.

    Any other failure (a hook's refusal, a bad path) is returned at once: it is the same on every try. The result
    carries `tries` and `waited_s`, so a caller can say how long it waited. `git` is the runner (default
    `dispatch.git`); `sleep` and `clock` are injectable for tests.

    SEL-149: factory's REVIEW-016 filing (2026-12-05T04:07Z) met the dispatcher's record commit on the index; its
    commit failed at once, so did the unstage after it, and the task was registered with its file left staged.
    """
    run = git or D.git
    started = clock()
    deadline = started + wait_s
    delay = INDEX_LOCK_FIRST_DELAY_S
    tries = 1
    while True:
        result = run(project_dir, *args)
        now = clock()
        if not index_lock_held(result) or now >= deadline:
            result.tries = tries
            result.waited_s = round(now - started, 3)
            return result
        sleep(min(delay, deadline - now))
        delay = min(delay * 2, INDEX_LOCK_MAX_DELAY_S)
        tries += 1


def _remove_unborn(project_dir: Path, rel: str, path: Path, wait_s: float) -> str:
    """Remove a task file this call wrote and HEAD does not hold: unstaged (waiting for a held index) and deleted.

    Returns "" when the tree is left as it was, else a sentence naming what is left and the command that clears it,
    for the caller's error: an unstage that still meets the index past its bound leaves the path staged, said loudly.
    """
    if D.git(project_dir, "cat-file", "-e", f"HEAD:{rel}").returncode == 0:
        return ""
    left = ""
    if D.git(project_dir, "ls-files", "--error-unmatch", "--", rel).returncode == 0:
        undone = git_index_waiting(project_dir, "rm", "--cached", "-q", "--ignore-unmatch", "--", rel, wait_s=wait_s)
        if undone.returncode != 0:
            left = (f"; and it is STILL STAGED, the index held past {wait_s} s{_waited(undone)}: run "
                    f"`git rm --cached -- {rel}` in {project_dir}")
    if path.exists():
        path.unlink()
    return left


def _waited(result) -> str:
    """` (after N tries over S s)` for a git result that was retried, else empty."""
    tries = getattr(result, "tries", 1)
    return f" (after {tries} tries over {getattr(result, 'waited_s', 0)} s)" if tries > 1 else ""


# ---------------------------------------------------------------- write, commit and register, in one call

def default_name(content: str, today: str) -> str:
    """`<today>_<slug of the title line>.md`, the cc_tasks naming convention.

    SEL-131 (factory filing a1d441e6): a title that leads with a task number (`# SEL-094: ...`, `# FAC-180 (idea):
    ...`, read by `numbering.description_token`) names the file `<today>_<TOKEN as written>_<slug of the rest>.md`,
    so `numbering.file_token` reads the same number registration's `number_taken` and `next_number` check. Slugging
    the whole title wrote `sel_094_...`, which they do not read, and five numbers were registered twice. The slug's
    length bound applies to the rest of the title, never to the token. A title with no leading token keeps the
    whole-title slug.
    """
    from seldon.core.numbering import description_match
    from seldon.core.returns import slug
    title = next((ln.lstrip("#").strip() for ln in content.splitlines() if ln.startswith("#")), "")
    if not title:
        raise FilingError("the content has no `# <title>` line to name the file from; pass a file name")
    m = description_match(title)
    if m is None:
        return f"{today}_{slug(title)}.md"
    token = title[m.start("prefix"):m.end("token")]
    rest = title[m.end():]
    # `slug` names an empty title `return` (its returns-file default); a title that is only a token gets no slug.
    return f"{today}_{token}_{slug(rest)}.md" if re.search(r"[A-Za-z0-9]", rest) else f"{today}_{token}.md"


def file_task(project_dir: Path, content: str, *, name: Optional[str] = None, actor: str = "cc",
              session_id: Optional[str] = None, emit=None, properties: Optional[dict] = None) -> dict:
    """Write `content` to `<project>/cc_tasks/<name>`, commit it through the hooks and register it, under the lock.

    The registration is `register_task_file` with `allow_untracked=True`, which commits the untracked file it accepts
    (AD-036-R12) after every gate, and applies the AD-038-R18 retry, as `seldon cc register` does. A refusal deletes
    the file again, so a refused filing leaves the project's tree as it was. The whole sequence holds the filing
    lock, which the dispatcher's pass takes before it reads the tree.

    `properties` are recorded on the registered task's own `artifact_created` (`register_task_file`'s `properties`):
    the dispatcher's verdict work records which note family a filing is for there, in the write that makes the task
    (SEL-100). Not applied to an addendum, which creates no task.

    Returns:
        The registration's outcome (`register_task_file`'s dict) with `path` and `rel_path`.

    Raises:
        FilingError: a malformed name, a file already there, the lock not acquired, or the registration's refusal.
    """
    from datetime import datetime, timezone

    from seldon.commands.cc import _get_domain_config, register_task_file, retry_mechanical_refusal
    from seldon.config import get_neo4j_driver, load_project_config

    project_dir = Path(project_dir).expanduser().resolve()
    config = load_project_config(project_dir)
    name = name or default_name(content, datetime.now(timezone.utc).date().isoformat())
    if "/" in name or not name.endswith(".md") or name.startswith("."):
        raise FilingError(f"file name {name!r} must be a bare `<YYYY-MM-DD>_<slug>.md` (it is written into cc_tasks/)")
    too_long = name_refusal(project_dir / "cc_tasks", name)
    if too_long:
        raise FilingError(too_long)
    path = project_dir / "cc_tasks" / name
    rel = f"cc_tasks/{name}"
    driver = get_neo4j_driver(config)
    database = config["neo4j"]["database"]
    if D.is_addendum_name(name):
        try:
            return file_addendum(project_dir, config, driver, database, content, name)
        finally:
            driver.close()
    try:
        with filing_lock(project_dir, config, holder=f"seldon cc file {rel}"):
            if path.exists():
                raise FilingError(f"{FILE_EXISTS}: {rel} already exists; nothing was written (a task file is never "
                                  f"overwritten: file a new one, or an ADDENDUM)")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

            # SEL-149: `require_commit`, so a registration whose commit of this file did not happen (after waiting
            # `filings.index_lock_wait_s` for a held index) refuses before anything is created, and the file goes
            # below. A registered, uncommitted task file is the state the comment below names as fatal.
            def _register(p: Path) -> dict:
                return register_task_file(project_dir=project_dir, config=config, driver=driver, database=database,
                                          domain_config=_get_domain_config(config), session_id=session_id,
                                          task_path=p, actor=actor, allow_untracked=True, emit=emit,
                                          properties=properties, require_commit=True)
            try:
                try:
                    out = _register(path)
                except ValueError as first:
                    out = retry_mechanical_refusal(project_dir=project_dir, config=config, driver=driver,
                                                   database=database, session_id=session_id, task_path=path,
                                                   refusal=str(first), register=_register, actor=actor)
                    if out is None:
                        raise
            except (ValueError, FileNotFoundError) as exc:
                # Every registration refusal comes before anything is created, so the file goes too: a refused filing
                # left on disk would dirty the tree and the dispatcher would refuse c7 for the whole queue.
                # Only the path this call wrote: a path named inside a refusal's text may be someone else's file.
                # SEL-149: the test is HEAD, not the index. This call wrote a path that did not exist, so a version of
                # it HEAD lacks is this call's; one left staged by a failed unstage read as tracked to `ls-files` and
                # stayed, staged, which the reconciler refuses as "a registered task file edited after registration".
                leftover = _remove_unborn(project_dir, rel, path, settings(config)["index_lock_wait_s"])
                raise FilingError(f"{rel} was refused and removed: {exc}{leftover}") from exc
    finally:
        driver.close()
    out["path"] = str(project_dir / out["rel_path"])
    return out


# ---------------------------------------------------------------- an addendum, in one call (SEL-040 Part C)

def addendum_base_stem(name: str) -> Optional[str]:
    """The stem of the task an addendum's file name belongs to, or None when the name is not an addendum's."""
    m = _ADDENDUM_BASE_RE.match(Path(name).name)
    return m.group("stem") if m else None


#: SEL-287: the trailer an addendum's commit carries when a dispatched session filed it (`SELDON_SESSION_ID`). The
#: finish reads it, so a session's own addendum is not named as one it was never given (`dispatch.addenda_not_given`).
FILED_BY_SESSION = "Filed-by-session"
#: The states of a task no session will be launched for again.
_NO_LAUNCH_TO_COME = ("completed", "verified", "superseded", "withdrawn", "rejected")


def addendum_delivery(project_dir: Path, driver, database: str, task_id: str) -> dict:
    """SEL-287 (AD-038-R59): will a session read an addendum filed on this task now? `{reads, state, notice}`.

    A session reads its task's addenda once, before it starts, so the answer is whether a launch is still to come: the
    task's state in the graph, and, for a blocked task, whether its newest finish already merged (`return_unfiled`,
    whose remedy is `cc return`, not a launch). `notice` is what `cc file` and `seldon_cc_file` both print, None when
    the launch is to come and today's reply is true. Nothing here refuses: a late addendum may be written for a
    stopped task's next launch. A record that cannot be read is said, and no reading is promised.
    """
    from seldon.core import events as E
    from seldon.core.completion_gate import MERGED_FINISH_OUTCOMES
    try:
        with driver.session(database=database) as s:
            row = s.run("MATCH (t:Artifact {artifact_id: $i}) RETURN t.state AS st", i=task_id).single()
        state = row["st"] if row else None
        launch = finish = None
        for e in E.read_events(Path(project_dir)):
            p = e.get("payload") or {}
            if p.get("task_id") != task_id:
                continue
            if e.get("event_type") == D.EVENT_LAUNCHED:
                launch, finish = p, None
            elif e.get("event_type") == D.EVENT_FINISHED:
                finish = p
    except Exception as exc:                                        # noqa: BLE001 - said in the reply; it is filed
        return {"reads": "unknown", "state": None, "notice":
                f"whether a session will read it is not known: the task's launch record could not be read "
                f"({type(exc).__name__}: {str(exc)[:200]})"}
    if state in _NO_LAUNCH_TO_COME or (state == BLOCKED_STATE
                                       and (finish or {}).get("outcome") in MERGED_FINISH_OUTCOMES):
        said = state if state in _NO_LAUNCH_TO_COME else "merged"
        return {"reads": "no_session", "state": state, "notice":
                f"LATE: this task is {said}, so no session is due to read it. File a new task for what it asks"}
    if state == "in_progress":
        me = os.environ.get("SELDON_SESSION_ID")
        if me and me == (launch or {}).get("child_session_id"):
            return {"reads": "own", "state": state, "notice":
                    "OWN: this session wrote it, and no other session is due to read it. Say in the RESULT what it "
                    "changes"}
        return {"reads": "if_relaunched", "state": state, "notice":
                "LATE: this task is running, and its session read its addenda before it started, so it is not due to "
                "read this one. A relaunch would, if the task stops before it merges; otherwise file a new task"}
    if state == BLOCKED_STATE:
        return {"reads": "next_launch", "state": state, "notice":
                "this task is blocked: its next launch reads it, if there is one"}
    return {"reads": "next_launch", "state": state, "notice": None}


def file_addendum(project_dir: Path, config: dict, driver, database: str, content: str, name: str) -> dict:
    """Write an addendum into cc_tasks/ and commit it, under the filing lock; register nothing (AD-038-R26).

    An addendum belongs to its base task: the dispatcher and the session read it as the task's sibling (the dispatch
    line tells every session to read `<stem>_ADDENDUM*.md`), so it needs no artifact, no candidacy headers and no
    registration gate. What it still may not do is carry a candidacy header (AD-038-R24), and it must belong to a
    task: the base file must exist and be registered (`addendum_without_task` otherwise). A refused or uncommittable
    addendum is removed again, so the tree is left as it was (AD-038-R20's contract).

    Returns ``{artifact_id, base_task, base_file, rel_path, path, addendum, existing, source_commit, delivery}``;
    `artifact_id` is the base task's id, the task the addendum amends, and `delivery` says whether a session is due to
    read it (:func:`addendum_delivery`, SEL-287), read after the commit so a launch that came first is seen.
    """
    from seldon.commands.cc import _find_existing

    rel = f"cc_tasks/{name}"
    path = Path(project_dir) / rel
    too_long = name_refusal(path.parent, name)
    if too_long:
        raise FilingError(too_long)
    stem = addendum_base_stem(name)
    if stem is None:
        raise FilingError(f"{name!r} reads as an addendum but not as `<task stem>_ADDENDUM_<NN>[_<slug>].md`; name it "
                          f"after its task's file")
    base_rel = f"cc_tasks/{stem}.md"
    refusal = D.addendum_header_refusal(content)
    if refusal:
        raise FilingError(f"{rel} was refused and not written: {refusal}")
    with filing_lock(project_dir, config, holder=f"seldon cc file {rel}"):
        base_id = _find_existing(driver, database, base_rel) if (Path(project_dir) / base_rel).is_file() else None
        if base_id is None:
            raise FilingError(f"{ADDENDUM_ORPHAN}: {rel} names task file {base_rel}, which "
                              f"{'is not registered' if (Path(project_dir) / base_rel).is_file() else 'does not exist'}"
                              f"; an addendum amends a registered task. Nothing was written.")
        if path.exists():
            raise FilingError(f"{FILE_EXISTS}: {rel} already exists; nothing was written (an addendum is never "
                              f"overwritten: file the next number)")
        path.write_text(content, encoding="utf-8")
        # SEL-149: each git write waits `filings.index_lock_wait_s` for an index another writer holds.
        wait = settings(config)["index_lock_wait_s"]
        added = git_index_waiting(project_dir, "add", "--", rel, wait_s=wait)
        session = os.environ.get("SELDON_SESSION_ID")
        done = None if added.returncode else git_index_waiting(
            project_dir, "commit", "-q", "-m",
            f"addendum: {rel} to task {base_id[:8]} ({stem}), filed in one call (AD-038-R26)",
            *(["-m", f"{FILED_BY_SESSION}: {session}"] if session else []), "--", rel, wait_s=wait)
        if added.returncode or done.returncode:
            failed = added if added.returncode else done
            leftover = _remove_unborn(project_dir, rel, path, wait)
            raise FilingError(f"{rel} could not be committed and was removed{_waited(failed)}: "
                              f"{(failed.stderr or failed.stdout).strip()[-500:]}{leftover}")
        sha = D.git(project_dir, "rev-parse", "HEAD").stdout.strip()
        delivery = addendum_delivery(project_dir, driver, database, base_id)
    return {"artifact_id": base_id, "base_task": base_id, "base_file": base_rel, "rel_path": rel,
            "path": str(path), "addendum": True, "existing": False, "source_commit": sha, "delivery": delivery}
