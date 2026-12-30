"""Prior-art receipts: search, verify, record (AD-036).

    seldon prior-art search --internal "<query>"   # the operator's own repositories
    seldon prior-art search --graphs "<query>"     # the built graph indexes, in-process (AD-036-R59)
    seldon prior-art verify docs/design/<note>.md  # re-run every receipt the note carries

**Why this exists.** The rule "search the prior art, internal and external, before writing a
design" was written in three repositories and bound in one (AD-036 section 1). A rule held in
prose decays inside an agent's session; a gate outside the agent does not. This module is the
gate's instrument: it runs the searches, prints what it found as RECEIPTS a note author pastes, and
re-runs a note's receipts to check that each cited hit is really there (AD-036-R1, R2).

**A receipt is a re-runnable query, not a logged assertion** (reproducible builds: a second party
re-derives the claim from declared inputs). So every receipt names the exact corpus it ran
against: a graph receipt names the index release and its sha256; an internal receipt names the
repository and its commit. Verification re-runs the query against that named corpus and passes the
receipt only when every cited id or line is in the result. A corpus that is no longer loadable
fails as `release_unavailable`, naming it.

**The receipt grammar** (one bullet per receipt, inside `### External` or `### Internal` under a
`## Prior art` heading; prose around the bullets is allowed and ignored):

    - graph receipt: query "<q>" | release <export file> sha256:<64 hex> | rows <row id>, <row id>
    - internal receipt: query "<q>" | repo <name>@<40-hex commit> | hits <path>:<line>, <path>:<line>
    - web receipt: url <https://...> | retrieved <YYYY-MM-DD>

**The graph arm was the "library" arm** until AD-036-R59 (SEL-201, operator ruling of 2026-12-05: "Library" names
one thing, factory's Library). A `library receipt:` line written before it is the same receipt in its old words and
verifies, for all time, exactly as a `graph receipt:` line does (R60); a search writes only `graph receipt:`.

`rows none` / `hits none` is the receipt of a search that found nothing, which is the only form a
"no prior art" finding may take (R1). A hit in a file the repository does not track (a gitignored
handoff) carries its content hash, `<path>:<line>#sha256=<12 hex>`, because a commit does not pin
it. A root that is not a git repository is named `<name>@tree:<64 hex>`, the digest of every file
searched. A query may not contain a double quote. A hit path is percent-encoded (RFC 3986 section
2.1) for `%`, `,` and whitespace, the three characters the grammar uses or splits on; every other
character is written as it is (AD-036 ADDENDUM 04).

**The internal arm** is lexical: case-insensitive, every query term must occur in one paragraph
(a run of non-blank lines), each term matched at a word start, so `pin` finds `pinned`. Paragraphs
are ranked by BM25 (Robertson and Zaragoza 2009) with the parameters in `seldon.yaml`; ranking
only orders what is printed, and verification checks membership in the full match set, so a later
file that outranks a cited hit never fails a receipt. AD-036-R3 says "ripgrep": the semantics are
ripgrep's (a fixed-string, case-insensitive search), but the files are read from git's object
store at the named commit, because verification must re-run the search against that commit and
ripgrep reads only a working tree. The departure is recorded in AD-036 ADDENDUM 01.

**Where verdicts go.** `verify` appends one `provenance` event per run to the governed ledger
(or, in a project with no governed graph, to `gate.verdict_ledger_without_governed`; AD-036
ADDENDUM 03) through squiddy's single write path (`squiddy.ledger.append`): the note's path and sha256, every
addendum's, each receipt's status and the overall verdict (AD-036-R4). `provenance` is the kit's
kind for statements about the graph that no projection imports, so `seldon governed sync` is
unchanged. `seldon verify` reads the newest verdict for a note's current hash.

**Dependencies.** The graph arm and the ledger write import squiddy lazily; everything else is
the standard library, PyYAML and git.
"""
from __future__ import annotations

import copy
import datetime as _dt
import hashlib
import json
import math
import os
import re
import subprocess
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator, Optional

import yaml

from seldon.core import workspace_port as WP

#: Bumped when the matching, ranking, grammar or verdict rules change. R5's recall control is
#: re-run on every bump, and every logged query and verdict carries it.
TOOL_VERSION = "prior-art/1"

#: Receipt statuses (PA-001 Part A step 2).
PASS = "pass"
ID_NOT_RETURNED = "id_not_returned"
RELEASE_UNAVAILABLE = "release_unavailable"
MALFORMED = "malformed"
#: AD-036-R14 (ADDENDUM 07, DISP-003R): an internal receipt whose every cited location is inside the note under
#: verification (its base or any addendum). The internal arm leaves that note out of its own search (a note is not
#: prior art for itself), so such a receipt can never be returned; it neither passes nor fails the note.
SELF_CITATION = "self_citation"
#: AD-036-R19 (SEL-029 Part A, SEL-028): a library receipt whose named release cannot be rebuilt, every one of whose
#: rows a release the library still carries contains (the served one first). The receipt is not rewritten in the note;
#: its verdict line names the release it was verified against (`Receipt.verified_against`), and the ledger carries it.
SUPERSEDED = "pass (superseded)"
#: A graph receipt whose rows today's search of its release leaves out, and the search under an earlier default segment
#: rule of squiddy's returned (AD-036-R2 as amended by ADDENDUM 33, SEL-282). Its detail names the rule.
EARLIER_RULE = "pass (earlier segment rule)"
#: Statuses that do not fail a note.
NOT_FAILING = (PASS, SELF_CITATION, SUPERSEDED, EARLIER_RULE)

#: Every default `block_kinds` squiddy has searched under (`squiddy.extract.DEFAULT_BLOCK_KINDS`), oldest first; the
#: last is the one in force (AD-036 ADDENDUM 33). squiddy fills a `parsed` index's places with rows whose block the
#: segment rule admits (its DN-050 R-229). Since SQ-260 a release records its rule and every search of it uses that one;
#: this list is only for a release that recorded none (seldon-biblio's `076422bb`), which is searched under the default
#: installed when the search runs. A fact about squiddy's history, not a setting: while a note cites such a release, a
#: change of squiddy's default needs a line here, and a receipt that fails says when one is missing.
KIT_BLOCK_KINDS = (
    ("squiddy's default before SQ-240 (b60a3829, 2026-12-20)", ("text", "table", "list")),
    ("squiddy's default since SQ-240 (b60a3829, 2026-12-20)", ("text", "table", "list", "page", "paragraph")),
)
#: How many register releases besides the served one a superseded receipt is resolved against, newest first, when
#: `prior_art.library.superseded_releases` is not set. Each costs one pass over the library's corpus checkpoint
#: (0.6 GB on 2026-11-08), so the default is bounded; 0 means the served release only.
SUPERSEDED_RELEASES_DEFAULT = 3

#: The governed-ledger event type a verdict is written as.
VERDICT_EVENT = "prior_art_verdict"

_HEADING_RE = re.compile(r"^##\s+(?:\d+\.\s*)?Prior art\s*$", re.IGNORECASE)
_SUB_RE = re.compile(r"^###\s+(External|Internal)\b", re.IGNORECASE)
#: AD-036-R59, R60 (SEL-201): the graph arm's receipt kind, and the word its receipts were written with before R59.
#: The reader takes both and parses each to `GRAPH_KIND`; the writer writes only `graph receipt:`. A note is never
#: rewritten, so the old word is read for all time.
GRAPH_KIND = "graph"
LEGACY_GRAPH_KIND = "library"
#: AD-036-R62, R63 (SEL-231): the kinds of a reference line before it is resolved against the saved store. Neither
#: survives a verify: each resolves to the saved receipts' own kinds, or fails with its reason.
SAVED_KIND = "saved"
READ_NONE_KIND = "read-none"
#: AD-036-R62: the saved store, beside the query log (`prior_art.log`) in the same directory, so it follows the log to
#: wherever a project puts it with no key of its own (a new seldon.yaml key would be refused by the release a merging
#: pass runs; SEL-114). A file-name convention, as the log's own lines are, not a tunable.
SAVED_STORE_NAME = "prior_art_receipts.jsonl"
#: The hex digits of a saved search's sha256 a search prints as its id: 64 bits, the length squiddy's export register
#: cites a release by (`EXPORT_REGISTER`'s sha16), and short enough for one line. A note may cite 16 to 64 digits; a
#: prefix two saved searches share is refused, never guessed between.
SAVED_ID_HEX = 16
#: Where the saved-receipt and read-none forms are ruled, named wherever a search prints them.
SAVED_IN = "AD-036-R62, R63, AD-036 ADDENDUM 30"
#: The query log's `arm` for the graph arm (search and verify), and the `seldon prior-art search` flag that runs it.
GRAPHS_ARM = "graphs"
GRAPHS_FLAG = "--graphs"
#: Where the rename is ruled, named in every refusal of an old name.
RENAMED_IN = "AD-036-R59, AD-036 ADDENDUM 29"
#: The one-line refusal of the old flag (or arm name), naming the new one and the ruling.
LIBRARY_FLAG_REFUSED = (f"--library is renamed {GRAPHS_FLAG} ({RENAMED_IN}): \"Library\" names factory's Library "
                        f"only; run `seldon prior-art search {GRAPHS_FLAG} \"<query>\"`")
_RECEIPT_START_RE = re.compile(r"^\s*[-*]\s+(graph|library|internal|web)\s+receipt:\s*(.*)$",
                               re.IGNORECASE)
_LOOSE_RECEIPT_RE = re.compile(r"^\s*[-*]\s+.*\breceipt\s*:", re.IGNORECASE)
#: AD-036-R62 (SEL-231): `- saved receipt: <id>` cites, by its content address, the receipts one search saved
#: (`save_search`); verify re-reads them from the store and re-runs each as if it were written in the note.
#: AD-036-R63: `- read-none receipt: saved <id> | [graph <name> | ]reader <who> | rows <id>, ... | rows all <n>`
#: records that the rows of a saved graph receipt were read and none was on topic. Both are matched before
#: `_LOOSE_RECEIPT_RE`, which would otherwise refuse them as an unknown kind.
_SAVED_START_RE = re.compile(r"^\s*[-*]\s+saved\s+receipt\s*:\s*(.*)$", re.IGNORECASE)
_READ_NONE_START_RE = re.compile(r"^\s*[-*]\s+read-none\s+receipt\s*:\s*(.*)$", re.IGNORECASE)
_SAVED_ID_RE = re.compile(r"^([0-9a-f]{16,64})$")
_READ_NONE_RE = re.compile(r"^saved ([0-9a-f]{16,64}) \| (?:graph ([A-Za-z0-9_.\-]+(?:/[A-Za-z0-9_.\-]+)?) \| )?"
                           r"reader ([^|]*?\S) \| rows (.+)$")
_ROWS_ALL_RE = re.compile(r"^all (\d+)$")
#: AD-036-R21 (SEL-036): `| graph <name> |` names the graph a receipt's rows came from. Optional: a receipt
#: without it names the FIRST graph `prior_art.graphs.graph` lists, which is the only graph every receipt written
#: before R21 could name (squiddy's library), so each of them verifies as it did. AD-036-R26 (SEL-039): another
#: project's graph, named on a call, is `<repository>/<graph>`, so the name takes one optional `/`.
_LIB_RE = re.compile(r'^query "([^"]+)" \| (?:graph ([A-Za-z0-9_.\-]+(?:/[A-Za-z0-9_.\-]+)?) \| )?'
                     r'release (\S+) sha256:([0-9a-f]{64}) '
                     r'\| rows (.+)$')
#: AD-036-R48 (SEL-178R): `| tier record |` before `repo` names the record tier; a receipt naming no tier (every one
#: written before R48) or `tier design` is the design tier's.
_INT_RE = re.compile(r'^query "([^"]+)" \| (?:tier (design|record) \| )?repo ([A-Za-z0-9_.\-]+)@((?:tree:)?[0-9a-f]{40,64}) '
                     r'\| hits (.+)$')
_WEB_RE = re.compile(r"^url (https?://\S+) \| retrieved (\d{4}-\d{2}-\d{2})$")
_HIT_RE = re.compile(r"^(\S+?):(\d+)(?:#sha256=([0-9a-f]{12}))?$")
_ROW_RE = re.compile(r"^\S+#\S+$|^\S+$")
#: AD-036-R41 (SEL-123): an erratum's `receipt correction:` line names one receipt line of a committed family member
#: and carries the receipt to judge in its place. Matched before any receipt pattern, wherever it stands in a file, so
#: the receipt it carries is never read as a receipt of the section it sits in. The grammar:
#: `<member path>:<line> sha256:<64 hex> | reason <text> | <graph|library|internal|web> receipt: <R1 body>`; the carried
#: receipt goes through `_parse_receipt`, the one receipt parser.
_CORRECTION_START_RE = re.compile(r"^\s*[-*]\s+receipt\s+correction\s*:\s*(.*)$", re.IGNORECASE)
_CORRECTION_RE = re.compile(r"^(\S+):(\d+) sha256:([0-9a-f]{64}) \| reason (.+?) \| "
                            r"(graph|library|internal|web) receipt:\s*(.*)$", re.IGNORECASE)
#: The name markers of an erratum, the one family member a receipt correction is honoured in (AD-036-R41).
ERRATUM_MARKERS = ("_erratum_", "_ERRATUM_")
#: A sentence asserting that nothing was found. Allowed only beside a receipt that found nothing.
_NO_PRIOR_ART_RE = re.compile(r"\bno\s+(?:internal\s+|external\s+)?(?:prior\s+art|precedent)\b",
                              re.IGNORECASE)
#: A note's identifier, at the start of its name (seldon `AD-036_...`) or after a date prefix
#: (squiddy `2026-10-10_DN-043_...`). SQ-010 Part 0: anchored at the start only, a date-prefixed note
#: never found its addenda.
_NOTE_ID_RE = re.compile(r"^(?:\d{4}-\d{2}-\d{2}_)?((?:AD|DN)-\d{3})(?=_|\.md$)")


class PriorArtError(Exception):
    """Configuration or corpus problem. Fatal: no receipt is printed or verified around it."""


# ------------------------------------------------------------------------------ configuration

@dataclass(frozen=True)
class Root:
    name: str
    path: Path
    include: tuple


@dataclass(frozen=True)
class Settings:
    project_dir: Path
    log: Path
    roots: tuple
    suffixes: tuple
    top_n: int
    max_file_bytes: int
    k1: float
    b: float
    library_graph: Path
    library_k: int
    #: Register releases besides the served one a superseded receipt is checked against (`SUPERSEDED`).
    library_superseded_releases: int
    design_dir: str
    baseline: Path
    exempt_globs: tuple
    #: Where a verdict goes in a project that keeps no governed graph (AD-036 ADDENDUM 03).
    verdict_ledger_without_governed: Path
    #: The seldon.yaml whose block was used, when the project's block is a `ref`; None when the
    #: project defines the block itself.
    defined_in: Optional[Path] = None
    #: AD-036-R21 (SEL-036): every library graph, `((name, path), ...)` in the order `library.graph` lists them; the
    #: first is `library_graph`. A graph's name is its directory's name, unique across the list. Empty only for a
    #: Settings built by hand (tests), which then means `library_graph` alone.
    library_graphs: tuple = ()
    #: AD-036-R25 (SEL-039): the project's own graphs as `((name, path), ...)` when it declares
    #: `prior_art.own_graphs`; None when it does not, and then every served graph in `own_repo` is its own.
    own_graphs: Optional[tuple] = None
    #: The project's repository, at the primary checkout (`corpus_anchor`): where its own graphs live, and the
    #: sibling of every other project a call may name (`<repository>/<graph>`, AD-036-R26). None for a Settings built
    #: by hand, which then has no own graphs.
    own_repo: Optional[Path] = None
    #: The repository of the block a `ref` names (AD-036 ADDENDUM 03), at its primary checkout; None when the project
    #: defines its block itself. A listed graph inside it is that project's own, not this one's (AD-036-R25).
    referenced_repo: Optional[Path] = None
    #: SEL-063 (AD-036-R32 as amended by ADDENDUM 17): what this machine narrowed, said in every search's output and
    #: log line. A portfolio file not on disk is one; the search is then `internal_roots` alone.
    notes: tuple = ()
    #: AD-036-R48 (SEL-178R): `prior_art.internal.record_include`, the record tier's globs (task RESULTs, after-action
    #: reports, evidence); None when the key is absent, and then there is no record tier and every search is today's.
    record_include: Optional[tuple] = None
    #: AD-036-R48: the record tier's roots: every design-tier root, by the same name and path, with `record_include`
    #: in place of its own include. Empty when `record_include` is None.
    record_roots: tuple = ()
    #: AD-036-R68 (SEL-366): `prior_art.graphs.former_names` as `((former folder, folder after the rename), ...)`,
    #: absolute. Empty when nothing is declared.
    former_graphs: tuple = ()


_REQUIRED = ("log", "internal_roots", "internal", "gate")
#: AD-036-R61 (SEL-201): the graph arm's config block, `prior_art.graphs`, and its name before R59. A block carries
#: exactly one of them. The promoted release (SEL-114's pin) requires `library`, so seldon.yaml keeps the old key until
#: a follow-up switches it once this release is promoted; this release reads either.
GRAPHS_KEY = "graphs"
LEGACY_GRAPHS_KEY = "library"


def graphs_block(block: dict, where: str) -> dict:
    """The graph arm's block: `prior_art.graphs`, else `prior_art.library` (AD-036-R61). Both, or neither, refused."""
    has = [k for k in (GRAPHS_KEY, LEGACY_GRAPHS_KEY) if k in block]
    if len(has) == 2:
        raise PriorArtError(f"{where} names both `{GRAPHS_KEY}` and `{LEGACY_GRAPHS_KEY}`: they are one block, the graph "
                            f"arm's, renamed ({RENAMED_IN}); keep `{GRAPHS_KEY}` only")
    if not has:
        raise PriorArtError(f"{where} block missing ['{GRAPHS_KEY}'] (the graph arm's block; `{LEGACY_GRAPHS_KEY}` "
                            f"before {RENAMED_IN})")
    return block[has[0]]

#: The key that makes a project's `prior_art:` block a reference (AD-036 ADDENDUM 03).
REF_KEY = "ref"
#: AD-036-R25 (SEL-039): a project's own library graphs, declared. Per project like the baseline: a referencing block
#: may set it, and the definer's value is never inherited (seldon's own graphs are not a consumer's).
OWN_GRAPHS_KEY = "own_graphs"
#: What a referencing block may set for itself, and nothing else: one definition, never a copy
#: (SQ-010 Part 0). The baseline is per project because it lists THAT project's grandfathered
#: notes, and `own_graphs` because it names THAT project's graphs (AD-036-R25); every other key is
#: the machine's one rule and lives only in the file the ref names.
REF_LOCAL_KEYS = {"ref": None, OWN_GRAPHS_KEY: None, "gate": ("baseline",)}
#: Where a project keeps its graphs, one directory each holding a `graph.yaml`: the layout `squiddy init` writes and
#: every governed repository uses (`graphs/seldon-biblio`, `graphs/hazbrief-corpus`). The kit's layout, not a tunable.
GRAPHS_DIR = "graphs"
GRAPH_FILE = "graph.yaml"
#: AD-036-R68 (SEL-366): the former names of renamed graphs, inside the graph arm's block: `{<repository>/<former name>:
#: <present name>}`. Declared rather than read from the link a rename leaves, because receipts outlive the link.
FORMER_NAMES_KEY = "former_names"
FORMER_IN = "AD-036-R68, AD-036 ADDENDUM 38"
#: A graph's receipt name: its directory's name, or `<repository>/<graph>` for another project's (AD-036-R26).
_GRAPH_PART_RE = re.compile(r"^[A-Za-z0-9_.\-]+$")


def resolve_block(project_dir: Path, config: dict) -> tuple[dict, Path, Optional[Path]]:
    """The `prior_art:` block this project runs under: its own, or the one its `ref` names.

    A referencing block is `ref: <file>#<dotted.key>` plus `gate.baseline`, the same
    `<file>#<dotted.path>` form as `dispatch.standing_band_ref` (`seldon.core.dispatch.
    resolve_standing_band`). The file is relative to the referencing seldon.yaml's directory, and
    `~` is expanded. It is read from disk even inside the commit hook: the defining file belongs to
    another repository, whose index this repository's commit cannot stage.

    Returns:
        `(block, definer_dir, defined_in)`: the block with the project's own baseline merged in,
        the directory corpus paths resolve against, and the defining file (None for a block the
        project defines itself, whose definer_dir is the project).

    Raises:
        PriorArtError: No block; a referencing block that sets anything but `ref` and
            `gate.baseline`, or omits the baseline; a malformed ref; a missing file or key; a
            target that is itself a ref (a chain would make "the one definition" two hops away).
    """
    project_dir = Path(project_dir).resolve()
    block = config.get("prior_art")
    if not isinstance(block, dict):
        raise PriorArtError("seldon.yaml has no `prior_art:` block (AD-036-R3)")
    if REF_KEY not in block:
        return block, project_dir, None
    ref = block[REF_KEY]
    if not isinstance(ref, str) or "#" not in ref:
        raise PriorArtError(f"prior_art.ref {ref!r} is not a reference: expected "
                            f"`<file>#<dotted.key>` (AD-036 ADDENDUM 03)")
    rel, dotted = ref.split("#", 1)
    written = Path(os.path.expanduser(rel))
    # The ref is a repository-level path, like the corpus paths, so it anchors where they do: at the primary
    # checkout when the project is a linked worktree (AD-036 ADDENDUM 08). Read from the worktree,
    # `../seldon/seldon.yaml` named `.claude/worktrees/seldon/seldon.yaml` and the hook refused every commit.
    naive = (written if written.is_absolute() else project_dir / written).resolve()
    target = (written if written.is_absolute() else corpus_anchor(project_dir) / written).resolve()
    extra = sorted(set(block) - set(REF_LOCAL_KEYS))
    gate_local = block.get("gate") or {}
    if not isinstance(gate_local, dict):
        raise PriorArtError("prior_art.gate in a referencing block must be a mapping holding "
                            "only `baseline`")
    extra += [f"gate.{k}" for k in sorted(set(gate_local) - set(REF_LOCAL_KEYS["gate"]))]
    if extra:
        raise PriorArtError(f"prior_art is a reference to {target}, so it may set only `ref` and "
                            f"`gate.baseline`; it also sets {extra}. One definition, never a copy: "
                            f"change those in {target} (AD-036 ADDENDUM 03)")
    if not gate_local.get("baseline"):
        raise PriorArtError(f"prior_art is a reference to {target} and sets no `gate.baseline`; "
                            f"each project lists its own grandfathered notes (AD-036-R4, "
                            f"ADDENDUM 03)")
    if not target.is_file():
        also = "" if naive == target else f" (read from this worktree it would name {naive})"
        raise PriorArtError(f"prior_art.ref {ref!r} names {target}, which does not exist{also}; a ref resolves "
                            f"at the primary checkout (AD-036 ADDENDUM 08)")
    node = WP.parsed_yaml(target.read_text(encoding="utf-8"))
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            raise PriorArtError(f"prior_art.ref {ref!r}: {target} has no {dotted!r}")
        node = node[part]
    if not isinstance(node, dict):
        raise PriorArtError(f"prior_art.ref {ref!r} resolves to {type(node).__name__}, not a "
                            f"prior_art block")
    if REF_KEY in node:
        raise PriorArtError(f"prior_art.ref {ref!r} resolves to another reference "
                            f"({node[REF_KEY]!r}); a ref must name the definition itself, never "
                            f"a chain (AD-036 ADDENDUM 03)")
    # AD-036-R25: the definer's own graphs are the definer's; the project's own, if it declares them, are its own.
    merged = {k: v for k, v in node.items() if k != OWN_GRAPHS_KEY}
    if OWN_GRAPHS_KEY in block:
        merged[OWN_GRAPHS_KEY] = block[OWN_GRAPHS_KEY]
    merged["gate"] = {**(node.get("gate") or {}), "baseline": gate_local["baseline"]}
    return merged, target.parent, target


def corpus_anchor(definer_dir: Path) -> Path:
    """The directory a block's relative CORPUS paths resolve against: `definer_dir`, or, when it lies in a linked git
    worktree, the same directory in that repository's primary checkout (AD-036 ADDENDUM 06).

    The corpus is the machine's: `../squiddy` in seldon's block names the repository beside the primary checkout.
    Resolved inside a dispatched session's worktree (`<primary>/.claude/worktrees/<name>`) it named
    `.claude/worktrees/squiddy`, which does not exist, so every sibling receipt and every library receipt verified
    from a worktree failed as `release_unavailable` (MCP-001 RESULT, 2026-10-17). A worktree shares the primary's
    object store, so a receipt's commit is readable from either; only the on-disk layout differs. A directory that is
    not in a git work tree, or is the primary itself, is returned unchanged.
    """
    definer_dir = Path(definer_dir).resolve()

    def ask(question: tuple) -> subprocess.CompletedProcess:
        # As text, the form the port's other callers keep: `hooks.toplevel` and `worktree.primary_checkout`.
        done = _git(definer_dir, *question)
        return subprocess.CompletedProcess(done.args, done.returncode, os.fsdecode(done.stdout), os.fsdecode(done.stderr))
    # SEL-358: asked once per directory inside a pass (`workspace_port`); outside one, every time.
    top = WP.remembered(definer_dir, WP.TOPLEVEL, lambda: ask(WP.TOPLEVEL))
    common = WP.remembered(definer_dir, WP.COMMON_DIR, lambda: ask(WP.COMMON_DIR))
    if top.returncode != 0 or common.returncode != 0:
        return definer_dir
    common_dir = Path(common.stdout.strip()).resolve()
    if common_dir.name != ".git":
        return definer_dir            # a bare repository's worktree: no primary checkout to anchor at
    primary, here = common_dir.parent, Path(top.stdout.strip()).resolve()
    if here == primary:
        return definer_dir
    return primary / definer_dir.relative_to(here)


def settings(project_dir: Path, config: dict) -> Settings:
    """The `prior_art:` block of seldon.yaml, validated. Every key is required: a missing one is a
    configuration error named here, never a default the reader cannot see.

    The block may be a reference (`resolve_block`). Paths then resolve by origin, the rule
    TypeScript's tsconfig `extends` uses ("relative paths found in the configuration file will be
    resolved relative to the configuration file they originated in"), split by what a path names:
    the CORPUS (internal_roots[].path, graphs.graph) is the machine's and resolves against the
    defining file's directory; the PROJECT'S OWN STATE (log, gate.design_dir, gate.baseline,
    gate.verdict_ledger_without_governed) resolves against the project using the block. For a
    block a project defines itself the two directories are the same.

    A defining file inside a linked git worktree anchors its corpus at the PRIMARY checkout
    (`corpus_anchor`, AD-036 ADDENDUM 06): `../squiddy` names the primary's sibling, and a
    dispatched session's worktree under `.claude/worktrees/` has no siblings.
    """
    project_dir = Path(project_dir).resolve()
    block, definer_dir, defined_in = resolve_block(project_dir, config)
    corpus_dir = corpus_anchor(definer_dir)
    where = f"{defined_in} prior_art" if defined_in else "seldon.yaml prior_art"
    missing = [k for k in _REQUIRED if k not in block]
    if missing:
        raise PriorArtError(f"{where} block missing {missing}")
    internal, gate = block["internal"], block["gate"]
    library = graphs_block(block, where)
    library_key = GRAPHS_KEY if GRAPHS_KEY in block else LEGACY_GRAPHS_KEY
    for name, sub, keys in (("internal", internal, ("default_include", "suffixes", "top_n",
                                                     "max_file_bytes", "bm25")),
                            (library_key, library, ("graph", "k")),
                            ("gate", gate, ("design_dir", "baseline", "exempt_globs",
                                            "verdict_ledger_without_governed"))):
        miss = [k for k in keys if k not in (sub or {})]
        if miss:
            raise PriorArtError(f"{where}.{name} missing {miss}")

    def at(base: Path, p: str) -> Path:
        q = Path(os.path.expanduser(str(p)))
        return q if q.is_absolute() else (base / q).resolve()

    roots = []
    for row in block["internal_roots"]:
        if not isinstance(row, dict) or not row.get("name") or not row.get("path"):
            raise PriorArtError(f"prior_art.internal_roots row {row!r} needs `name` and `path`")
        roots.append(Root(name=str(row["name"]), path=at(corpus_dir, row["path"]),
                          include=tuple(row.get("include") or internal["default_include"])))
    names = [r.name for r in roots]
    if len(set(names)) != len(names):
        raise PriorArtError(f"prior_art.internal_roots names are not unique: {names}")
    notes: list = []
    roots += portfolio_roots(block, corpus_dir, internal, roots, where, notes)
    former = former_graphs_of(library.get(FORMER_NAMES_KEY), corpus_dir.parent, f"{where}.{library_key}")
    graphs = library_graphs_of(library["graph"], lambda p: graph_now(at(corpus_dir, p), former), where,
                               key=f"{library_key}.graph")
    # AD-036-R25: the project's own graphs live in ITS repository, at the primary checkout like every corpus path
    # (ADDENDUM 06: a worktree holds no served export, which is gitignored).
    own_repo = corpus_anchor(project_dir)
    own = None
    if block.get(OWN_GRAPHS_KEY) is not None:
        own = library_graphs_of(block[OWN_GRAPHS_KEY], lambda p: graph_now(at(own_repo, p), former),
                                f"{project_dir / 'seldon.yaml'} prior_art", key=OWN_GRAPHS_KEY)

    record_include = _record_include(internal, where)
    record_roots = (tuple(Root(name=r.name, path=r.path, include=record_include) for r in roots)
                    if record_include is not None else ())
    return Settings(project_dir=project_dir, log=at(project_dir, block["log"]), roots=tuple(roots),
                    suffixes=tuple(internal["suffixes"]), top_n=int(internal["top_n"]),
                    max_file_bytes=int(internal["max_file_bytes"]),
                    k1=float(internal["bm25"]["k1"]), b=float(internal["bm25"]["b"]),
                    library_graph=graphs[0][1], library_graphs=graphs, library_k=int(library["k"]),
                    library_superseded_releases=int(library.get("superseded_releases",
                                                                SUPERSEDED_RELEASES_DEFAULT)),
                    design_dir=str(gate["design_dir"]), baseline=at(project_dir, gate["baseline"]),
                    exempt_globs=tuple(gate["exempt_globs"]),
                    verdict_ledger_without_governed=at(project_dir,
                                                       gate["verdict_ledger_without_governed"]),
                    defined_in=defined_in, own_graphs=own, own_repo=own_repo,
                    referenced_repo=corpus_dir if defined_in else None, notes=tuple(notes),
                    record_include=record_include, record_roots=record_roots, former_graphs=former)


#: AD-036-R48 (SEL-178R): the key naming the record tier's globs, inside `prior_art.internal`. Optional: absent, there
#: is no record tier, so a release that cannot read it and a project that has not turned it on search as before.
RECORD_INCLUDE_KEY = "record_include"
#: The two tiers of the internal arm (AD-036-R48). A receipt names `tier record`; a receipt naming no tier is the
#: design tier's, which is every receipt written before R48.
TIER_DESIGN = "design"
TIER_RECORD = "record"
TIERS = (TIER_DESIGN, TIER_RECORD)


def _record_include(internal: dict, where: str) -> Optional[tuple]:
    """`prior_art.internal.record_include` as a tuple of globs, or None when the key is absent.

    Raises:
        PriorArtError: The key is present and is not a non-empty list of non-empty glob strings. Present and empty
            would be a tier that searches nothing, which is a mistake to name, not a silent no-op.
    """
    if RECORD_INCLUDE_KEY not in internal or internal[RECORD_INCLUDE_KEY] is None:
        return None
    value = internal[RECORD_INCLUDE_KEY]
    if not isinstance(value, list) or not value or not all(isinstance(g, str) and g.strip() for g in value):
        raise PriorArtError(f"{where}.internal.{RECORD_INCLUDE_KEY} must be a non-empty list of path globs "
                            f"(AD-036-R48); got {value!r}")
    return tuple(value)


#: SEL-052 (factory's 2026-11-26 filing, item 1): the registered repositories come from ONE list, the portfolio's,
#: never a second hand-kept copy in `internal_roots`. `<file>#<dotted.key>` naming a `{name: path}` map, paths relative
#: to that file's directory, the `standing_band_ref` form.
ROOTS_FROM_KEY = "internal_roots_from"
def portfolio_roots(block: dict, corpus_dir: Path, internal: dict, explicit: list, where: str,
                    notes: Optional[list] = None) -> list:
    """The roots `internal_roots_from` adds: every repository the portfolio lists that `internal_roots` does not
    already name or point at (an explicit row keeps its own name and include). `[]` when the key is absent.

    A portfolio file not on this machine (no sibling factory checkout) adds nothing and appends why to `notes`, which
    the search prints and logs (SEL-063, REVIEW-001 F-28; AD-036-R32 as amended by ADDENDUM 17): one machine's
    checkout layout does not stop the commit hook, `verify` or `cc register` judging a note.

    Raises:
        PriorArtError: A malformed reference, a key the file does not hold, or a value that is not a `{name: path}`
            map: defects in the file, not absences on this machine. A listed repository that is not on disk is a root
            like any other: its receipt would fail, so it is reported by the search, not dropped here.
    """
    ref = block.get(ROOTS_FROM_KEY)
    if ref is None:
        return []
    if not isinstance(ref, str) or "#" not in ref:
        raise PriorArtError(f"{where}.{ROOTS_FROM_KEY} {ref!r} is not a reference: expected `<file>#<dotted.key>`")
    rel, dotted = ref.split("#", 1)
    written = Path(os.path.expanduser(rel))
    target = (written if written.is_absolute() else corpus_dir / written).resolve()
    if not target.is_file():
        if notes is not None:
            notes.append(f"{where}.{ROOTS_FROM_KEY} {ref!r} names {target}, which does not exist on this machine: "
                         f"searched internal_roots only")
            return []
        raise PriorArtError(f"{where}.{ROOTS_FROM_KEY} {ref!r} names {target}, which does not exist")
    node = WP.parsed_yaml(target.read_text(encoding="utf-8"))
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            raise PriorArtError(f"{where}.{ROOTS_FROM_KEY} {ref!r}: {target} has no {dotted!r}")
        node = node[part]
    if not isinstance(node, dict) or not all(isinstance(k, str) and isinstance(v, str) and v.strip()
                                             for k, v in node.items()):
        raise PriorArtError(f"{where}.{ROOTS_FROM_KEY} {ref!r} resolves to {node!r}, not a {{name: path}} map")
    include = tuple(internal["default_include"])
    names, paths = {r.name for r in explicit}, {Path(r.path).resolve() for r in explicit}
    out = []
    for name, path in node.items():
        q = Path(os.path.expanduser(path))
        q = q if q.is_absolute() else (target.parent / q).resolve()
        if name in names or q in paths:
            continue
        out.append(Root(name=name, path=q, include=include))
    return out


def library_graphs_of(value, resolve, where: str = "seldon.yaml prior_art", key: str = "graphs.graph") -> tuple:
    """`graphs.graph` (or `own_graphs`) as `((name, path), ...)`: one path, or a list of them searched together
    (AD-036-R21, R25). A graph's name is its directory's name (`library`, `seldon-biblio`); a receipt names it, so two
    graphs may not share one."""
    paths = [value] if isinstance(value, str) else value
    if not isinstance(paths, list) or not paths or not all(isinstance(p, str) and p.strip() for p in paths):
        raise PriorArtError(f"{where}.{key} is a graph directory or a non-empty list of them; got {value!r}")
    # One graph listed by two paths (its folder and a link to it) is one graph (AD-036-R68).
    out = tuple((p.name, p) for p in dict.fromkeys(Path(resolve(p)) for p in paths))
    names = [n for n, _p in out]
    if len(set(names)) != len(names):
        raise PriorArtError(f"{where}.{key} names two graphs with one directory name: {names}; a receipt "
                            f"names its graph by that name (AD-036-R21)")
    return out


# ------------------------------------------------------------------------------ a renamed graph (AD-036-R68)

def _holds_graph(path: Path) -> bool:
    return (Path(path) / GRAPH_FILE).is_file()


def _qualified(path: Path) -> str:
    """`<repository>/<graph>` of a graph folder (`<repository>/graphs/<graph>`)."""
    return f"{Path(path).parent.parent.name}/{Path(path).name}"


def former_graphs_of(value, siblings: Path, where: str) -> tuple:
    """`former_names` as `((former folder, folder after the rename), ...)`: each key is `<repository>/<former name>`,
    a repository beside the defining one (AD-036-R26's form), and its value the folder's name after the rename.

    Raises:
        PriorArtError: the value is not such a map, or the names lead back to where they started.
    """
    if value is None:
        return ()
    said = f"{where}.{FORMER_NAMES_KEY}"
    if not isinstance(value, dict):
        raise PriorArtError(f"{said} is a map of `<repository>/<former name>: <present name>`; got {value!r} "
                            f"({FORMER_IN})")

    def part(x) -> bool:
        return isinstance(x, str) and bool(_GRAPH_PART_RE.match(x)) and x not in (".", "..")

    out = {}
    for old, new in value.items():
        parts = old.split("/") if isinstance(old, str) else []
        if len(parts) != 2 or not all(map(part, parts)) or not part(new):
            raise PriorArtError(f"{said} row {old!r}: {new!r} is not `<repository>/<former name>: <present name>`, each "
                                f"a directory name ({FORMER_IN})")
        graphs = (Path(siblings) / parts[0]).resolve() / GRAPHS_DIR
        out[graphs / parts[1]] = graphs / new
    for old in out:
        seen, at = {old}, out[old]
        while at in out and at not in seen:
            seen.add(at)
            at = out[at]
        if at in seen:
            raise PriorArtError(f"{said}: {_qualified(old)} leads back to a name it came from ({FORMER_IN})")
    return tuple(out.items())


def renamed_to(former: tuple, old: Path) -> Optional[Path]:
    """The graph that was once at `old`, by the declared names, or None when `old` is not declared or no graph is at its
    new place yet: a name declared before the rename says nothing until the folder has moved."""
    names = dict(former)
    at = names.get(Path(old))
    while at is not None and not _holds_graph(at):
        at = names.get(at)
    return at.resolve() if at is not None else None


def graph_now(path: Path, former: tuple) -> Path:
    """A configured graph path, resolved; where it holds no graph and is a declared former place, the graph's present
    one. So a path that was right before a rename stays right after the link beside the graph is gone."""
    p = Path(path).resolve()
    return p if _holds_graph(p) else (renamed_to(former, p) or p)


def _name_now(s: Settings, name: str | None) -> str | None:
    """A receipt's graph name with a declared former name replaced by the present one; any other name as it is."""
    for old, _new in s.former_graphs:
        if name in (old.name, _qualified(old)):
            now = renamed_to(s.former_graphs, old)
            if now is not None:
                return _qualified(now) if "/" in name else now.name
    return name


# ------------------------------------------------------------------------------ which graphs (AD-036-R25 to R27)

def served_export_reason(graph_dir: Path) -> Optional[str]:
    """None when the graph's served export is on disk, else why not. The served export is squiddy's own name for it,
    `<exports_dir>/<artifact_stem>.json` (`squiddy.serve.ExportBackend`, the file the library arm's search loads),
    read through squiddy's loader so seldon keeps no second copy of the graph's layout. Never raises: a graph squiddy
    cannot load is reported with squiddy's reason, beside the graphs that can."""
    try:
        from squiddy.config import load_graph
    except ImportError as exc:
        return f"squiddy is not installed in this interpreter ({exc})"
    try:
        graph = load_graph(str(graph_dir))
        p = Path(graph.path("exports_dir")) / f"{graph.engine['export']['artifact_stem']}.json"
    except (SystemExit, KeyError, TypeError, ValueError, OSError, yaml.YAMLError) as exc:
        # squiddy stops with SystemExit("FATAL: ...") on a graph it cannot load; here it is this graph's reason.
        return f"squiddy cannot load it: {exc}"
    return None if p.is_file() else f"no served export ({p.name} absent)"


def index_reason(graph_dir: Path) -> Optional[str]:
    """None when the graph's served index is on disk (its manifest, `squiddy.index.INDEX_MANIFEST`, in the index's work
    directory), else why not. The library arm's search needs it beside the export. Never raises."""
    try:
        from squiddy import index as ix
        from squiddy.config import load_graph
    except ImportError as exc:
        return f"squiddy is not installed in this interpreter ({exc})"
    try:
        graph = load_graph(str(graph_dir))
        cfg = ix.load_config(graph)
        mp = Path(ix.work_dir(graph, cfg)) / ix.INDEX_MANIFEST
    except ix.NotApplicable as exc:
        return f"the graph declares no index ({exc})"
    except (SystemExit, KeyError, TypeError, ValueError, OSError, yaml.YAMLError) as exc:
        return f"squiddy cannot load it: {exc}"
    return None if mp.is_file() else f"no served index ({mp.name} absent)"


def _inside(path: Path, root: Optional[Path]) -> bool:
    if root is None:
        return False
    try:
        Path(path).resolve().relative_to(Path(root).resolve())
    except ValueError:
        return False
    return True


def _own_graph_dirs(s: Settings) -> list:
    """`[(name, path)]`: the declared own graphs, else every `graphs/*/graph.yaml` directory in the project's
    repository, in directory-name order. A folder with a link to it beside it is one graph, under the folder's own name
    (AD-036-R68)."""
    if s.own_graphs is not None:
        return [(n, Path(p)) for n, p in s.own_graphs]
    if s.own_repo is None:
        return []
    home = (Path(s.own_repo) / GRAPHS_DIR).resolve()
    found: dict = {}
    for g in sorted(home.glob(f"*/{GRAPH_FILE}")):
        real = g.parent.resolve()
        # A link to a graph kept somewhere else has no folder here, so it is known by the link's name.
        found.setdefault(real, real.name if real.parent == home else g.parent.name)
    return sorted((name, path) for path, name in found.items())


def library_plan(s: Settings) -> dict:
    """The library arm's graphs for this project, in search order (AD-036-R25):

    1. own: `own_graphs` when declared, else every graph in the project's repository with a served export; a listed
       graph that lies in the project's repository is an own graph too;
    2. shared: the graphs `library.graph` lists, less every graph inside the referenced project's repository;
    3. another project's graph: never here; only when a call names it (`Libraries(s, graphs=...)`).

    Returns:
        `{"search": [{name, path, origin}], "not_searched": [{name, path, why}], "reachable": {name: path},
        "former": {former name: [path, ...]}}`.
        `reachable` is every graph a receipt may name by its bare name (AD-036-R26): the searched ones, the ones
        removed from the shared list, and the first graph listed (an unnamed receipt's). `former` is every declared
        former name of a reachable graph (AD-036-R68); empty until that graph's folder has been renamed.

    Raises:
        PriorArtError: two searched graphs share one directory name, or one has the former name of another graph
            reachable here (a receipt could not say which).
    """
    own, skipped = [], []
    declared = s.own_graphs is not None
    for name, path in _own_graph_dirs(s):
        why = None if declared else served_export_reason(path)
        if why is None:
            own.append((name, Path(path).resolve()))
        else:
            skipped.append({"name": name, "path": Path(path).resolve(), "why": why})
    listed = s.library_graphs or ((s.library_graph.name, s.library_graph),)
    shared, removed = [], []
    for name, path in listed:
        rp = Path(path).resolve()
        if _inside(rp, s.own_repo):
            # A listed graph in this project's own repository is its own (seldon's seldon-biblio, squiddy's library).
            if all(rp != p for _n, p in own) and all(rp != g["path"] for g in skipped):
                own.append((name, rp))
        elif _inside(rp, s.referenced_repo):
            why = (f"lives in the referenced project's repository {s.referenced_repo}, so it is that project's own, "
                   f"not this one's (AD-036-R25); name it on the call to search it")
            skipped.append({"name": name, "path": rp, "why": why})
            removed.append((name, rp))
        else:
            shared.append((name, rp))
    search = ([{"name": n, "path": p, "origin": "own"} for n, p in own]
              + [{"name": n, "path": p, "origin": "shared"} for n, p in shared])
    names = [g["name"] for g in search]
    if len(set(names)) != len(names):
        raise PriorArtError(f"the graph arm's graphs for {s.project_dir} name two graphs with one directory name: "
                            + ", ".join(f"{g['name']} ({g['origin']}: {g['path']})" for g in search)
                            + "; a receipt names its graph by that name (AD-036-R21, R25). Declare "
                              "`prior_art.own_graphs` to choose")
    reachable = {n: p for n, p in removed}
    reachable[s.library_graph.name] = Path(s.library_graph).resolve()
    reachable.update({g["name"]: g["path"] for g in search})
    former: dict = {}
    for old, _new in s.former_graphs:
        now = renamed_to(s.former_graphs, old)
        if now is not None and now in reachable.values():
            former.setdefault(old.name, []).append(now)
    plan = {"search": search, "not_searched": skipped, "reachable": reachable, "former": former}
    for g in search:
        refuse_shared_name(plan, g["name"])
    return plan


def refuse_shared_name(plan: dict, name: str) -> None:
    """Refuse a bare name that is a former name of one graph and also names another, present or former (AD-036-R68): a
    receipt that says it could mean either, and which one is never guessed.

    Raises:
        PriorArtError: naming every graph the name could mean.
    """
    was = plan["former"].get(name, [])
    present = {Path(p) for n, p in plan["reachable"].items() if n == name}
    present |= {Path(g["path"]) for g in plan["not_searched"] if g["name"] == name}
    also = sorted(str(p) for p in present if p not in was)
    if was and (also or len(set(was)) > 1):
        raise PriorArtError(f"{RELEASE_UNAVAILABLE}: {name!r} is a former name of "
                            + " and of ".join(_qualified(p) for p in dict.fromkeys(was))
                            + (f", and the name of the graph at {', '.join(also)}" if also else "")
                            + f", so it does not say which graph is meant; rename the newer graph, or name the one meant "
                              f"as `<repository>/<graph>` ({FORMER_IN})")


def own_graph_notice(project_dir: Path, config: dict) -> Optional[str]:
    """AD-036-R27: the warning for a project with a `prior_art:` block and a graph directory, none of whose own graphs
    the library arm can read (a served export AND a served index); None otherwise. Names each graph and what it lacks.

    Raises:
        PriorArtError: the project's prior_art block is malformed (its own error, reported by the caller).
    """
    if not isinstance((config or {}).get("prior_art"), dict):
        return None
    s = settings(project_dir, config)
    dirs = _own_graph_dirs(s)
    if not dirs:
        return None
    lacking = []
    for name, path in dirs:
        why = served_export_reason(path) or index_reason(path)
        if why is None:
            return None
        lacking.append(f"{name}: {why}")
    return (f"the project has {len(dirs)} graph(s) of its own and the prior-art graph arm can read none, so its "
            f"graph searches never reach its own literature (AD-036-R27): " + "; ".join(lacking))


def _glob_re(pattern: str) -> re.Pattern:
    """A path glob where `**` crosses directories and `*` does not."""
    out, i = [], 0
    while i < len(pattern):
        c = pattern[i]
        if pattern.startswith("**", i):
            out.append(".*")
            i += 2
            if i < len(pattern) and pattern[i] == "/":
                i += 1
            continue
        out.append("[^/]*" if c == "*" else "[^/]" if c == "?" else re.escape(c))
        i += 1
    return re.compile("^" + "".join(out) + "$")


def _matcher(include: Iterable[str]):
    pats = [_glob_re(p) for p in include]
    return lambda rel: any(p.match(rel) for p in pats)


def _walk_bases(include: Iterable[str]) -> list[str]:
    """The literal directory prefix of each include glob, so a walk never descends into trees no
    glob can match (a repository's data or node_modules)."""
    bases = set()
    for p in include:
        parts = []
        for part in p.split("/"):
            if any(ch in part for ch in "*?["):
                break
            parts.append(part)
        bases.add("/".join(parts))
    return sorted(bases)


# ------------------------------------------------------------------------------- the corpus

@dataclass
class Doc:
    root: str
    path: str
    text: str
    tracked: bool
    sha12: str
    paragraphs: list = field(default_factory=list)   # (start, end, lowered text, length in terms)


@dataclass
class Corpus:
    root: Root
    identity: str               # 40-hex commit, or tree:<64 hex>
    docs: list
    untracked: int = 0
    dirty_tracked: int = 0
    skipped_large: int = 0


def _git(root: Path, *args: str, input_bytes: bytes | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args], input=input_bytes,
                          capture_output=True, check=False)


def _is_git(root: Path) -> bool:
    r = _git(root, "rev-parse", "--show-toplevel")
    return r.returncode == 0 and Path(r.stdout.decode().strip()).resolve() == root.resolve()


def _split(text: str) -> list:
    """Paragraphs: maximal runs of non-blank lines, as (first line, last line, lowered text, n)."""
    out, start, buf = [], None, []
    lines = text.splitlines()
    for i, line in enumerate(lines, 1):
        if line.strip():
            if start is None:
                start = i
            buf.append(line)
        elif start is not None:
            body = "\n".join(buf)
            out.append((start, i - 1, body.lower(), max(1, len(body.split()))))
            start, buf = None, []
    if start is not None:
        body = "\n".join(buf)
        out.append((start, len(lines), body.lower(), max(1, len(body.split()))))
    return out


def _disk_files(root: Root, suffixes: tuple) -> dict:
    """Files on disk under the root that an include glob matches: {relative path: Path}."""
    match = _matcher(root.include)
    found = {}
    for base in _walk_bases(root.include):
        start = root.path / base if base else root.path
        if start.is_file():
            rel = start.relative_to(root.path).as_posix()
            if match(rel) and start.suffix in suffixes:
                found[rel] = start
            continue
        if not start.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(start):
            dirnames[:] = sorted(d for d in dirnames if d != ".git")
            for fn in filenames:
                p = Path(dirpath) / fn
                rel = p.relative_to(root.path).as_posix()
                if p.suffix in suffixes and match(rel):
                    found[rel] = p
    return found


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_corpus(root: Root, s: Settings, commit: str | None = None) -> Corpus:
    """Read a root's searchable files: tracked files from git's objects at `commit` (HEAD when
    None), plus files on disk the commit does not contain; or, for a non-git root, every file on
    disk, named by the digest of their paths and hashes.

    Raises:
        PriorArtError: `release_unavailable` when the root or the named commit cannot be read.
    """
    if not root.path.is_dir():
        raise PriorArtError(f"{RELEASE_UNAVAILABLE}: root {root.name} ({root.path}) does not exist")
    disk = _disk_files(root, s.suffixes)
    docs, skipped = [], 0
    if not _is_git(root.path):
        lines = []
        for rel in sorted(disk):
            data = disk[rel].read_bytes()
            lines.append(f"{rel}\0{_sha(data)}")
            if len(data) > s.max_file_bytes:
                skipped += 1
                continue
            docs.append(Doc(root.name, rel, data.decode("utf-8", "replace"), False, _sha(data)[:12]))
        identity = "tree:" + _sha("\n".join(lines).encode())
        if commit is not None and commit != identity:
            raise PriorArtError(f"{RELEASE_UNAVAILABLE}: {root.name}@{commit} is not the files on "
                                f"disk now ({identity}); a non-git root keeps no history")
        corpus = Corpus(root, identity, docs, untracked=len(docs), skipped_large=skipped)
    else:
        rev = commit or "HEAD"
        r = _git(root.path, "rev-parse", "--verify", f"{rev}^{{commit}}")
        if r.returncode != 0:
            raise PriorArtError(f"{RELEASE_UNAVAILABLE}: {root.name}@{rev} is not a commit in "
                                f"{root.path}")
        identity = r.stdout.decode().strip()
        ls = _git(root.path, "ls-tree", "-r", "-z", "--name-only", identity)
        if ls.returncode != 0:
            raise PriorArtError(f"{RELEASE_UNAVAILABLE}: cannot list {root.name}@{identity}")
        match = _matcher(root.include)
        tracked = sorted(p for p in ls.stdout.decode("utf-8", "replace").split("\0")
                         if p and match(p) and Path(p).suffix in s.suffixes)
        tracked_set = set(tracked)
        if tracked:
            req = "".join(f"{identity}:{p}\n" for p in tracked).encode()
            out = _git(root.path, "cat-file", "--batch", input_bytes=req)
            if out.returncode != 0:
                raise PriorArtError(f"{RELEASE_UNAVAILABLE}: cannot read blobs of "
                                    f"{root.name}@{identity}")
            buf, pos = out.stdout, 0
            for p in tracked:
                nl = buf.index(b"\n", pos)
                header = buf[pos:nl].split()
                if len(header) < 3 or header[1] != b"blob":
                    raise PriorArtError(f"{RELEASE_UNAVAILABLE}: {root.name}@{identity}:{p} "
                                        f"did not read as a blob")
                size = int(header[2])
                data = buf[nl + 1: nl + 1 + size]
                pos = nl + 1 + size + 1
                if size > s.max_file_bytes:
                    skipped += 1
                    continue
                docs.append(Doc(root.name, p, data.decode("utf-8", "replace"), True,
                                _sha(data)[:12]))
        untracked = 0
        for rel in sorted(set(disk) - tracked_set):
            data = disk[rel].read_bytes()
            if len(data) > s.max_file_bytes:
                skipped += 1
                continue
            docs.append(Doc(root.name, rel, data.decode("utf-8", "replace"), False,
                            _sha(data)[:12]))
            untracked += 1
        dirty = 0
        if commit is None:
            st = _git(root.path, "status", "--porcelain", "-z", "--untracked-files=no")
            dirty = sum(1 for e in st.stdout.decode("utf-8", "replace").split("\0")
                        if len(e) > 3 and e[3:] in tracked_set)
        corpus = Corpus(root, identity, docs, untracked=untracked, dirty_tracked=dirty,
                        skipped_large=skipped)
    for d in corpus.docs:
        d.paragraphs = _split(d.text)
    return corpus


# ------------------------------------------------------------------------------- the search

def terms_of(query: str) -> list[str]:
    q = (query or "").strip()
    if not q:
        raise PriorArtError("empty query")
    if '"' in q:
        raise PriorArtError('a query may not contain a double quote (the receipt grammar quotes it)')
    return [t.lower() for t in q.split()]


@dataclass
class Hit:
    root: str
    path: str
    start: int
    end: int
    score: float
    tracked: bool
    sha12: str

    def cite(self) -> str:
        return f"{encode_hit_path(self.path)}:{self.start}" + ("" if self.tracked else f"#sha256={self.sha12}")


def encode_hit_path(path: str) -> str:
    """A hit path as a receipt writes it: `%`, `,` and whitespace percent-encoded, nothing else.

    MODEL-003 found the defect: a path containing spaces (ai-readiness-kg `docs/research/AI Readiness  A ...md`)
    was printed as-is, and the verifier, which reads a hit as one non-space token and splits hits on commas, called
    the receipt `malformed`. Only the characters the grammar itself uses are encoded, so every path the old grammar
    could express is written exactly as before and `urllib.parse.unquote` reads it back unchanged."""
    out = []
    for ch in path:
        if ch == "%" or ch == "," or ch.isspace():
            out.append("".join(f"%{b:02X}" for b in ch.encode("utf-8")))
        else:
            out.append(ch)
    return "".join(out)


def search_corpora(query: str, corpora: list, s: Settings) -> list[Hit]:
    """Every paragraph containing every term, ranked by BM25 over all paragraphs of all corpora."""
    terms = terms_of(query)
    regs = [re.compile(r"(?<!\w)" + re.escape(t)) for t in terms]
    paras = [(c, d, p) for c in corpora for d in c.docs for p in d.paragraphs]
    n = len(paras) or 1
    avg = sum(p[3] for _c, _d, p in paras) / n
    df = [0] * len(terms)
    tf_rows = []
    for c, d, p in paras:
        low = p[2]
        tfs = []
        for i, (t, rg) in enumerate(zip(terms, regs)):
            k = len(rg.findall(low)) if t in low else 0
            if k:
                df[i] += 1
            tfs.append(k)
        if all(tfs):
            tf_rows.append((c, d, p, tfs))
    idf = [math.log(1 + (n - x + 0.5) / (x + 0.5)) for x in df]
    hits = []
    for c, d, p, tfs in tf_rows:
        norm = s.k1 * (1 - s.b + s.b * p[3] / avg)
        score = sum(w * tf * (s.k1 + 1) / (tf + norm) for w, tf in zip(idf, tfs))
        hits.append(Hit(d.root, d.path, p[0], p[1], round(score, 6), d.tracked, d.sha12))
    order = {r.name: i for i, r in enumerate(s.roots)}
    hits.sort(key=lambda h: (-h.score, order.get(h.root, 99), h.path, h.start))
    return hits


class Internal:
    """The internal arm with a per-process corpus cache keyed by (root, its include, identity).

    `tier` (AD-036-R48) chooses the roots searched: the design tier's (`s.roots`, today's arm) or the record tier's
    (`s.record_roots`), each ranked on its own BM25 statistics, so a record-tier hit never moves a design-tier rank.

    Raises:
        PriorArtError: `tier` is the record tier and the project sets no `record_include`.
    """

    def __init__(self, s: Settings, tier: str = TIER_DESIGN):
        if tier not in TIERS:
            raise PriorArtError(f"unknown internal tier {tier!r}; one of {TIERS} (AD-036-R48)")
        if tier == TIER_RECORD and not s.record_roots:
            raise PriorArtError(f"no record tier: prior_art.internal.{RECORD_INCLUDE_KEY} is not set (AD-036-R48)")
        self.s = s
        self.tier = tier
        self.roots = s.record_roots if tier == TIER_RECORD else s.roots
        self._cache: dict = {}

    def corpus(self, root: Root, commit: str | None = None) -> Corpus:
        # The include is part of the key: a record-tier root has a design-tier root's name and path (AD-036-R48).
        key = (root.name, root.include, commit or "HEAD")
        if key not in self._cache:
            c = load_corpus(root, self.s, commit)
            self._cache[key] = c
            self._cache[(root.name, root.include, c.identity)] = c
        return self._cache[key]

    def search(self, query: str, roots: Iterable[str] | None = None, exclude: frozenset = frozenset()) -> dict:
        """`exclude` is `note_keys` of the note the receipts are for: a note is not prior art for itself, and a receipt
        naming its own bytes cannot verify once it is inserted (QC-001 premise 3)."""
        wanted = set(roots) if roots else None
        corpora = [self.corpus(r) for r in self.roots if wanted is None or r.name in wanted]
        hits = [h for h in search_corpora(query, corpora, self.s) if (h.root, h.path) not in exclude]
        return {"query": query, "hits": hits,
                "corpora": {c.root.name: {"identity": c.identity, "files": len(c.docs),
                                          "untracked": c.untracked, "dirty_tracked": c.dirty_tracked,
                                          "skipped_large": c.skipped_large} for c in corpora}}

    def excerpt(self, hit: Hit) -> str:
        """The text of a hit's paragraph, from a corpus this arm loaded (AD-036-R49, R50 print it beside the id);
        empty when no loaded corpus holds the hit's file."""
        for (name, _include, _rev), corpus in self._cache.items():
            if name != hit.root:
                continue
            for d in corpus.docs:
                if d.path == hit.path:
                    return "\n".join(d.text.splitlines()[hit.start - 1: hit.end])
        return ""

    def receipts(self, result: dict, top_n: int | None = None) -> list[str]:
        """One receipt per searched root, citing that root's top hits (or `hits none`)."""
        top_n = top_n or self.s.top_n
        out = []
        for name, meta in result["corpora"].items():
            mine = [h for h in result["hits"] if h.root == name][:top_n]
            cites = ", ".join(h.cite() for h in mine) or "none"
            tier = f"tier {TIER_RECORD} | " if self.tier == TIER_RECORD else ""
            out.append(f'- internal receipt: query "{result["query"]}" | {tier}repo '
                       f'{name}@{meta["identity"]} | hits {cites}')
        return out


#: The library graph's export register: one row per release, carrying the first 16 hex of the release's sha256.
#: Its name and place are the kit's (`squiddy.registers` writes it, `squiddy.gates.derive_position` reads it), so
#: this is a file-format coupling, as the governed ledger is (AD-030-R10), not a tunable.
EXPORT_REGISTER = "EXPORT_VERSIONS.md"
#: The corpus checkpoint and the dense shard directory inside the index work directory, as `squiddy.index.build`
#: names them (`wd / "corpus_rows.jsonl"`, `wd / "dense"`). The same coupling as EXPORT_REGISTER.
CORPUS_ROWS = "corpus_rows.jsonl"
DENSE_DIR = "dense"


class Library:
    """The library arm: squiddy's served `search` verb, in-process (AD-036-R3), and any older release a receipt names,
    rebuilt from the library's own checkpoints (AD-036 ADDENDUM 06)."""

    def __init__(self, s: Settings, graph: Path | None = None, name: str | None = None):
        self.s = s
        #: The graph this arm searches (AD-036-R21): one of `s.library_graphs`; the first when not named.
        self.path = Path(graph) if graph is not None else s.library_graph
        self.name = name or self.path.name
        self._verbs = None
        self._graph = None
        self._qenc = None
        self._digests: dict = {}
        #: The one rebuilt older release held open: `(sha256, index, info, TemporaryDirectory)`. One at a time,
        #: because each holds a dense matrix the size of the served one; `_verify_library` orders its work by release.
        self._rebuilt = None
        #: Row-id sets of carried releases, read for `resolve_superseded`: "served" and each register `sha16`.
        self._carried: dict = {}
        #: `{earlier rule's name: (index, the same index under that rule)}`, for `earlier_searches`.
        self._under: dict = {}

    @staticmethod
    def _offline() -> None:
        # The library search is local; nothing here may reach a network (PA-001: Network none).
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
        # The internal arm forks git after the encoder has loaded; say so up front rather than
        # let the tokenizer library warn on every fork.
        os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

    def graph(self):
        """The library graph's squiddy `Graph`, loaded once."""
        if self._graph is None:
            self._offline()
            try:
                from squiddy.config import load_graph
            except ImportError as exc:
                raise PriorArtError(f"the graph arm needs squiddy installed in this interpreter "
                                    f"(pip install -e <squiddy> --no-deps): {exc}") from exc
            if not self.path.is_dir():
                raise PriorArtError(f"{RELEASE_UNAVAILABLE}: graph "
                                    f"{self.path} does not exist")
            self._graph = load_graph(str(self.path))
        return self._graph

    def verbs(self):
        if self._verbs is None:
            graph = self.graph()
            from squiddy.serve import Verbs
            self._verbs = Verbs(graph)
            # One query encoder for the served index and any rebuilt one (`Verbs` reads this attribute when it opens
            # its index): each is the pinned model, so two would only double the memory.
            self._verbs._query_encoder = self._encoder
        return self._verbs

    def _encoder(self, q: str):
        if self._qenc is None:
            from squiddy import index as ix
            self._qenc = ix.query_encoder(ix.load_config(self.graph())["encoder"])
        return self._qenc(q)

    @staticmethod
    def _rows(hits: list) -> list:
        return [r["receipt"]["row_id"] for h in hits for r in h["rows"]
                if (r.get("receipt") or {}).get("row_id")]

    def search(self, query: str, k: int | None = None) -> dict:
        """The served release's top-k: the receipt `search --library` prints, and verification's current-release
        path."""
        terms_of(query)
        return self._search_verbs(self.verbs(), query, k)

    def _search_verbs(self, verbs, query: str, k: int | None) -> dict:
        try:
            res = verbs.search(query, k=k or self.s.library_k)
        except SystemExit as exc:
            # squiddy's verbs stop with SystemExit on a graph with no served export (a fresh graph, or a checkout the
            # release was not cut in); that is this graph being unavailable, not the process ending.
            raise PriorArtError(f"{RELEASE_UNAVAILABLE}: graph {self.name} has no served index: {exc}") from exc
        if res.get("error"):
            raise PriorArtError(f"{RELEASE_UNAVAILABLE}: graph search failed: {res['error']}")
        index = res.get("index") or {}
        rel = index.get("release") or {}
        # SEL-064 (squiddy SQ-156, DN-063 ADDENDUM 02 R-318; seldon's filing c923eb5a): squiddy serves the index from
        # release stage 15, before the seal, so say whether this release is sealed: True, False (before the seal, or a
        # release a later gate killed), None (a ledger that seals nothing, or a squiddy before SQ-156). Reported, not
        # refused: the receipt names the export by sha256 and verification rebuilds it (SEL-064 RESULT).
        return {"query": query, "graph": self.name, "release": Path(str(rel.get("export"))).name,
                "sha256": rel.get("sha256"), "release_sealed": index.get("release_sealed"),
                "rows": self._rows(res["hits"]), "hits": res["hits"], "index": "served"}

    def exports_dir(self) -> Path:
        """Where the library keeps its release exports (the graph's `exports_dir`)."""
        return Path(self.graph().path("exports_dir"))

    def export_path(self, release: str) -> Path:
        """The export file a receipt's `release` names. A release is a file NAME in the exports directory; a name
        carrying a path is refused rather than followed out of it."""
        if not release or Path(release).name != release or release in (".", ".."):
            raise PriorArtError(f"{RELEASE_UNAVAILABLE}: release {release!r} is not a file name in the graph's "
                                f"exports directory")
        return self.exports_dir() / release

    def _export_exists(self, path: Path) -> bool:
        """Is the export on disk, plain or held compressed (AD-036-R24, squiddy DN-059 R-253)? Read through
        `squiddy.exports.exists`, the kit's one accessor for a dated export.

        Raises:
            PriorArtError: `release_unavailable` when the release is held (`<name>.gz` beside it) and the squiddy
                installed in this interpreter predates the accessor, so it cannot be read; never a silent "absent".
        """
        acc = _exports_accessor()
        if acc is not None:
            return bool(acc.exists(path))
        if path.is_file():
            return True
        held = path.with_name(path.name + HELD_SUFFIX)
        if held.is_file():
            raise PriorArtError(f"{RELEASE_UNAVAILABLE}: {path.name} is held compressed as {held} and the squiddy "
                                f"installed in this interpreter has no `squiddy.exports` to read it (squiddy DN-059 "
                                f"R-253); install a squiddy that carries it")
        return False

    def _digest(self, path: Path) -> str:
        """The sha256 of the export's ORIGINAL bytes, plain or held, cached by path, size and modification time."""
        acc = _exports_accessor()
        if acc is None:
            st = path.stat()
            key = (str(path), st.st_size, st.st_mtime_ns)
            if key not in self._digests:
                self._digests[key] = _sha_file(path)
            return self._digests[key]
        try:
            key = (str(path), acc.size(path), acc.mtime(path))
            if key not in self._digests:
                self._digests[key] = acc.sha256(path)
        except (FileNotFoundError, SystemExit) as exc:
            # `HeldExportError` is a SystemExit (squiddy's FATAL convention): a held file that does not decompress to
            # the bytes it was held as. Here it is this release being unavailable, not the process ending.
            raise PriorArtError(f"{RELEASE_UNAVAILABLE}: {path} cannot be read through squiddy.exports: "
                                f"{exc}") from exc
        return self._digests[key]

    def search_release(self, query: str, release: str, sha256: str, k: int | None = None) -> dict:
        """The top-k of the release a receipt NAMES (AD-036-R2, R3; ADDENDUM 06): its export must be on disk and hash
        to `sha256`; its index is rebuilt in a temporary directory (`rebuild_release`) and queried exactly as the
        served one is.

        Raises:
            PriorArtError: `release_unavailable`, naming the path looked for, when the export is absent or its
                bytes do not hash to `sha256`, or when the release cannot be rebuilt (the reason named).
        """
        terms_of(query)
        path = self.export_path(release)
        if not self._export_exists(path):
            raise PriorArtError(f"{RELEASE_UNAVAILABLE}: release {release} is not on disk: looked for {path}, "
                                f"plain or held ({path.name}{HELD_SUFFIX})")
        got = self._digest(path)
        if got != sha256:
            raise PriorArtError(f"{RELEASE_UNAVAILABLE}: {path} hashes to sha256:{got[:12]}..., not the "
                                f"sha256:{sha256[:12]}... the receipt names")
        idx, info = self._release_index(release, sha256, path)
        return self._search_rebuilt(idx, info, query, release, sha256, path, k)

    def _search_rebuilt(self, idx, info: dict, query: str, release: str, sha256: str, path: Path,
                        k: int | None) -> dict:
        try:
            res = idx.search(query, k or self.s.library_k)
        except _arm_error() as exc:
            # SEL-282: the segment rule reads each document's parse at its first use, and squiddy refuses one that is
            # no longer the text the release was cut from.
            raise PriorArtError(f"{RELEASE_UNAVAILABLE}: release {release} cannot be searched as it was: {exc}") from exc
        return {"query": query, "graph": self.name, "release": release, "sha256": sha256,
                "rows": self._rows(res["hits"]),
                "hits": res["hits"], "index": "rebuilt", "export_path": str(path),
                "commit": info.get("commit"), "index_rows": info.get("rows")}

    def earlier_searches(self, query: str, res: dict, k: int | None = None) -> Iterator[dict]:
        """The search that gave `res`, run again on the same index under each earlier default segment rule of
        squiddy's (AD-036 ADDENDUM 33), newest first: each a result as `search` gives it, with `segment_rule` naming
        its rule.

        Nothing is yielded when the installed squiddy's default had no part in `res`: an index not cut from the parse
        (it has no segment rule), a release that recorded its rule (SEL-292), or a graph that names its own
        `block_kinds`.

        Raises:
            PriorArtError: when the index cannot be searched, as the search that gave `res` raises it.
        """
        served = res.get("index", "served") == "served"
        idx = self._served_index() if served else (self._rebuilt[1] if self._rebuilt else None)
        now = _default_kinds_searched(idx)
        if now is None:
            return
        for name, kinds in reversed(KIT_BLOCK_KINDS):
            if set(kinds) == now:
                continue
            # Kept with the index it copies: a copy reads each document's parse once, whatever the number of receipts.
            if self._under.get(name, (None,))[0] is not idx:
                self._under[name] = (idx, _under_block_kinds(idx, kinds))
            under = self._under[name][1]
            if served:
                verbs = copy.copy(self.verbs())       # the verb's own steps after the ranking run on this index too
                verbs._idx = under
                out = self._search_verbs(verbs, query, k)
            else:
                out = self._search_rebuilt(under, self._rebuilt[2], query, res["release"], res["sha256"],
                                           Path(res["export_path"]), k)
            yield {**out, "segment_rule": name}

    def unrecorded_default(self, res: dict) -> str | None:
        """Why an earlier rule may be missing from `earlier_searches`: the installed squiddy's default segment rule is
        one `KIT_BLOCK_KINDS` does not hold. None when it holds it, or when the default had no part in `res`."""
        served = res.get("index", "served") == "served"
        now = _default_kinds_searched(self._served_index() if served else (self._rebuilt[1] if self._rebuilt else None))
        if now is None or any(set(kinds) == now for _name, kinds in KIT_BLOCK_KINDS):
            return None
        return (f"the installed squiddy's default segment rule admits {', '.join(sorted(now))}, which "
                f"seldon.core.prior_art.KIT_BLOCK_KINDS does not record, so this release may be searched another way "
                f"than when the receipt was taken")

    def _served_index(self):
        """The served index this object has already searched, or None when it has not opened one."""
        return getattr(self._verbs, "_idx", None)

    def _release_index(self, release: str, sha256: str, path: Path):
        """`(index, info)` for an older release, rebuilt once and held until another release is asked for."""
        if self._rebuilt and self._rebuilt[0] == sha256:
            return self._rebuilt[1], self._rebuilt[2]
        self.close()
        import tempfile
        tmp = tempfile.TemporaryDirectory(prefix="prior-art-release-")
        try:
            idx, info = self._rebuild(sha256, Path(tmp.name))
        except BaseException:
            tmp.cleanup()
            raise
        self._rebuilt = (sha256, idx, info, tmp)
        return idx, info

    def _rebuild(self, sha256: str, work: Path):
        """`(index, info)`: the release rebuilt in `work` and opened for query."""
        info = rebuild_release(self.graph(), sha256, work)
        return open_rebuilt(info, self._encoder), info

    def close(self) -> None:
        """Drop the rebuilt release and its temporary directory."""
        if self._rebuilt:
            self._rebuilt[3].cleanup()
            self._rebuilt = None
            self._under = {}

    def served_rows(self) -> dict:
        """The served release and every row id its index holds: `{release, sha256, rows}` (AD-036-R19).

        Read from the served index's manifest and database (`squiddy.index.Index.open`'s own files), and refused when
        the database does not hash to its manifest, as `Index.open` refuses it. Cached for this Library.

        Raises:
            PriorArtError: when there is no served index to read.
        """
        if "served" not in self._carried:
            graph = self.graph()                      # first: it names a missing squiddy as a PriorArtError
            from squiddy import index as ix
            try:
                cfg = ix.load_config(graph)
            except ix.NotApplicable as exc:
                raise PriorArtError(f"the graph declares no index ({exc})") from exc
            wd = Path(ix.work_dir(graph, cfg))
            mp = wd / ix.INDEX_MANIFEST
            if not mp.is_file():
                raise PriorArtError(f"no served index manifest at {mp}")
            man = json.loads(mp.read_text(encoding="utf-8"))
            db = wd / man["db"]["file"]
            if not db.is_file() or _sha_file(db) != man["db"]["sha256"]:
                raise PriorArtError(f"the served index database {db} is missing or does not hash to {mp}")
            rel = man.get("release") or {}
            self._carried["served"] = {"release": Path(str(rel.get("export"))).name, "sha256": rel.get("sha256"),
                                       "rows": _db_row_ids(db)}
        return self._carried["served"]

    def register_releases(self) -> list[dict]:
        """The releases the library's export register carries, newest first: `[{release, sha16}]` (AD-036-R19)."""
        return register_rows(self.exports_dir() / EXPORT_REGISTER)[::-1]

    def release_rows(self, release: str, sha16: str) -> dict:
        """`{release, sha256, rows}` of a register release: its export on disk must hash to a digest starting with
        the register's `sha16`; its rows are rebuilt from the library's checkpoints (`release_row_ids`). Cached.

        Raises:
            PriorArtError: when the export is absent, hashes otherwise, or its rows cannot be rebuilt.
        """
        if sha16 not in self._carried:
            path = self.export_path(release)
            if not self._export_exists(path):
                raise PriorArtError(f"export {path} is not on disk, plain or held ({path.name}{HELD_SUFFIX})")
            sha = self._digest(path)
            if not sha.startswith(sha16):
                raise PriorArtError(f"export {path} hashes to sha256:{sha[:16]}, not the register's {sha16}")
            self._carried[sha16] = {"release": release, "sha256": sha,
                                    "rows": release_row_ids(self.graph(), sha)}
        return self._carried[sha16]

    def resolve_superseded(self, rows: list, exclude_sha256: str | None = None) -> dict:
        """Resolve a receipt whose release cannot be rebuilt against the releases the library still carries
        (AD-036-R19): the served release first, then up to `library_superseded_releases` register releases, newest
        first.

        Returns:
            `{"against": {release, sha256}}` for the first release holding every row in `rows`; otherwise
            `{"missing": [rows the served release lacks], "served": name or None, "unchecked": [why]}`.
        """
        unchecked = []
        try:
            served = self.served_rows()
        except PriorArtError as exc:
            served, missing = None, list(rows)
            unchecked.append(f"the served release: {exc}")
        else:
            missing = [x for x in rows if x not in served["rows"]]
            if not missing:
                return {"against": {"release": served["release"], "sha256": served["sha256"]}}
        try:
            others = [r for r in self.register_releases()
                      if not (served and str(served["sha256"]).startswith(r["sha16"]))
                      and not (exclude_sha256 and exclude_sha256.startswith(r["sha16"]))]
        except PriorArtError as exc:
            others = []
            unchecked.append(f"the register: {exc}")
        for r in others[:max(0, self.s.library_superseded_releases)]:
            try:
                got = self.release_rows(r["release"], r["sha16"])
            except PriorArtError as exc:
                unchecked.append(f"{r['release']}: {exc}")
                continue
            if all(x in got["rows"] for x in rows):
                return {"against": {"release": got["release"], "sha256": got["sha256"]}}
        return {"missing": missing, "served": served["release"] if served else None, "unchecked": unchecked}

    @staticmethod
    def receipt(result: dict) -> str:
        """The receipt line, naming the graph its rows came from when the result says (AD-036-R21). Always the
        `graph receipt:` form (AD-036-R60): the old `library receipt:` word is read, never written."""
        rows = ", ".join(result["rows"]) or "none"
        graph = f'graph {result["graph"]} | ' if result.get("graph") else ""
        return (f'- {GRAPH_KIND} receipt: query "{result["query"]}" | {graph}release {result["release"]} '
                f'sha256:{result["sha256"]} | rows {rows}')


def _arm_error() -> type:
    """squiddy's `ArmExecutionError`: an index that cannot be searched as it was built."""
    from squiddy import index as ix
    return ix.ArmExecutionError


def _default_kinds_searched(idx) -> set | None:
    """The block kinds squiddy's DEFAULT admitted when `idx` was searched, or None when its default had no part: no
    index, an index with no segment rule (not cut from the parse), or a rule that names its own `block_kinds`: the
    graph's choice, or the rule the release recorded, which squiddy writes out in full."""
    segments = getattr(idx, "segments", None)
    if segments is None or segments.rule.get("block_kinds"):
        return None
    from squiddy import extract
    return set(extract.DEFAULT_BLOCK_KINDS)


def _under_block_kinds(idx, kinds: tuple):
    """`idx` with its segment rule's `block_kinds` set to `kinds`: the same database, vectors and encoder. A copy, so
    the index it came from is searched as before."""
    under, segments = copy.copy(idx), copy.copy(idx.segments)
    segments.rule = {**idx.segments.rule, "block_kinds": list(kinds)}
    segments._blocks = {}                 # squiddy keeps each document's admitted blocks here, computed under the rule
    under.segments = segments
    return under


class Libraries:
    """The library graphs of one project, searched together (AD-036-R21, SEL-036), in AD-036-R25's order (SEL-039):
    its own graphs, then the shared list less the referenced project's own, or exactly the graphs a call names.

    Each graph is its own `Library` (its own served index, release and register), so a result, a receipt and a
    verification each belong to ONE graph: rows from two graphs are never one receipt, because no single release holds
    them. `search` asks every graph and returns one result per graph; a graph that cannot answer (no served index yet,
    a missing directory) is reported beside the others with its reason and never fails the search of the rest.
    Verification routes each receipt to the graph it names (`for_graph`), the first graph `library.graph` lists when it
    names none; a named graph resolves whether or not it is searched by default (AD-036-R26)."""

    def __init__(self, s: Settings, graphs: Iterable[str] | None = None):
        self.s = s
        self.plan = library_plan(s)
        #: An unnamed receipt's graph: the first `library.graph` lists, as AD-036-R21 rules, whatever is searched first.
        self.default = s.library_graph.name
        #: How each searched graph came to be searched: own, shared or named.
        self.origin: dict = {}
        #: The graphs R25 leaves out, `[{name, path, why}]`; empty when the call names its graphs.
        self.not_searched = [] if graphs else list(self.plan["not_searched"])
        self._extra: dict = {}
        self.libs: dict = {}
        if graphs:
            targets = []
            for g in graphs:
                name, path = self._resolve(g)
                targets.append({"name": name, "path": path, "origin": "named"})
        else:
            targets = self.plan["search"]
        for t in targets:
            self.libs[t["name"]] = self._make(t["name"], t["path"])
            self.origin[t["name"]] = t["origin"]

    def _make(self, name: str, path: Path) -> Library:
        # The first listed graph is `Library(s)`'s own default (`s.library_graph`), so it is built exactly as every
        # caller before R21 built the arm: one argument. Tests that stand in for the arm by replacing `Library` keep
        # working.
        if Path(path).resolve() == Path(self.s.library_graph).resolve() and name == self.s.library_graph.name:
            return Library(self.s)
        return Library(self.s, path, name)

    def _resolve(self, name: str) -> tuple[str, Path]:
        """`(receipt name, path)` of a graph a receipt or a call names (AD-036-R26): one of this project's reachable
        graphs by its bare name, or `<repository>/<graph>`, which is `graphs/<graph>` in the repository of that name
        beside this project's (a qualified name for one of this project's own graphs is receipted by its bare name).
        A declared former name, bare or qualified, gives the graph under its present name (AD-036-R68).

        Raises:
            PriorArtError: `release_unavailable`, naming the graph, when the name is malformed, resolves to no graph,
                or is a former name that another graph also has.
        """
        reach = self.plan["reachable"]
        refuse_shared_name(self.plan, name)
        if name in reach:
            return name, reach[name]
        for path in self.plan["former"].get(name, []):
            return next((n, p) for n, p in reach.items() if p == path)
        known = sorted(set(reach) | set(self.libs))
        if "/" not in name:
            raise PriorArtError(f"{RELEASE_UNAVAILABLE}: the receipt names graph {name!r}, which is not one of "
                                f"this project's graphs ({known}); another project's graph is named "
                                f"`<repository>/<graph>` (AD-036-R26)")
        parts = name.split("/")
        if len(parts) != 2 or not all(_GRAPH_PART_RE.match(p) and p not in (".", "..") for p in parts):
            raise PriorArtError(f"{RELEASE_UNAVAILABLE}: {name!r} is not a graph name: expected `<graph>` or "
                                f"`<repository>/<graph>`, each a directory name (AD-036-R26)")
        siblings = Path(self.s.own_repo or self.s.project_dir).resolve().parent
        home = (siblings / parts[0]).resolve() / GRAPHS_DIR
        path, now = (home / parts[1]).resolve(), renamed_to(self.s.former_graphs, home / parts[1])
        if now is not None and _holds_graph(path) and path != now:
            raise PriorArtError(f"{RELEASE_UNAVAILABLE}: {name!r} is a former name of {_qualified(now)}, and {path} holds "
                                f"another graph under it, so it does not say which graph is meant ({FORMER_IN})")
        path = now or path
        for n, p in reach.items():
            if p == path:
                return n, p
        if not (path / GRAPH_FILE).is_file():
            raise PriorArtError(f"{RELEASE_UNAVAILABLE}: graph {name!r} names {path}, which holds no "
                                f"{GRAPH_FILE} (AD-036-R26)")
        return (f"{parts[0]}/{path.name}" if path.parent == home.resolve() else name), path

    def for_graph(self, name: str | None) -> Library:
        name = name or self.default
        if name in self.libs:
            return self.libs[name]
        if name not in self._extra:
            canonical, path = self._resolve(name)
            self._extra[name] = (self.libs.get(canonical) or self._extra.get(canonical)
                                 or self._make(canonical, path))
            self._extra[canonical] = self._extra[name]        # two names of one graph open it once
        return self._extra[name]

    def search(self, query: str, k: int | None = None) -> list[dict]:
        """One result per graph, in search order: the Library result, or `{graph, query, error}`; each carries the
        graph's `origin` (own, shared, named)."""
        out = []
        for name, lib in self.libs.items():
            try:
                res = lib.search(query, k)
            except PriorArtError as exc:
                res = {"graph": name, "query": query, "error": str(exc)}
            out.append({**res, "origin": self.origin.get(name)})
        return out

    def close(self) -> None:
        for lib in [*self.libs.values(), *self._extra.values()]:
            lib.close()


#: The name squiddy gives a held export, the original's plus this suffix (squiddy DN-059 R-253, `squiddy.exports.SUFFIX`:
#: logrotate's and gzip's convention). Read here only to NAME a held release when the installed squiddy cannot read it.
HELD_SUFFIX = ".gz"


def _exports_accessor():
    """`squiddy.exports`, the kit's one reader of a dated export, plain or held (AD-036-R24, squiddy DN-059 R-253), or
    None when the squiddy installed in this interpreter predates it (a squiddy without the accessor holds nothing
    itself; a host whose exports another squiddy held is named by `Library._export_exists`)."""
    try:
        from squiddy import exports
    except ImportError:
        return None
    return exports


def _sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def release_commit(register: Path, sha256: str) -> str | None:
    """The first commit of the register's repository whose `register` carries the release's digest (its first 16 hex
    in backticks, as the kit writes a row), or None.

    That commit records the release, so it holds the corpus manifest the release's index was built from: on
    2026-10-19 the commit recording `20261017_sq018_02` held a `corpus/manifest.yaml` hashing to exactly the sha256
    the served index manifest records (AD-036 ADDENDUM 06)."""
    found = release_commit_at(register, sha256)
    return found[0] if found else None


def release_commit_at(register: Path, sha256: str) -> tuple[str, str] | None:
    """`(commit, path)`: `release_commit`, and the register's path in its repository at that commit.

    git follows the register through a rename of its graph's folder (AD-036-R68). By its present path alone, the
    commit that renamed the folder adds the whole register, and would be taken for the one that recorded every
    release before it."""
    register = Path(register).resolve()
    r = _git(register.parent, "-c", "core.quotePath=false", "log", "--follow", "--name-only", "--format=%H",
             f"-S`{sha256[:16]}`", "--", register.name)
    lines = [x for x in r.stdout.decode().splitlines() if x] if r.returncode == 0 else []
    return (lines[-2], lines[-1]) if lines else None      # newest first, two lines a commit: the last two are the first


def rebuild_release(graph, sha256: str, work: Path) -> dict:
    """Rebuild the library index of the release whose export hashes to `sha256`, in `work`, encoding nothing.

    The served index is rebuilt in place at every release, so an older release's index survives only as its inputs,
    and the kit keeps every one of them (AD-036 ADDENDUM 06):

    1. the corpus manifest, from the commit that recorded the release (`release_commit`);
    2. the rows, from the index's corpus checkpoint, which keeps one line per (unit, content sha256, rule) and never
       drops one (`squiddy.index.iter_rows`; a unit it lacks is a refusal, not a gap);
    3. the database, built by the kit's own `build_db` into `work`;
    4. the vectors, from the dense shard log, which never deletes a shard: for each entry, the shard KEYED under the
       key the kit computes from that entry's rows at that release (`squiddy.index.unit_key`), live or retired,
       its bytes and row ids verified as the kit verifies them.

    The query-time configuration is today's `index:` block, which must equal the block at the release's commit;
    otherwise the rebuilt index would rank under parameters the receipt never ran with.

    Returns:
        `{commit, db, dense_dir, shards, rows, row_fingerprint, shard_set_sha256, cfg, release_sha256, segments}`,
        which `open_rebuilt` opens for query.

    Raises:
        PriorArtError: `release_unavailable`, naming what is missing.
    """
    from squiddy import index as ix
    unavailable = f"{RELEASE_UNAVAILABLE}: release sha256:{sha256[:12]}... cannot be rebuilt"
    inputs = _release_rows(graph, sha256, unavailable)
    commit, cfg, manifest, stage, wd, rows = (inputs[k] for k in ("commit", "cfg", "manifest", "stage", "wd", "rows"))
    db = Path(work) / "corpus.db"
    built = ix.build_db(rows, db)
    del rows, inputs
    enc, dense = cfg["encoder"], cfg["dense"]
    text_sha = {e["id"]: (e["text_sha256"] if ix.acquired(e) else None) for e in manifest if ix.indexed(e, stage)}
    ddir = wd / DENSE_DIR
    log = ddir / ix.SHARD_LOG
    if not log.is_file():
        raise PriorArtError(f"{unavailable}: no dense shard log at {log}")
    keyed = {(ev["entry"], ev["key"]): ev for ev in ix.read_jsonl(log) if ev.get("event") == "keyed"}
    shards = []
    for entry, erows in sorted(ix.unit_rows(db).items()):
        key = ix.unit_key(entry, text_sha.get(entry), erows, enc, dense["pad_to"])
        rec = keyed.get((entry, key))
        if rec is None:
            raise PriorArtError(f"{unavailable}: entry {entry} has no dense shard keyed {key[:12]} in {log}")
        p = ddir / rec["npy"]
        if not p.is_file() or _sha_file(p) != rec["npy_sha256"]:
            raise PriorArtError(f"{unavailable}: dense shard {p} is missing or does not hash to its keyed line")
        want = [row for _rid, row, _t in erows]
        if json.loads((ddir / rec["ids"]).read_text(encoding="utf-8")) != want:
            raise PriorArtError(f"{unavailable}: dense shard {p}: its row ids are not the release's rows for {entry}")
        shards.append({**rec, "row_ids": want})
    return {"commit": commit, "db": str(db), "dense_dir": str(ddir), "shards": shards, "rows": built["rows"],
            "row_fingerprint": ix.row_fingerprint(db), "shard_set_sha256": ix.shard_set_sha256(shards),
            "cfg": cfg, "release_sha256": sha256,
            "segments": release_segments(ix, graph, cfg, manifest, commit, unavailable)}


#: The kit call that returns the segment rule a release recorded (squiddy SQ-260, its DN-063 ADDENDUM 03 R-459).
KIT_RELEASE_SEGMENT_RULE = "release_segment_rule"


def release_segments(ix, graph, cfg: dict, manifest: list, commit: str, unavailable: str):
    """The segment rule a `parsed` release is searched under (squiddy DN-050 R-229), over the manifest entries of that
    release, or None for an index not cut from the parse: what `squiddy.index.Index.open` gives the served index.
    Until SEL-282 a rebuilt release was opened without it and returned other rows than it did when served.

    The rule is the one the release recorded at `commit` (SEL-292). A release that recorded none, or a kit from before
    SQ-260 (feature-checked by name, as `checkpoint_rows` does), is searched under the installed kit's rule, and
    `Library.earlier_searches` then tries the earlier defaults.

    Raises:
        PriorArtError: prefixed `unavailable`, when the kit refuses to say which rule the release recorded.
    """
    from squiddy import text_of_record as tor
    if cfg.get("_text_of_record") != tor.PARSED:
        return None
    entries = {e["id"]: e for e in manifest}
    call = getattr(ix, KIT_RELEASE_SEGMENT_RULE, None)
    if not callable(call):
        return ix.SegmentRows(graph, entries)
    try:
        rule = call(graph, commit=commit)
    except SystemExit as exc:          # squiddy's refusal convention, as in `_release_rows`
        raise PriorArtError(f"{unavailable}: {exc}") from exc
    return ix.SegmentRows(graph, entries, rule)


def release_row_ids(graph, sha256: str) -> frozenset:
    """Every row id of the release whose export hashes to `sha256`: steps 1 and 2 of `rebuild_release` (the manifest at
    the release's commit, the rows from the corpus checkpoint), with no database and no vectors. What a superseded
    receipt's rows are checked against for a register release that is not the served one (AD-036-R19).

    Raises:
        PriorArtError: naming what is missing, as `rebuild_release` does.
    """
    unavailable = f"release sha256:{sha256[:12]}... rows cannot be read"
    return frozenset(r["row_id"] for r in _release_rows(graph, sha256, unavailable)["rows"])


def _db_row_ids(db: Path) -> frozenset:
    """Every row id of a built index database (`squiddy.index.build_db`'s `rows` table)."""
    import sqlite3
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return frozenset(r for (r,) in con.execute("SELECT row_id FROM rows"))
    finally:
        con.close()


#: One row of the export register as the kit writes it (`squiddy.registers`): `| **<version>** | `<export file>` |
#: <date> | `<first 16 hex of sha256>` | ...`.
_REGISTER_ROW_RE = re.compile(r"^\|\s*\*\*([^*|]+)\*\*\s*\|\s*`([^`]+)`\s*\|[^|]*\|\s*`([0-9a-f]{16})`\s*\|")


def register_rows(register: Path) -> list[dict]:
    """`[{version, release, sha16}]` for each row of the export register, in file order (oldest first).

    Raises:
        PriorArtError: when the register cannot be read.
    """
    try:
        text = Path(register).read_text(encoding="utf-8")
    except OSError as exc:
        raise PriorArtError(f"the export register {register} cannot be read: {exc}") from exc
    return [{"version": m.group(1).strip(), "release": m.group(2), "sha16": m.group(3)}
            for m in map(_REGISTER_ROW_RE.match, text.splitlines()) if m]


def _release_rows(graph, sha256: str, unavailable: str) -> dict:
    """Steps 1 and 2 of `rebuild_release`: `{commit, cfg, manifest, stage, wd, rows}`, `rows` the checkpointed row
    dicts of the release whose export hashes to `sha256`. `unavailable` prefixes every refusal."""
    from squiddy import index as ix
    try:
        cfg = ix.load_config(graph)
    except ix.NotApplicable as exc:
        raise PriorArtError(f"{unavailable}: the graph declares no index ({exc})") from exc
    if ix.units_source(cfg) == ix.UNITS_LEDGER_NODES:
        raise PriorArtError(f"{unavailable}: an index over ledger nodes depends on the ledger at the release, which "
                            f"this rebuild does not replay")
    register = Path(graph.path("exports_dir")) / EXPORT_REGISTER
    recorded = release_commit_at(register, sha256)
    if recorded is None:
        raise PriorArtError(f"{unavailable}: no commit of {register} carries `{sha256[:16]}`")
    top = _git(register.parent, "rev-parse", "--show-toplevel")
    repo = Path(top.stdout.decode().strip()).resolve()
    commit, register_then = recorded
    # The graph's folder now and at that commit: the register's two paths, less what they end in alike.
    now, then_ = register.resolve().relative_to(repo).parts, Path(register_then).parts
    alike = next((n for n, (x, y) in enumerate(zip(reversed(now), reversed(then_))) if x != y), min(len(now), len(then_)))
    home, home_then = Path(*now[:len(now) - alike]), Path(*then_[:len(then_) - alike])

    def at_commit(p: Path) -> str:
        path = Path(p).resolve().relative_to(repo)
        rel = (home_then / path.relative_to(home) if path.is_relative_to(home) else path).as_posix()
        r = _git(repo, "show", f"{commit}:{rel}")
        if r.returncode != 0:
            raise PriorArtError(f"{unavailable}: {rel} is not in commit {commit[:12]}: "
                                f"{r.stderr.decode().strip()}")
        return r.stdout.decode("utf-8")

    control = Path(ix.control_path(graph))
    then = (yaml.safe_load(at_commit(control)) or {}).get("index")
    now = (yaml.safe_load(control.read_text(encoding="utf-8")) or {}).get("index")
    if then != now:
        raise PriorArtError(f"{unavailable}: the `index:` block of {control} at {commit[:12]} differs from today's; "
                            f"the release ranked under other parameters")
    manifest = (yaml.safe_load(at_commit(graph.manifest_path)) or {}).get("documents")
    if not isinstance(manifest, list):
        raise PriorArtError(f"{unavailable}: the corpus manifest at {commit[:12]} has no `documents` list")
    stage = ix.in_graph_stage(graph)
    wd = ix.work_dir(graph, cfg)
    try:
        rows = checkpoint_rows(ix, graph, cfg, Path(wd), manifest, stage, commit)
    except SystemExit as exc:          # the kit's refusal: a unit of that release has no checkpointed rows
        raise PriorArtError(f"{unavailable}: {exc}") from exc
    return {"commit": commit, "cfg": cfg, "manifest": manifest, "stage": stage, "wd": Path(wd), "rows": rows}


#: SEL-043 (AD-036-R30): the kit call seldon asks squiddy for, `release_rows(graph, manifest, *, commit) -> iterable
#: of row dicts`: the rows of the release recorded at `commit` (whose corpus manifest is `manifest`), read from the
#: corpus checkpoint under the row rule that release was cut under, refusing as `iter_rows` does (SystemExit naming
#: the unit) when a unit has none. Until the kit has it, seldon reads as before.
KIT_RELEASE_ROWS = "release_rows"


def checkpoint_rows(ix, graph, cfg: dict, wd: Path, manifest: list, stage, commit: str) -> list:
    """Step 2 of `rebuild_release`: an older release's rows from the corpus checkpoint.

    Through the kit's `release_rows` when the installed kit has it (feature-checked by name: the kit's version
    string is not a contract and its call is). Otherwise `iter_rows` with its default rule, `q003-corpus/1` (arm A's),
    which is what seldon has read since AD-036 ADDENDUM 06. The known limit (AD-036-R30): for squiddy's library 3 of
    2,261 units differ from the rows its releases served, and a graph whose checkpoint holds no arm A lines (a
    `text_of_record: parsed` graph) cannot rebuild an older release at all; both end when the kit's call exists."""
    call = getattr(ix, KIT_RELEASE_ROWS, None)
    if callable(call):
        return list(call(graph, manifest, commit=commit))
    return list(ix.iter_rows(wd / CORPUS_ROWS, manifest, ix.meta_renderer(cfg), stage, None))


def open_rebuilt(info: dict, query_encoder) -> object:
    """A rebuilt release (`rebuild_release`) opened for query through the kit's own `Index`: the served query path,
    line for line."""
    import numpy as np
    from squiddy import index as ix
    ddir = Path(info["dense_dir"])
    parts, ids = [], []
    for s in info["shards"]:
        parts.append(np.load(ddir / s["npy"]))
        ids.extend(s["row_ids"])
    dim = int(info["cfg"]["encoder"]["dimension"])
    matrix = np.concatenate(parts, axis=0) if parts else np.zeros((0, dim), dtype="float32")
    man = {"rule": ix.INDEX_RULE, "release": {"sha256": info["release_sha256"], "rebuilt_from": info["commit"]},
           "rows": info["rows"]}
    # SEL-043 (AD-036-R29): since squiddy SQ-139 the reader checks the index it is handed when it opens it and
    # raises `IndexSchemaError` (`index_schema_mismatch: ...`). That is the release being unreadable, which verify
    # answers by name (AD-036-R19), not a crash. Looked up by name so a kit from before SQ-139 still imports.
    schema_error = getattr(ix, "IndexSchemaError", None)
    try:
        # only when the release has one, so a kit from before SQ-043R, whose `Index` takes no rule, still opens the rest
        fill = {"segments": info["segments"]} if info.get("segments") is not None else {}
        return ix.Index(Path(info["db"]), (ids, matrix), info["cfg"], query_encoder, man, **fill)
    except Exception as exc:
        if schema_error is not None and isinstance(exc, schema_error):
            # The kit's message first: squiddy's release-receipt stage reads `refusal.startswith(INDEX_SCHEMA_REFUSAL)`;
            # seldon's verify reads the refusal by its type (`PriorArtError` is `release_unavailable`), not its prefix.
            raise _rebuilt_index_refused(schema_error)(
                f"{exc} ({RELEASE_UNAVAILABLE}: release sha256:{info['release_sha256'][:12]}... rebuilt from commit "
                f"{str(info['commit'])[:12]})", exc) from exc
        raise


def _rebuilt_index_refused(schema_error: type) -> type:
    """The error `open_rebuilt` raises for a refused index (AD-036-R29): a `PriorArtError`, so verify answers
    `release_unavailable`, and an instance of the kit's own `IndexSchemaError`, so a caller that catches the kit's
    error still does. squiddy's release-receipt control (`squiddy.release_receipt._planted`, SQ-139 stage 18) catches
    `IndexSchemaError` from this very call; converting the error alone would have crashed that stage."""
    class RebuiltIndexRefused(PriorArtError, schema_error):
        def __init__(self, message: str, cause):
            Exception.__init__(self, message)
            self.db, self.missing = getattr(cause, "db", None), tuple(getattr(cause, "missing", ()) or ())
    return RebuiltIndexRefused


def note_keys(s: Settings, paths: Iterable[Path]) -> frozenset:
    """`{(root name, path within the root)}` for each file that lies inside an internal root: what the internal arm
    leaves out when it searches for, or verifies, the receipts of these files (QC-001 premise 3)."""
    out = set()
    for p in paths:
        rp = Path(p).resolve()
        # A note in a linked worktree is the same note as its path in the primary checkout, where the roots are
        # anchored (`corpus_anchor`); without this, a note verified from a worktree was prior art for itself.
        for cand in {rp, corpus_anchor(rp.parent) / rp.name}:
            for r in s.roots:
                try:
                    out.add((r.name, cand.relative_to(r.path.resolve()).as_posix()))
                except ValueError:
                    continue
    return frozenset(out)


def log_query(s: Settings, record: dict) -> None:
    """Append one line to the query log, flushed and fsynced (constitution section 15).

    The log is `s.log`, resolved against the calling project (AD-036-R10), and each line names that project, so a
    line that is ever found in the wrong repository says whose it is."""
    s.log.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps({"ts": _now(), "tool": TOOL_VERSION, "project": s.project_dir.name, **record},
                      sort_keys=True, default=str)
    with s.log.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat().replace("+00:00", "Z")


# ------------------------------------------------------------------ saved receipts (AD-036-R62, SEL-231)

def saved_store(s: Settings) -> Path:
    """The calling project's saved-receipt store: `SAVED_STORE_NAME` beside its query log."""
    return s.log.with_name(SAVED_STORE_NAME)


def saved_digest(receipts: list) -> str:
    """The content address of a search's receipts: sha256 of the lines, each ended by a newline, in printed order."""
    return hashlib.sha256("".join(f"{r}\n" for r in receipts).encode("utf-8")).hexdigest()


def save_search(s: Settings, arm: str, query: str, receipts: list, **extra) -> dict:
    """Save one search's receipts in the store and return `{id, sha256, line}`; `line` is what a note cites.

    Content-addressed (git's object model): the id is the leading `SAVED_ID_HEX` hex of `saved_digest(receipts)`, so the
    same receipts are one record, and a search that returns them again appends nothing. Appended, flushed and fsynced
    as the query log is (constitution section 15); a line carries the `prior-art/` tool stamp, so the run's commit and
    the dispatcher's sweep take it as they take the log's lines (`_is_log_line`).

    Raises:
        PriorArtError: when `receipts` is empty: a search always prints at least one receipt, so none is a caller bug.
    """
    if not receipts:
        raise PriorArtError(f"no receipts to save for {arm} search {query!r}")
    full = saved_digest(receipts)
    out = {"id": full[:SAVED_ID_HEX], "sha256": full, "line": f"- {SAVED_KIND} receipt: {full[:SAVED_ID_HEX]}"}
    found, _problem = saved_search(s, full)
    if found is not None:
        return out
    store = saved_store(s)
    store.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps({"ts": _now(), "tool": TOOL_VERSION, "project": s.project_dir.name, "purpose": "saved",
                       "id": out["id"], "sha256": full, "arm": arm, "query": query, "receipts": list(receipts),
                       **extra}, sort_keys=True, default=str)
    with store.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    return out


def saved_search(s: Settings, ref: str) -> tuple[dict | None, str | None]:
    """The saved search a reference names: `(record, None)`, or `(None, why)` when the store does not hold it, holds
    it changed (its receipts no longer hash to the sha256 it names), or holds two searches the prefix names."""
    store = saved_store(s)
    good: dict = {}
    changed = 0
    if store.is_file():
        with store.open(encoding="utf-8") as fh:
            for raw in fh:
                if ref[:SAVED_ID_HEX] not in raw:
                    continue                       # cheap pre-filter: every record carries its id in the clear
                try:
                    row = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                sha = str(row.get("sha256", ""))
                if not sha.startswith(ref):
                    continue
                if isinstance(row.get("receipts"), list) and saved_digest(row["receipts"]) == sha:
                    good[sha] = row
                else:
                    changed += 1
    where = _rel_to(s.project_dir, store) or str(store)
    if len(good) == 1:
        return next(iter(good.values())), None
    if len(good) > 1:
        return None, f"saved receipt {ref} names {len(good)} saved searches in {where}; cite more of its digest"
    if changed:
        return None, (f"saved receipt {ref} is changed in {where}: its receipts no longer hash to the sha256 they "
                      f"were saved under (AD-036-R62)")
    return None, f"saved receipt {ref} is not in {where} (AD-036-R62)"


def resolve_saved(receipts: list, s: Settings) -> list:
    """Each `saved receipt:` line replaced by the saved search's receipts, and each `read-none receipt:` line by the
    graph receipt it read (AD-036-R62, R63); every other receipt as it is. A reference that cannot be resolved stays
    one receipt with its status set (`release_unavailable` for a store that does not hold it unchanged, `malformed`
    for a line outside the grammar or a read-none the saved search cannot answer, `id_not_returned` for read rows that
    are not the saved receipt's), so the note fails naming it."""
    out = []
    for r in receipts:
        if r.kind not in (SAVED_KIND, READ_NONE_KIND):
            out.append(r)
            continue
        if r.error:
            r.status, r.detail = MALFORMED, r.error
            out.append(r)
            continue
        rec, why = saved_search(s, r.saved)
        if rec is None:
            r.status, r.detail = RELEASE_UNAVAILABLE, why
            out.append(r)
            continue
        expanded = []
        for raw in rec["receipts"]:
            m = _RECEIPT_START_RE.match(raw)
            if not m:
                x = Receipt(section=r.section, kind="unknown", line=r.line, source=r.source, raw=raw,
                            error=f"saved receipt {r.saved} holds a line that is not a receipt")
            else:
                x = _parse_receipt(r.section, m.group(1), m.group(2), r.line, r.source, raw)
            x.saved, x.cited_as = r.saved, r.cited_as
            expanded.append(x)
        if r.kind == SAVED_KIND:
            out.extend(expanded)
            continue
        out.append(_read_none(r, expanded, s))
    return out


def _read_none(r: Receipt, expanded: list, s: Settings) -> Receipt:
    """A read-none line judged against the saved search's receipts (AD-036-R63): the one graph receipt it names (or
    the only one), whose rows must be exactly the rows read. The result is that graph receipt, carrying the reader,
    so verify re-runs it as it would the copied line."""
    graphs = [x for x in expanded if x.kind == GRAPH_KIND and (r.graph is None or x.graph == r.graph)]
    if not graphs and r.graph:                # the search may have been saved before the graph was renamed (AD-036-R68)
        graphs = [x for x in expanded if x.kind == GRAPH_KIND and _name_now(s, x.graph) == _name_now(s, r.graph)]
    if len(graphs) != 1:
        named = f"graph {r.graph}" if r.graph else "a graph"
        have = sorted({x.graph or "(unnamed)" for x in expanded if x.kind == GRAPH_KIND})
        r.status = MALFORMED
        r.detail = (f"saved search {r.saved} holds {len(graphs)} graph receipt(s) for {named}"
                    + (f" (its graphs: {', '.join(have)}); name one with `| graph <name> |`" if have
                       else "; read-none is for a graph search's rows") + " (AD-036-R63)")
        return r
    g = graphs[0]
    g.reader, g.read_rows, g.read_all = r.reader, r.read_rows, r.read_all
    if g.error:
        return g
    if not g.rows:
        g.status, g.detail = MALFORMED, (f"saved search {r.saved} returned no rows; cite it as `saved receipt:`, "
                                         f"which records a search that found nothing (AD-036-R63)")
        return g
    if r.read_all is not None:
        if r.read_all != len(g.rows):
            g.status, g.detail = ID_NOT_RETURNED, (f"rows all {r.read_all}: the saved receipt holds {len(g.rows)} "
                                                   f"row(s) (AD-036-R63)")
        return g
    read, saved = set(r.read_rows), set(g.rows)
    if read != saved or len(r.read_rows) != len(read):
        extra, unread = sorted(read - saved), sorted(saved - read)
        g.status = ID_NOT_RETURNED
        g.detail = ("rows read are not the saved receipt's rows: "
                    + "; ".join(x for x in (f"not returned: {', '.join(extra[:5])}" if extra else "",
                                            f"not read: {', '.join(unread[:5])}" if unread else "",
                                            "a row is listed twice" if len(r.read_rows) != len(read) else "")
                                if x) + " (AD-036-R63)")
    return g


# ------------------------------------------------------------------ the calling project (AD-036-R10)

PROJECT_FILE = "seldon.yaml"


def project_of(path: Path) -> Path | None:
    """The nearest directory at or above `path` holding a `seldon.yaml`, or None.

    The discovery rule git uses for `.git`: a command run anywhere inside a project acts on that project."""
    p = Path(path).expanduser().resolve()
    for d in ([p] if p.is_dir() else []) + list(p.parents):
        if (d / PROJECT_FILE).is_file():
            return d
    return None


def calling_project(explicit: Path | str | None, note: Path | str | None, cwd: Path | str) -> Path:
    """The repository whose evidence a search or a verify is (AD-036-R10).

    In order: `explicit` (`--project`, or an MCP `project_dir`); the repository holding `note` (a relative note is
    read against `cwd`); the project at or above `cwd`. A receipt's log line belongs beside the document the receipt
    supports, so a search run from seldon's checkout for a squiddy note is logged, and committed, in squiddy.

    Raises:
        PriorArtError: `explicit` holds no seldon.yaml, or none of the three resolves to a project.
    """
    if explicit is not None:
        d = Path(explicit).expanduser().resolve()
        if not (d / PROJECT_FILE).is_file():
            raise PriorArtError(f"--project {d} holds no {PROJECT_FILE}")
        return d
    cwd = Path(cwd).expanduser().resolve()
    if note:
        n = Path(note).expanduser()
        found = project_of(n if n.is_absolute() else cwd / n)
        if found is not None:
            return found
    found = project_of(cwd)
    if found is None:
        raise PriorArtError(f"no {PROJECT_FILE} at or above {cwd}; run from a project or pass --project")
    return found


# ------------------------------------------------------------- committing what was written (AD-036-R11)

def _git_out(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, capture_output=True)


def append_state(project_dir: Path, paths: Iterable[Path]) -> dict:
    """`{path: True}` for each path whose working copy differs from HEAD (or that is untracked and present) BEFORE a
    run writes to it. A run commits only the files it found clean: lines already waiting in a file are someone
    else's, and a commit made by this run must contain only this run's lines (the rule the event store's per-tool
    commits keep)."""
    out = {}
    for p in paths:
        p = Path(p)
        rel = _rel_to(project_dir, p)
        if rel is None:
            out[str(p)] = True
            continue
        head = _git_out(project_dir, "show", f"HEAD:{rel}")
        if head.returncode != 0:
            out[str(p)] = p.exists()
        else:
            out[str(p)] = (p.read_bytes() if p.exists() else b"") != head.stdout
    return out


def _rel_to(project_dir: Path, p: Path) -> str | None:
    try:
        return Path(p).resolve().relative_to(Path(project_dir).resolve()).as_posix()
    except ValueError:
        return None


def _appended_lines_ok(project_dir: Path, rel: str, accept) -> str | None:
    """None when the file's change against HEAD is append-only and every appended line parses and passes `accept`;
    otherwise the reason."""
    path = Path(project_dir) / rel
    head = _git_out(project_dir, "show", f"HEAD:{rel}")
    base = head.stdout if head.returncode == 0 else b""
    work = path.read_bytes()
    if not work.startswith(base):
        return "not_append_only"
    for raw in work[len(base):].decode("utf-8").splitlines():
        if not raw.strip():
            continue
        try:
            row = json.loads(raw)
        except json.JSONDecodeError:
            return "unparseable"
        if not accept(row):
            return "foreign_lines"
    return None


def _is_log_line(row: dict) -> bool:
    return str(row.get("tool", "")).startswith("prior-art/")


def _is_verdict_line(row: dict) -> bool:
    return row.get("type") == VERDICT_EVENT


def _lease_defers(project_dir: Path, config: dict) -> bool:
    """Is another session working here under a dispatcher lease? Then nothing is committed beside it (DN-006
    ADDENDUM 04: "a pass never commits without the lease"); the next pass that takes the lease commits the lines
    (`commit_leftovers`). A session the lease launched (`SELDON_SESSION_ID` is its child session) is not "another
    session": committing its own writes is its job."""
    from seldon.core import dispatch as D
    from seldon.core import worktree as WT
    # The lease guards the PRIMARY checkout's tree, where a pass commits. A linked worktree's tree is its own
    # session's (AD-034), so nothing there is "beside" the lease. Explicit since SEL-018 resolves `lease_file` at the
    # primary: before it, a worktree simply never found the lease file, which was this same answer by accident.
    if WT.anchor(Path(project_dir)) != Path(project_dir):
        return False
    try:
        cfg = D.load_dispatch_config(Path(project_dir), config)
    except (D.DispatchConfigError, OSError):
        return False
    if not D.lease_is_held(project_dir, cfg):
        return False
    body = D.read_lease(D.config_path(project_dir, cfg["lease_file"])) or {}
    sid = os.environ.get("SELDON_SESSION_ID")
    if not sid or not body.get("task"):
        return True
    from seldon.core import stations
    from seldon.core.events import store_path
    store = store_path(Path(project_dir))
    events = []
    if store.is_file():
        with store.open(encoding="utf-8") as fh:
            for raw in fh:
                if '"dispatch_launched"' in raw:
                    try:
                        events.append(json.loads(raw))
                    except json.JSONDecodeError:
                        continue
    launch = stations.launch_for_session(events, sid)
    return not (launch and (launch.get("payload") or {}).get("task_id") == body.get("task"))


def commit_appends(project_dir: Path, config: dict, written: dict, message: str) -> dict:
    """Commit the prior-art files this run appended to, path-scoped and through the hooks (AD-036-R11).

    Args:
        project_dir: The calling project.
        config: Its seldon.yaml.
        written: `{path: dirty_before}` from `append_state`, for the files the run appended to.
        message: The commit message.

    Returns:
        `{committed, reason, ...}`; `reason` is None, `not_a_work_tree`, `lease_held`, `nothing_to_commit`,
        `dirty_before_this_run`, `not_append_only`, `unparseable`, `foreign_lines`, `git_add_failed` or
        `git_commit_failed`. **Never raises on a git state**: the search or verify did its work, and its bookkeeping
        reports rather than undoing it. The caller prints any reason that leaves a file dirty.
    """
    from seldon.core import dispatch as D
    project_dir = Path(project_dir).resolve()
    top = _git_out(project_dir, "rev-parse", "--show-toplevel")
    if top.returncode != 0 or Path(top.stdout.decode().strip()).resolve() != project_dir:
        return {"committed": False, "reason": "not_a_work_tree"}
    rels, skipped = [], []
    for p, dirty_before in written.items():
        rel = _rel_to(project_dir, Path(p))
        if rel is None or not Path(p).exists():
            continue
        if D.git(project_dir, "check-ignore", "-q", "--", rel).returncode == 0:
            continue
        if dirty_before:
            skipped.append(rel)
            continue
        rels.append(rel)
    if not rels:
        return {"committed": False, "reason": "dirty_before_this_run" if skipped else "nothing_to_commit",
                "skipped": skipped}
    for rel in rels:
        why = _appended_lines_ok(project_dir, rel, lambda row: _is_log_line(row) or _is_verdict_line(row))
        if why:
            return {"committed": False, "reason": why, "path": rel, "skipped": skipped}
    if _lease_defers(project_dir, config):
        return {"committed": False, "reason": "lease_held", "skipped": skipped}
    out = D.commit_paths(project_dir, rels, message)
    out["skipped"] = skipped + out.get("skipped", [])
    return out


def prior_art_paths(project_dir: Path, config: dict) -> list[Path]:
    """The files `search` and `verify` append to in this project: the query log, the saved-receipt store
    (AD-036-R62) and the verdict ledger."""
    s = settings(project_dir, config)
    return [s.log, saved_store(s), verdict_ledger(project_dir, config)]


def commit_leftovers(project_dir: Path, config: dict) -> dict:
    """The dispatcher pass's sweep: commit prior-art lines a run left uncommitted (a run deferred by the lease, or one
    whose commit failed). Called by a pass that holds the lease with no claim in flight, before it reads the tree.

    Commits the query log (and the saved-receipt store, AD-036-R62) only when every appended line is a prior-art
    tool line, and the verdict ledger only when every
    appended line is a verdict; a ledger carrying anyone else's lines is theirs to commit, and stays dirty for c7 to
    name. Returns `{committed, reason, ...}` as `commit_appends` does; `no_prior_art_block` when the project has none.
    """
    from seldon.core import dispatch as D
    if not isinstance((config or {}).get("prior_art"), dict):
        return {"committed": False, "reason": "no_prior_art_block"}
    project_dir = Path(project_dir).resolve()
    s = settings(project_dir, config)
    rels = []
    for p, accept in ((s.log, _is_log_line), (saved_store(s), _is_log_line),
                      (verdict_ledger(project_dir, config), _is_verdict_line)):
        rel = _rel_to(project_dir, p)
        if rel is None or not p.is_file():
            continue
        if D.git(project_dir, "check-ignore", "-q", "--", rel).returncode == 0:
            continue
        head = _git_out(project_dir, "show", f"HEAD:{rel}")
        if head.returncode == 0 and p.read_bytes() == head.stdout:
            continue
        if _appended_lines_ok(project_dir, rel, accept) is None:
            rels.append(rel)
    if not rels:
        return {"committed": False, "reason": "nothing_to_commit"}
    return D.commit_paths(project_dir, rels, f"record: prior-art lines left uncommitted ({', '.join(rels)}), "
                                             f"committed by the standing dispatcher (AD-036-R11)")


# ------------------------------------------------------------------------------ parsing a note

@dataclass
class Receipt:
    section: str             # External | Internal
    kind: str                # graph | internal | web | unknown (`library receipt:` parses to graph, R60)
    line: int                # 1-based line in its file
    source: str              # the file it was read from (note or addendum)
    raw: str
    query: str | None = None
    #: The library graph the receipt names (AD-036-R21); None names the first graph listed.
    graph: str | None = None
    release: str | None = None
    sha256: str | None = None
    rows: list = field(default_factory=list)
    repo: str | None = None
    commit: str | None = None
    #: AD-036-R48: the internal tier the receipt names; None is the design tier (every receipt before R48).
    tier: str | None = None
    hits: list = field(default_factory=list)      # (path, line, sha12 or None)
    url: str | None = None
    retrieved: str | None = None
    error: str | None = None                      # set when malformed
    status: str | None = None
    detail: str | None = None
    #: A superseded receipt's resolution (`SUPERSEDED`): `{release, sha256}` of the carried release whose rows it
    #: was verified against. The ledger carries it; the note is never rewritten (AD-036-R19).
    verified_against: dict | None = None
    #: AD-036-R41: the `<member path>:<line>` this receipt is judged in place of, when an erratum's receipt
    #: correction carried it; `source` and `line` then name the erratum's correction line.
    corrects: str | None = None
    #: AD-036-R62 (SEL-231): the saved search's content address this receipt was read from (`saved receipt:` or
    #: `read-none receipt:`); `source` and `line` name the note's reference line, `raw` the saved receipt's text.
    saved: str | None = None
    #: AD-036-R63: who read a saved graph receipt's rows and found none on topic (`read-none receipt:`), and the rows
    #: the line says were read: a list of row ids, or `read_all`, the count of `rows all <n>`.
    reader: str | None = None
    read_rows: list = field(default_factory=list)
    read_all: int | None = None
    #: The reference line itself (`saved receipt:` / `read-none receipt:`), kept when `raw` becomes the saved text.
    cited_as: str | None = None

    @property
    def empty(self) -> bool:
        # AD-036-R63: rows read and none on topic is a search that found nothing on the topic, so a "no prior art"
        # sentence may stand beside it, as beside `hits none`.
        return (self.kind in (GRAPH_KIND, "internal") and not (self.rows or self.hits)) or self.reader is not None

    def as_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v not in (None, [], "")}


@dataclass
class Parsed:
    path: str
    has_section: bool = False
    subsections: dict = field(default_factory=dict)   # name -> list[Receipt]
    no_prior_art_sentences: dict = field(default_factory=dict)   # name -> [line]
    present: set = field(default_factory=set)
    corrections: list = field(default_factory=list)   # [Correction], AD-036-R41


@dataclass
class Correction:
    """One `receipt correction:` line (AD-036-R41): the receipt line of a family member it corrects, that member's
    sha256 when the correction was written, the reason, and the receipt to judge in the named line's place."""
    source: str                  # the file carrying the correction
    line: int                    # its line there
    raw: str
    member: str | None = None
    target_line: int | None = None
    sha256: str | None = None
    reason: str | None = None
    receipt: Receipt | None = None
    error: str | None = None     # set when the line is not in the correction grammar


def _parse_receipt(section: str, kind: str, body: str, line: int, source: str, raw: str) -> Receipt:
    kind = kind.lower()
    # AD-036-R60: the old word names the same receipt; `raw` keeps the words it was written in.
    r = Receipt(section=section, kind=GRAPH_KIND if kind == LEGACY_GRAPH_KIND else kind, line=line, source=source,
                raw=raw.strip())
    body = body.strip()
    if r.kind == GRAPH_KIND:
        m = _LIB_RE.match(body)
        if not m:
            r.error = ('expected: query "<q>" | [graph <name> | ]release <file> sha256:<64 hex> | rows <id>, ... '
                       'or none')
            return r
        r.query, r.graph, r.release, r.sha256, rows = m.groups()
        if rows.strip() != "none":
            r.rows = [x.strip() for x in rows.split(",") if x.strip()]
            if not r.rows or any(not _ROW_RE.match(x) for x in r.rows):
                r.error = "rows must be a comma-separated list of row ids, or none"
    elif r.kind == "internal":
        m = _INT_RE.match(body)
        if not m:
            r.error = ('expected: query "<q>" | [tier record | ]repo <name>@<40-hex commit or tree:<64 hex>> | '
                       'hits <path>:<line>, ... or none')
            return r
        r.query, r.tier, r.repo, r.commit, hits = m.groups()
        if not (re.fullmatch(r"[0-9a-f]{40}", r.commit) or re.fullmatch(r"tree:[0-9a-f]{64}",
                                                                         r.commit)):
            r.error = "commit must be the full 40-hex sha (or tree:<64 hex> for a non-git root)"
            return r
        if hits.strip() != "none":
            for x in [x.strip() for x in hits.split(",") if x.strip()]:
                hm = _HIT_RE.match(x)
                if not hm:
                    r.error = f"hit {x!r} is not <path>:<line> or <path>:<line>#sha256=<12 hex>"
                    return r
                r.hits.append((urllib.parse.unquote(hm.group(1)), int(hm.group(2)), hm.group(3)))
            if not r.hits:
                r.error = "hits must be a comma-separated list, or none"
    else:
        m = _WEB_RE.match(body)
        if not m:
            r.error = "expected: url <https://...> | retrieved <YYYY-MM-DD>"
            return r
        r.url, r.retrieved = m.groups()
    return r


def _parse_reference(section: str, saved: bool, body: str, line: int, source: str, raw: str) -> Receipt:
    """A `saved receipt:` (AD-036-R62) or `read-none receipt:` (AD-036-R63) line, unresolved: its kind is
    `SAVED_KIND` or `READ_NONE_KIND` until `resolve_saved` reads the saved search it names."""
    r = Receipt(section=section, kind=SAVED_KIND if saved else READ_NONE_KIND, line=line, source=source,
                raw=raw.strip(), cited_as=raw.strip())
    body = body.strip()
    if saved:
        m = _SAVED_ID_RE.match(body)
        if not m:
            r.error = f"expected: saved receipt: <{SAVED_ID_HEX} to 64 hex, the id the search printed>"
            return r
        r.saved = m.group(1)
        return r
    m = _READ_NONE_RE.match(body)
    if not m:
        r.error = ("expected: read-none receipt: saved <id> | [graph <name> | ]reader <who> | "
                   "rows <row id>, ... or rows all <n>")
        return r
    r.saved, r.graph, r.reader, rows = m.groups()
    if re.search(r"[<>]", r.reader):
        # SEL-274 (REVIEW-016 F-21): the search prints the form with its reader left as `<...>`. A line nobody filled
        # in is not a record that anyone read the rows.
        r.error = (f"reader {r.reader!r} is the printed template's placeholder: name who read the rows (AD-036-R63)")
        return r
    am = _ROWS_ALL_RE.match(rows.strip())
    if am:
        r.read_all = int(am.group(1))
    else:
        r.read_rows = [x.strip() for x in rows.split(",") if x.strip()]
        if not r.read_rows or any(not _ROW_RE.match(x) for x in r.read_rows):
            r.error = "rows must be the comma-separated row ids read, or all <n>"
    return r


def _parse_correction(body: str, line: int, source: str, raw: str) -> Correction:
    """One `receipt correction:` line (AD-036-R41). The receipt it carries is parsed by `_parse_receipt`, so a
    corrected receipt outside R1's grammar is `malformed` exactly as any receipt is. Its section is set when the
    correction is applied: it stands in the named line's section."""
    c = Correction(source=source, line=line, raw=raw.strip())
    m = _CORRECTION_RE.match(body.strip())
    if not m:
        c.error = ("expected: <member path>:<line> sha256:<64 hex> | reason <text> | "
                   "<graph|internal|web> receipt: <receipt>")
        return c
    c.member, target, c.sha256, c.reason, kind, rbody = m.groups()
    c.target_line, c.reason = int(target), c.reason.strip()
    c.receipt = _parse_receipt("", kind, rbody, line, source, f"- {kind} receipt: {rbody}")
    return c


def parse_note(path: Path, display: str | None = None) -> Parsed:
    """The `## Prior art` section of one file: its two subsections and their receipts."""
    out = Parsed(path=display or str(path))
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    in_section, sub, fence = False, None, False
    for i, line in enumerate(lines, 1):
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        cm = _CORRECTION_START_RE.match(line)
        if cm:
            out.corrections.append(_parse_correction(cm.group(1), i, out.path, line))
            continue
        if line.startswith("## ") or line.startswith("# "):
            in_section = bool(_HEADING_RE.match(line))
            out.has_section = out.has_section or in_section
            sub = None
            continue
        if not in_section:
            continue
        m = _SUB_RE.match(line)
        if m:
            sub = m.group(1).capitalize()
            out.present.add(sub)
            out.subsections.setdefault(sub, [])
            continue
        if line.startswith("### "):
            sub = None
            continue
        if sub is None:
            continue
        rm = _RECEIPT_START_RE.match(line)
        sm = _SAVED_START_RE.match(line) or _READ_NONE_START_RE.match(line)
        if rm:
            out.subsections[sub].append(_parse_receipt(sub, rm.group(1), rm.group(2), i,
                                                       out.path, line))
        elif sm:
            out.subsections[sub].append(_parse_reference(sub, sm.re is _SAVED_START_RE, sm.group(1), i,
                                                         out.path, line))
        elif _LOOSE_RECEIPT_RE.match(line):
            r = Receipt(section=sub, kind="unknown", line=i, source=out.path, raw=line.strip(),
                        error="a receipt is `graph receipt:` (`library receipt:` before AD-036-R59), "
                              "`internal receipt:` or `web receipt:`")
            out.subsections[sub].append(r)
        elif _NO_PRIOR_ART_RE.search(line):
            out.no_prior_art_sentences.setdefault(sub, []).append(i)
    return out


#: The name markers of a note's family members (SEL-095, AD-036-R40): an addendum (`_ADDENDUM_`, DN-006 decision 3)
#: completes a committed note's section and an erratum (`_erratum_`, `_ERRATUM_`) corrects it; neither edits it
#: (AD-036-R7). The gate's `exempt_globs` exempt the same two names for the same reason: they are verified WITH their
#: note. A naming convention, not a tunable.
FAMILY_MARKERS = ("_ADDENDUM_",) + ERRATUM_MARKERS


def _member_split(name: str) -> int:
    """Where the first family marker starts in `name`, or -1 for a base note's name."""
    found = [i for i in (name.find(m) for m in FAMILY_MARKERS) if i >= 0]
    return min(found) if found else -1


def is_family_member(name: str) -> bool:
    """Is this file name an addendum's or an erratum's (SEL-095)?"""
    return _member_split(name) >= 0


def addenda_of(note: Path) -> list[Path]:
    """A note's addenda and errata: `<AD-NNN or DN-NNN>_ADDENDUM_*.md` (or `_erratum_`, `_ERRATUM_`) beside it, or
    `<stem>_ADDENDUM_*.md` (and the erratum forms) for a note without an identifier. A note is immutable once
    committed, so its prior-art section is completed, never edited, by an addendum, and corrected by an erratum
    (AD-036-R7; errata joined the family in SEL-095, AD-036-R40)."""
    m = _NOTE_ID_RE.match(note.name)
    if m is None:
        return sorted({p for mark in FAMILY_MARKERS for p in note.parent.glob(f"{note.stem}{mark}*.md")
                       if p != note})
    # Same identifier, with or without a date prefix: an addendum is dated the day it is written,
    # which is rarely the base note's date.
    return sorted({p for mark in FAMILY_MARKERS for p in note.parent.glob(f"*{mark}*.md")
                   if p != note and (a := _NOTE_ID_RE.match(p.name)) and a.group(1) == m.group(1)})


def base_of(note: Path) -> Path | None:
    """The base note of an addendum or erratum, or None: for a base note, and for a member whose base does not resolve
    to exactly one file (SEL-095, AD-036-R40).

    Resolution, first that answers: the file named by the member's name up to its first marker
    (`<stem>_ADDENDUM_01_x.md` -> `<stem>.md`); then, for a member with an AD-/DN- identifier, the one non-member note
    beside it with the same identifier (`2026-10-24_DN-008_ADDENDUM_00_x.md` -> `2026-09-30_DN-008_y.md`, the dated
    form squiddy and hazbrief-mcp use). Two candidates are not guessed between: the member is judged as itself."""
    note = Path(note)
    cut = _member_split(note.name)
    if cut < 0:
        return None
    exact = note.parent / f"{note.name[:cut]}.md"
    if exact.is_file() and exact != note:
        return exact
    m = _NOTE_ID_RE.match(note.name)
    if m is None:
        return None
    cands = [p for p in note.parent.glob(f"*{m.group(1)}_*.md")
             if p != note and not is_family_member(p.name)
             and (a := _NOTE_ID_RE.match(p.name)) and a.group(1) == m.group(1)]
    return cands[0] if len(cands) == 1 else None


def family_root(note: Path) -> Path:
    """The note whose verify reads the whole family `note` belongs to: its base when it resolves, else `note`."""
    return base_of(note) or Path(note)


# ----------------------------------------------------------------------------- verification

@dataclass
class Verdict:
    note: str
    sha256: str
    addenda: list
    verdict: str                 # pass | fail
    problems: list
    receipts: list
    #: Every receipt correction applied (AD-036-R41): the member line replaced, the erratum line that replaced it,
    #: and the original line's text, so a verdict never hides what it did not judge.
    substitutions: list = field(default_factory=list)

    def as_payload(self) -> dict:
        return {"note": self.note, "sha256": self.sha256, "addenda": self.addenda,
                "verdict": self.verdict, "problems": self.problems,
                "receipts": [r.as_dict() for r in self.receipts],
                "self_citations": [f"{r.source}:{r.line}" for r in self.receipts if r.status == SELF_CITATION],
                "substitutions": self.substitutions,
                "tool": TOOL_VERSION, "authority": "AD-036-R2, R4, R14, R41, R42"}


def _rel(s: Settings, p: Path) -> str:
    try:
        return p.resolve().relative_to(s.project_dir).as_posix()
    except ValueError:
        return str(p)


def verify_note(note: Path, s: Settings, internal: Internal | None = None,
                library: "Libraries | Library | None" = None, include_addenda: bool = True) -> Verdict:
    """Re-run every receipt in a note (and its addenda and errata) and judge the section (AD-036-R1, R2).

    An addendum or erratum is verified as its family (SEL-095, AD-036-R40): the verify reads its base note with every
    member, and the verdict is the base's, recorded under the base's path. Before, an addendum was read with its
    siblings but without its base, so the base's section never counted for it (R7). A member whose base does not
    resolve (`base_of`) is verified as itself, with its siblings, as before."""
    note = Path(note).resolve()
    if not note.is_file():
        raise PriorArtError(f"no such note: {note}")
    if include_addenda:
        note = family_root(note).resolve()
    internal = internal or Internal(s)
    owned = library is None
    library = library or Libraries(s)
    files = [note] + (addenda_of(note) if include_addenda else [])
    parsed = [parse_note(f, _rel(s, f)) for f in files]
    substitutions, problems = apply_corrections(parsed, files)
    # AD-036-R62, R63 (SEL-231): a reference to a saved search stands for its receipts, read from this project's
    # store and judged below exactly as copied lines are; after corrections, so an erratum's carried receipt is too.
    for p in parsed:
        for sub, rs in p.subsections.items():
            p.subsections[sub] = resolve_saved(rs, s)
    if not any(p.has_section for p in parsed):
        problems.append("missing: no `## Prior art` section (AD-036-R1)")
    by_sub = {"External": [], "Internal": []}
    present = set()
    nopa = {"External": [], "Internal": []}
    for p in parsed:
        present |= p.present
        for sub, rs in p.subsections.items():
            by_sub[sub].extend(rs)
        for sub, ls in p.no_prior_art_sentences.items():
            nopa[sub].extend(f"{p.path}:{x}" for x in ls)
    for sub in ("External", "Internal"):
        if any(p.has_section for p in parsed) and sub not in present:
            problems.append(f"missing: no `### {sub}` subsection (AD-036-R1)")
        elif sub in present and not by_sub[sub]:
            if nopa[sub]:
                problems.append(f"empty: `### {sub}` asserts no prior art ({', '.join(nopa[sub])}) "
                                f"with no receipt of the query that found nothing (AD-036-R1)")
            else:
                problems.append(f"empty: `### {sub}` carries no receipt (AD-036-R1)")
        elif nopa[sub] and not any(r.empty for r in by_sub[sub]):
            problems.append(f"`### {sub}` asserts no prior art ({', '.join(nopa[sub])}) but no "
                            f"receipt in it found nothing (AD-036-R1)")
    ext = by_sub["External"]
    if ext and all(r.kind == "web" for r in ext):
        problems.append("External carries only web receipts; at least one graph receipt is "
                        "required, even one that found nothing (AD-036-R1)")
    if any(r.kind == "web" for r in by_sub["Internal"]):
        problems.append("a web receipt is allowed in External only (AD-036-R1)")
    receipts = by_sub["External"] + by_sub["Internal"]
    for r in receipts:
        if r.error:
            r.status, r.detail = MALFORMED, r.error
    try:
        _verify_library([r for r in receipts if r.kind == GRAPH_KIND and not r.status], s, library)
    finally:
        if owned:
            library.close()       # a rebuilt release's temporary index goes with the Library that built it
    _verify_internal([r for r in receipts if r.kind == "internal" and not r.status], s, internal,
                     exclude=note_keys(s, files))
    for r in receipts:
        if r.kind == "web" and not r.status:
            r.status, r.detail = PASS, "well-formed; a web page is not re-fetched"
    for sub in ("External", "Internal"):
        rs = by_sub[sub]
        if rs and all(r.status == SELF_CITATION for r in rs):
            problems.append(f"`### {sub}` carries only self-citations, which are not prior art (AD-036-R14)")
    bad = [r for r in receipts if r.status not in NOT_FAILING]
    for r in bad:
        problems.append(f"{r.source}:{r.line} {r.kind} receipt {r.status}: {r.detail}")
    return Verdict(note=_rel(s, note), sha256=_sha(note.read_bytes()),
                   addenda=[{"path": _rel(s, f), "sha256": _sha(f.read_bytes())} for f in files[1:]],
                   verdict="pass" if not problems else "fail", problems=problems,
                   receipts=receipts, substitutions=substitutions)


def apply_corrections(parsed: list, files: list) -> tuple[list, list]:
    """Apply a family's receipt corrections in place (AD-036-R41); return (substitutions, problems).

    A correction is honoured only in an erratum, only for a receipt line of another member of the family being
    verified, and only while that member's bytes still have the sha256 the correction names. The corrected receipt
    then replaces the named one in its section, so it is judged by the same arm, in the same place, as any receipt;
    nothing committed is edited (R7). A refused correction substitutes nothing and fails the family with its own
    reason, and the line it named is judged as written. Two corrections of one line are both refused: the verifier
    does not choose between them."""
    shas = {p.path: _sha(f.read_bytes()) for p, f in zip(parsed, files)}
    by_path = {p.path: p for p in parsed}
    problems, valid = [], []
    for p in parsed:
        erratum = any(m in Path(p.path).name for m in ERRATUM_MARKERS)
        for c in p.corrections:
            where = f"{c.source}:{c.line} receipt correction"
            if c.error:
                problems.append(f"{where} malformed: {c.error} (AD-036-R41)")
            elif not erratum:
                problems.append(f"{where}: only an erratum may carry a receipt correction, and {p.path} is not one "
                                f"(AD-036-R41)")
            elif c.member == p.path:
                problems.append(f"{where}: names a line of the erratum that carries it (AD-036-R41)")
            elif c.member not in by_path:
                problems.append(f"{where}: names {c.member}, which is not a member of this note's family "
                                f"({', '.join(by_path)}) (AD-036-R41)")
            elif shas[c.member] != c.sha256:
                problems.append(f"{where}: sha256 {c.sha256[:12]}... is not the member's: {c.member} is now "
                                f"sha256 {shas[c.member][:12]}..., not the bytes the correction names (AD-036-R41)")
            else:
                target = by_path[c.member]
                orig = next((r for rs in target.subsections.values() for r in rs if r.line == c.target_line), None)
                if orig is None:
                    problems.append(f"{where}: {c.member}:{c.target_line} is not a receipt of that member's "
                                    f"`## Prior art` section (AD-036-R41)")
                else:
                    valid.append((c, target, orig))
    named: dict = {}
    for c, _t, _o in valid:
        named[(c.member, c.target_line)] = named.get((c.member, c.target_line), 0) + 1
    substitutions = []
    for c, target, orig in valid:
        if named[(c.member, c.target_line)] > 1:
            problems.append(f"{c.source}:{c.line} receipt correction: {c.member}:{c.target_line} is corrected more "
                            f"than once; no correction of it is applied (AD-036-R41)")
            continue
        r = c.receipt
        r.section, r.corrects = orig.section, f"{c.member}:{c.target_line}"
        rs = target.subsections[orig.section]
        rs[next(i for i, x in enumerate(rs) if x is orig)] = r
        substitutions.append({"member": c.member, "line": c.target_line, "sha256": c.sha256,
                              "erratum": c.source, "erratum_line": c.line, "reason": c.reason,
                              "original": orig.raw, "corrected": r.raw})
    return substitutions, problems


def _verify_library(receipts: list, s: Settings, library) -> None:
    """Each library receipt re-run in the GRAPH it names (AD-036-R21), against the release it names.

    `library` is a `Libraries` (every listed graph; a receipt that names none goes to the first) or a single
    `Library`-like object, which then answers every receipt, as before R21. A receipt naming a graph the list does
    not hold is `release_unavailable`, naming the graph."""
    if not hasattr(library, "for_graph"):
        _verify_library_one(receipts, s, library)
        return
    groups: dict = {}
    for r in receipts:
        groups.setdefault(r.graph or library.default, []).append(r)
    for name, rs in groups.items():
        try:
            lib = library.for_graph(name)
        except PriorArtError as exc:
            for r in rs:
                r.status, r.detail = RELEASE_UNAVAILABLE, str(exc)
            continue
        _verify_library_one(rs, s, lib)


def _verify_library_one(receipts: list, s: Settings, library: Library) -> None:
    """Each library receipt re-run against the release it NAMES (AD-036-R2, R3; ADDENDUM 06), in one graph.

    A receipt naming the served release is judged on the served search, as before. Any other receipt is re-run with
    `library.search_release`, which rebuilds the named release when its export is on disk with the named digest and
    raises `release_unavailable` (naming the path) when it is not. That work runs grouped by release, so each older
    release is rebuilt once per verification. Every run is logged with the release it ran against.

    A receipt with a row the search leaves out is judged on the same release under each earlier default segment rule
    of squiddy's before it fails (AD-036 ADDENDUM 33): one of those searches must have returned EVERY row it cites."""
    earlier: dict = {}

    def judge(r: Receipt, res: dict) -> None:
        got = set(res["rows"])
        missing = [x for x in r.rows if x not in got]
        if not missing:
            r.status, r.detail = PASS, f"{len(r.rows)} row(s) returned"
            return
        shown = ", ".join(missing[:5])
        key = (res["sha256"], r.query)
        if key not in earlier:
            earlier[key] = _earlier(res)
        tried, note = earlier[key]
        for e in tried:
            if set(r.rows) <= set(e["rows"]):
                r.status = EARLIER_RULE
                r.detail = (f"{len(r.rows)} row(s) returned under {e['segment_rule']}; the same release searched under "
                            f"today's rule leaves out: {shown}")
                return
        r.status = ID_NOT_RETURNED
        r.detail = (f"not returned in the top {s.library_k}: {shown}"
                    + "".join(f"; nor all returned under {e['segment_rule']}" for e in tried)
                    + (f"; {note}" if note else ""))

    def _earlier(res: dict) -> tuple[list, str | None]:
        if not hasattr(library, "earlier_searches"):
            return [], None
        tried = []
        try:
            for e in library.earlier_searches(res["query"], res):
                logged(e)
                tried.append(e)
        except PriorArtError as exc:
            return tried, f"an earlier segment rule could not be tried: {exc}"
        return tried, library.unrecorded_default(res)

    def logged(res: dict) -> None:
        log_query(s, {"arm": GRAPHS_ARM, "purpose": "verify", "query": res["query"],
                      **({"graph": res["graph"]} if res.get("graph") else {}), "release": res["release"],
                      "sha256": res["sha256"], "rows": len(res["rows"]), "index": res.get("index", "served"),
                      **{k: res[k] for k in ("export_path", "commit", "segment_rule") if res.get(k)}})

    groups: dict = {}
    for r in receipts:
        groups.setdefault(r.query, []).append(r)
    elsewhere: dict = {}
    for query, rs in groups.items():
        try:
            res = library.search(query)
        except PriorArtError as exc:
            served_error, res = str(exc), None
        else:
            served_error = None
            logged(res)
        for r in rs:
            if res is not None and r.sha256 == res["sha256"]:
                judge(r, res)
            else:
                elsewhere.setdefault((r.sha256, r.release, query), []).append((r, served_error))
    for (sha, release, query), items in sorted(elsewhere.items()):
        try:
            res = library.search_release(query, release, sha)
        except PriorArtError as exc:
            for r, served_error in items:
                _resolve_superseded(r, str(exc), served_error, library)
            continue
        logged(res)
        for r, _e in items:
            judge(r, res)


def _resolve_superseded(r: Receipt, why: str, served_error: str | None, library: Library) -> None:
    """A library receipt whose release cannot be rebuilt (`why`), resolved before it fails (AD-036-R19, SEL-028).

    It is `pass (superseded)` when a release the library still carries holds every row it lists (`resolve_superseded`:
    the served release, then the register's newest), matched on the full row id: squiddy's index rule (`sq028r-index/3`)
    builds a row id as `<doc id>#<pointer into the document's text>` (or `#meta`), with nothing in it that names a
    release, so an equal id in another release names the same passage. Otherwise it stays `release_unavailable`, and the
    detail adds the rows the current release lacks. A receipt listing no rows (`rows none`) records a search that found
    nothing in a release nobody can re-run, so it is never resolved this way."""
    tail = f" (and the served search failed: {served_error})" if served_error else ""
    if r.rows:
        got = library.resolve_superseded(r.rows, exclude_sha256=r.sha256)
        if "against" in got:
            r.status, r.verified_against = SUPERSEDED, got["against"]
            r.detail = (f"{len(r.rows)} row(s) all in release {got['against']['release']} "
                        f"(sha256:{str(got['against']['sha256'])[:12]}...), which supersedes the named release; "
                        f"the named release: {why}")
            return
        r.status = RELEASE_UNAVAILABLE
        if got.get("served") is not None and got["missing"]:
            shown = ", ".join(got["missing"][:5]) + (f" and {len(got['missing']) - 5} more"
                                                      if len(got["missing"]) > 5 else "")
            why += f"; rows missing from the current release {got['served']}: {shown}"
        if got["unchecked"]:
            why += "; not checked: " + "; ".join(got["unchecked"][:3])
        r.detail = why + tail
        return
    r.status, r.detail = RELEASE_UNAVAILABLE, why + tail


def _verify_internal(receipts: list, s: Settings, internal: Internal, exclude: frozenset = frozenset()) -> None:
    """Each receipt re-run at its commit. The note being verified and its addenda (`exclude`) are left out of the
    search: a note is not prior art for itself (QC-001 premise 3). A cited location inside them is therefore a
    self-citation, not a miss (AD-036-R14): a receipt citing only such locations is `self_citation` and is not
    re-run; in a receipt that also cites other locations those are checked as usual and the self-citations named."""
    by_tier = {TIER_DESIGN: {r.name: r for r in s.roots}, TIER_RECORD: {r.name: r for r in s.record_roots}}
    for r in receipts:
        # AD-036-R48: a receipt is re-run in the tier it names, at its commit; no tier is the design tier.
        tier = r.tier or TIER_DESIGN
        if tier == TIER_RECORD and not s.record_roots:
            r.status, r.detail = MALFORMED, (f"names the record tier, and prior_art.internal.{RECORD_INCLUDE_KEY} "
                                             f"is not set here (AD-036-R48)")
            continue
        roots = by_tier[tier]
        root = roots.get(r.repo)
        if root is None:
            r.status, r.detail = MALFORMED, (f"repo {r.repo!r} is not in prior_art.internal_roots "
                                             f"({', '.join(roots)})")
            continue
        own = [f"{path}:{line}" for path, line, _sha in r.hits if (root.name, path) in exclude]
        if r.hits and len(own) == len(r.hits):
            r.status, r.detail = SELF_CITATION, ("cites the note under verification, which is not prior art for "
                                                 "itself: " + ", ".join(own[:5]) + " (AD-036-R14)")
            continue
        try:
            corpus = internal.corpus(root, r.commit)
        except PriorArtError as exc:
            r.status, r.detail = RELEASE_UNAVAILABLE, str(exc)
            continue
        hits = [h for h in search_corpora(r.query, [corpus], s) if (h.root, h.path) not in exclude]
        log_query(s, {"arm": "internal", "purpose": "verify", "query": r.query,
                      "corpora": {root.name: corpus.identity}, "hits": len(hits),
                      **({"tier": TIER_RECORD} if tier == TIER_RECORD else {})})
        found = {(h.path, h.start): h for h in hits}
        missing, moved = [], []
        for path, line, sha12 in r.hits:
            h = found.get((path, line))
            if (root.name, path) in exclude:
                continue                    # a self-citation beside other hits: named below, never a miss
            if h is None:
                missing.append(f"{path}:{line}")
            elif sha12 and h.sha12 != sha12:
                moved.append(f"{path} (sha256 now {h.sha12})")
            elif not sha12 and not h.tracked:
                missing.append(f"{path}:{line} (untracked at {r.commit[:12]}; cite it with "
                               f"#sha256={h.sha12})")
        if moved:
            r.status, r.detail = RELEASE_UNAVAILABLE, ("untracked file changed since the receipt: "
                                                       + ", ".join(moved))
        elif missing:
            r.status, r.detail = ID_NOT_RETURNED, "not in the result: " + ", ".join(missing[:5])
        else:
            r.status, r.detail = PASS, f"{len(r.hits) - len(own)} hit(s) returned of {len(hits)}"
        if own:
            r.detail += "; self-citation(s) not checked: " + ", ".join(own[:5]) + " (AD-036-R14)"


# ------------------------------------------------------------------------- the ledger verdict

def governed_ledger(project_dir: Path, config: dict) -> Path | None:
    """This project's governed ledger, or None when the project keeps no governed graph."""
    from seldon.core.governed import ledger_path
    p = ledger_path(Path(project_dir), config)
    return p if p.parent.is_dir() else None


def verdict_ledger(project_dir: Path, config: dict) -> Path:
    """Where this project's AD-036-R4 verdicts live: the governed ledger when the project keeps a
    governed graph, otherwise `gate.verdict_ledger_without_governed` (AD-036 ADDENDUM 03).

    Before the fallback a project with no governed graph could not record a verdict, so once the
    gate reached it (SQ-010 Part 0) every new design note would have been refused for good.
    """
    gov = governed_ledger(project_dir, config)
    if gov is not None:
        return gov
    return settings(project_dir, config).verdict_ledger_without_governed


def record_verdict(v: Verdict, project_dir: Path, config: dict) -> dict:
    """Append the verdict to the verdict ledger through squiddy's single write path (R4)."""
    path = verdict_ledger(project_dir, config)
    try:
        from squiddy import ledger as L
    except ImportError as exc:
        raise PriorArtError(f"recording a verdict needs squiddy installed: {exc}") from exc
    path.parent.mkdir(parents=True, exist_ok=True)
    event = L.make_event(run_id=L.new_run_id("prior_art_verify"), stage="prior_art_verify",
                         etype=VERDICT_EVENT, schema_version="1", kind="provenance", doc_id=None,
                         payload=v.as_payload(),
                         provenance={"source": f"seldon prior-art verify {v.note}",
                                     "tool": TOOL_VERSION, "authority": "AD-036-R4"})
    L.append(path, [event], canonical=path)
    return event


def verdicts(project_dir: Path, config: dict) -> dict:
    """{note path: newest verdict payload per note sha256} read from the verdict ledger.

    Returns {note: {sha256: payload}} with the newest event winning for each (note, sha256).
    """
    path = verdict_ledger(project_dir, config)
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8") as fh:
        return verdicts_from_lines(fh, str(path))


def verdicts_from_lines(lines: Iterable[str], where: str) -> dict:
    """`verdicts` over ledger lines from any source: the file on disk, or a blob read from git's
    index or a commit (the commit hook judges the STAGED ledger, HOOK-001).

    Args:
        lines: The ledger's lines, in order.
        where: How to name the source in an error.

    Raises:
        PriorArtError: On a verdict line that is not JSON. A corrupt ledger is never half-read.
    """
    out: dict = {}
    for n, line in enumerate(lines, 1):
        if VERDICT_EVENT not in line:
            continue
        try:
            e = json.loads(line)
        except json.JSONDecodeError as exc:
            raise PriorArtError(f"corrupt governed ledger line {where}:{n}: {exc}") from exc
        if e.get("type") != VERDICT_EVENT:
            continue
        p = e.get("payload") or {}
        out.setdefault(p.get("note"), {})[p.get("sha256")] = p
    return out


# -------------------------------------------------------------------------------- the gate

def baseline(s: Settings) -> set:
    """The notes grandfathered by AD-036-R4: every design note on main at PA-001's merge."""
    if not s.baseline.is_file():
        raise PriorArtError(f"the AD-036 baseline list {s.baseline} does not exist")
    return baseline_from_text(s.baseline.read_text(encoding="utf-8"))


def baseline_from_text(text: str) -> set:
    """The baseline list's entries: one path per line, `#` comments and blank lines ignored."""
    return {ln.strip() for ln in text.splitlines() if ln.strip() and not ln.startswith("#")}


def is_gated(s: Settings, rel: str) -> bool:
    """Is this repository-relative path a gated design note (markdown under the design
    directory, at any depth, and not matching an exempt glob)? The rule `design_notes` walks."""
    if not rel.endswith(".md") or not rel.startswith(s.design_dir.rstrip("/") + "/"):
        return False
    name = rel.rsplit("/", 1)[-1]
    return not any(_glob_re(g).match(name) for g in s.exempt_globs)


def design_notes(s: Settings) -> list[str]:
    """Every gated design note: markdown under the design directory, less the exempt globs."""
    base = s.project_dir / s.design_dir
    if not base.is_dir():
        return []
    exempt = [_glob_re(g) for g in s.exempt_globs]
    out = []
    for p in sorted(base.rglob("*.md")):
        if any(e.match(p.name) for e in exempt):
            continue
        out.append(p.relative_to(s.project_dir).as_posix())
    return out


def gate_status(project_dir: Path, config: dict, notes: Iterable[str] | None = None) -> list[dict]:
    """For each gated note outside the baseline: does a passing verdict exist for its bytes?

    Returns one row per note checked: {note, sha256, ok, recorded, why}; an addendum or erratum named in `notes` is
    judged by its family's verdict and its row also carries {family, family_sha256, members} (`judge_path`, SEL-095).
    A baseline note is not listed.
    """
    s = settings(project_dir, config)
    base = baseline(s)
    have = verdicts(project_dir, config)
    rows = []
    for rel in (notes if notes is not None else design_notes(s)):
        if rel in base:
            continue
        p = s.project_dir / rel
        if not p.is_file():
            rows.append({"note": rel, "sha256": None, "ok": False, "why": "file does not exist"})
            continue
        rows.append(judge_path(s, rel, have))
    return rows


def judge_path(s: Settings, rel: str, have: dict) -> dict:
    """One working-tree note's gate row: `judge` for a base note, `judge_family` for an addendum or erratum whose
    base resolves (SEL-095, AD-036-R40). Shared by `gate_status` and the dispatcher's verdict work, so c14 and the
    work it files read one rule."""
    p = s.project_dir / rel
    root = base_of(p)
    if root is None:
        return judge(rel, _sha(p.read_bytes()), have)
    files = [root] + addenda_of(root)
    return judge_family(rel, _sha(p.read_bytes()), _rel(s, root), _sha(root.read_bytes()),
                        [{"path": _rel(s, f), "sha256": _sha(f.read_bytes())} for f in files[1:]], have)


def judge_family(rel: str, sha: str, base_rel: str, base_sha: str, members: list, have: dict) -> dict:
    """The gate row of an addendum or erratum: its family's verdict (SEL-095, AD-036-R40).

    AD-036-R7: a committed note's section is completed by its addenda, so an addendum's prior art is its family's. The
    verdict read is the base note's (a family is verified, and recorded, under its base), and it counts only when it
    read the family's current bytes: the base's sha256 and every member's path and sha256, no more and no fewer. A
    base verdict recorded before a member joined or changed did not read that member, so it clears nothing; the row
    says the family has no verdict, and registration produces one (R37).

    Args:
        rel: The member named (the row's `note`, what the Governing line named).
        sha: That member's own sha256.
        base_rel, base_sha: The family's base note and its bytes.
        members: `[{path, sha256}]`, every addendum and erratum of the base on disk now.
        have: `verdicts(...)`.
    """
    row = {"note": rel, "sha256": sha, "family": base_rel, "family_sha256": base_sha, "members": members}
    v = (have.get(base_rel) or {}).get(base_sha)
    want = sorted((m["path"], m["sha256"]) for m in members)
    if v is None or sorted((a.get("path"), a.get("sha256")) for a in v.get("addenda") or []) != want:
        why = (f"no prior-art verdict for its family's current bytes (base {base_rel} sha256 {base_sha[:12]}, "
               f"{len(members)} addenda and errata); run `seldon prior-art verify {base_rel}` (AD-036-R4, R40)")
        return {**row, "ok": False, "recorded": False, "why": why}
    if v.get("verdict") != "pass":
        return {**row, "ok": False, "recorded": True,
                "why": f"prior-art verdict is fail for its family (base {base_rel}): "
                       + "; ".join(v.get("problems", [])[:3]) + " (AD-036-R4, R40)"}
    return {**row, "ok": True, "recorded": True, "why": "pass"}


def judge(rel: str, sha: str, have: dict) -> dict:
    """One note's gate row: does `have` (from `verdicts`) hold a passing verdict for these bytes?

    Shared by `gate_status` (the working tree), the commit hook (the staged blob) and the bypass
    audit (the blob a past commit carried), so the three cannot disagree about what passes.
    """
    v = (have.get(rel) or {}).get(sha)
    if v is None:
        why = (f"no prior-art verdict for its current bytes (sha256 {sha[:12]}); run "
               f"`seldon prior-art verify {rel}` (AD-036-R4)")
        return {"note": rel, "sha256": sha, "ok": False, "recorded": False, "why": why}
    if v.get("verdict") != "pass":
        return {"note": rel, "sha256": sha, "ok": False, "recorded": True,
                "why": "prior-art verdict is fail: " + "; ".join(v.get("problems", [])[:3])
                       + " (AD-036-R4)"}
    return {"note": rel, "sha256": sha, "ok": True, "recorded": True, "why": "pass"}


_GOVERNING_BLOCK_RE = re.compile(r"^\*\*Governing:\*\*(.*?)(?=^\*\*[A-Z][^*]*:\*\*|^#|\Z)",
                                 re.MULTILINE | re.DOTALL)
_PATH_RE = re.compile(r"(?:^|[\s`(/])((?:[\w.\-]+/)*docs/design/[\w.\-/]+\.md)")
#: An AD-/DN- id with an optional `<repository>:` qualifier (`seldon:AD-036`, the verdict task's Governing line, SEL-100).
_QUALIFIED_ID_RE = re.compile(r"(?:\b([A-Za-z0-9][\w.\-]*):)?\b((?:AD|DN)-\d{3})\b")


def governing_notes(task_text: str, project_dir: Path, s: Settings) -> list[str]:
    """The design notes in THIS project a task is governed by, read from its `**Governing:**` block only
    (AD-036-R15): every `docs/design/*.md` path in the block that resolves here, and every AD-/DN- identifier
    in it, resolved to `docs/design/<id>_*.md` (addenda and errata excluded). An identifier qualified
    `<repository>:AD-NNN` resolves only in the repository of that name (SEL-100). A `docs/design/` path anywhere
    else in the task (a premise, the note a task repairs) is text: STD-001 and DISP-003 were held
    `governing_unverified` for naming the note they repair."""
    project_dir = Path(project_dir).resolve()
    found = set()
    blocks = _GOVERNING_BLOCK_RE.findall(task_text)
    for block in blocks:
        for m in _PATH_RE.finditer(block):
            raw = m.group(1)
            idx = raw.find(s.design_dir + "/")
            rel = raw[idx:] if idx >= 0 else raw
            if (project_dir / rel).is_file():
                found.add(rel)
    exempt = [_glob_re(g) for g in s.exempt_globs]
    own_name = None
    for block in blocks:
        for m in _QUALIFIED_ID_RE.finditer(block):
            repo, ident = m.group(1), m.group(2)
            if repo is not None:
                # SEL-100 (REVIEW-008 F-03): `<repository>:AD-NNN` names that repository's note; it resolves here only
                # when this IS that repository (its primary checkout's name, as `returns.producer_name` gives it).
                if own_name is None:
                    from seldon.core.returns import producer_name
                    own_name = producer_name(project_dir)
                if repo != own_name:
                    continue
            for p in sorted((project_dir / s.design_dir).glob(f"*{ident}_*.md")):
                own = _NOTE_ID_RE.match(p.name)
                if own and own.group(1) == ident and not any(e.match(p.name) for e in exempt):
                    found.add(p.relative_to(project_dir).as_posix())
    return sorted(found)


def registration_holds(task_path: Path, project_dir: Path, config: dict) -> list[dict]:
    """AD-036-R4 as amended by ADDENDUM 05 (DESK-001): the governing notes of this project with no
    passing verdict for their current bytes, as `gate_status` rows. Registration records and
    reports them, and commits a new one as a draft (R43); since SEL-130 (AD-036-R44) nothing holds the task on them,
    and they are listed (`unverified_notes`). Empty when the project declares no `prior_art:` block (the gate is per
    project)."""
    if not isinstance(config.get("prior_art"), dict):
        return []
    s = settings(project_dir, config)
    text = Path(task_path).read_text(encoding="utf-8", errors="replace")
    notes = governing_notes(text, project_dir, s)
    return [r for r in gate_status(project_dir, config, notes) if not r["ok"]]


def unverified_notes(project_dir: Path, config: dict) -> list[dict]:
    """SEL-130 (AD-036-R45): the notes of this project without a passing verdict for their current bytes, one entry per
    family, for `seldon go` and the pages to list. Nothing is held on them (R44); each is corrected when it is next
    amended, or by ordinary backlog work.

    A family is a base note with its addenda and errata (R40): a base outside the baseline is judged by its own bytes
    (`judge`), and every addendum or erratum by its family's verdict (`judge_family`), so a baseline base whose member
    fails is listed through that member. Returns `[{family, members, sha256, recorded, why}]`, `recorded` False when no
    verdict was ever recorded for the current bytes (registration records one for a note a task cites, R37). Empty
    when the project declares no `prior_art:` block."""
    if not isinstance(config.get("prior_art"), dict):
        return []
    s = settings(project_dir, config)
    base = baseline(s)
    have = verdicts(project_dir, config)
    design = s.project_dir / s.design_dir
    if not design.is_dir():
        return []
    exempt = [_glob_re(g) for g in s.exempt_globs]
    out: dict[str, dict] = {}
    for p in sorted(design.rglob("*.md")):
        rel = p.relative_to(s.project_dir).as_posix()
        member = any(e.match(p.name) for e in exempt)
        if not member and rel in base:
            continue
        row = judge_path(s, rel, have) if member else judge(rel, _sha(p.read_bytes()), have)
        if row["ok"]:
            continue
        family = row.get("family") or rel
        entry = out.setdefault(family, {"family": family, "members": [], "sha256": row.get("family_sha256")
                                        or row["sha256"], "recorded": row["recorded"], "why": row["why"]})
        if member and rel not in entry["members"]:
            entry["members"].append(rel)
    return [out[k] for k in sorted(out)]


def registration_refusal(task_path: Path, project_dir: Path, config: dict) -> str | None:
    """AD-036-R4, registration: the refusal text when a governing note has no passing verdict.

    None when every governing note in this project is baseline or has a passing verdict for its
    current bytes, or when the project declares no `prior_art:` block (the gate is per project).
    """
    if not isinstance(config.get("prior_art"), dict):
        return None
    s = settings(project_dir, config)
    text = Path(task_path).read_text(encoding="utf-8", errors="replace")
    notes = governing_notes(text, project_dir, s)
    bad = [r for r in gate_status(project_dir, config, notes) if not r["ok"]]
    if not bad:
        return None
    return ("AD-036-R4: refusing to register: the governing design note has no passing "
            "prior-art verdict: " + "; ".join(f"{r['note']}: {r['why']}" for r in bad))
