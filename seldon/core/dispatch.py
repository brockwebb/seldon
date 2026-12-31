"""The standing dispatcher's pure logic: candidacy, eligibility, the lease, the config.

`docs/design/2026-09-15_standing_dispatcher.md` in this repo describes the command group;
`ai-readiness-kg/docs/design/2026-09-15_DN-006_standing_dispatcher.md` is the design note this
implements, and its §3 decisions are the spec.

**The condition this closes.** A registered ResearchTask whose gate is clean waited in
`proposed` until a person relayed a dispatch line into Claude Code. Nothing about *which* task
to run was missing — only the act of starting it. That is a latency defect, and it is the only
one this module addresses (DN-006 §4 is explicit that post-completion decision latency is not
touched).

**Everything here is pure or filesystem-local.** No Neo4j, no subprocess, no launch. The command
module composes these against the graph; keeping the evaluation separable is what lets each
criterion be tested against a fixture task file that fails exactly that one.

Prior art the shape is taken from, read before designing (DN-006 §2): Airflow's scheduler claim
as a database row transition rather than a message; the Kubernetes `Lease` object's separation
of holder identity from the thing acted on; Chubby (Burrows, OSDI 2006) for advisory locks whose
holder is identified and whose release is never inferred from age alone.
"""
from __future__ import annotations

import copy
import fcntl
import fnmatch
import json
import os
import re
import shutil
import shlex
import socket
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from seldon import models
from seldon.core import cadence as C
from seldon.core.timestamps import parse_ts as _parse_ts  # SEL-077 (REVIEW-004 F-07): the one parser, UTC
from seldon.core import review_findings as RF
from seldon.core import session_loads as SL
from seldon.core import step_times as STEPS
from seldon.core import workspace_port as WP
from seldon.core import worktree as WT
from seldon.core.moving import is_future

#: DN-006 decision 3, as corrected by this build's ADDENDUM_01 to that note. The marker survey
#: over 34 addenda in `ai-readiness-kg/cc_tasks/` found a `**Status:**` field in the first ten
#: lines to be an existing habit (5 files) with an upper-case verb vocabulary — `AMENDS` in
#: four, `SUPERSEDED` in one — but only ONE file has ever expressed base-task supersession, and
#: it spells it `**Status of base task: SUPERSEDED — DO NOT EXECUTE.**`
#: (`2026-09-01_harness_reconciliation_ADDENDUM-01.md`). One instance in 34 is not a convention,
#: so decision 3's `**Status:** SUPERSEDED` is what gets written from here on; the matcher also
#: accepts the one historical spelling, because the alternative is a dispatcher that reads the
#: single genuinely superseded task in the repository as executable.
#:
#: Case-sensitive on `SUPERSEDED` deliberately: `**Status:** AMENDS the base task. Does not
#: supersede it.` is four of the five Status lines, and lower-case `supersede` inside a sentence
#: saying the opposite is exactly what a case-insensitive match would read as a supersession.
SUPERSEDED_MARKER = "**Status:** SUPERSEDED"
SUPERSEDED_RE = re.compile(r"\*\*Status(?:\s+of\s+base\s+task)?\s*:?\*?\*?:?\s*[^*\n]*"
                           r"\bSUPERSEDED\b")
#: How far into an addendum the marker must appear. DN-006 decision 3.
MARKER_WINDOW_LINES = 10

#: The three headers a dispatchable task file must carry. The first two are DN-006 decision 2;
#: the third is ADDENDUM_01 to the implementing task, which binds DN-005 §5 rule 1 — every task
#: names the framework layer it advances, or says it is hygiene — to something other than a
#: reader's attention.
#:
#: The dispatcher does not judge whether the named layer is the RIGHT one. It asserts that a
#: layer was named, which is what the rule requires.
HEADER_SPEND = "Spend"
HEADER_NETWORK = "Network"
HEADER_LAYER = "Framework layer served"
REQUIRED_HEADERS = (HEADER_SPEND, HEADER_NETWORK, HEADER_LAYER)

#: SEL-010R2 Part B (AD-038-R11): the headers are a per-project list, `dispatch.candidacy_headers`, and these two are
#: the kit-wide minimum no project may drop: without `Spend` c4 has no number to hold against the band, and without
#: `Network` c5 has no declaration to refuse. `Framework layer served` is DN-005 §5 rule 1, ai-readiness-kg's
#: framework rule, which every project that adopted the dispatcher inherited by copying the constant. A project with
#: no `candidacy_headers` key keeps `REQUIRED_HEADERS`, so installing this build changes no project's candidates;
#: `seldon dispatch adopt` writes the minimum for a new project, which adds what its own rules require.
MINIMUM_HEADERS = (HEADER_SPEND, HEADER_NETWORK)

#: `**Spend:** zero model calls.` / `**Network:** none.` / `**Framework layer served (DN-005 §5
#: rule 1):** §2.2 Tier M.` — the same bolded-header shape `seldon cc register` already parses.
#: The header name may carry a parenthetical, which the third one does. One field; where it may
#: stand is the header block's business (:func:`header_block`, AD-038-R14).
_HEADER_RE_CACHE: dict[str, re.Pattern] = {}


def _header_re(name: str) -> re.Pattern:
    if name not in _HEADER_RE_CACHE:
        _HEADER_RE_CACHE[name] = re.compile(
            # The value starts at the closing `**`, not after its spaces: the reader matches on a line whose code
            # spans are blanked, and a value that opens with one (`**After:** \`<stem>\``) must not be skipped.
            r"\*\*" + re.escape(name) + r"(?:[ \t]*\([^)\n]*\))?[ \t]*:\*\*(?P<value>[^\n]*)"
            r"|\*\*" + re.escape(name) + r"(?:[ \t]*\([^)\n]*\))?[ \t]*:(?P<v2>[^*\n]*)\*\*"
            r"(?P<rest>[^\n]*)")
    return _HEADER_RE_CACHE[name]


#: AD-038-R14 (NUM-001R Part B): headers are read from the header block, never from prose. Before it the
#: first match ANYWHERE in the file won, so a header quoted in prose was read as the header: 2f5d4492 recorded
#: network_kind=cadence from a Supersedes sentence, and registration refused twice on 2026-09-22 for a prose
#: `**After:**`. The block is the file's preamble: the lines after the `# ` title up to the first `##` heading or
#: thematic break, fenced code excluded (RFC 5322 §2.1's header section, which ends where the body begins; the
#: Pandoc and MultiMarkdown metadata blocks are the Markdown form). Not "the contiguous header lines": over the 1,623
#: task files in ~/GitHub on 2026-10-27, authors separate header groups with blank lines and a sentence, so a
#: contiguity rule would have dropped 106 real Network headers; the preamble rule changed 10 reads, every one a prose
#: match or a legacy file.
#:
#: A header line STARTS with a bold label carrying a colon (`**Spend:** ...`, `- **Exclusive:** no`); a field later
#: on such a line is read too (`**Spend:** zero model calls. **Network:** none.`, a shape 79 files use), except
#: inside a backtick code span, which is how a header is quoted (`its \`**Network:**\` header opened with ...`).
_HEADER_LINE_RE = re.compile(r"^[ \t]*(?:[-*+][ \t]+)?\*\*[A-Za-z][^*\n]*:")
#: A colon-less label alone on its line, its value in the list under it (arnold KG-006's `**Spend**`); the reader
#: before AD-038-R14 accepted it, so the block reader does too.
_BARE_LABEL_RE = re.compile(r"^[ \t]*\*\*(?P<name>[A-Za-z][^*\n]*?)(?:[ \t]*\([^)\n]*\))?\*\*[ \t]*$")
_BLOCK_END_RE = re.compile(r"^(?:#{2,}[ \t]|[ \t]*(?:-[ \t]*){3,}$|[ \t]*(?:\*[ \t]*){3,}$|[ \t]*(?:_[ \t]*){3,}$)")
_FENCE_RE = re.compile(r"^[ \t]*(?:```|~~~)")
#: A list item or indented line under a header whose own line carries no value (`**Spend:**` then `- est. 6M ...`).
_CONTINUATION_RE = re.compile(r"^(?:[ \t]*(?:[-*+]|\d+[.)])[ \t]|[ \t]+\S)")
_CODE_SPAN_RE = re.compile(r"`+[^`\n]*`+")
#: The refusal code for a header the block carries twice.
HEADER_REPEATED = "header_repeated"


def header_block(text: str) -> list[tuple[int, str]]:
    """The header block as `(1-based line number, line)` pairs: after the title, before the first section."""
    lines = text.split("\n")
    start = next((i + 1 for i, line in enumerate(lines) if line.startswith("# ")), 0)
    out, fenced = [], False
    for i in range(start, len(lines)):
        line = lines[i]
        if _FENCE_RE.match(line):
            fenced = not fenced
            continue
        if fenced:
            continue
        if _BLOCK_END_RE.match(line):
            break
        out.append((i + 1, line))
    return out


def header_hits(text: str, name: str) -> list[tuple[int, str]]:
    """Every `**<name>:**` field in the header block, in order, as `(line number, raw value)`."""
    block = header_block(text)
    rx = _header_re(name)
    hits = []
    for k, (no, line) in enumerate(block):
        bare = _BARE_LABEL_RE.match(line)
        if bare and bare.group("name").strip() == name:
            values = [""]
        elif _HEADER_LINE_RE.match(line):
            # Masked to the same length, so a match's offsets index the original line.
            masked = _CODE_SPAN_RE.sub(lambda m: " " * len(m.group()), line)
            values = [line[m.start("value"):m.end("value")].strip() if m.group("value") is not None
                      else (line[m.start("v2"):m.end("v2")] + line[m.start("rest"):m.end("rest")]).strip()
                      for m in rx.finditer(masked)]
        else:
            continue
        for value in values:
            if not value:
                cont = []
                for _no, nxt in block[k + 1:]:
                    if not nxt.strip() or _HEADER_LINE_RE.match(nxt) or not _CONTINUATION_RE.match(nxt):
                        break
                    cont.append(nxt.strip())
                value = " ".join(cont)
            hits.append((no, value))
    return hits


#: AD-038-R24 (SEL-029 Part C, answering SEL-027): the candidacy headers a task ADDENDUM may not carry. AD-038-R11
#: reads them from the task file only (the registered hash is the base file's), so a `**Spend:**` raised in an addendum
#: was never read: HB-115's ceiling stayed at 1.2 x the base line and the andon halted the run at 942k. Refused where an
#: addendum enters the machine (`seldon_commit_governed` and `seldon_cc_register`), with the rule and the remedy.
ADDENDUM_FORBIDDEN_HEADERS = (HEADER_SPEND, HEADER_NETWORK, HEADER_LAYER, "Exclusive")
#: The refusal code an addendum carrying one of them gets.
ADDENDUM_CARRIES_HEADER = "addendum_carries_header"
#: A task addendum's name, the `_ADDENDUM_` pattern of DN-006 decision 3 (`<stem>_ADDENDUM_<NN>_<slug>.md`).
_ADDENDUM_NAME_RE = re.compile(r"_ADDENDUM[_-]?[^/]*\.md$")


def is_addendum_name(name: str) -> bool:
    return bool(_ADDENDUM_NAME_RE.search(name))


def addendum_header_refusal(text: str, names=ADDENDUM_FORBIDDEN_HEADERS) -> str | None:
    """`addendum_carries_header: <header>; ...` for the first of `names` an addendum's text carries anywhere outside
    fenced code and code spans (a header quoted in backticks is prose about it), else None (AD-038-R24).

    Anywhere, not the header block only: an addendum has no candidacy block of its own, and a raise written under a
    section heading is the case that misled the consumer. The one line says the rule and the remedy.
    """
    fenced = False
    for line in text.split("\n"):
        if _FENCE_RE.match(line):
            fenced = not fenced
            continue
        if fenced:
            continue
        masked = _CODE_SPAN_RE.sub(lambda m: " " * len(m.group()), line)
        for name in names:
            if _header_re(name).search(masked):
                return (f"{ADDENDUM_CARRIES_HEADER}: **{name}:**; headers are read from the task file only "
                        f"(AD-038-R11); to change one, re-file the task with an R suffix")
    return None


def repeated_headers(text: str, names) -> list[dict]:
    """`{code, message}` for each of `names` the header block carries more than once (AD-038-R14)."""
    out = []
    for name in dict.fromkeys(names):
        hits = header_hits(text, name)
        if len(hits) > 1:
            out.append({"code": f"{HEADER_REPEATED}:{name}",
                        "message": (f"`**{name}:**` appears {len(hits)} times in the header block (lines "
                                    f"{', '.join(str(no) for no, _ in hits)}); the block carries each header once, "
                                    f"so keep one")})
    return out

#: A framework-layer value that satisfies ADDENDUM_01: a DN-005 §2 layer reference, a capability
#: tier, or the word `none` for a hygiene task.
_LAYER_VALUE_RE = re.compile(r"§\s?2\.[1-5]\b|\bTier\s+[MOD]\b|\bnone\b", re.IGNORECASE)
#: The same rule as text, quoted by every refusal that reads it (SEL-011; Issue 9965fbed asked for it beside
#: `NETWORK_GRAMMAR`).
LAYER_GRAMMAR = ("`**Framework layer served (DN-005 §5 rule 1):** <value>` where the value names a DN-005 §2 "
                 "reference (§2.1 to §2.5), a capability tier (Tier M, O or D), or `none` for a hygiene task")

#: `zero` in a Spend header means zero model calls. Anything else must name a token count that
#: the standing band can be compared against; `M`/`K` suffixes are the spelling the task files
#: and `--ceiling-tokens` already use.
_ZERO_RE = re.compile(r"\bzero\b", re.IGNORECASE)
_STRICT_TOKENS_RE = re.compile(r"(?P<n>\d[\d,_]*(?:\.\d+)?)\s*(?:(?P<suffix>[MmKk])\b(?:\s*tokens?\b)?|tokens?\b)")
_TOKENS_RE = re.compile(r"(?P<n>\d[\d,_]*(?:\.\d+)?)\s*(?P<suffix>[MmKk])?\s*(?:tokens?|$|[ .,;)])")

#: The Network header's grammar (ai-readiness-kg/cc_tasks/2026-09-18_network_allowlist.md
#: decision 1, amending DN-006 decision 2). Network is a declared budget, like Spend, and not a
#: binary: a task either contacts no host, or names the exact hosts it may contact, or carries
#: the cadence provenance decision 8 writes. `beyond git push` is implied by all three.
#:
#: The shape is an egress allowlist, the way CI runners and build sandboxes declare network
#: (Nix and Bazel deny by default and allow named fetches). It is DECLARATIVE: macOS offers no
#: cheap per-process egress filter, so the dispatcher enforces nothing at the socket. The
#: session-side fetch helper refuses off-list hosts and logs every request, and the RESULT
#: quotes that log — the same standing as the Spend header, a declared budget audited after.
NETWORK_GRAMMAR = ("`**Network:** none` (optionally followed by prose, e.g. `none beyond "
                   "git push`), or `**Network:** allowlist: host1, host2, ...` with exact "
                   "hostnames (no wildcards, no schemes, no paths, no ports), or "
                   "`**Network:** <hosts>, under cadence <name>`")

#: `none` must LEAD the value. It used to match anywhere, so `the hosts in §2, none else`
#: passed as if it declared no network; every surveyed task file that meant none says so
#: first (`none.`, `none beyond git push`, `NONE — ...`, a backticked `none`).
_NETWORK_NONE_RE = re.compile(r"^[\s`*_]*none\b", re.IGNORECASE)
#: The child's copy of a launched task's allowlist, comma-separated. The session-side fetch
#: helper refuses any host not on it and refuses to run at all when it is unset; the dispatcher
#: strips any inherited value, so a `none` task never runs with a stale list.
NETWORK_ALLOWLIST_ENV = "SELDON_NETWORK_ALLOWLIST"
_NETWORK_CADENCE_RE = re.compile(r"under\s+cadence\s+\S+", re.IGNORECASE)
_NETWORK_ALLOWLIST_RE = re.compile(r"^[\s`*_]*allowlist\s*:(?P<hosts>.*)$", re.IGNORECASE)
#: RFC 1123 host names: dot-separated labels of letters, digits and inner hyphens, each at most
#: 63 characters, the whole at most 253. Compared case-insensitively (RFC 4343) and stored
#: lower-case, so the child's list and the helper's comparison speak one spelling.
_HOSTNAME_RE = re.compile(
    r"^(?=.{1,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*$")

#: The OPTIONAL fourth header, read by `seldon cc register` and not by candidacy
#: (ai-readiness-kg/cc_tasks/2026-09-19_seldon_hygiene_superseded_cadence_after.md decision 3).
#:
#: **What it closes.** DN-007 records that SEQUENCING lines are "read into `precedes` edges
#: inconsistently". They are not read at all: a repo-wide `grep -rn -i sequencing seldon/` on
#: 2026-09-19 returned zero hits. `cc register` wrote no edge, dispatcher readiness reads
#: `precedes` edges only, and every such edge in ai-readiness-kg's graph was written by a
#: Desktop session calling `seldon_task_chain` by hand, when it remembered to. The sentence at
#: the end of a SEQUENCING line — "Not launched before `X.md` is `completed` on the graph" — is
#: prose the dispatcher cannot see, the same class as a supersession stated only in prose
#: (DN-006 ADDENDUM_01).
#:
#: Prior art, and the reason this is a separate header rather than a parser for the prose:
#: systemd's `After=` is an ORDERING-only declaration, deliberately separate from `Requires=`
#: (systemd.unit(5)) — which is exactly what `precedes` is, order and not requirement; Make
#: declares prerequisites where the scheduler reads them; Airflow's `set_upstream` is a call,
#: not a docstring. Every one of them puts the ordering in the machine-read place and leaves
#: the comment as a comment. The name is taken from systemd for that reason.
HEADER_AFTER = "After"
AFTER_GRAMMAR = ("`**After:** none`, or `**After:** <ref>[ (reads|writes|order)][, <ref> ...]` where each ref is a "
                 "cc_tasks file stem (with or without `.md`) or an artifact id prefix of 8 or "
                 "more hex characters, optionally qualified `<project>:<ref>` for a task in "
                 "another project's graph (a cross-project wait, AD-038-R8), and the optional "
                 "parenthesised kind says why the order exists (AD-034-R48; a bare ref is `order`, "
                 "and a cross-project ref cannot be `writes`)")
#: `none` must LEAD the value, for the reason `_NETWORK_NONE_RE` gives: a `none` matched
#: anywhere would read "after the scan, none of the report tasks" as declaring no predecessor.
_AFTER_NONE_RE = re.compile(r"^[\s`*_]*none\b", re.IGNORECASE)
#: A ref: a path-free stem, optionally `.md`, optionally backticked, optionally with a
#: `cc_tasks/` prefix that is stripped. No globs and no directories, so a ref names one file.
_AFTER_REF_RE = re.compile(r"^(?:cc_tasks/)?(?P<stem>[A-Za-z0-9][A-Za-z0-9._-]*?)(?:\.md)?$")
#: An artifact id prefix. Eight hex characters is what `short()` prints and what every task
#: file and commit message in these projects quotes.
AFTER_ID_MIN_HEX = 8
_AFTER_ID_RE = re.compile(r"^[0-9a-f]{%d,}$" % AFTER_ID_MIN_HEX)
#: SEL-008 (AD-038-R8): `<project>:<ref>`, a ref in another project's graph. `cc register` records it as a
#: cross-project wait on the created task (the other graph is read, never written); the ref is resolved there by the
#: same rule a local ref is. The project is a directory-style name, so no `:` or `/` inside it.
_AFTER_XREF_RE = re.compile(r"^(?P<project>[A-Za-z0-9][A-Za-z0-9._-]*):(?P<ref>.+)$")
#: SEL-097 (AD-034-R48): an entry's trailing `(<kind>)`. Any parenthesised text is taken as a kind and checked against
#: the vocabulary, so `X (later)` is refused as an unknown kind, naming the entry, not read as part of a ref.
_AFTER_KIND_RE = re.compile(r"^(?P<item>.*?)\s*\(\s*(?P<kind>[^()]*?)\s*\)$")


def parse_after(value: str | None) -> dict:
    """The After header against :data:`AFTER_GRAMMAR`: `{kind, refs, edge_kinds, error}`.

    `kind` is `none` or `refs` when the value parses, and `None` when it does not — in which
    case `error` says which part failed and quotes the grammar. The header is OPTIONAL: a
    `value` of None is `{"kind": "absent"}`, which means no edges, as before this existed.

    `edge_kinds` (SEL-097, AD-034-R48) maps each ref to the kind its entry named, `reads`, `writes` or `order`, and
    to None for a bare entry, which reads as `order` and is written with no kind, as every edge before it was. An
    unknown kind, a `writes` on a cross-project ref (it names another repository, which shares no path with this
    one), or one ref given two kinds is refused, naming the entry.
    """
    from seldon.core.precedence import EDGE_KINDS, KIND_WRITES
    if value is None:
        return {"kind": "absent", "refs": [], "edge_kinds": {}, "error": None}
    stripped = value.strip()
    if not stripped:
        return {"kind": None, "refs": [], "edge_kinds": {},
                "error": f"After header is empty; expected {AFTER_GRAMMAR}"}
    if _AFTER_NONE_RE.match(stripped):
        return {"kind": "none", "refs": [], "edge_kinds": {}, "error": None}
    # A trailing sentence period is prose, the way it is in the Network header's allowlist.
    stripped = stripped[:-1] if stripped.endswith(".") else stripped
    items = [r.strip().strip("`").strip() for r in stripped.split(",")]
    refs, bad, wrong_kind, edge_kinds = [], [], [], {}
    for item in items:
        entry, kind = item, None
        k = _AFTER_KIND_RE.match(item)
        if k:
            item, kind = k.group("item").strip().strip("`").strip(), k.group("kind")
            if kind not in EDGE_KINDS:
                wrong_kind.append(f"{entry!r} names kind {kind!r}, not one of {', '.join(EDGE_KINDS)}")
                continue
        x = _AFTER_XREF_RE.match(item)
        m = _AFTER_REF_RE.match(x.group("ref") if x else item)
        if not item or not m:
            bad.append(entry)
            continue
        stem = f"{x.group('project')}:{m.group('stem')}" if x else m.group("stem")
        if x and kind == KIND_WRITES:
            wrong_kind.append(f"{entry!r} is a cross-project wait, which cannot be `{KIND_WRITES}`: another "
                              f"repository shares no path with this one")
            continue
        if stem in edge_kinds and edge_kinds[stem] != kind:
            wrong_kind.append(f"{entry!r} gives {stem!r} a second kind (it was {edge_kinds[stem] or 'bare'})")
            continue
        if stem not in refs:
            refs.append(stem)
            edge_kinds[stem] = kind
    if wrong_kind:
        return {"kind": None, "refs": [], "edge_kinds": {},
                "error": f"After header kinds refused: {'; '.join(wrong_kind)}; expected {AFTER_GRAMMAR}"}
    if bad:
        return {"kind": None, "refs": [], "edge_kinds": {},
                "error": (f"After header entries are not refs: "
                          f"{', '.join(repr(b) for b in bad)}; expected {AFTER_GRAMMAR}")}
    return {"kind": "refs", "refs": refs, "edge_kinds": edge_kinds, "error": None}


def after_ref_is_id(ref: str) -> bool:
    """True when a ref may also be read as an artifact id prefix."""
    return bool(_AFTER_ID_RE.match(ref))


#: SEL-013R (AD-036-R16): the OPTIONAL header of a task that answers a filing from another repository. Its one value
#: names the filing, qualified by the repository it came from, and that repository is where the answer's return task
#: is filed (`seldon.core.returns`). The grammar is read here, with the other static checks; whether the filing
#: exists in that repository's graph is read by registration, which may open another graph.
HEADER_ANSWERS = "Answers"
ANSWERS_UNRESOLVED = "answers_unresolved"
ANSWERS_GRAMMAR = ("`**Answers:** <repo>:<ref>[, <repo>:<ref> ...]`, one filing or several with one consumer: the "
                   "repository's name (its directory, or seldon.yaml `tasks.projects`) and the filing's task number "
                   "(`HB-37`), cc_tasks file stem or artifact id prefix")


def parse_answers(value: str | None) -> dict:
    """The Answers header against :data:`ANSWERS_GRAMMAR`: `{kind, project, ref, refs, error}`.

    `kind` is `absent` (no header), `ref` (parses) or None (does not, and `error` says why). `refs` is every
    `(project, ref)` the header names, in order, once each; `project` and `ref` are the first.

    SEL-074 (aacps-ai-policy d1a92cfa, AD-036 ADDENDUM 19, AD-036-R16 and R18 amended): a list. The rule before it
    was "one filing per task: a task that answers two filings files two returns", but a return is found by the
    answering task's id (`returns.find_return`), so a second return to the same consumer could never be written, and
    the second filing stayed open with its work done (aacps AP-10, hazbrief-mcp HB-249). The filings a task answers
    share ONE consumer (`returns.resolve_all` refuses two), so one RESULT section feeds one return and no ordering rule
    is needed.
    """
    if value is None:
        return {"kind": "absent", "project": None, "ref": None, "refs": [], "error": None}
    refs = []
    for raw in value.split(","):
        item = raw.strip()
        item = item[:-1] if item.endswith(".") else item
        item = item.strip().strip("`").strip()
        x = _AFTER_XREF_RE.match(item)
        m = _AFTER_REF_RE.match(x.group("ref")) if x else None
        if not x or not m:
            return {"kind": None, "project": None, "ref": None, "refs": [],
                    "error": f"Answers header {value.strip()!r}: {raw.strip()!r} is not a qualified ref; expected "
                             f"{ANSWERS_GRAMMAR}"}
        pair = (x.group("project"), m.group("stem"))
        if pair not in refs:
            refs.append(pair)
    return {"kind": "ref", "project": refs[0][0], "ref": refs[0][1], "refs": refs, "error": None}


# ------------------------------------------------------- SEL-023: what a file is, and who launches it

#: SEL-023 Part A (AD-036-R17): the OPTIONAL header that says what a cc_tasks file is. `task` (the default, and what
#: every file without the header is) is a dispatchable task held to the candidacy headers. `filing` is a consumer's
#: report filed into this repository under AD-036-R12: it registers WITHOUT candidacy headers, is never a candidate,
#: and closes when the return that answers it is filed (`seldon cc return`) or when it is withdrawn. Before it, a
#: filing that followed R12 could not register under AD-038-R11 (ai-readiness-kg AR-7 into squiddy, 2026-11-03).
HEADER_KIND = "Kind"
KIND_TASK = "task"
KIND_FILING = "filing"
KIND_UNPARSABLE = "kind_unparsable"
KIND_GRAMMAR = ("`**Kind:** task` (the default) or `**Kind:** filing` (a consumer's report, with `**Filed by:** "
                "<repository>`: registers without candidacy headers and is never a candidate, AD-036-R17, R66)")
#: The not-a-candidate reason a filing is listed under, by the pass and `seldon dispatch status`.
FILING_REASON = "filing"
FILING_MESSAGE = ("a consumer filing (`**Kind:** filing`, AD-036-R17): a report, never a candidate; it closes when "
                  "the task that answers it files its return (`seldon cc return`) or by `seldon task withdraw`")
#: The header of a filing naming the consumer repository that filed it, which is where its return goes. Registration
#: refuses a filing without it (`filing.unaddressed_refusal`, AD-036-R66); one registered before that may lack it.
HEADER_FILED_BY = "Filed by"
#: SEL-284 (AD-036-R64, filing fae0daba): the OPTIONAL header of a filing saying whether its filer wants a reply. `no`
#: writes the answer's return closed at filing (`seldon.core.returns.reply_unwanted`), unless the answer needs an edit
#: in the consumer. Absent means yes. Any other value is refused at registration: read as yes it would make the session
#: the filer declined, and read as no it would drop a reply the filer may want.
HEADER_REPLY = "Reply wanted"
REPLY_UNPARSABLE = "reply_unparsable"
REPLY_GRAMMAR = ("`**Reply wanted:** yes` (the default) or `**Reply wanted:** no` (the answer's return is closed at "
                 "filing and starts no session, unless the answer needs an edit in the filer's repository, AD-036-R64)")

#: SEL-023 Part B (AD-038-R19): the OPTIONAL header that says who launches a task. `dispatcher` (the default) lets the
#: standing dispatcher launch it; `hand` means a person or a session launches it, never the dispatcher. squiddy
#: SQ-050RM was registered as hand-dispatched (it fast-forwards main, SEL-004 decision 3) and the dispatcher launched
#: it before its `blocked` state landed; the protection was luck (SQ11 work order addendum 01, W7).
HEADER_DISPATCH = "Dispatch"
DISPATCH_DISPATCHER = "dispatcher"
DISPATCH_HAND = "hand"
DISPATCH_UNPARSABLE = "dispatch_unparsable"
DISPATCH_HAND_REASON = "dispatch_hand"
DISPATCH_GRAMMAR = ("`**Dispatch:** dispatcher` (the default) or `**Dispatch:** hand`, optionally followed by who "
                    "launches it, e.g. `**Dispatch:** hand (the operator, from the primary checkout)` (AD-038-R19)")
_WORD_HEAD_RE = re.compile(r"^[\s`*_]*(?P<word>[A-Za-z]+)\b(?P<rest>.*)$", re.S)


def parse_kind(value: str | None) -> dict:
    """The Kind header against :data:`KIND_GRAMMAR`: `{kind, error}`; `kind` is `task`, `filing`, or None."""
    if value is None:
        return {"kind": KIND_TASK, "error": None}
    m = _WORD_HEAD_RE.match(value)
    word = m.group("word").lower() if m else None
    if word not in (KIND_TASK, KIND_FILING):
        return {"kind": None, "error": f"Kind header {value.strip()!r} is not a kind; expected {KIND_GRAMMAR}"}
    return {"kind": word, "error": None}


def parse_reply(value: str | None) -> dict:
    """The Reply wanted header against :data:`REPLY_GRAMMAR`: `{wanted, error}`; `wanted` is None when it does not parse."""
    if value is None:
        return {"wanted": True, "error": None}
    m = _WORD_HEAD_RE.match(value)
    word = m.group("word").lower() if m else None
    if word not in ("yes", "no"):
        return {"wanted": None,
                "error": f"Reply wanted header {value.strip()!r} is not yes or no; expected {REPLY_GRAMMAR}"}
    return {"wanted": word == "yes", "error": None}


def parse_dispatch(value: str | None) -> dict:
    """The Dispatch header against :data:`DISPATCH_GRAMMAR`: `{mode, launcher, error}`.

    `launcher` is the prose after `hand` (who launches it), stripped of brackets and punctuation, or None.
    """
    if value is None:
        return {"mode": DISPATCH_DISPATCHER, "launcher": None, "error": None}
    m = _WORD_HEAD_RE.match(value)
    word = m.group("word").lower() if m else None
    if word not in (DISPATCH_DISPATCHER, DISPATCH_HAND):
        return {"mode": None, "launcher": None,
                "error": f"Dispatch header {value.strip()!r} names no launcher; expected {DISPATCH_GRAMMAR}"}
    rest = m.group("rest").strip().strip("`*_").strip(" .;:,-—–").strip("()").strip()
    return {"mode": word, "launcher": rest or None, "error": None}


def kind_of_text(text: str) -> str | None:
    """`task`, `filing`, or None when the header does not parse."""
    return parse_kind(_header_value(text, HEADER_KIND))["kind"]


def hand_message(launcher: str | None) -> str:
    """The reason line's text for a hand-dispatched task: who launches it."""
    who = f"by {launcher}" if launcher else "by hand, by whoever registered it"
    return f"`**Dispatch:** hand`: launched {who}, never by the dispatcher (AD-038-R19)"


# ------------------------------------------------------- concurrency: Exclusive and Touches

#: The two OPTIONAL concurrency headers (seldon `cc_tasks/2026-10-07_SEL-004_worktree_per_task
#: _dispatch.md` decision 1, AD-034).
#:
#: **What it closes.** ai-readiness-kg DN-013-R3 said "the precedes graph already says which
#: tasks are independent". It does not: a `precedes` edge records an ordering a Desktop wrote
#: down, and its absence says nothing about whether two tasks write the same files or the same
#: database. Independence is therefore DECLARED per task, by resource, and the scheduler never
#: infers it. Prior art: GitHub Actions `concurrency` groups (the author names the lock key)
#: and the declared outputs of Make and Bazel (the author names what a step writes).
#:
#: `Exclusive` defaults to `yes`: a task with neither header runs alone, exactly as every task
#: did before this existed.
#:
#: **Amended by AD-034 ADDENDUM 22 (SEL-093; built by SEL-098).** AD-034-R1 now reads: independence is declared
#: per task, by resource; in a project whose accepted record under AD-034-R45 sets `dispatch.concurrency:
#: optimistic`, two tasks that declare nothing are instead validated at the merge round on their measured write
#: sets; in neither case does the scheduler infer independence from a prediction of what a task will write. SEL-093
#: measured why: every prediction tried either held as many pairs apart as the declarations (96%, 80% needlessly) or
#: let most conflicts through. Under `optimistic` an absent `Exclusive` is `no` and an absent `Touches` declares no
#: write set (`parse_concurrency(optimistic=True)`); `declared` is the default and is the text above, unchanged.
HEADER_EXCLUSIVE = "Exclusive"
HEADER_TOUCHES = "Touches"
CONCURRENCY_HEADERS = (HEADER_EXCLUSIVE, HEADER_TOUCHES)
CONCURRENCY_GRAMMAR = (
    "`**Exclusive:** yes` or `**Exclusive:** no` (absent means yes), and "
    "`**Touches:** none` or `**Touches:** <item>, <item>, ...` where each item is a resource "
    "named under `dispatch.resources` in seldon.yaml or a repository-relative path glob "
    "(fnmatch syntax; a trailing `/` means the whole directory; `./name` for a root file "
    "whose name has no dot; no absolute paths, no `..`, no whitespace). A task with "
    "`Exclusive: no` must carry `Touches`")
_EXCLUSIVE_RE = re.compile(r"^[\s`*_]*(?P<v>yes|no)\b", re.IGNORECASE)
_TOUCHES_NONE_RE = re.compile(r"^[\s`*_]*none\b", re.IGNORECASE)
#: A bare word is a resource NAME and must be configured: a typo such as `neo4J` that fell
#: through to a path glob would silently overlap nothing, which is the one failure a lock
#: declaration may not have.
_RESOURCE_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")
_GLOB_CHARS = "*?["


#: The concurrency headers are read from the header block like every other (AD-038-R14), which is what their own
#: line anchor was for: they are read from every candidate in serial mode as well, and a task file that quotes the
#: grammar in prose (the SEL-004 task does, inside a list item and backticks) would otherwise be read as a malformed
#: declaration and refused.
def parse_concurrency_headers(text: str) -> dict:
    """The two optional headers as raw values; `None` where absent."""
    return {name: _header_value(text, name) for name in CONCURRENCY_HEADERS}


def _touch_item(item: str, resources: dict) -> tuple:
    """`("resource", name)`, `("path", glob)`, or `("error", message)` for one Touches item."""
    if not item:
        return ("error", "empty item")
    if _RESOURCE_NAME_RE.match(item):
        if item in resources:
            return ("resource", item)
        known = ", ".join(sorted(resources)) or "none configured"
        return ("error", f"unknown resource {item!r} (configured: {known}; write "
                         f"`./{item}` for a root path)")
    path = item[2:] if item.startswith("./") else item
    parts = path.split("/")
    if (not path or path.startswith("/") or "\\" in path or any(c.isspace() for c in path)
            or ".." in parts):
        return ("error", f"{item!r} is not a repository-relative path glob")
    return ("path", path)


def parse_concurrency(exclusive: str | None, touches: str | None, resources: dict,
                      optimistic: bool = False) -> dict:
    """The concurrency declaration against :data:`CONCURRENCY_GRAMMAR`.

    Returns `{declared, exclusive, resources, paths, error}`. `declared` is False when the
    task carries neither header, which is the pre-SEL-004 task: exclusive, touching
    everything. `error` names what failed and quotes the grammar, as the Network header's
    refusal does.

    `optimistic` (SEL-098, AD-034-R45: the project's `dispatch.concurrency` is `optimistic`): an absent `Exclusive`
    is not exclusive, and an absent `Touches` declares no write set, so the task holds nothing at launch and its
    writes are decided at the merge round. `Exclusive: yes` still runs alone and a declared `Touches` still defers an
    overlapping declared candidate.
    """
    out = {"declared": exclusive is not None or touches is not None, "exclusive": not optimistic,
           "resources": [], "paths": [], "error": None}

    def fail(msg):
        return {**out, "error": f"{msg}; expected {CONCURRENCY_GRAMMAR}"}

    if exclusive is not None:
        m = _EXCLUSIVE_RE.match(exclusive)
        if not m:
            return fail(f"Exclusive header {exclusive!r} is not yes or no")
        out["exclusive"] = m.group("v").lower() == "yes"
    if touches is None:
        if not out["exclusive"] and not optimistic:
            return fail("a non-exclusive task must declare Touches")
        return out
    raw = touches.strip()
    if not raw:
        return fail("Touches header is empty")
    if _TOUCHES_NONE_RE.match(raw):
        return out
    # A sentence-ending period is prose, as in the Network allowlist and the After header.
    raw = raw[:-1] if raw.endswith(".") else raw
    for item in (i.strip().strip("`").strip() for i in raw.split(",")):
        kind, value = _touch_item(item, resources)
        if kind == "error":
            return fail(f"Touches item: {value}")
        bucket = out["resources"] if kind == "resource" else out["paths"]
        if value not in bucket:
            bucket.append(value)
    return out


def _literal_bounds(glob: str) -> tuple:
    """The literal text before the first wildcard and after the last, and whether any exists."""
    first = min((glob.index(c) for c in _GLOB_CHARS if c in glob), default=None)
    if first is None:
        return glob, glob, False
    ends = [glob.rindex(c) for c in "*?" if c in glob]
    if "[" in glob and "]" in glob[glob.index("["):]:
        ends.append(glob.rindex("]"))
    return glob[:first], glob[max(ends) + 1:], True


def _expand_dir(glob: str) -> list:
    """A trailing `/` is the whole directory; a literal path may be a file or a directory."""
    if glob.endswith("/"):
        return [glob + "**"]
    if not any(c in glob for c in _GLOB_CHARS):
        return [glob, glob + "/**"]
    return [glob]


def _pair_may_overlap(a: str, b: str) -> bool:
    pa, sa, wild_a = _literal_bounds(a)
    pb, sb, wild_b = _literal_bounds(b)
    if not wild_a and not wild_b:
        return a == b
    # One literal side is decided exactly: the only path it names is itself. fnmatch's `*`
    # crosses `/`, which is broader than a shell glob, so exact here is still conservative.
    if not wild_a or not wild_b:
        literal, wild = (a, b) if not wild_a else (b, a)
        return fnmatch.fnmatchcase(literal, wild)
    return ((pa.startswith(pb) or pb.startswith(pa))
            and (sa.endswith(sb) or sb.endswith(sa)))


def globs_may_overlap(a: str, b: str) -> bool:
    """Can some path match both globs? Sound, deliberately not exact.

    Any path matching an fnmatch glob begins with the glob's literal prefix (the text before
    its first wildcard) and ends with its literal suffix (the text after its last). A path
    matching both globs therefore begins with both prefixes, so one is a prefix of the other,
    and the same holds for the suffixes. When either pair is unrelated the globs are disjoint;
    otherwise they are treated as overlapping. The error is one-sided: an unnecessary wait,
    never two writers on one file.
    """
    a, b = _normalize_glob(a), _normalize_glob(b)
    return any(_pair_may_overlap(x, y) for x in _expand_dir(a) for y in _expand_dir(b))


def _normalize_glob(glob: str) -> str:
    """One spelling per path: `//` and `.` segments collapsed, and lower-cased because the
    default macOS file system is case-insensitive, so `Docs/x` and `docs/x` are one file.
    Lower-casing can only add overlaps, which is the safe direction. A trailing `/` is kept:
    it means "the whole directory"."""
    trailing = glob.endswith("/")
    parts = [p for p in glob.split("/") if p not in ("", ".")]
    out = "/".join(parts).lower()
    return out + "/" if trailing and out else out


def _all_paths(conc: dict, resources: dict) -> list:
    paths = list(conc.get("paths") or [])
    for name in conc.get("resources") or []:
        paths += list((resources.get(name) or {}).get("paths") or [])
    return paths


def _only_new_files(x: str, y: str, register_pending: str | None) -> bool:
    """Do both globs stay inside the register's pending directory (SEL-359, AD-034-R80)? Each task writes only new files
    there, under names that carry their content's hash (`decisions.pending_name`), so two that both stay inside never
    write one file. A glob that can reach anything outside it does not count, nor do two that name one file."""
    if not register_pending:
        return False
    home = _normalize_glob(register_pending).rstrip("/")
    x, y = _normalize_glob(x), _normalize_glob(y)
    if any(".." in g.split("/") or not (g == home or g.startswith(home + "/")) for g in (x, y)):
        return False
    one_file = x == y and x.rstrip("/") != home and not x.endswith("/") and not any(c in x for c in _GLOB_CHARS)
    return not one_file


def touches_overlap(a: dict, b: dict, resources: dict, register_pending: str | None = None) -> list:
    """What two non-exclusive declarations share: resource names, then `glob ~ glob` pairs.

    A named resource's configured paths take part in the path comparison, so `views` and a
    raw `site/app.js` collide when `views` names `site/`. With `register_pending`, two globs inside that
    directory are not shared (`_only_new_files`).
    """
    shared = [r for r in a.get("resources") or [] if r in (b.get("resources") or [])]
    for x in _all_paths(a, resources):
        for y in _all_paths(b, resources):
            if globs_may_overlap(x, y) and not _only_new_files(x, y, register_pending):
                pair = f"{x + '**' if x.endswith('/') else x} ~ {y}"
                if pair not in shared:
                    shared.append(pair)
    return shared


def _reached(conc: dict, resources: dict, named: list) -> list:
    """The paths of `named` (`dispatch.one_at_a_time`) that this declaration reaches into."""
    return [n for n in named if any(globs_may_overlap(n, p) for p in _all_paths(conc, resources))]


def _held_apart(holders: list, conc: dict, resources: dict, named: list, register_pending: str | None = None) -> tuple:
    """What keeps `conc` from running beside `holders`: `(deferral, one)`.

    `deferral` is `{reason, with, overlap}`, or None when nothing does: `overlap` where a Touches pair or a resource is
    shared, else `one_at_a_time` where only a path of `named` is; the path is listed in `overlap` either way. `one` is
    whether any holder shares such a path."""
    mine, ids, pairs, paths = _reached(conc, resources, named), [], [], []
    for h in holders:
        # What waits for a named path holds only named paths: it is met on those, never as a file of its own.
        shared = [] if h.get("waits_for_path") else touches_overlap(h["concurrency"], conc, resources,
                                                                              register_pending)
        both = [n for n in _reached(h["concurrency"], resources, named) if n in mine]
        if shared or both:
            ids.append(h["task_id"])
            pairs += shared
            paths += both
    if not ids:
        return None, False
    return {"reason": "overlap" if pairs else DEFERRED_ONE_AT_A_TIME, "with": ids,
            "overlap": list(dict.fromkeys(pairs + paths))}, bool(paths)


def plan_launches(candidates: list, running: list, max_parallel: int, resources: dict,
                  lane: dict | None = None, one_at_a_time: list | None = None,
                  register_pending: str | None = None) -> dict:
    """Which of the otherwise-eligible candidates launch this pass, and why the rest wait.

    Args:
        candidates: `{task_id, concurrency}` rows in FIFO order (decision 9), each eligible
            on every criterion except concurrency. A row may carry `writes_with` (SEL-097).
        running: `{task_id, concurrency}` for every task a dispatcher claim holds.
        max_parallel: `dispatch.max_parallel`.
        resources: `dispatch.resources`.
        one_at_a_time: `dispatch.one_at_a_time` (SEL-310). None or empty: planned as before that key existed.
        register_pending: the decision register's pending directory (`decisions.pending_dir`; SEL-359). None: a
            directory like any other.

    Returns:
        `{"launch": [task_id, ...], "deferred": {task_id: {reason, with, overlap}}}`.
        `reason` is `exclusive_waits` (an exclusive task waiting for others to finish),
        `exclusive` (something exclusive holds or is waiting for everything), `overlap`
        (shared Touches), `one_at_a_time` (SEL-310), `writes_edge` (SEL-097) or `max_parallel`.

    **A `writes` pair is held apart, not ordered (SEL-097, AD-034-R48).** A candidate whose `writes_with` names a task
    that is running, or that this pass has already chosen to launch, waits as `writes_edge`, whatever either one
    declared. A waiting partner holds nothing back: either may go first, so the first of the two in FIFO order that is
    otherwise free launches (Bernstein's output dependence needs exclusion, not order). The check is made before every
    other one, lane rows included, so a lane slot cannot run a pair together either.

    **Waiting tasks hold their resources.** A candidate deferred for any reason reserves what
    it declared, so a later candidate that overlaps it cannot overtake it when a slot frees:
    FIFO per resource, the way GitHub Actions queues a concurrency group. A waiting EXCLUSIVE
    candidate reserves everything, so later candidates wait behind it rather than starve it:
    writer preference, the second readers-writers problem (Courtois, Heymans and Parnas,
    CACM 1971).

    **One running task per named path (SEL-310, AD-034-R75).** Two tasks whose Touches both reach into a path of
    `one_at_a_time` are held apart as an overlap is, whatever files they name inside it. A candidate waiting for such a
    path reserves the named paths it reaches and nothing else, so later tasks that reach in stay behind it and the free
    slot still goes to a task that does not, also where the two share a record folder. It loses its place there only
    while it could not have started anyway: once nobody holds the path, it reserves all it declared again.

    **The register's pending directory holds no two tasks apart (SEL-359, AD-034-R80).** Two declarations that share
    only `register_pending` run together: each writes new files there and nothing else, and an id one of them took is
    refused to the other when it writes (AD-033-R17). One that reaches the register's numbered files, or a directory
    above it, is held apart as on any path. Read at `max_parallel` above 1, so a one-lane project plans as before.

    **The coordination lane (SEL-054, AD-038-R40 as amended by ADDENDUM 17).** With `lane` given, a row marked
    `lane: True` (its name matches the lane's pattern) takes one of `lane["slots"]` reserved slots and no `max_parallel`
    slot, and is exempt from exclusive holds only: it is not held by an exclusive task, running or waiting, and holds
    none back. For every other hold its declaration is its lane's `writes` (what the merge lets it change, R41): it
    waits as `overlap` on a non-exclusive task, running or waiting, that touches them, and running or waiting it holds
    them for the rest (REVIEW-001 F-10: it used to skip the overlap check and hold nothing). Other lane tasks do not
    hold it: the lane's `slots` bound them (REVIEW-002 F-05). A full lane defers it as `lane_slots`. Without `lane` the
    flag is ignored and every row is planned as before.
    """
    from seldon.core import lane as LN
    lane_held: list = []
    named = list(one_at_a_time or ())
    if max_parallel <= 1:
        register_pending = None
    if lane:
        lane_decl = {"exclusive": False, "paths": list(lane["writes"]), "resources": []}
        lane_running = [r["task_id"] for r in running if r.get("lane")]
        lane_held = [{"task_id": tid, "concurrency": lane_decl} for tid in lane_running]
        running = [r for r in running if not r.get("lane")]
    held = [{"task_id": r["task_id"], "concurrency": r["concurrency"]} for r in running]
    slots = max_parallel - len(running)
    launch, deferred = [], {}
    # SEL-097: everything in flight, lane tasks included, for the `writes` pair check.
    in_flight = [r["task_id"] for r in running] + [h["task_id"] for h in lane_held]
    for cand in candidates:
        c = cand["concurrency"]
        partners = [t for t in in_flight + launch if t in set(cand.get("writes_with") or ())]
        if partners:
            deferred[cand["task_id"]] = {"reason": DEFERRED_WRITES_EDGE, "with": partners, "overlap": []}
            # It reserves what it declared, as every waiting candidate does, so the FIFO order above it stands.
            if lane and cand.get("lane"):
                lane_held.append({"task_id": cand["task_id"], "concurrency": lane_decl})
            else:
                _why, one = _held_apart(held + lane_held, c, resources, named, register_pending)
                held.append(_waiting_for_a_path(cand, resources, named) if one and not c["exclusive"] else cand)
            continue
        if lane and cand.get("lane"):
            # SEL-070 (REVIEW-002 F-05, AD-038-R40 as amended by ADDENDUM 20): another lane task is not an overlap.
            # Every lane task holds the same `writes`, so checking it against `lane_held` made two lane tasks always
            # overlap and `slots` above 1 never act. Lane tasks are bounded by `slots`; the merge is serial and refuses
            # a lane branch's write outside `writes` (R41), so two lane branches meet only at the rebase.
            why, _one = _held_apart([h for h in held if not h["concurrency"]["exclusive"]
                                     and h["task_id"] != cand["task_id"]], lane_decl, resources, named,
                                    register_pending)
            if len(lane_running) >= lane["slots"]:
                deferred[cand["task_id"]] = {"reason": LN.DEFERRED_LANE_SLOTS, "with": list(lane_running),
                                             "overlap": []}
            elif why:
                deferred[cand["task_id"]] = why
            else:
                launch.append(cand["task_id"])
                lane_running.append(cand["task_id"])
            # Running or waiting, a lane task holds its lane's writes for the candidates after it.
            lane_held.append({"task_id": cand["task_id"], "concurrency": lane_decl})
            continue
        if c["exclusive"]:
            if held:
                deferred[cand["task_id"]] = {"reason": "exclusive_waits",
                                             "with": [h["task_id"] for h in held],
                                             "overlap": []}
            elif slots > 0:
                launch.append(cand["task_id"])
                slots -= 1
            held.append(cand)
            continue
        excl = [h["task_id"] for h in held if h["concurrency"]["exclusive"]]
        if excl:
            deferred[cand["task_id"]] = {"reason": "exclusive", "with": excl, "overlap": []}
        else:
            why, one = _held_apart(held + lane_held, c, resources, named, register_pending)
            if why:
                deferred[cand["task_id"]] = why
                if one:
                    held.append(_waiting_for_a_path(cand, resources, named))
                    continue
            elif slots <= 0:
                deferred[cand["task_id"]] = {"reason": "max_parallel",
                                             "with": [r["task_id"] for r in running]
                                             + launch, "overlap": []}
            else:
                launch.append(cand["task_id"])
                slots -= 1
        held.append(cand)
    return {"launch": launch, "deferred": deferred}


def _waiting_for_a_path(cand: dict, resources: dict, named: list) -> dict:
    """What a candidate waiting for a path of `named` reserves: the named paths it reaches (SEL-310, AD-034-R75)."""
    return {"task_id": cand["task_id"], "waits_for_path": True, "concurrency": {
        "exclusive": False, "resources": [], "paths": _reached(cand["concurrency"], resources, named)}}


#: SEL-310 (AD-034-R75): `plan_launches`' deferral of a candidate that shares nothing with a holder but a path of
#: `dispatch.one_at_a_time`.
DEFERRED_ONE_AT_A_TIME = "one_at_a_time"

#: SEL-097 (AD-034-R48): `plan_launches`' deferral of a candidate whose `writes` partner is running or launching.
DEFERRED_WRITES_EDGE = "writes_edge"

#: Predecessor states that let a successor run (DN-006 decision 2, c2). `blocked` and `rejected`
#: are deliberately absent: a successor whose predecessor is blocked is a successor whose
#: premise nobody has checked.
PREDECESSOR_SATISFIED = ("completed", "verified", "superseded", "withdrawn")

#: The states a task may be dispatched from (c1).
DISPATCHABLE_STATES = ("proposed", "accepted")

#: DN-006 decision 7's event names.
EVENT_LAUNCHED = "dispatch_launched"
EVENT_FINISHED = "dispatch_finished"
EVENT_REFUSED = "dispatch_refused"
EVENT_OBSERVED_STOP = "dispatch_observed_stop"
#: DN-006 decision 8's. A cadence that created a task asserted that a period was due and that
#: nothing had served it yet; that is a judgement and it goes on the log. A cadence that created
#: NOTHING writes no event, for decision 7's reason — a five-minute poll that logged its own
#: silence would bury the assertions in it.
EVENT_CADENCE_CREATED = "cadence_created"
#: A candidate refused on the same criterion for `dispatch.stuck_after_passes` consecutive
#: passes (ADDENDUM_01 to ai-readiness-kg/cc_tasks/2026-09-19_seldon_hygiene_superseded_cadence
#: _after.md, decision 6b). The incident: 84 consecutive passes over seven hours printed
#: `65e5da0e dirty_tree: c7`, exit 0, no event, no notification, while one untracked task file
#: sat in `cc_tasks/`. Every refusal reason reachable from the quiet branch is a STANDING
#: condition, so decision 7 rightly forbids logging each pass — but a queue that can stop needs
#: a staleness alarm SEPARATE from its failure alarm. Prior art: the dead man's switch; Nagios
#: freshness checks; Prometheus `absent()` with a `for:` duration. A healthy exit code on a
#: pass that has refused the same candidate 84 times is the case those exist for.
EVENT_STUCK = "dispatch_stuck"
#: Passes on one criterion before the alarm. `seldon.yaml dispatch.stuck_after_passes`; at the
#: standing `poll_interval_s: 300` the default is fifteen minutes. **No measured basis**, like
#: `poll_interval_s` itself, and it says so in the config file.
STUCK_AFTER_PASSES_DEFAULT = 3
#: Per-criterion overrides of `stuck_after_passes` (`dispatch.stuck_after_passes_by_criterion`).
#: DESK-001 Part B step 6: `dirty_tree` alarms on the FIRST refused pass. A dirty tree refuses the
#: whole queue, not one task, and the three recorded stalls (2026-09-22, 3 hours; 2026-10-12, 36
#: hours; 2026-10-14, 14 hours) were each a Desktop write nobody committed, found by reading the log.
#: Fifteen minutes of grace bought nothing there: the condition never clears by itself.
#: SEL-022: `api_key_present` alarms on its first pass for the same reason. It refuses every pass before the lease,
#: and a key in `.env` never leaves by itself (hazbrief-mcp, 2026-10-31 07:42 to 2026-11-01 00:57, 17 hours, no alert).
#: SEL-140 (factory filing `b33fcbdd` item 2): `above_band` alarms on its first pass. Spend is read from the base file
#: only (AD-038-R11), so no later pass can clear it; only a new task file or a higher band can. Counting three passes
#: added only the wait, and a pass lasts as long as the session it launches: squiddy SQ-169's alarm came 4.52 h after
#: its first refusal where CTAI-006's and HB-262's came after 0.17 h (factory DIAG-002).
STUCK_AFTER_PASSES_BY_CRITERION_DEFAULT = {"dirty_tree": 1, "api_key_present": 1, "above_band": 1}
#: SEL-022: the per-criterion defaults that apply even under a project map that does not name them. `dispatch adopt`
#: copied the kit's `{dirty_tree: 1}` map into every consumer (hazbrief-mcp, factory, aacps-ai-policy) before this key
#: existed, so without this the consumer that motivated it would alarm after three passes, not one. Only the new key:
#: a map that leaves out `dirty_tree` (an empty map, as several tests write) keeps the meaning it had.
#: SEL-058 (AD-037-R23, hazbrief's 2026-11-24 filing item 3): a consumer's wait on a producer's lease rings once it has
#: held one holding window for this many passes. A producer's merge window is normal and clears by itself, so the
#: default is not the task streak's three.
#: SEL-062 (AD-037 erratum 01, REVIEW-001 F-20): SEL-058's twelve (one hour) rested on one figure and rang inside normal
#: windows. Measured 2026-11-28: seldon's full merge gates ran p50 4,854 s, max 5,788 s (n=5); consumers' first sightings
#: of a held window ran to p90 8,158 s (hazbrief-mcp, n=35). A producer's normal window is bounded by the gate timeout it
#: declares (seldon and hazbrief-mcp: 7,200 s), so the alarm rings on the first pass past that bound at the standing
#: 300 s poll: 25 passes, 7,500 s. A project that names `environment_in_flight` keeps its own value.
PRODUCER_WINDOW_BOUND_S = 7200
ENVIRONMENT_WAIT_PASSES_DEFAULT = 25
#: SEL-140: `above_band` is here too, for SEL-022's reason: factory, hazbrief-mcp (HB-262's), critical-thinking-ai
#: (CTAI-006's) and ai-readiness-kg carry the copied `{dirty_tree: 1}` map (read 2026-12-04), and without this would
#: still alarm after three passes. squiddy (SQ-169's) names no map and gets the kit default above.
#: SEL-307: `source_file_missing` rings on the second pass in a row, the number the filing cb542863 asks for (ask 3).
#: NO MEASURED BASIS beyond that: one pass can fall between a registration and its commit; 19 did not clear (arnold).
SOURCE_FILE_MISSING = "source_file_missing"
STUCK_AFTER_PASSES_BY_CRITERION_UNLESS_NAMED = {"api_key_present": 1, "above_band": 1, SOURCE_FILE_MISSING: 2,
                                                "environment_in_flight": ENVIRONMENT_WAIT_PASSES_DEFAULT}
#: SEL-052 (factory's 2026-11-24 filing "a hold that waits on a person tells nobody"): a task in `blocked` is not a
#: candidate, so the stuck alarm above never counts it, and the one banner its finish raised is dismissed and gone.
#: FAC-06 sat `merge_blocked` for ten days; critical-thinking-ai CTAI-006R twenty minutes. A blocked task waits on a
#: person (the dispatcher's own defects are redriven by AD-038-R2 before this is read), so once it has waited
#: `held_alarm_after_s` it rings `notify` with its reason, its age and what clears it, and again every
#: `held_repeat_s` while it stays blocked. Prior art: alert on a symptom a person must act on, with its age (Google
#: SRE book ch. 6, "Monitoring Distributed Systems"); an unacknowledged page is re-sent on a fixed interval (the
#: re-notification interval of Nagios `notification_interval` and Alertmanager `repeat_interval`).
EVENT_HELD = "dispatch_held"
#: The writer's prefix on every block reason the dispatcher stores (`commands.dispatch.block_reason`); `held_remedy`
#: reads past it (SEL-074, factory b5456536).
BLOCK_REASON_PREFIX = "dispatcher: "
#: SEL-074 (factory b5456536, AD-038-R36 as amended by AD-038 ADDENDUM 22): who a held task waits on. A
#: coordination-lane task (AD-038-R40) is the project's coordinator's, not a person's: its ring is recorded
#: (`dispatch_held`, `owner: coordinator`), which is the channel the coordinator reads, and `notify`, the
#: operator's notifier, is not run for it.
HELD_OWNER_PERSON = "person"
HELD_OWNER_COORDINATOR = "coordinator"
#: Seconds a task stays blocked before the first ring. NO MEASURED BASIS: the stuck alarm's own grace at the standing
#: 300 s poll (three passes); the one observation, CTAI-006R, sat 1,200 s before a person looked.
HELD_ALARM_AFTER_S_DEFAULT = 900
#: Seconds between rings while the task stays blocked; 0 rings once. NO MEASURED BASIS: one day, so FAC-06's ten
#: days would have rung ten times rather than once at its finish (Alertmanager's own `repeat_interval` default is 4 h).
HELD_REPEAT_S_DEFAULT = 86400
#: SEL-083 (REVIEW-006 F-03, AD-038 ADDENDUM 23): the ring of one block at which a coordinator's held task runs the
#: operator's notifier, once, saying the coordinator did not clear it. Nothing in seldon or factory's `scripts/` reads
#: `dispatch_held` (REVIEW-006), so without this a lane task blocked while its coordinator is down rings into nothing.
#: Prior art: an escalation policy (PagerDuty; Alertmanager's `repeat_interval` re-sends to the same receiver, the
#: escalation sends to the next). Ring 2 is the second ring: the coordinator has had its first ring and one whole
#: `held_repeat_s` (a day by default) to clear it. NO MEASURED BASIS beyond that. The one observation (AD-038
#: ADDENDUM 22's evidence): of factory's four held lane tasks three rang once and OODA-030 rang twice, at 900 s and at
#: a day; under this default OODA-030 alone would have reached the operator, once, as "its coordinator has not
#: cleared this in a day", which is the operator's to act on (is the coordinator running?), not its check-in's ask.
HELD_COORDINATOR_ESCALATE_RING_DEFAULT = 2
#: Where the held rings are remembered, beside the streak file (gitignored local state; the EVENT is the record).
HELD_STATE_FILE = "dispatch_held.json"
#: Test override of the held-state path, as `STUCK_STATE_ENV` is for the streak file.
HELD_STATE_ENV = "SELDON_DISPATCH_HELD_STATE"
#: The last pass's refusals, for `seldon go` (DESK-001 Part B step 5). Beside the streak file,
#: under the gitignored lease directory: what the last pass saw is local state, not a record.
LAST_PASS_FILE = "dispatch_last_pass.json"
#: Test override of the last-pass file's path, as `STUCK_STATE_ENV` is for the streak file.
LAST_PASS_ENV = "SELDON_DISPATCH_LAST_PASS"
#: Where the streak is kept. Under `.seldon/`, which is gitignored: a count of passes is local
#: state and not a project record. The EVENT is the record.
STUCK_STATE_FILE = "dispatch_stuck.json"

#: The finish notification's failure (ai-readiness-kg/cc_tasks/2026-09-17_dispatcher_notifies.md
#: decision 1). A notifier that ran is not an event: the finish it reports is already on the log.
#: A notifier that did not run, failed or hung is one, because it is the only trace that the
#: operator was never told.
EVENT_NOTIFY_FAILED = "dispatch_notify_failed"

#: FRICTION-002 Part B: a task that ended unmerged keeps its worktree and branch, and says so with the branch
#: name and the reason; a merged task's worktree is removed by the sweep, which records each removal.
EVENT_WORKTREE_KEPT = "worktree_kept"
EVENT_WORKTREE_REMOVED = "worktree_removed"

# ------------------------------------------------------------------- a launch's scratch folder (SEL-283, AD-034-R68)

#: The sweep's record of one launch's scratch folder, removed.
EVENT_SCRATCH_REMOVED = "scratch_removed"
#: Where the launches' folders are made; tests point it at their own.
SCRATCH_HOME_ENV = "SELDON_SCRATCH_HOME"
#: Beside the releases (`~/.seldon/releases`). Not under `/tmp`: every user can write there and the system removes what
#: is old there, while a kept task's folder has to last as long as its worktree. And short: `<home>/SEL-283-1c61502e`
#: is 41 bytes on this machine, against 49 for the `/var/folders/.../T/` it replaces, and a Unix socket path holds
#: about 104 (`sun_path`, macOS `sys/un.h`).
SCRATCH_HOME_DEFAULT = "~/.seldon/tmp"
#: How much of a task's name goes in the folder's: enough for the longest task code in use (`REVIEW-006-F2`).
SCRATCH_NAME_CHARS = 16
#: How much of the launch's session id follows it, so a redriven task's launches do not share a folder.
SCRATCH_ID_CHARS = 8
_SCRATCH_CODE = re.compile(r"[A-Z][A-Z0-9]*-\d+[A-Z0-9]*(?:-F\d+)?")
#: How long the machine may take to say which directories its processes work in (`lsof`, 0.6 s here for 1,700 of them).
WORKING_DIRECTORIES_TIMEOUT_S = 30


def scratch_home() -> Path:
    return Path(os.environ.get(SCRATCH_HOME_ENV) or SCRATCH_HOME_DEFAULT).expanduser().resolve()


def make_scratch(stem: str, child_session_id: str) -> dict:
    """Make the folder one launch's session gets as `TMPDIR`; returns what `dispatch_launched` records of it.

    `{"scratch": <absolute path>}`, named for the task and the launch and private to this user. When it cannot be made,
    `{"scratch": None, "scratch_error": <why>}`, said on stderr: the session then inherits the dispatcher's own
    `TMPDIR`, as every session did before, since a cleanup aid is no reason to stop the queue."""
    code = _SCRATCH_CODE.search(stem)
    name = (code.group(0) if code else re.sub(r"[^A-Za-z0-9]+", "-", stem).strip("-"))[:SCRATCH_NAME_CHARS]
    path = scratch_home() / f"{name}-{child_session_id[:SCRATCH_ID_CHARS]}"
    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        path.mkdir(mode=0o700)
    except OSError as exc:
        error = f"{type(exc).__name__}: {exc}"
        print(f"scratch: no folder for this launch ({error}); its session uses the shared one", file=sys.stderr)
        return {"scratch": None, "scratch_error": error}
    return {"scratch": str(path)}


def scratch_refusal(path: str) -> str | None:
    """Why a recorded path may not be removed, or None. Only a plain directory of this user's, directly in the scratch
    home and recorded by its real path, may: a link, a `..` or another place could make the removal somebody else's."""
    p = Path(path)
    if p.is_symlink():
        return "it is a symbolic link"
    if str(p) != str(p.resolve()) or p.parent != scratch_home():
        return f"it is not a folder directly in {scratch_home()}"
    st = p.lstat()
    if not p.is_dir() or st.st_uid != os.getuid():
        return "it is not a directory this user owns"
    return None


def remove_scratch(path: str) -> str | None:
    """Remove one launch's folder; returns why it could not be, or None. The caller asked `scratch_refusal` first.

    `shutil.rmtree` does not follow a link it meets. A directory a session left without write permission (a test's
    fixture, a package cache) stops it, so those are opened and it is tried once more."""
    try:
        shutil.rmtree(path)
        return None
    except OSError:
        pass
    try:
        for root, dirs, _ in os.walk(path):
            for d in dirs:
                full = os.path.join(root, d)
                if not os.path.islink(full):
                    os.chmod(full, 0o700)
        shutil.rmtree(path)
    except OSError as exc:
        return f"{type(exc).__name__}: {exc}"
    return None


def working_directories() -> set | None:
    """The working directory of every process of this user, or None when the machine cannot say. This process is
    always among them, so a reading without it is no reading."""
    lsof = shutil.which("lsof") or "/usr/sbin/lsof"
    try:
        r = subprocess.run([lsof, "-w", "-a", "-d", "cwd", "-u", str(os.getuid()), "-Fn"], capture_output=True,
                           text=True, errors="surrogateescape", timeout=WORKING_DIRECTORIES_TIMEOUT_S)
        own = os.path.realpath(os.getcwd())
    except (OSError, subprocess.TimeoutExpired):
        return None
    found = {line[1:] for line in r.stdout.splitlines() if line.startswith("n")}
    return found if own in found else None


#: How long the finish notifier may run before it is killed. Decision 1 of the task above: a
#: desktop or push notifier returns in well under a second, and a notifier that is still running
#: after thirty has hung — it must not hold the lease, and with it every later pass, hostage.
#: Overridable per project as `dispatch.notify_timeout_s`.
NOTIFY_TIMEOUT_S_DEFAULT = 30

#: Refusal reasons. A closed set, so `status` and the log speak one vocabulary.
REFUSAL_REASONS = ("lease_held", "stop_file", "disabled", "dirty_tree", "above_band",
                   "network_undeclared", "api_key_present", "claim_failed",
                   # SEL-004: a Exclusive/Touches declaration that does not parse (c10), and a
                   # task whose worktree path or branch is already taken (c11).
                   "concurrency_undeclared", "worktree_unavailable",
                   # c7's other two halves, which were reported as `dirty_tree` until
                   # ai-readiness-kg/cc_tasks/2026-10-09_main_green_dispatch_stuck_without_a_path
                   # .md decision 3: a checkout on another branch (or a detached HEAD) with no
                   # dirty path, and a git read that failed. `dirty_tree` now always names a path.
                   "wrong_branch", "tree_unreadable",
                   # QC-002 (AD-037-R6 a): a false premise, and a sibling dispatcher's lease on this project's
                   # environment.
                   "premise_false", "environment_in_flight",
                   # SEL-065 (AD-038-R47): a launch premise that does not hold yet. A wait, with no Issue; re-run on
                   # every pass, and the task launches on the first pass where it holds.
                   "premise_waiting",
                   # DESK-001 (AD-036 ADDENDUM 05): a governing design note without a passing
                   # prior-art verdict, committed as a draft. R4's gate moved here from the commit.
                   "governing_unverified",
                   # FRICTION-001 Part E (AD-038-R6, Issue 59b2db84): Neo4j unreachable. Written once
                   # per outage, with one STUCK notification, instead of a traceback every pass.
                   "database_unavailable",
                   # SEL-008 (AD-038-R8, c17): a wait on a task in another project's graph that is not yet
                   # satisfied, and one whose other graph could not be read (not ready, never ready by default).
                   "waits_on_unsatisfied", "waits_on_unreachable",
                   # SEL-010R2 (AD-038-R10, c18), as AD-038-R17 (SEL-014R) ruled it: a chained task whose completed
                   # predecessor's OODA is still due, and one whose predecessor's latest OODA record is a block.
                   "ooda_pending", "ooda_blocked",
                   # SEL-011 (AD-038-R12): a Spend header that names neither `zero` nor a token count. c4 used to
                   # report it as `above_band`, which sent its reader to the band for a header that does not parse.
                   "spend_unreadable",
                   # SEL-054 (AD-038-R42, R45): a false project premise (`dispatch.premises`), and a limit the launch line
                   # sets whose planted control went through. Both standing conditions of the project, not of a task.
                   "project_premise_false", "limit_control_failed",
                   # SEL-062 (AD-038-R45 amended, REVIEW-001 F-05): a planted control the harness could not run. It
                   # refuses its pass and is tried again on the next; it is not a limit that let its plant through.
                   "limit_control_untried",
                   # SEL-213 (AD-034 ADDENDUM 36, c19): a failure class recurred past its count in its window, so the
                   # repository's ordinary build launches wait while its fixes, finished work and the lane go.
                   "recurring_class_hold",
                   # SEL-236 (AD-037-R37, c20): the task's `**Needs seldon:**` names a seldon change the release this
                   # pass hands its session lacks (or a header or ref that resolves to nothing); never launched on it.
                   "release_lacks_change",
                   # SEL-241 (DN-006 ADDENDUM 09, c2): a `precedes` predecessor the task waits on has not finished. The
                   # candidate stays counted and its line names each such predecessor; a wait, never a stuck streak.
                   "predecessor_unfinished")

#: The outage file, beside the lease: `{first_seen, passes, error}` while the database is unreachable,
#: removed by the first pass that reaches it. Runtime state, gitignored with the lease.
OUTAGE_STATE_FILE = "dispatch_outage.json"
#: SEL-022, the same file for DD-007: `{first_seen, passes, variable}` while an API-key variable is set, removed by the
#: first pass without one. The variable's NAME only; its value is never read into any file, event or notification.
API_KEY_STATE_FILE = "dispatch_api_key.json"
#: SEL-022: the stuck-streak key of a refusal that belongs to the dispatcher and not to a task (a pre-lease refusal has
#: chosen no task). Task streaks are keyed by artifact id, which never begins with this prefix.
STANDING_KEY_PREFIX = "dispatcher:"


def standing_key(reason: str) -> str:
    """The stuck-streak key of a dispatcher-level standing refusal (SEL-022)."""
    return f"{STANDING_KEY_PREFIX}{reason}"

#: Points the stuck-streak file somewhere other than `<lease dir>/dispatch_stuck.json`. Unset in
#: production. A test that runs a REAL pass sets it to its own copy, so passes in two tests (or a
#: test and the launchd dispatcher in the same checkout) never advance each other's streaks: the
#: daily suite's three passes in four seconds counted as three polls and raised `dispatch_stuck`
#: on 2026-10-08 and 2026-10-09 (decision 4 of the task above). The `AIRKG_DISPATCH_LOG`
#: precedent: one variable, read at the one place the path is computed.
STUCK_STATE_ENV = "SELDON_DISPATCH_STUCK_STATE"

#: DD-007. The subscription-OAuth gate, the same one `kg/extraction/model_stub.py` enforces at
#: its own choke point: an inherited API key means a dispatched session would spend against a
#: credential nobody declared. Checked BEFORE any claim, so a refusal leaves no state change.
API_KEY_VARS = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")

#: SEL-254 (filing 531b869c; `docs/evidence/key_under_another_name/decision.md`). sudoers(5) `env_reset` + `env_keep`,
#: applied to the layer a project writes: every name the project's `.env` sets is withheld from a dispatched session
#: unless `dispatch.session_env_keep` names it. A key under a name seldon does not list (icsp_notebook's
#: `FSSKG_ANTHROPIC_API_KEY`, slosh-pipe's misspelled `ANTRHOPIC_KEY`) is therefore withheld without anyone predicting
#: its name. Empty by default: a project passes a `.env` name to its sessions only by declaring it.
SESSION_ENV_KEEP_KEY = "session_env_keep"
#: sudoers(5) `env_delete`, the complement for the layer the project does not write (the dispatcher's own environment:
#: launchd's, or a shell's on a hand-run pass): a name matching one of these (re.search, case-insensitive) is withheld
#: too, unless kept. A denylist misses the next name, which is why it is only the second layer.
SESSION_ENV_WITHHOLD_KEY = "session_env_withhold"
#: An Anthropic credential under any spelling that says so. Not `CLAUDE_*`: `CLAUDE_CODE_OAUTH_TOKEN` is the Max OAuth
#: DD-007 runs on. The model lock's `ANTHROPIC_DEFAULT_*_MODEL` ids and `ANTHROPIC_BASE_URL` do not match.
SESSION_ENV_WITHHOLD_DEFAULT = (r"anthropic.*(key|token|secret)",)
_ENV_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
#: SEL-353 (`docs/evidence/shell_limit/decision.md`): how long a session's shell call that names no limit of its own may
#: run, in seconds. Optional: absent, a session keeps the CLI's default (two minutes) or the operator's own setting.
SESSION_SHELL_TIMEOUT_KEY = "session_shell_timeout_s"
#: The CLI's name for it, in milliseconds (code.claude.com/docs/en/headless; tried on CLI 2.1.358, same decision).
SHELL_TIMEOUT_ENV = "BASH_DEFAULT_TIMEOUT_MS"
#: The longest limit the CLI lets a call ask for. The key raises the default only, so it may not pass this.
SHELL_TIMEOUT_MAX_S = 600


def compile_withhold(patterns) -> list:
    """The `session_env_withhold` patterns compiled case-insensitively. Raises re.error on one that does not compile."""
    return [re.compile(p, re.IGNORECASE) for p in patterns]


def _load_session_env_config(block: dict) -> None:
    """SEL-254, SEL-353, SEL-367: validate what the block says of a session's surroundings at load, so a value that cannot be
    honoured refuses here and not at the first launch. A keep list may not name `API_KEY_VARS`: DD-007 has no opt-out."""
    keep = block.get(SESSION_ENV_KEEP_KEY, [])
    if not isinstance(keep, list) or not all(isinstance(n, str) and _ENV_NAME_RE.match(n) for n in keep):
        raise DispatchConfigError(f"dispatch.{SESSION_ENV_KEEP_KEY} must be a list of environment variable names, "
                                  f"got {keep!r}")
    refused = [n for n in keep if n in API_KEY_VARS]
    if refused:
        raise DispatchConfigError(f"dispatch.{SESSION_ENV_KEEP_KEY} names {', '.join(refused)}: dispatch is Max OAuth "
                                  f"only (DD-007), and no project may pass that key to a session")
    block[SESSION_ENV_KEEP_KEY] = list(keep)
    patterns = block.get(SESSION_ENV_WITHHOLD_KEY, list(SESSION_ENV_WITHHOLD_DEFAULT))
    if not isinstance(patterns, list) or not all(isinstance(p, str) and p for p in patterns):
        raise DispatchConfigError(f"dispatch.{SESSION_ENV_WITHHOLD_KEY} must be a list of non-empty regular "
                                  f"expressions, got {patterns!r}")
    try:
        compile_withhold(patterns)
    except re.error as exc:
        raise DispatchConfigError(f"dispatch.{SESSION_ENV_WITHHOLD_KEY} holds a pattern that does not compile: "
                                  f"{exc}") from exc
    block[SESSION_ENV_WITHHOLD_KEY] = list(patterns)
    limit = block.get(SESSION_SHELL_TIMEOUT_KEY)
    if limit is not None and (type(limit) is not int or not 0 < limit <= SHELL_TIMEOUT_MAX_S):
        raise DispatchConfigError(f"dispatch.{SESSION_SHELL_TIMEOUT_KEY} must be a whole number of seconds from 1 to "
                                  f"{SHELL_TIMEOUT_MAX_S} (the CLI's own maximum), got {limit!r}")
    # SEL-367 (AD-034-R82): the plugins and account servers a session loads. Optional; absent, nothing changes.
    if why := SL.config_error(block):
        raise DispatchConfigError(why)


def session_env_withheld(environ, project_dir: Path, keep, withhold) -> dict:
    """SEL-254: `{"withheld": [names], "kept": [names]}`, sorted, of the names in `environ` a dispatched session does
    not inherit, and of those it inherits only because `keep` (`dispatch.session_env_keep`) names them.

    Withheld: a name the project's `.env` sets (python-dotenv's `dotenv_values`, the parser `load_project_config`
    loads it with, so its names are the ones that reached `environ`), and a name matching a compiled `withhold`
    pattern. Names only: no value is read into the result. A `.env` that is there and cannot be read raises (OSError,
    UnicodeDecodeError): a launch whose withholding is unknown does not start. `API_KEY_VARS` are not reported here;
    the caller strips them unconditionally."""
    from dotenv import dotenv_values
    path = Path(project_dir) / ".env"
    declared = set(dotenv_values(path)) if path.is_file() else set()
    keep = set(keep)
    withheld, kept = [], []
    for name in environ:
        if name in API_KEY_VARS or not (name in declared or any(p.search(name) for p in withhold)):
            continue
        (kept if name in keep else withheld).append(name)
    return {"withheld": sorted(withheld), "kept": sorted(kept)}


class DispatchConfigError(ValueError):
    """The `dispatch:` block is missing, malformed, or names a reference that does not resolve."""


# --------------------------------------------------------------------------- a configuration the release cannot read

#: SEL-176 (AD-037-R32): a pass whose running release cannot read the project's `dispatch:` block records it once per
#: condition (key, release, message), naming the key and the release; the record is the sensor, nothing rings.
EVENT_CONFIG_UNREADABLE = "dispatch_config_unreadable"
#: The standing-condition file beside the pass lease (gitignored runtime state, as `release_unpinned.json` is).
CONFIG_UNREADABLE_STATE_FILE = "config_unreadable.json"
#: The last-pass record's `outcome_detail` of such a pass (outcome `refused`).
CONFIG_UNREADABLE_DETAIL = "config_unreadable"
#: The only keys the release step reads (AD-037-R32): the kill switch, the lease, the branch, and the notifier a held
#: candidate rings. Read by `release_view` without the full loader, so a value elsewhere in the block that only a
#: newer release accepts does not stop the step that would promote that release.
RELEASE_VIEW_KEYS = ("enabled", "stop_file", "lease_file", "branch")


def unreadable_keys(message: str) -> list:
    """The dotted keys a `DispatchConfigError` message names, for the one line and the record (SEL-176).

    Every loader under `load_dispatch_config` names its key as `dispatch.<path>` and, for a closed block, lists the
    keys it does not know as `unknown key(s) [...]` (those are joined to the block's path), or the key it misses as
    `missing '<key>'`. A message that names none of these is attributed to `dispatch` as a whole; the record carries
    the message itself, so nothing is lost when the key cannot be placed."""
    found = re.search(r"\bdispatch(?:\.[A-Za-z_]\w*)*", message)
    base = found.group(0) if found else "dispatch"
    unknown = re.search(r"unknown key\(s\) \[([^\]]*)\]", message)
    if unknown:
        names = [n.strip().strip("'\"") for n in unknown.group(1).split(",") if n.strip()]
        if names:
            return [f"{base}.{n}" for n in names]
    missing = re.search(r"\bmissing '([A-Za-z_]\w*)'", message)
    if missing and base == "dispatch":
        return [f"dispatch.{missing.group(1)}"]
    return [base]


def release_view(config: dict | None) -> tuple:
    """`(view, None)` with the keys the release step reads, or `(None, why)` when one of them cannot be read.

    SEL-176 (AD-037-R32), the tolerant reader applied to one reader: the release step takes only the keys it uses and
    leaves the rest of the block to the full loader (`load_dispatch_config`), which stays strict. Each key read here is
    held to the loader's own rule for it, so the view never accepts what the loader would refuse for that key; an
    optional key that fails its rule (`notify`, `notify_timeout_s`) is left out or defaulted, so a held candidate is
    then printed and not rung, rather than the step not running."""
    block = (config or {}).get("dispatch")
    if not isinstance(block, dict):
        return None, "seldon.yaml has no readable `dispatch:` block"
    for key in RELEASE_VIEW_KEYS:
        if key not in block:
            return None, f"dispatch.{key} is missing"
    if not isinstance(block["enabled"], bool):
        return None, f"dispatch.enabled is {block['enabled']!r}, not a bool"
    for key in ("stop_file", "lease_file", "branch"):
        if not isinstance(block[key], str) or not block[key].strip():
            return None, f"dispatch.{key} is {block[key]!r}, not a non-empty string"
    view = {key: block[key] for key in RELEASE_VIEW_KEYS}
    notify = block.get("notify")
    view["notify"] = notify if isinstance(notify, str) and notify.strip() else None
    timeout = block.get("notify_timeout_s", NOTIFY_TIMEOUT_S_DEFAULT)
    ok = not isinstance(timeout, bool) and isinstance(timeout, (int, float)) and timeout > 0
    view["notify_timeout_s"] = timeout if ok else NOTIFY_TIMEOUT_S_DEFAULT
    return view, None


# --------------------------------------------------------------------------- configuration

#: Dispatch keys AD-035 retired: the lock names the CLI and the model.
FORBIDDEN_DISPATCH_KEYS = ("cli", "model")


#: SEL-076 (REVIEW-004 F-01, AD-034-R26 as amended by ADDENDUM 21): the key naming the commands whose passing run is
#: merge evidence. It replaced `dispatch.evidential_checks` (regular expressions, SEL-070/SEL-072), which is refused.
EVIDENCE_COMMANDS_KEY = "evidence_commands"
RETIRED_EVIDENCE_KEY = "evidential_checks"
#: The evidence commands of a project that declares none: pytest, the test runner every Python consumer's gate runs
#: (seldon, factory, squiddy, aacps-ai-policy). A default allow-list, not a deny-list: any other program is no evidence
#: until a project names it, and the merge then needs a gate record or runs the project's gate (R26, fail-safe).
DEFAULT_EVIDENCE_COMMANDS = (("pytest",),)
#: Programs no evidence command may start with, because a template naming one would allow anything: a shell runs any
#: string, a launcher (`env`, `dotenv`) or a bare interpreter runs any program, a constant program cannot fail, and a
#: reader (`test`, `grep`, ...) reads a file the session wrote. Each is refused at load, loud.
NO_EVIDENCE_PROGRAMS = ("sh", "bash", "zsh", "dash", "ksh", "env", "dotenv", "xargs", "time", "nohup", "nice",
                        "true", "false", ":", "echo", "printf", "exit",
                        "test", "[", "ls", "cat", "stat", "wc", "head", "tail", "file", "grep", "egrep", "fgrep",
                        "rg", "cd")
_BARE_INTERPRETER_RE = re.compile(r"python(?:\d+(?:\.\d+)*)?$")
#: A template word that is a shell list operator: the runner runs no shell, so it would be an argv word.
_TEMPLATE_OPERATORS = ("&&", "||", ";", "|", "&")


def load_evidence_commands(value) -> tuple:
    """SEL-076 (REVIEW-004 F-01, AD-034-R26 as amended by ADDENDUM 21): `dispatch.evidence_commands`, the allow-list of
    command templates whose passing Stop gate run is merge evidence. Each template is a command line, split as the
    runner splits it (`shlex`): its program, subcommand and any fixed arguments (`pytest`, `seldon gate run`,
    `uv run pytest`). A check counts only when the argv it executes (`dispatch_worktree.executed_command`) begins with
    one template's words exactly (`dispatch_worktree.evidential_check`). Absent: `DEFAULT_EVIDENCE_COMMANDS`.

    Fail-safe defaults by allow-list (Saltzer and Schroeder 1975) replace the regular expressions of SEL-070 and
    SEL-072, a deny-list parser that four review rounds extended. A malformed list, a template that would allow any
    program (`NO_EVIDENCE_PROGRAMS`, a bare interpreter) and the retired key all refuse here, at load."""
    if value is None:
        return DEFAULT_EVIDENCE_COMMANDS

    def split(x) -> tuple | None:
        # A template already split (a block this loader returned, loaded again) is taken as its words.
        if isinstance(x, (tuple, list)) and x and all(isinstance(w, str) and w for w in x):
            return tuple(x)
        if isinstance(x, str) and x.strip():
            return None
        raise DispatchConfigError(f"dispatch.{EVIDENCE_COMMANDS_KEY} must be a non-empty list of command templates "
                                  f"(e.g. ['pytest', 'seldon gate run']), got {value!r}")

    if not isinstance(value, (list, tuple)) or not value:
        raise DispatchConfigError(f"dispatch.{EVIDENCE_COMMANDS_KEY} must be a non-empty list of command templates "
                                  f"(e.g. ['pytest', 'seldon gate run']), got {value!r}")
    out = []
    for x in value:
        words = split(x)
        try:
            words = words if words is not None else tuple(shlex.split(x))
        except ValueError as exc:
            raise DispatchConfigError(f"dispatch.{EVIDENCE_COMMANDS_KEY}: {x!r} does not parse: {exc}") from exc
        prog = Path(words[0]).name if words else ""
        if not words or prog in NO_EVIDENCE_PROGRAMS or (_BARE_INTERPRETER_RE.fullmatch(prog) and len(words) == 1):
            raise DispatchConfigError(
                f"dispatch.{EVIDENCE_COMMANDS_KEY}: {x!r} names no program that proves the project's work (a shell, a "
                f"launcher, a bare interpreter, a constant program or a file reader allows anything or cannot fail)")
        if any(w in _TEMPLATE_OPERATORS for w in words):
            raise DispatchConfigError(f"dispatch.{EVIDENCE_COMMANDS_KEY}: {x!r} holds a shell list operator; the "
                                      f"runner runs no shell, so name one command")
        out.append((prog, *words[1:]))
    return tuple(out)


#: SEL-128 (REVIEW-011 F-04, AD-034-R26 as amended): the key naming the variables an evidence check may set through a
#: launcher (an `env NAME=VALUE` word, or a variable in the file a `dotenv run` loads) and still count. An allow-list
#: beside `evidence_commands`: SEL-107's deny-list of name prefixes missed `BASH_ENV` and `HOME`, each of which
#: changes the code a check runs.
EVIDENCE_ENV_NAMES_KEY = "evidence_env_names"


def _default_evidence_env_names() -> tuple:
    from seldon.config import NEO4J_CREDENTIAL_ENV_PAIRS
    return ("NEO4J_URI", *(name for pair in NEO4J_CREDENTIAL_ENV_PAIRS for name in pair))


#: The allowed names of a project that declares none: the graph connection seldon itself reads (`NEO4J_URI`,
#: `seldon.commands.init`; the credential pairs, `seldon.config.NEO4J_CREDENTIAL_ENV_PAIRS`). On 2026-12-04 these
#: were the only names any seldon check set through a launcher besides `PYTHONPATH=.` (its `.env`, read by 71
#: `dotenv run` check lines), and no other repository's check lines used `env` or `dotenv`; so no check on record
#: changes reading. They change which database a test reaches, not which code runs.
DEFAULT_EVIDENCE_ENV_NAMES = _default_evidence_env_names()
#: Names no project may allow, because each changes which code a check runs or what it is told to do: pytest's own
#: (`PYTEST_ADDOPTS=--co`, `PYTEST_PLUGINS`), the interpreter's (`PYTHONPATH`, `PYTHONSTARTUP`, `PYTHONHOME`;
#: python(1)), the loader's injection variables (ld.so(8) `LD_PRELOAD`, dyld(1) `DYLD_INSERT_LIBRARIES`), bash's
#: startup and exported functions (`BASH_ENV`, `ENV`, `SHELLOPTS`, `BASHOPTS`, `BASH_FUNC_*`: the bash manual, "Bash
#: Variables" and "Bash Startup Files"), the program search path (`PATH`) and `HOME` (Python's user site directory,
#: whose `usercustomize` is imported at startup, sits under it: the `site` module documentation). Refused at load,
#: loud, as `NO_EVIDENCE_PROGRAMS` is for templates. `PYTHONPATH=.` (the check's own tree) is read through by value,
#: not by name (`dispatch_worktree._ENV_TREE_ASSIGNMENTS`).
EVIDENCE_ENV_REFUSED_PREFIXES = ("PYTEST_", "PYTHON", "LD_", "DYLD_", "BASH_")
EVIDENCE_ENV_REFUSED_NAMES = ("PATH", "HOME", "ENV", "SHELLOPTS", "BASHOPTS", "IFS", "CDPATH")
_ENV_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*$")


def evidence_env_name_refused(name: str) -> bool:
    """A name no `dispatch.evidence_env_names` may hold (`EVIDENCE_ENV_REFUSED_*`)."""
    return name in EVIDENCE_ENV_REFUSED_NAMES or name.startswith(EVIDENCE_ENV_REFUSED_PREFIXES)


def load_evidence_env_names(value) -> tuple:
    """SEL-128 (REVIEW-011 F-04): `dispatch.evidence_env_names`, the variables an evidence check may set through `env`
    or a `dotenv run` file and still count (`dispatch_worktree.evidential_check`). Absent:
    `DEFAULT_EVIDENCE_ENV_NAMES`. A declared list replaces the default. A malformed list, a word that is no variable
    name, and a name that changes the code a check runs (`evidence_env_name_refused`) all refuse here, at load."""
    if value is None:
        return DEFAULT_EVIDENCE_ENV_NAMES
    if not isinstance(value, (list, tuple)) or not value or not all(isinstance(x, str) for x in value):
        raise DispatchConfigError(f"dispatch.{EVIDENCE_ENV_NAMES_KEY} must be a non-empty list of variable names "
                                  f"(e.g. ['NEO4J_PASSWORD']), got {value!r}")
    for name in value:
        if not _ENV_NAME_RE.match(name):
            raise DispatchConfigError(f"dispatch.{EVIDENCE_ENV_NAMES_KEY}: {name!r} is not a variable name")
        if evidence_env_name_refused(name):
            raise DispatchConfigError(
                f"dispatch.{EVIDENCE_ENV_NAMES_KEY}: {name!r} changes the code a check runs (pytest's, the "
                f"interpreter's, the loader's or the shell's startup variables, PATH or HOME), so a check that sets it "
                f"is never merge evidence (SEL-128)")
    return tuple(value)


def load_dispatch_config(project_dir: Path, config: dict | None = None) -> dict:
    """The project's `dispatch:` block, validated. Read at call time, never cached.

    DN-006 decision 2's c8 requires `enabled` and the STOP file to be read on *every* pass; a
    cached config would make the kill switch advisory, which is the one thing a kill switch may
    not be (DD-004).
    """
    if config is None:
        config = WP.parsed_yaml((project_dir / "seldon.yaml").read_text(encoding="utf-8"))
    if config and not isinstance(config, dict):
        raise DispatchConfigError(f"{project_dir}/seldon.yaml must be a mapping, got {type(config).__name__}")
    block = (config or {}).get("dispatch")
    if block is None:
        raise DispatchConfigError(
            f"{project_dir}/seldon.yaml has no `dispatch:` block; the dispatcher is opt-in per "
            f"project and refuses to guess one")
    # SEL-360 (REVIEW-026 F-04): asked before any key is looked for. `yes` or a number has no keys to look among, and a
    # word or a list was told that one is missing.
    if not isinstance(block, dict):
        raise DispatchConfigError(
            f"seldon.yaml `dispatch:` must be a mapping of settings, got {block!r} ({type(block).__name__})")
    # SEL-074 (factory 029f48fe): a copy. The loader normalises what it returns, and it used to do so in the caller's
    # dict, so a second load of the same parsed config read its own output: the loaded lane's compiled `_re` is not a
    # key `load_lane` accepts, and `seldon verify`'s protected-paths check, loaded after an earlier check, was refused in
    # every project with a coordination lane. Deep, because the nested blocks are loaded into in turn (`stations`).
    block = copy.deepcopy(block)
    for key in ("enabled", "branch", "standing_band_ref", "poll_interval_s", "permission_mode",
                "stop_file", "log_dir", "lease_file"):
        if key not in block:
            raise DispatchConfigError(f"seldon.yaml dispatch block missing {key!r}")
    # AD-035 R3 and R4: the dispatcher execs the lock's CLI with the lock's id for the task's
    # role. A `cli` or `model` key here would be a second, unlocked source of both, so it is
    # refused rather than ignored: an operator who set one must learn it no longer applies.
    for key in FORBIDDEN_DISPATCH_KEYS:
        if key in block:
            raise DispatchConfigError(
                f"seldon.yaml dispatch.{key} is no longer read: sessions launch the CLI and model "
                f"in seldon's models/models.lock.yaml, for the task's `**Model:**` role or "
                f"`primary` (AD-035 R3, R4). Remove the key.")
    if not isinstance(block["enabled"], bool):
        raise DispatchConfigError(
            f"dispatch.enabled must be a bool, got {block['enabled']!r}: a kill switch that "
            f"can be a truthy string is a kill switch nobody can read")
    # DN-006 decision 8. Optional — a project with no schedule has no `cadence:` key — but an
    # entry that IS there is validated here, so an unreadable rule refuses at config load and
    # not at 00:00 on the first Monday, unattended, at the only moment it mattered.
    # SEL-368 (REVIEW-027 F-01): refused as every other block here is. Its own type passed the callers that keep going
    # when the settings do not load, so one bad entry on main ended a finished session's merge round (AD-034-R79).
    try:
        block["cadence"] = C.validate_cadence(block.get("cadence"))
    except C.CadenceConfigError as exc:
        raise DispatchConfigError(str(exc)) from exc
    # The finish notifier. Optional; a value that IS there must be a non-empty command string,
    # checked here so an unusable notifier refuses at load and not after an hour-long task has
    # finished with nobody to tell.
    notify = block.get("notify")
    if notify is not None and (not isinstance(notify, str) or not notify.strip()):
        raise DispatchConfigError(
            f"dispatch.notify must be a non-empty shell command string, got {notify!r}")
    block["notify"] = notify
    # SEL-040 (AD-034-R21): how the finish classes a session its transport cut off, and the probe that says the API
    # answers again. Validated here, so a malformed block refuses at load and not at the first lost connection.
    from seldon.core import interruption as INT
    try:
        block[INT.CONFIG_KEY] = INT.load_settings(block.get(INT.CONFIG_KEY))
    except INT.InterruptionConfigError as exc:
        raise DispatchConfigError(str(exc)) from exc
    # SEL-024 (AD-034-R16): the project's declared pass record, validated at load so a malformed one refuses here and
    # not at the first merge. Absent or `none` is None: the merge round asks for no record.
    from seldon.core import gate_record as GR
    try:
        block[GR.CONFIG_KEY] = GR.parse(block.get(GR.CONFIG_KEY))
    except GR.GateRecordError as exc:
        raise DispatchConfigError(str(exc)) from exc
    # SEL-005: the launchd job that runs this project's passes. Optional; when given, `seldon go`
    # reports `dispatch: on` only while that job is loaded, because a config that says enabled with
    # no job running launches nothing and a Desktop session that believed otherwise would wait.
    label = block.get("launchd_label")
    if label is not None and (not isinstance(label, str) or not label.strip()):
        raise DispatchConfigError(f"dispatch.launchd_label must be a non-empty string, got {label!r}")
    block["launchd_label"] = label
    timeout = block.get("notify_timeout_s", NOTIFY_TIMEOUT_S_DEFAULT)
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
        raise DispatchConfigError(
            f"dispatch.notify_timeout_s must be a positive number of seconds, got {timeout!r}")
    block["notify_timeout_s"] = timeout
    # Decision 6b. Optional with a default, so installing this build changes no config file;
    # a value that IS there is validated at load for `notify_timeout_s`'s reason.
    stuck = block.get("stuck_after_passes", STUCK_AFTER_PASSES_DEFAULT)
    if isinstance(stuck, bool) or not isinstance(stuck, int) or stuck < 1:
        raise DispatchConfigError(
            f"dispatch.stuck_after_passes must be a positive whole number of passes, got "
            f"{stuck!r}")
    block["stuck_after_passes"] = stuck
    by = block.get("stuck_after_passes_by_criterion", STUCK_AFTER_PASSES_BY_CRITERION_DEFAULT)
    if not isinstance(by, dict) or any(
            k not in (*REFUSAL_REASONS, *static_check_codes(), "disk_short", "disk_unmeasured", WAIT_IN_PLACE_CLAIM)
            or isinstance(v, bool) or not isinstance(v, int) or v < 1 for k, v in by.items()):
        raise DispatchConfigError(
            f"dispatch.stuck_after_passes_by_criterion must map refusal reasons to positive whole "
            f"numbers of passes, got {by!r}")
    block["stuck_after_passes_by_criterion"] = {**STUCK_AFTER_PASSES_BY_CRITERION_UNLESS_NAMED, **by}
    # SEL-052: the held alarm. Optional with defaults, so installing this build changes no config file.
    for key, default in (("held_alarm_after_s", HELD_ALARM_AFTER_S_DEFAULT), ("held_repeat_s", HELD_REPEAT_S_DEFAULT)):
        value = block.get(key, default)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            raise DispatchConfigError(f"dispatch.{key} must be a number of seconds, 0 or more, got {value!r}")
        block[key] = value
    # SEL-088 (AD-036-R38): the verdict work the pass files for a task c14 holds. Optional with defaults (on), so
    # installing this build changes no config file; a value that IS there is validated here, not at the first hold.
    from seldon.core import verdict_work as VW
    try:
        block[VW.CONFIG_KEY] = VW.load_settings(block.get(VW.CONFIG_KEY))
    except VW.VerdictWorkConfigError as exc:
        raise DispatchConfigError(str(exc)) from exc
    # SEL-083 (REVIEW-006 F-03, AD-038-R52 as amended by AD-038 ADDENDUM 23): the ring at which a coordinator's held
    # task escalates to the operator. Optional with a default; 0 never escalates; 1 would page on a lane task's first
    # ring, which is the page ADDENDUM 22 removed, so it is refused. Rings past the first need `held_repeat_s`.
    esc = block.get("held_coordinator_escalate_ring", HELD_COORDINATOR_ESCALATE_RING_DEFAULT)
    if isinstance(esc, bool) or not isinstance(esc, int) or esc < 0 or esc == 1:
        raise DispatchConfigError(
            f"dispatch.held_coordinator_escalate_ring must be 0 (never) or a whole ring number of 2 or more (a lane "
            f"task's first ring is the coordinator's alone, AD-038 ADDENDUM 22), got {esc!r}")
    if esc and not block["held_repeat_s"]:
        raise DispatchConfigError(
            f"dispatch.held_coordinator_escalate_ring is {esc} but dispatch.held_repeat_s is 0, so a held task rings "
            f"once and ring {esc} never comes: set held_repeat_s above 0 or the escalation ring to 0")
    block["held_coordinator_escalate_ring"] = esc
    # SQ-010 ADDENDUM 02 D3.4. Optional with a default, so installing this build changes no config file.
    factor = block.get("disk_need_factor", DISK_NEED_FACTOR_DEFAULT)
    if isinstance(factor, bool) or not isinstance(factor, (int, float)) or factor < 1:
        raise DispatchConfigError(
            f"dispatch.disk_need_factor must be a number of at least 1 (the launch's measured footprint is "
            f"multiplied by it), got {factor!r}")
    block["disk_need_factor"] = factor
    # AD-038-R17 (SEL-014R): the OODA session's wall-clock timeout, no longer a gate. Optional with a default of 0;
    # `dispatch.ooda` (the knowledge source, R16) is optional and off by default, so installing this build changes no
    # project's queue, and an enabled one requires the timeout above 0.
    grace = block.get("ooda_grace_s", OODA_GRACE_S_DEFAULT)
    if isinstance(grace, bool) or not isinstance(grace, (int, float)) or grace < 0:
        raise DispatchConfigError(
            f"dispatch.ooda_grace_s must be a number of seconds, 0 or more (the OODA session's timeout, AD-038-R17), "
            f"got {grace!r}")
    block["ooda_grace_s"] = grace
    from seldon.core import ooda as O
    try:
        block["ooda"] = O.load_config(block)
    except O.OodaConfigError as exc:
        raise DispatchConfigError(str(exc)) from exc
    # DISP-004R (AD-034-R12). Optional with defaults, so installing this build changes no config file.
    root = block.get("cross_repo_root", CROSS_REPO_ROOT_DEFAULT)
    if not isinstance(root, str) or not root.strip():
        raise DispatchConfigError(
            f"dispatch.cross_repo_root must be a directory path (relative to the project), got {root!r}")
    block["cross_repo_root"] = root
    xbranch = block.get("cross_repo_branch", CROSS_REPO_BRANCH_DEFAULT)
    if not isinstance(xbranch, str) or not xbranch.strip():
        raise DispatchConfigError(f"dispatch.cross_repo_branch must be a branch name, got {xbranch!r}")
    block["cross_repo_branch"] = xbranch
    # SEL-359 (AD-034-R80): not a key of this block. The planner's reading of the project's own `decisions:` setting.
    from seldon.core import decisions as DEC
    block["register_pending"] = DEC.pending_dir(config)
    # SEL-054 (AD-038-R40 to R44): the coordination lane, the project's own premises, the session's board identity and
    # the session guard. Each optional; absent changes nothing, and a malformed one refuses here, not at a launch.
    from seldon.core import controls as CT
    from seldon.core import hive as HV
    from seldon.core import lane as LN
    try:
        block[LN.LANE_KEY] = LN.load_lane(block.get(LN.LANE_KEY))
        # SEL-071 (F-17): a premise's `{python}` and kit-relative words resolve against the primary, as the hive's do.
        premises_block = block.get(LN.PREMISES_KEY)
        block[LN.PREMISES_KEY] = LN.load_premises(premises_block,
                                                  base=WT.anchor(Path(project_dir)) if premises_block else None)
        block[LN.PROTECTED_KEY] = LN.load_protected(block.get(LN.PROTECTED_KEY))   # SEL-066 (AD-038-R49)
        # SEL-063 (F-29): `{python}` and kit-relative words resolve here, against the primary checkout.
        hive_block = block.get(HV.HIVE_KEY)
        block[HV.HIVE_KEY] = HV.load_hive(hive_block, base=WT.anchor(Path(project_dir)) if hive_block else None)
        block[CT.GUARD_KEY] = CT.load_guard(block.get(CT.GUARD_KEY))
    except (LN.LaneConfigError, HV.HiveConfigError, CT.GuardConfigError) as exc:
        raise DispatchConfigError(str(exc)) from exc
    # SEL-162 (AD-034 ADDENDUM 35): the recurring-fix class. Its register resolves against the primary, where factory's
    # gitignored register lies. SEL-295 (AD-034 ADDENDUM 52): on where the key is absent, as is the asked-for class.
    from seldon.core import asked_first as AF
    from seldon.core import fix_first as FF
    try:
        fx_block = block.get(FF.KEY)
        fx_block = dict(FF.DEFAULT) if fx_block is None else fx_block
        block[FF.KEY] = FF.load(fx_block, base=WT.anchor(Path(project_dir)) if fx_block else Path(project_dir))
        block[AF.KEY] = AF.load(block.get(AF.KEY))
    except (FF.FixFirstConfigError, AF.AskedFirstConfigError) as exc:
        raise DispatchConfigError(str(exc)) from exc
    # SEL-213 (AD-034 ADDENDUM 36): the recurring-class hold. Optional; absent changes nothing. It counts from the
    # recurring-fix class's register and lets that class through, so it is refused at load without it.
    from seldon.core import recurring_hold as RH
    try:
        block[RH.KEY] = RH.load(block.get(RH.KEY), block[FF.KEY])
    except RH.RecurringHoldConfigError as exc:
        raise DispatchConfigError(str(exc)) from exc
    block["candidacy_headers"] = load_candidacy_headers(block.get("candidacy_headers"))
    block["allow"] = _load_allow(block.get("allow"))
    if RETIRED_EVIDENCE_KEY in block:
        raise DispatchConfigError(
            f"dispatch.{RETIRED_EVIDENCE_KEY} (regular expressions) was replaced by dispatch.{EVIDENCE_COMMANDS_KEY} "
            f"(command templates matched word for word, SEL-076, AD-034 ADDENDUM 21); declare e.g. "
            f"{EVIDENCE_COMMANDS_KEY}: ['pytest', 'seldon gate run']")
    block[EVIDENCE_COMMANDS_KEY] = load_evidence_commands(block.get(EVIDENCE_COMMANDS_KEY))
    block[EVIDENCE_ENV_NAMES_KEY] = load_evidence_env_names(block.get(EVIDENCE_ENV_NAMES_KEY))
    _load_parallel_config(block)
    # SEL-254: what a dispatched session does not inherit. Optional with defaults (keep nothing, seldon's patterns).
    _load_session_env_config(block)
    # SEL-098 (AD-034-R45, R46): `concurrency` and the kept branch's hold. Optional with defaults (`declared`), so
    # installing this build changes no config file; `optimistic` is refused here unless an accepted record anchored
    # at AD-034-R45 names the project, so the refusal comes at load and not at a launch.
    from seldon.core import optimistic as OP
    try:
        OP.load_settings(block, project_dir, config)
    except OP.OptimisticConfigError as exc:
        raise DispatchConfigError(str(exc)) from exc
    # SEL-041 (AD-034-R29 to R37): the gate's two tiers. Validated at load, after `gate_command` (the full tier), so a
    # malformed slice refuses here and not at the first gate. Absent is `gate_defaults.yaml`: a bounded gate (SEL-293).
    from seldon.core import gate_plan as GP
    from seldon.core import gate_record_rule as RR
    # SEL-266 Part B (filing e4bb351d): under `gate_record.at: scheduled` the declared pass record is the full tier, so
    # a `gate_command` beside it would be a second one, and which runs a full plan would be a guess.
    if RR.full_tier(None, block[GR.CONFIG_KEY]) == RR.FULL_BY_RECORD and block["gate_command"]:
        raise DispatchConfigError(
            f"dispatch.gate_command and dispatch.{GR.CONFIG_KEY}.at: {RR.AT_SCHEDULED} declare two full tiers; under "
            f"`at: {RR.AT_SCHEDULED}` the record command is the full tier (SEL-266). Remove one of them")
    try:
        block[GP.CONFIG_KEY] = GP.load_gate_config(
            block.get(GP.CONFIG_KEY), block["gate_command"],
            record_full=RR.full_tier(block["gate_command"], block[GR.CONFIG_KEY]) == RR.FULL_BY_RECORD)
    except GP.GateConfigError as exc:
        raise DispatchConfigError(str(exc)) from exc
    # QC-002: the stations' block, validated at load like every other key, so a misspelt ceiling refuses here.
    from seldon.core import stations as S
    try:
        scfg = S.load_stations_config(block, project_dir)
    except S.StationsConfigError as exc:
        raise DispatchConfigError(str(exc)) from exc
    # STATION-001 (AD-037-R15): the declared interpreter, resolved against this project, so every later
    # `load_stations_config(cfg)` reads the absolute path whatever its working directory.
    if scfg["interpreter"]:
        block["stations"] = {**block["stations"], "interpreter": scfg["interpreter"]}
    return block


def load_candidacy_headers(value) -> tuple:
    """`dispatch.candidacy_headers` (AD-038-R11): the headers a task file must carry to be a candidate.

    Absent: `REQUIRED_HEADERS`, the list every project read before this key existed. Present: a list of header names
    that contains `MINIMUM_HEADERS`, refused at load otherwise, so a project can add a header of its own and never
    drop the two c4 and c5 cannot run without."""
    if value is None:
        return REQUIRED_HEADERS
    # A tuple is this loader's own output: `seldon cc register`, called from a pass's cadence with the block the
    # pass already loaded, loads it again (SEL-011), and a loader that refuses what it returned refuses that.
    if not isinstance(value, (list, tuple)) or not value or not all(isinstance(v, str) and v.strip() for v in value):
        raise DispatchConfigError(
            f"dispatch.candidacy_headers must be a list of header names, got {value!r}")
    names = tuple(dict.fromkeys(v.strip() for v in value))
    missing = [h for h in MINIMUM_HEADERS if h not in names]
    if missing:
        raise DispatchConfigError(
            f"dispatch.candidacy_headers must include the kit-wide minimum {list(MINIMUM_HEADERS)}; missing "
            f"{missing} (c4 holds Spend against the band and c5 refuses an undeclared Network: AD-038-R11)")
    return names


#: The shape of one `dispatch.allow` rule: a Claude Code permission rule for the Bash tool with a non-empty pattern.
_ALLOW_RULE_RE = re.compile(r"^Bash\([^()]+\)$")


def _load_allow(value) -> list:
    """`dispatch.allow` (DISP-002 Part B, AD-034 ADDENDUM 02): the `permissions.allow` rules a dispatched session is
    launched with. Optional, default none. Each entry is `{rule, instruction}`: a Bash permission rule and the
    task-file instruction that needs it, quoted, so the reason a session may run a command without the classifier is
    in the file an operator reads. An entry without its instruction refuses at load."""
    if value is None:
        return []
    if not isinstance(value, list):
        raise DispatchConfigError(f"dispatch.allow must be a list of {{rule, instruction}} entries, got {value!r}")
    out = []
    for entry in value:
        rule = entry.get("rule") if isinstance(entry, dict) else None
        why = entry.get("instruction") if isinstance(entry, dict) else None
        if not isinstance(rule, str) or not _ALLOW_RULE_RE.match(rule):
            raise DispatchConfigError(f"dispatch.allow rule must look like `Bash(<pattern>)`, got {entry!r}")
        if not isinstance(why, str) or not why.strip():
            raise DispatchConfigError(f"dispatch.allow rule {rule!r} must quote the task instruction that needs it")
        out.append({"rule": rule, "instruction": why})
    return out


#: `dispatch.max_parallel` when absent: one task at a time, the pre-SEL-004 dispatcher, which
#: `tests/test_dispatch_serial_transcript.py` holds byte for byte. Nothing changes in any
#: project until it opts in.
MAX_PARALLEL_DEFAULT = 1

#: Where every task's worktree lives and the branch it is cut on: the Claude Code CLI's own
#: convention for `claude --worktree <name>` (`<repo>/.claude/worktrees/<name>`, branch
#: `worktree-<name>`, observed on CLI 2.1.302 in `docs/evidence/friction002/`). FRICTION-002 Part
#: B (AD-034 ADDENDUM 01): the dispatcher cuts the worktree there and the CLI enters it, which
#: turns on the CLI's hard isolation. Fixed by the vendor, so not configuration: a
#: `dispatch.worktree_dir` or `dispatch.branch_prefix` key is refused at load.
CLI_WORKTREE_DIR = ".claude/worktrees"
CLI_BRANCH_PREFIX = "worktree-"
RETIRED_WORKTREE_KEYS = ("worktree_dir", "branch_prefix")

#: The worktree keys and their defaults (SEL-004, AD-034). Since FRICTION-002 every task runs in
#: a worktree, so they are filled in at every `max_parallel` and `status` shows the values in
#: force; only a full tier (`gate_command`, or `gate_record` at `scheduled`) is required for `max_parallel > 1` alone.
PARALLEL_DEFAULTS = {
    # One lease per worktree (decision 2): `<lease_dir>/<stem>.lock`, holder = supervisor.
    "lease_dir": ".seldon/leases",
    # Named resources a Touches header may use: name -> {paths: [globs], description}.
    "resources": {},
    # SEL-310 (AD-034-R75): paths of which only one running task may hold any part. Two tasks whose Touches both reach
    # into one never run at once. Read at `max_parallel` above 1; empty holds nothing.
    "one_at_a_time": [],
    # Files a worktree session writes in the PRIMARY checkout (decision 5): the pass commits
    # their appended lines under the file's own flock and c7 does not count them as dirt.
    "shared_paths": [],
    # Gitignored files a session needs, symlinked from the primary checkout into each
    # worktree (a worktree carries no gitignored file). FRICTION-002: `.env` by default, because
    # every task now runs in a worktree and every project here keeps its credentials there; a
    # path absent from the primary is skipped (`worktree.link`), so the default costs nothing.
    "worktree_links": [".env"],
    # Rebase-gate-merge rounds before a task whose main keeps moving is merge_blocked.
    # **No measured basis**: three is the declared starting value.
    "merge_attempts": 3,
    # How long a finishing supervisor waits for the pass lease before it gives up and leaves
    # the task for the stale-lease path. **No measured basis**; a pass is seconds long.
    "merge_lock_timeout_s": 600,
    # The re-gate's wall-clock ceiling. **No measured basis**: ai-readiness-kg's full suite
    # took 42 minutes on 2026-10-06 (DN-013 §2), and an hour leaves room for it.
    "gate_timeout_s": 3600,
    # The field that must be unique across every line of a `merge=union` file (decision 4).
    "union_unique_key": "event_id",
    # SEL-163 (AD-034-R42 as amended by ADDENDUM 38): how far back another task's red gate on the same failed file
    # classes a merge gate's red as main's. A day, the after-action report's N4 window (SEL-157 section 7a): it
    # covers the reds a red main caused in one day's queue (CTAI-078's main was red and green again within ~14 h;
    # factory DIAG-001's shared reds fell within one to four days). **Measured basis, one week**: the replay in
    # `docs/evidence/red_shared_with_main/replay.md` gives the count at this window.
    "red_shared_window_s": 86400,
}


def _relative_glob_list(block: dict, key: str) -> list:
    value = block.get(key, PARALLEL_DEFAULTS[key])
    if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
        raise DispatchConfigError(f"dispatch.{key} must be a list of non-empty strings, got "
                                  f"{value!r}")
    for v in value:
        if v.startswith("/") or ".." in v.split("/"):
            raise DispatchConfigError(f"dispatch.{key} entry {v!r} is not repository-relative")
    return value


def _load_parallel_config(block: dict) -> None:
    """Validate `max_parallel` always, and the parallel keys when it is above one.

    A parallel config that cannot be honoured refuses at load, never at the first merge: the
    re-gate needs a full tier (decision 3; SEL-319, AD-034-R77: `gate_record_rule.full_tier`, the one reading of what
    runs a full plan), and a resource with no readable paths would be a lock that collides with nothing.
    `block["gate_record"]` is read as `gate_record.parse` left it: the caller validates it first, so a malformed one
    gives its own error.
    """
    n = block.get("max_parallel", MAX_PARALLEL_DEFAULT)
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise DispatchConfigError(f"dispatch.max_parallel must be a positive whole number, got "
                                  f"{n!r}")
    block["max_parallel"] = n
    resources = block.get("resources", PARALLEL_DEFAULTS["resources"])
    if not isinstance(resources, dict):
        raise DispatchConfigError(f"dispatch.resources must be a mapping, got {resources!r}")
    for name, spec in resources.items():
        if not isinstance(name, str) or not _RESOURCE_NAME_RE.match(name):
            raise DispatchConfigError(f"dispatch.resources name {name!r} must be a bare word "
                                      f"({_RESOURCE_NAME_RE.pattern})")
        paths = (spec or {}).get("paths", []) if isinstance(spec, dict) else None
        if not isinstance(paths, list) or not all(isinstance(p, str) and p for p in paths):
            raise DispatchConfigError(f"dispatch.resources.{name} must be a mapping with a "
                                      f"`paths` list of globs, got {spec!r}")
    block["resources"] = resources
    for key in RETIRED_WORKTREE_KEYS:
        if key in block:
            raise DispatchConfigError(
                f"seldon.yaml dispatch.{key} is no longer read: every task runs in the Claude Code "
                f"CLI's worktree, {CLI_WORKTREE_DIR}/<stem> on branch {CLI_BRANCH_PREFIX}<stem> "
                f"(FRICTION-002, AD-034 ADDENDUM 01). Remove the key.")
    gate = block.get("gate_command")
    if gate is not None and (not isinstance(gate, str) or not gate.strip()):
        raise DispatchConfigError(f"dispatch.gate_command must be a non-empty shell command, got {gate!r}")
    block["gate_command"] = gate
    from seldon.core import gate_record as GR
    from seldon.core import gate_record_rule as RR
    if n > 1 and RR.full_tier(gate, block.get(GR.CONFIG_KEY)) is None:
        raise DispatchConfigError(
            f"dispatch.max_parallel > 1 needs a full tier: dispatch.gate_command, or dispatch.{GR.CONFIG_KEY} with "
            f"`at: {RR.AT_SCHEDULED}` (AD-034-R77). The re-gate after a rebase (SEL-004 decision 3) has nothing to run "
            f"otherwise, and a merge that cannot be re-gated would be a merge on faith")
    for key, default in PARALLEL_DEFAULTS.items():
        if key in ("shared_paths", "worktree_links", "one_at_a_time"):
            block[key] = _relative_glob_list(block, key)
        elif key == "resources":
            continue
        elif isinstance(default, int):
            v = block.get(key, default)
            if isinstance(v, bool) or not isinstance(v, int) or v < 1:
                raise DispatchConfigError(f"dispatch.{key} must be a positive whole number, "
                                          f"got {v!r}")
            block[key] = v
        else:
            v = block.get(key, default)
            if not isinstance(v, str) or not v:
                raise DispatchConfigError(f"dispatch.{key} must be a non-empty string, got "
                                          f"{v!r}")
            block[key] = v


def lanes_refusal(project_dir: Path, config: dict, lanes: int) -> str | None:
    """SEL-319 (filing 247702c1): why the loader would refuse this project's own `dispatch` block at `max_parallel:
    lanes`, in the loader's words, or None when it would load. The loader is asked, so this holds no rule of its own.
    A block that does not load at the count it has is refused for something else, and is None here."""
    def refused(block: dict) -> str | None:
        try:
            load_dispatch_config(project_dir, {**config, "dispatch": block})
        except DispatchConfigError as exc:
            return str(exc)
        return None
    block = (config or {}).get("dispatch") or {}
    why = refused({**block, "max_parallel": lanes})
    return why if why is not None and refused(block) is None else None


def launchd_loaded(label: str) -> bool:
    """Whether the per-user launchd job `label` is loaded (`launchctl print gui/<uid>/<label>`)."""
    import os
    import subprocess
    r = subprocess.run(["launchctl", "print", f"gui/{os.getuid()}/{label}"],
                       capture_output=True, text=True, check=False)
    return r.returncode == 0


def dispatch_state(project_dir: Path, config: dict | None = None, loaded=None) -> dict:
    """`{"on": bool, "why": str}`: will a registered task here launch without a pasted line?

    SEL-005 (AD-036 section 6.2): on 2026-10-09 a Desktop session twice said the dispatcher
    "may pick up" a task in a project that had no dispatcher at all. The answer is read from state
    every time: a `dispatch:` block that loads, `enabled: true`, no STOP file, and (when the block
    names its `launchd_label`) that job loaded. Anything else is `off` with the reason.
    """
    project_dir = Path(project_dir)
    if config is None:
        path = project_dir / "seldon.yaml"
        config = WP.parsed_yaml(path.read_text(encoding="utf-8")) if path.is_file() else {}
    if not (config or {}).get("dispatch"):
        return {"on": False, "why": "no `dispatch:` block; every task needs a pasted line"}
    try:
        cfg = load_dispatch_config(project_dir, config)
    except DispatchConfigError as exc:
        return {"on": False, "why": f"the dispatch block does not load: {exc}"}
    if not cfg["enabled"]:
        return {"on": False, "why": "dispatch.enabled is false"}
    stop = present_stop(project_dir, cfg)
    if stop is not None:
        return {"on": False, "why": f"STOP file {stop} present"}
    unread = machine_stop_unread()
    if unread:
        return {"on": False, "why": machine_stop_unread_line(unread)}
    label = cfg.get("launchd_label")
    loaded = loaded or launchd_loaded
    if label and not loaded(label):
        return {"on": False, "why": f"launchd job {label} is not loaded"}
    why = (f"enabled, launchd job {label} loaded" if label
           else "enabled (no launchd_label declared to confirm a job)")
    # SEL-248 (DIAG-011 conditions 1 and 2): the four reads pass, and a pass can still refuse before any launch. A key
    # line in the project's `.env` refused every icsp_notebook pass for 30 minutes on 2026-12-13 while this said `on`.
    standing = standing_refusal(project_dir, cfg)
    notes = "; ".join(standing["notes"])
    if standing["line"]:
        return {"on": False, "why": standing["line"] + (f"; {notes}" if notes else "")}
    return {"on": True, "why": why + (f"; {notes}" if notes else "")}


#: SEL-248: the first words of the line `every_pass_refuses_line` builds, so a reader can find it in any output.
EVERY_PASS_REFUSES_PREFIX = "every pass refuses:"


def api_key_remedy(variable: str) -> str:
    """What clears DD-007's refusal: the one wording, printed by the pass (`_api_key_present`) and by the reader."""
    return f"remove {variable} from the dispatcher's environment and the project's .env (DD-007)"


def env_file_api_keys(project_dir: Path) -> list:
    """SEL-248: the NAMES in `API_KEY_VARS` the project's `.env` sets to a non-empty value, in `API_KEY_VARS` order.

    Read with python-dotenv's `dotenv_values`, the parser `seldon.config.load_project_config` loads the same file with,
    so a commented line, an empty value and `export NAME=...` read here as they do for a pass. Never loaded into the
    process and never read from the caller's environment: the wrapper unsets an inherited key before a pass
    (`scripts/jobs/seldon_dispatch.sh`), and it is the file's line that comes back. No value leaves this function.
    Raises OSError or UnicodeDecodeError when the file is there and cannot be read; a missing file is `[]`."""
    from dotenv import dotenv_values
    path = Path(project_dir) / ".env"
    if not path.is_file():
        return []
    values = dotenv_values(path)
    return [name for name in API_KEY_VARS if values.get(name)]


def standing_refusal(project_dir: Path, cfg: dict) -> dict:
    """SEL-248: `{"line": str | None, "notes": [str]}`, whether every pass of this project's dispatcher refuses before
    any launch for a reason seldon already holds, whatever `enabled`, the stop file or launchd say.

    Two reads, names and counts only:
    - the streak record (`stuck_state_path`, the file `_standing_streak` writes): a `dispatcher:<criterion>` entry
      whose alarm has rung (`notified`) is the dispatcher's own judgment that the condition is stuck (SEL-022). One
      whose alarm has not rung (a wait that may clear by itself, factory's `environment_in_flight`) goes in `notes`;
    - the project's `.env` (`env_file_api_keys`): a key name there refuses every pass and never clears by itself.
    A file that is there and cannot be read goes in `notes` and decides nothing. `line` is built here and only here.
    """
    project_dir = Path(project_dir)
    parts, remedies, notes = [], [], []
    path = stuck_state_path(project_dir, cfg)
    try:
        body = json.loads(path.read_text(encoding="utf-8") or "{}") if path.is_file() else {}
        if not isinstance(body, dict):
            raise ValueError("not a mapping")
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        notes.append(f"the dispatcher's streak record {path} could not be read ({type(exc).__name__})")
        body = {}
    for key in sorted(k for k in body if str(k).startswith(STANDING_KEY_PREFIX)):
        entry = body[key] if isinstance(body[key], dict) else {}
        said = f"`{key}`, {entry.get('passes')} refused pass(es) since {entry.get('first_seen')}"
        if not entry.get("notified"):
            notes.append(f"the dispatcher's streak record {path} holds {said}, its alarm not rung")
            continue
        criterion = entry.get("criterion") or key[len(STANDING_KEY_PREFIX):]
        remedy = entry.get("remedy") or (
            api_key_remedy(entry["identity"]) if criterion == "api_key_present" and entry.get("identity")
            in API_KEY_VARS else "the pass log's STUCK line and its `dispatch_stuck` event name what clears it")
        parts.append(f"the dispatcher's streak record {path} holds {said}")
        remedies.append(remedy)
    env = project_dir / ".env"
    try:
        names = env_file_api_keys(project_dir)
    except (OSError, UnicodeDecodeError) as exc:
        notes.append(f"the project's {env} could not be read ({type(exc).__name__}); whether it sets "
                     f"{' or '.join(API_KEY_VARS)} is not known")
        names = []
    for name in names:
        parts.append(f"{env} sets {name}, which seldon's own load of that file brings back after the wrapper unsets "
                     f"it, so the pass refuses before any launch")
        remedies.append(api_key_remedy(name))
    # Each remedy once: a streak of `api_key_present` and the `.env` line that keeps it have one remedy.
    line = (f"{EVERY_PASS_REFUSES_PREFIX} " + "; and ".join(parts) + "; " + "; ".join(dict.fromkeys(remedies))
            if parts else None)
    return {"line": line, "notes": notes}


def every_pass_refuses_line(project_dir: Path, cfg: dict) -> str | None:
    """SEL-248: the one line adoption and `project new --dispatch` print, and `seldon go`'s `dispatch: off` carries,
    while every pass refuses (`standing_refusal`); None otherwise. A sensor, as `no_merge_gate_line` is: nothing
    refuses on it, and the pass already refuses."""
    return standing_refusal(project_dir, cfg)["line"]


#: REVIEW-016 F-01: the refusal of a pass that cannot look for the machine's stop file.
MACHINE_STOP_UNREAD = "machine_stop_unread"


def _machine_stop() -> tuple:
    """`(path, None)`, or `(None, why)` when the model registry cannot say where the machine's stop file is."""
    from seldon.core import usage_limit as UL
    try:
        return UL.stop_path(), None
    except (UL.UsageLimitError, OSError, yaml.YAMLError) as exc:
        return None, f"{type(exc).__name__}: {' '.join(str(exc).split())[:400]}"


def machine_stop_path() -> Path | None:
    """SEL-237 (AD-038 ADDENDUM 28): the machine's one stop file (`usage_limit.STOP_FILE` beside the usage-limit
    record), or None when the model registry cannot say where that is (:func:`machine_stop_unread` says why)."""
    return _machine_stop()[0]


def machine_stop_unread() -> str | None:
    """REVIEW-016 F-01: why the machine's stop file cannot be looked for, or None when it can.

    AD-038-R57 has every pass obey that file. One that cannot tell whether he placed it does not go on as if he had
    not (fail-safe defaults, Saltzer and Schroeder 1975): before, a registry that did not validate read as no stop,
    with nothing said, while merges, scheduled gates and release steps went on."""
    return _machine_stop()[1]


def machine_stop_unread_line(why: str) -> str:
    """The one wording of that refusal: the pass, `seldon go` and the release step say it."""
    return (f"the machine's stop file cannot be looked for ({why}); nothing runs until the model registry "
            f"(models/registry.yaml) reads")


def present_stop(project_dir: Path, cfg: dict) -> Path | None:
    """The stop file that stops this project's dispatch now: its own `dispatch.stop_file`, else the machine's
    (:func:`machine_stop_path`), when it exists; else None. Read on every pass, never cached."""
    own = config_path(project_dir, cfg["stop_file"])
    if own.exists():
        return own
    machine = machine_stop_path()
    return machine if machine is not None and machine.exists() else None


def config_path(project_dir: Path, value) -> Path:
    """A path read from the `dispatch:` block, as the file it names (SEL-018, AD-034).

    A relative value is joined to the PRIMARY checkout (`worktree.anchor`), never to `project_dir` as given: the
    operator wrote `standing_band_ref`, `stop_file`, `lease_file`, `lease_dir`, `log_dir` and `cross_repo_root` for the
    checkout they work in, and from a linked worktree each names a sibling or gitignored file that exists only there
    (hazbrief HB-73: `../squiddy/...` joined to a worktree). One STOP file, one lease and one log directory per
    project is AD-034-R8's rule for a file that must be one file across worktrees. An absolute value is left alone.
    """
    p = Path(value)
    return p if p.is_absolute() else WT.anchor(Path(project_dir)) / p


def config_rel(project_dir: Path, path: Path) -> str:
    """`path` (a `config_path` result) as recorded in an event or printed: relative to the primary checkout, which is
    what a reader joins it back to (`part-complete` reads `<primary>/<log_path>`, AD-038-R4)."""
    return str(Path(path).relative_to(WT.anchor(Path(project_dir))))


def resolve_standing_band(project_dir: Path, ref: str) -> int:
    """`controls.yaml#spend.daily_tokens` -> the int that file holds, today.

    A REFERENCE and never a copied number (DN-006 §5): the standing band is the same value the
    spend guard enforces, and a second copy of it in `seldon.yaml` would be a number that drifts
    silently the first time the operator moves the cap.
    """
    if "#" not in ref:
        raise DispatchConfigError(
            f"standing_band_ref {ref!r} is not a reference: expected `<file>#<dotted.path>`")
    rel, dotted = ref.split("#", 1)
    path = config_path(project_dir, rel)
    if not path.is_file():
        raise DispatchConfigError(
            f"standing_band_ref {ref!r} names {rel}, which does not exist (looked for {path}, resolved against "
            f"the primary checkout {WT.anchor(Path(project_dir))})")
    node: Any = WP.parsed_yaml(path.read_text(encoding="utf-8"))
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            raise DispatchConfigError(f"standing_band_ref {ref!r}: {rel} has no {dotted!r}")
        node = node[part]
    if not isinstance(node, int):
        raise DispatchConfigError(
            f"standing_band_ref {ref!r} resolves to {node!r}, which is not an integer token count")
    return node


# ------------------------------------------------------------------ the task file's headers

def _header_value(text: str, name: str) -> str | None:
    """The header's value from the header block (AD-038-R14), the first where it repeats; None where absent.

    A repeat is refused by :func:`static_checks` (`header_repeated`), so the first is only ever read on a file that
    registration refused or that was registered before the rule.
    """
    hits = header_hits(text, name)
    return hits[0][1] if hits else None


def parse_headers(text: str, names=REQUIRED_HEADERS) -> dict:
    """The candidacy headers, as raw values. `None` where the header is absent.

    Reads the same bolded-header lines `seldon cc register` already reads, from the header block
    only (:func:`header_block`, AD-038-R14), and adds nothing to
    the task file format — the opt-in is that a task file carries them, not that it adopts a
    new syntax (DN-006 decision 2). The three `REQUIRED_HEADERS` are always read, required or not,
    because c4, c5 and c9 record their values; `names` adds a project's own (AD-038-R11).
    """
    return {name: _header_value(text, name) for name in dict.fromkeys(REQUIRED_HEADERS + tuple(names))}


def spend_tokens(value: str | None) -> int | None:
    """The Spend header as a token count: 0 for `zero`, the declared ceiling otherwise.

    `None` means the header says something this cannot read, which is a refusal and never a
    zero — a Spend line nobody can parse is the one case where guessing costs money.
    """
    if value is None:
        return None
    # QC-002: an explicit token count wins over the word `zero`. QC-002's own header reads "est. 1.5M tokens ...
    # Zero model calls beyond the session", and zero-first read it as 0 tokens: c4 passed it against the band at
    # 0 and station (c) had no estimate to compute CPI from. Only an unambiguous count (`<n> tokens`, `<n>M`,
    # `<n>K`) outranks `zero`, so an incidental number in a zero header ("DN-005 §5") is not read as a count.
    strict = _STRICT_TOKENS_RE.search(value)
    if strict:
        n = float(strict.group("n").replace(",", "").replace("_", ""))
        return int(n * {"m": 1_000_000, "k": 1_000}.get((strict.group("suffix") or "").lower(), 1))
    if _ZERO_RE.search(value):
        return 0
    m = _TOKENS_RE.search(value)
    if not m:
        return None
    n = float(m.group("n").replace(",", "").replace("_", ""))
    mult = {"m": 1_000_000, "k": 1_000}.get((m.group("suffix") or "").lower(), 1)
    return int(n * mult)


def parse_network(value: str | None) -> dict:
    """The Network header against `NETWORK_GRAMMAR`: `{kind, hosts, error}`.

    `kind` is `none`, `allowlist` or `cadence` when the value parses and `None` when it does
    not, in which case `error` says which part failed and quotes the grammar. `hosts` is the
    parsed allowlist, lower-cased and de-duplicated in order, and empty for the other kinds.
    """
    if value is None:
        return {"kind": None, "hosts": [], "error": f"no Network header; expected {NETWORK_GRAMMAR}"}
    m = _NETWORK_ALLOWLIST_RE.match(value)
    if m:
        raw = m.group("hosts").strip()
        # A sentence-ending period after the last host is prose, not a trailing-dot FQDN.
        raw = raw[:-1] if raw.endswith(".") else raw
        items = [h.strip().strip("`").strip() for h in raw.split(",")]
        if not raw or not any(items):
            return {"kind": None, "hosts": [],
                    "error": f"allowlist names no host; expected {NETWORK_GRAMMAR}"}
        bad = [h for h in items if not _HOSTNAME_RE.match(h.lower())]
        if bad:
            return {"kind": None, "hosts": [],
                    "error": (f"allowlist entries are not exact hostnames: "
                              f"{', '.join(repr(b) for b in bad)}; expected {NETWORK_GRAMMAR}")}
        hosts = list(dict.fromkeys(h.lower() for h in items))
        return {"kind": "allowlist", "hosts": hosts, "error": None}
    if _NETWORK_NONE_RE.search(value):
        return {"kind": "none", "hosts": [], "error": None}
    if _NETWORK_CADENCE_RE.search(value):
        return {"kind": "cadence", "hosts": [], "error": None}
    return {"kind": None, "hosts": [],
            "error": f"Network header {value!r} does not parse; expected {NETWORK_GRAMMAR}"}


def network_declared_none(value: str | None) -> bool:
    """True for the two forms that name no host of their own: `none` and the cadence
    provenance. An allowlist is declared, and passes c5, but is not `none`."""
    return parse_network(value)["kind"] in ("none", "cadence")


def layer_named(value: str | None) -> bool:
    """ADDENDUM_01: the header is present AND names a layer, a tier, or `none`."""
    return value is not None and bool(_LAYER_VALUE_RE.search(value))


def candidacy(task_file: Path, required=REQUIRED_HEADERS) -> dict:
    """Is this task file dispatchable at all, and if not, which header failed.

    A task whose file lacks the headers is **not a candidate** — not "ineligible". The
    distinction is the whole opt-in (DN-006 decision 2): nothing already queued changes
    behaviour when the job is installed, and `status` can say so in one word.

    `required` is the project's `dispatch.candidacy_headers` (AD-038-R11). The headers are read from
    the BASE file only, never from an addendum: an addendum amends what a task does, and a
    candidacy read across several files would need a precedence rule every other reader of the
    headers (registration, the stations' Parts and Premises, the Stop gate) would then have to
    share. A committed file's missing header is repaired by a new task file (`<id>R`).

    SEL-011 (AD-038-R12): the not-a-candidate half of :func:`static_checks`, which is where the checks live, so this
    and registration cannot drift. Kept for its callers that ask only "is it a candidate, and why not".
    """
    s = static_checks(task_file, {"candidacy_headers": tuple(required)})
    return {"candidate": s["candidate"], "reason": s["reason"], "message": s["message"],
            "headers": s["headers"], "model": s["model"]}


# ------------------------------------------------------- SEL-011: the static checks, one function

#: SEL-011 (AD-038-R12): the reason codes of a task file whose `**Parts:**` header is absent or does not parse, and
#: whose `**After:**` header does not parse. Both are registration's own words (`stations.PARTS_REFUSAL`, and the
#: `after_unresolved` registration has refused an unparseable or unresolvable After header with since 2026-09-19);
#: the dispatcher now reads both, so a file registered by any road is held to them.
PARTS_UNDECLARED = "parts_undeclared"
AFTER_UNRESOLVED = "after_unresolved"
SPEND_GRAMMAR = ("`**Spend:** zero` (no model calls) or a token count, e.g. `**Spend:** est. 0.4M tokens` "
                 "(`<n> tokens`, `<n>M`, `<n>K`)")


def _no_header_message(missing: list, required) -> str:
    return (f"the task file carries no {', '.join(f'`**{n}:**`' for n in missing)} header; a dispatchable task "
            f"carries each of {', '.join(required)} (DN-006 decision 2, AD-038-R11: `dispatch.candidacy_headers`). "
            f"The headers are read from this file only: an addendum cannot supply one, so a committed file that "
            f"lacks one is re-filed as a new task file")


def above_band_message(tokens: int, band: int, band_ref: str) -> str:
    """The `above_band` text registration refuses with and the stuck alarm carries (SEL-140, filing `b33fcbdd` items
    1 and 3): both numbers and the band's reference, so a reader learns by how much without opening the task file or
    resolving the band, and whose move it is (AD-038 ADDENDUM 04 section 4a)."""
    return (f"Spend declares {tokens:,} tokens, above the standing band of {band:,} ({band_ref}); the dispatcher never "
            f"launches it while the band stays there. The filer re-files the work within the band, split into tasks "
            f"that each fit; the operator is asked only when it cannot be split under it")


#: The codes only :func:`static_checks` writes. `no_header` and `header_repeated` carry their headers after a colon.
NO_HEADER = "no_header"
LAYER_UNNAMED = "framework_layer_names_no_layer"
MODEL_LOCK_UNREADABLE = "model_lock_unreadable"
MODEL_NOT_IN_LOCK = "model_not_in_lock"


def static_check_codes() -> tuple:
    """Every code :func:`static_checks` can return, without the headers some carry after a colon.

    The stuck alarm counts a file that fails a check under its code (`commands.dispatch._stuck_refusals`, SEL-343), so
    `dispatch.stuck_after_passes_by_criterion` takes each of these as a key (REVIEW-025 F-07). A code added to a check is
    added here; `tests/test_sel355_a_reading_agrees_with_the_one_beside_it.py` reads the checks and is red without it."""
    from seldon.core import stations as S
    return (SOURCE_FILE_MISSING, HEADER_REPEATED, REPLY_UNPARSABLE, KIND_UNPARSABLE, DISPATCH_UNPARSABLE, NO_HEADER,
            LAYER_UNNAMED, "spend_unreadable", "above_band", "network_undeclared", "concurrency_undeclared",
            MODEL_LOCK_UNREADABLE, MODEL_NOT_IN_LOCK, PARTS_UNDECLARED, S.CHECK_NEEDS_SHELL, AFTER_UNRESOLVED,
            ANSWERS_UNRESOLVED, RF.FOUND_IN_UNPARSABLE)


def static_checks(task_file: Path, cfg: dict | None, project_dir: Path | None = None,
                  config: dict | None = None, registration: bool = False, band: int | None = None) -> dict:
    """Every candidacy check that reads only the task file and the project's configuration (SEL-011, AD-038-R12).

    The ONE function `evaluate` and `seldon cc register` both call, so a file registration accepts is a file the
    dispatcher can run, refused on the same reason code with the same grammar. Before it, registration applied Parts,
    the Model lock and the After grammar while the dispatcher applied the headers, Spend, Network and Exclusive/Touches,
    and a file could pass the first and sit unlaunched at the second with nothing said (SEL-010, SEL-010R, squiddy
    SQ-088 and SQ-091, Issue 9965fbed). What depends on live state stays at the dispatcher: the band (c4's comparison),
    the tree (c7), the lease and claims (c6), worktrees (c11), disk (c12), premises (c13), waits (c2, c17, c18).

    Args:
        task_file: The task's base file. Addenda are never read (AD-038-R11).
        cfg: The project's validated `dispatch:` block, or None for a project with no dispatcher, in which case the
            dispatcher's own checks (headers, Framework layer, Spend, Network, Exclusive/Touches) do not apply and
            only those registration has always applied do (Model lock, Parts, After).
        project_dir: The project root, for the Parts gate's baseline. Without it the Parts check is skipped.
        config: The project's parsed seldon.yaml, for the Parts gate (`qc.parts_baseline`). Read from
            `project_dir` when omitted.
        registration: True from `seldon cc register` only. It adds the one check that is registration's alone,
            `check_needs_shell` (SEL-110, AD-037-R24 as amended; SEL-146: in every project, with or without a
            `qc.parts_baseline`, and without `project_dir`): the dispatcher never re-reads a registered task for it, since
            a registered spec cannot be corrected (AD-038-R48) and refusing it there would strand the task.
        band: The standing band as registration resolved it a moment ago (SEL-140, AD-038 ADDENDUM 04 section 4a).
            With `registration`, a declared Spend above it fails as `above_band`. The pass never passes it: there c4
            compares against the band the pass resolved, so a band that moves after registration is still caught.

    Returns:
        `{candidate, reason, message, headers, model, tokens, network, concurrency, failures}`. `failures` is every
        failed check, in the dispatcher's order, as `{code, message}`, with `unreadable: True` on one that could not be
        made because the project's configuration or the model lock could not be read; registration refuses on any. `candidate` and
        `reason` are the dispatcher's not-a-candidate verdict, the first failure that is not one of c4, c5 or c10:
        Spend, Network and Exclusive/Touches stay criteria at the dispatcher, so a candidate refused on one of them
        keeps its refusal line and its `dispatch_stuck` alarm. `tokens`, `network` and `concurrency` are the parsed
        values c4, c5 and c10 record.
    """
    out = {"candidate": True, "reason": None, "message": None, "headers": {}, "model": None,
           "tokens": None, "network": None, "concurrency": None, "failures": []}
    if not task_file.is_file():
        msg = f"the task file {task_file} does not exist"
        return {**out, "candidate": False, "reason": SOURCE_FILE_MISSING, "message": msg,
                "failures": [{"code": SOURCE_FILE_MISSING, "message": msg}]}
    text = task_file.read_text(encoding="utf-8", errors="surrogateescape")
    out["kind"], out["dispatch"] = KIND_TASK, parse_dispatch(None)
    # SEL-023 Part A (AD-036-R17): a filing is a report, not a task. It is never a candidate, and of the other headers
    # it sets only `Reply wanted` is read (SEL-284); the rest are ignored, not refused: a report of an experience has
    # no Spend, Parts or Model to check.
    kind = parse_kind(_header_value(text, HEADER_KIND))
    if kind["kind"] == KIND_FILING:
        failures = repeated_headers(text, (HEADER_KIND, HEADER_REPLY))
        reply = parse_reply(_header_value(text, HEADER_REPLY))
        if reply["error"]:
            failures.append({"code": REPLY_UNPARSABLE, "message": reply["error"]})
        return {**out, "kind": KIND_FILING, "candidate": False, "reason": FILING_REASON, "message": FILING_MESSAGE,
                "failures": failures}
    criteria_codes = set()
    # AD-038-R14: every header these checks read is read from the header block, once. A header the block carries
    # twice is refused rather than resolved by order: which one the author meant is not the reader's to guess.
    read = ((tuple(cfg.get("candidacy_headers", REQUIRED_HEADERS)) + REQUIRED_HEADERS + CONCURRENCY_HEADERS
             if cfg is not None else ()) + (HEADER_AFTER, HEADER_ANSWERS, RF.HEADER_FOUND_IN, HEADER_KIND,
                                            HEADER_DISPATCH))
    failures = repeated_headers(text, read)
    if kind["kind"] is None:
        failures.append({"code": KIND_UNPARSABLE, "message": kind["error"]})
    # SEL-023 Part B (AD-038-R19): who launches it. A hand task registers, and is never the dispatcher's candidate.
    out["dispatch"] = parse_dispatch(_header_value(text, HEADER_DISPATCH))
    if out["dispatch"]["error"]:
        failures.append({"code": DISPATCH_UNPARSABLE, "message": out["dispatch"]["error"]})
    if cfg is not None:
        required = cfg.get("candidacy_headers", REQUIRED_HEADERS)
        headers = parse_headers(text, required)
        out["headers"] = headers
        missing = [n for n in required if headers[n] is None]
        if missing:
            failures.append({"code": f"{NO_HEADER}:{','.join(missing)}",
                             "message": _no_header_message(missing, required)})
        if HEADER_LAYER in required and headers[HEADER_LAYER] is not None and not layer_named(headers[HEADER_LAYER]):
            failures.append({"code": LAYER_UNNAMED,
                             "message": (f"`**{HEADER_LAYER}:**` {headers[HEADER_LAYER]!r} names no layer; "
                                         f"expected {LAYER_GRAMMAR}")})
        if headers[HEADER_SPEND] is not None:
            out["tokens"] = spend_tokens(headers[HEADER_SPEND])
            if out["tokens"] is None:
                failures.append({"code": "spend_unreadable",
                                 "message": (f"Spend header {headers[HEADER_SPEND]!r} names neither `zero` nor a "
                                             f"token count; expected {SPEND_GRAMMAR}")})
                criteria_codes.add("spend_unreadable")
            elif registration and band is not None and out["tokens"] > band:
                # SEL-140 (filing b33fcbdd item 1): no later pass can clear it (Spend is read from this file only,
                # AD-038-R11), so it is refused where it is first known, as SEL-011 moved its three siblings here.
                failures.append({"code": "above_band",
                                 "message": above_band_message(out["tokens"], band, cfg["standing_band_ref"])})
                criteria_codes.add("above_band")
        if headers[HEADER_NETWORK] is not None:
            out["network"] = parse_network(headers[HEADER_NETWORK])
            if out["network"]["error"]:
                failures.append({"code": "network_undeclared", "message": out["network"]["error"]})
                criteria_codes.add("network_undeclared")
        raw = parse_concurrency_headers(text)
        out["concurrency"] = parse_concurrency(raw[HEADER_EXCLUSIVE], raw[HEADER_TOUCHES],
                                               cfg.get("resources") or {},
                                               optimistic=cfg.get("concurrency") == "optimistic")
        if out["concurrency"]["error"]:
            failures.append({"code": "concurrency_undeclared", "message": out["concurrency"]["error"]})
            criteria_codes.add("concurrency_undeclared")
    # AD-035 R5: a `**Model:**` header or a code-block `--model` naming an id the lock does not hold.
    try:
        out["model"] = models.check_task_models(text)
    except models.ModelsError as exc:
        out["model"] = {"errors": [str(exc)]}
        failures.append({"code": MODEL_LOCK_UNREADABLE, "message": f"the model lock cannot be read ({exc})",
                         "unreadable": True})
    else:
        if not out["model"]["ok"]:
            failures.append({"code": MODEL_NOT_IN_LOCK, "message": "; ".join(out["model"]["errors"])})
    # AD-037-R6 (c): the Parts gate, under the project's baseline exactly as registration has applied it since QC-002.
    if project_dir is not None:
        from seldon.core import stations as S
        unreadable = {}
        try:
            if config is None:
                path = Path(project_dir) / "seldon.yaml"
                config = (WP.parsed_yaml(path.read_text(encoding="utf-8")) if path.is_file() else {}) or {}
            refusal = S.parts_registration_refusal(task_file, Path(project_dir), config)
        except (OSError, yaml.YAMLError) as exc:
            # Fail closed, like c14: a gate that cannot be evaluated does not pass the file.
            refusal = f"{S.PARTS_REFUSAL}: the Parts gate cannot be evaluated ({exc})"
            unreadable = {"unreadable": True}
        if refusal:
            failures.append({"code": PARTS_UNDECLARED,
                             "message": refusal.removeprefix(f"{S.PARTS_REFUSAL}: "), **unreadable})
    # SEL-146 (REVIEW-013 F-02, AD-037-R24 as amended): a check that needs a shell, refused at registration in every
    # project. It is its own check, not the Parts gate's, which returns first where no `qc.parts_baseline` is named.
    if registration:
        from seldon.core import stations as S
        shell = S.checks_registration_refusal(text)
        if shell:
            failures.append({"code": S.CHECK_NEEDS_SHELL, "message": shell.removeprefix(f"{S.CHECK_NEEDS_SHELL}: ")})
    after = parse_after(_header_value(text, HEADER_AFTER))
    if after["kind"] is None:
        failures.append({"code": AFTER_UNRESOLVED, "message": after["error"]})
    answers = parse_answers(_header_value(text, HEADER_ANSWERS))
    if answers["kind"] is None:
        failures.append({"code": ANSWERS_UNRESOLVED, "message": answers["error"]})
    # SEL-021 (factory F-011): the optional `**Found in:**` header names the review finding a task fixes. Its grammar
    # is read here, with the other static checks, so registration and the dispatcher refuse the same file.
    found_in = RF.parse_found_in_header(_header_value(text, RF.HEADER_FOUND_IN))
    if found_in["kind"] is None:
        failures.append({"code": RF.FOUND_IN_UNPARSABLE, "message": found_in["error"]})
    out["failures"] = failures
    blocking = [f for f in failures if f["code"] not in criteria_codes]
    if blocking:
        out.update(candidate=False, reason=blocking[0]["code"], message=blocking[0]["message"])
    elif out["dispatch"]["mode"] == DISPATCH_HAND:
        out.update(candidate=False, reason=DISPATCH_HAND_REASON, message=hand_message(out["dispatch"]["launcher"]))
    return out


def static_refusal(failures: list) -> str | None:
    """The registration refusal text for :func:`static_checks`'s failures: one `<code>: <message>` per failure, so an
    author with three wrong headers learns all three in one turn (SEL-010 had three). None when there are none."""
    if not failures:
        return None
    return "; ".join(f"{f['code']}: {f['message']}" for f in failures) + "."


# ------------------------------------------------------------------------- the addendum scan

def addenda_for(task_file: Path) -> list[Path]:
    return sorted(task_file.parent.glob(f"{task_file.stem}_ADDENDUM*.md"))


def addenda_on(project_dir: Path, ref: str, source_file: str) -> list[str]:
    """The addenda of the task at `source_file` in the commit `ref`, as project-relative paths: `addenda_for`, read
    from git rather than from a working tree. Raises `RuntimeError` when git cannot read the ref."""
    folder, stem = Path(source_file).parent.as_posix(), Path(source_file).stem
    r = git(project_dir, "ls-tree", "--name-only", "-z", ref, f"{folder}/")
    if r.returncode != 0:
        raise RuntimeError(f"git ls-tree {ref}: {r.stderr.strip()[:200]}")
    return sorted(p for p in r.stdout.split("\0")
                  if Path(p).name.startswith(f"{stem}_ADDENDUM") and p.endswith(".md"))


def addenda_not_given(project_dir: Path, events: list, finish: dict, main: str) -> list[str]:
    """SEL-287 (AD-038-R60): the task's addenda on `main` that the launch this finish ends never gave its session.

    Given is what `dispatch_launched` listed (`criteria.c3.addenda`), and what the commit its worktree was cut from
    held: an addendum filed between the pass's look and the cut is in the session's tree (factory FAC-482's was read).
    A session's own addendum is left out: one its branch wrote (`merge.addenda_written`), or one it filed on main,
    whose commit names it (`filing.FILED_BY_SESSION`). Raises when the launch or git cannot be read.
    """
    on_main = addenda_on(project_dir, main, finish["source_file"])
    if not on_main:
        return []
    child = finish.get("child_session_id")
    launch, base = None, finish.get("base")
    for e in events:
        p = e.get("payload") or {}
        if not child or p.get("child_session_id") != child:
            continue
        if e.get("event_type") == EVENT_LAUNCHED:
            launch = p
        elif e.get("event_type") == "dispatch_worktree_named":
            base = p.get("base") or base
    if launch is None:
        raise LookupError(f"no dispatch_launched on record for session {child}")
    given = set((launch.get("criteria") or {}).get("c3", {}).get("addenda") or [])
    if base:
        given |= {Path(p).name for p in addenda_on(project_dir, base, finish["source_file"])}
    own = set((finish.get("merge") or {}).get("addenda_written") or [])
    return [p for p in on_main if Path(p).name not in given and p not in own
            and _filed_by_session(project_dir, main, p) != child]


def _filed_by_session(project_dir: Path, ref: str, path: str) -> str | None:
    """The session the commit that added `path` says filed it (its `filing.FILED_BY_SESSION` trailer), or None."""
    from seldon.core.filing import FILED_BY_SESSION
    r = git(project_dir, "log", "-1", "--diff-filter=A",
            f"--format=%(trailers:key={FILED_BY_SESSION},valueonly)", ref, "--", path)
    return r.stdout.strip() or None


def superseding_addendum(task_file: Path) -> Path | None:
    """The first sibling addendum carrying the supersession marker in its first ten lines."""
    for path in addenda_for(task_file):
        head = path.read_text(encoding="utf-8", errors="surrogateescape").splitlines()
        for line in head[:MARKER_WINDOW_LINES]:
            # SEARCH, not match: every Status line in the surveyed repository sits after a
            # `**Date:** ...` on the same line, so an anchored pattern reads none of them.
            if SUPERSEDED_RE.search(line):
                return path
    return None


# --------------------------------------------------------------------------------- git state

def git(project_dir: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=project_dir, capture_output=True, text=True)


def _branch_read(project_dir: Path) -> subprocess.CompletedProcess:
    """`git rev-parse --abbrev-ref HEAD`: `tree_state`'s first question, and the only one `current_branch` asks."""
    return git(project_dir, "rev-parse", "--abbrev-ref", "HEAD")


def current_branch(project_dir: Path) -> str:
    """The checked-out branch (`HEAD` when detached), exactly `tree_state(project_dir)["branch"]`, without the status.

    SEL-245 (AD-041 seam 14, the workspace port's second slice; plan item 14): seven sites compare only the branch with
    the configured one (`_reconcile`, `_record_own_lines`, `_record_journals`, `_push`, `_commit_shared`, `_merge`,
    `commit_journal_append`). Through `tree_state` each also ran a `git status --porcelain` it discarded: about 26 ms
    a call, nine in a launching pass (`docs/evidence/seam14_branch_only_reads/`). The answer is the same in every
    state, a failed read included: `tree_state`'s `branch` is this call's stdout, stripped, whatever its exit code.
    Pinned by `tests/test_seam14_branch_only_sites_read_the_branch_alone.py`. A caller that needs `dirty` keeps
    `tree_state`. (`seldon.core.adopt.current_branch` is a different question: it answers `None` off a branch.)
    """
    return _branch_read(project_dir).stdout.strip()


@STEPS.timed()
def tree_state(project_dir: Path, exclude=()) -> dict:
    """`{branch, dirty, dirty_paths}` — c7's raw material, recorded as values.

    DN-006 decision 2 asks every criterion to be recorded as a value rather than a boolean
    summary, and this is the criterion where the value matters most: "the tree was dirty" is
    not actionable and "the tree was dirty on these three paths" is. A caller that needs only
    the branch asks `current_branch` (SEL-245).
    """
    rev = _branch_read(project_dir)
    branch = rev.stdout.strip()
    # `--no-optional-locks`: git(1) documents it for exactly this caller, a process that runs
    # `git status` in the background of a checkout someone else is working in. Without it the
    # status takes `index.lock` to refresh the index, and a session's own `git commit` in the
    # same instant fails on the lock.
    #
    # NOT `.strip()` on the porcelain output. Every line is `XY PATH` with X and Y each
    # possibly a space, so an unstaged modification is `" M path"` — and stripping the whole
    # blob removes the leading space of the FIRST line only, after which `ln[3:]` eats the
    # first character of that one path and no other. Found by running the dry pass and reading
    # `LAUDE.md` in the criteria vector; a defect that corrupts exactly one entry of a
    # diagnostic list is one no amount of staring at the code finds.
    status = git(project_dir, "--no-optional-locks", "status", "--porcelain")
    # A git call that FAILED is a failed read, not a clean tree and not a dirty one. Before
    # ai-readiness-kg/cc_tasks/2026-10-09_main_green_dispatch_stuck_without_a_path.md decision 3
    # the return codes were not looked at, so a failed status read as "no paths" and a failed
    # rev-parse as a wrong branch, and c7 reported either as `dirty_tree`.
    failed = [(name, r) for name, r in (("rev-parse", rev), ("status", status))
              if r.returncode != 0]
    if failed:
        name, r = failed[0]
        return {"branch": branch, "dirty": False, "dirty_paths": [], "dirty_count": 0,
                "read_error": f"git {name} exited {r.returncode}: "
                              f"{(r.stderr or '').strip()[:200]}"}
    porcelain = status.stdout
    paths = [ln[3:] for ln in porcelain.split("\n") if ln.strip()]
    # SEL-004 decision 5: a shared append-only file (a spend ledger) that worktree sessions
    # append to in the PRIMARY checkout is not dirt the pass waits on; the pass commits it.
    if exclude:
        paths = [p for p in paths if p not in set(exclude)]
    return {"branch": branch, "dirty": bool(paths), "dirty_paths": paths[:20],
            "dirty_count": len(paths)}


def stage(project_dir: Path, paths: list) -> subprocess.CompletedProcess:
    """`git add` exactly these paths. Never `-A`.

    A dispatcher that staged the whole tree would commit whatever else happened to be lying in
    the checkout, under a message saying it created a task file.
    """
    return git(project_dir, "add", "--", *[str(p) for p in paths])


def _project_config(project_dir: Path) -> dict:
    """The project's parsed seldon.yaml, `{}` when it has none (a scaffold or a bare repository)."""
    path = Path(project_dir) / "seldon.yaml"
    return (WP.parsed_yaml(path.read_text(encoding="utf-8")) if path.is_file() else {}) or {}


def commit_paths(project_dir: Path, paths: list, message: str, deletions: tuple = ()) -> dict:
    """Commit exactly these paths, and report what happened as values.

    **Why the dispatcher commits at all.** DN-006 decision 8 says the rendered task "flows
    through decisions 2 to 5 like any other task" — and decision 2's c1 requires the task file
    to be git-tracked while c7 requires the working tree to be clean. A rendered file that is
    never committed fails both, forever, for every task in the queue: the cadence would create
    January's cycle and then wedge the dispatcher until a person came and committed it, which
    is the exact latency this whole mechanism exists to remove. The commit is entailed by
    decision 8, not added to it; DN-006 ADDENDUM_02 records that the note does not say so.

    Pathspec-limited (`git commit -- <paths>`), so a tree that is dirty for some other reason
    keeps its other changes and this commit contains only what the cadence wrote. This function
    does not push; the pass pushes separately (`push_if_ahead`), after every commit it makes
    and on every pass that finds the branch still ahead
    (`ai-readiness-kg/cc_tasks/2026-09-16_dispatcher_commits_its_record.md` decision 2).

    **A held index is waited for** (SEL-153, as a filing's commit waits since SEL-149). The add, the `rm --cached`,
    the commit and the unstage after a refused commit each run through `filing.git_index_waiting`: a write that
    fails only because another git writer holds `index.lock` is tried again, backing off, for up to the project's
    `filings.index_lock_wait_s` (one bound for both writers of one index). Any other failure returns at once. Before
    this, factory's record commit failed `git_add_failed` at once on a filer's lock (dispatch log line 9775) and
    its store lines waited for a later pass. The filing lock is deliberately not taken (a filing holds it ~65 s).
    """
    # Imported here: `filing` imports this module at its top.
    from seldon.core import filing as F
    wait_s = F.settings(_project_config(project_dir))["index_lock_wait_s"]

    def run(*args: str):
        return F.git_index_waiting(project_dir, *args, wait_s=wait_s)

    # A path the project ignores is dropped rather than staged: `git add` on an ignored path
    # is an error, and it would abort a commit for a file the project has deliberately said it
    # does not track (a test project ignores its event store; the real one tracks it). What is
    # skipped is reported, so the difference is visible rather than assumed.
    #
    # `deletions` (SEL-066, factory 7647be0f): paths the CALLER has established git tracks and the working tree has
    # deleted. They are staged with `git rm --cached` and committed in the same pathspec-limited commit, so a move is
    # one commit. Only a caller that checked them passes any: every other caller's absent path is still skipped.
    wanted = [str(p) for p in paths]
    gone = [str(p) for p in deletions if str(p) in wanted]
    keep = [p for p in wanted
            if p not in gone and (Path(project_dir) / p).exists()
            and git(project_dir, "check-ignore", "-q", "--", p).returncode != 0]
    skipped = [p for p in wanted if p not in keep and p not in gone]
    if not keep and not gone:
        return {"committed": False, "reason": "nothing_to_commit", "skipped": skipped}
    added = run("add", "--", *keep) if keep else None   # `stage`, waiting for a held index
    if added is None or added.returncode == 0:
        if gone:
            added = run("rm", "--cached", "-q", "--ignore-unmatch", "--", *gone)
    keep = keep + gone
    if added.returncode != 0:
        return {"committed": False, "reason": "git_add_failed", "stderr": added.stderr.strip(),
                "skipped": skipped}
    done = run("commit", "-m", message, "--", *keep)
    if done.returncode != 0:
        # Unstage what this call staged: a refused commit (a hook) must leave the index as it found
        # it, or the next commit anyone makes carries these paths under its own message.
        run("reset", "-q", "--", *keep)
        return {"committed": False, "reason": "git_commit_failed",
                "stderr": (done.stderr or done.stdout).strip(), "skipped": skipped}
    head = git(project_dir, "rev-parse", "--short", "HEAD").stdout.strip()
    return {"committed": True, "reason": None, "commit": head, "message": message,
            "committed_paths": keep, "skipped": skipped}


def appended_events(project_dir: Path, store_rel: str) -> dict:
    """The events appended to the tracked store since HEAD, whoever wrote them.

    The store's commit precondition since AD-038-R1 retired the actor allowlist (FRICTION-001
    Part A): what qualifies a line is that the change is an append, never who wrote it. Checked against
    HEAD's blob: the working copy must begin with HEAD's bytes, and every appended line must
    parse. Returns `{ok, reason, events}` with `reason` one of `None`, `clean`, `untracked`,
    `not_append_only`, `unparseable`; never raises on a state.
    """
    path = Path(project_dir) / store_rel
    if not path.is_file() or not is_tracked(Path(project_dir), path):
        return {"ok": False, "reason": "untracked", "events": []}
    head = subprocess.run(["git", "show", f"HEAD:{store_rel}"], cwd=project_dir,
                          capture_output=True)
    if head.returncode != 0:
        return {"ok": False, "reason": "untracked", "events": []}
    work = path.read_bytes()
    if work == head.stdout:
        return {"ok": False, "reason": "clean", "events": []}
    if not work.startswith(head.stdout):
        return {"ok": False, "reason": "not_append_only", "events": []}
    events = []
    for raw in work[len(head.stdout):].decode("utf-8").splitlines():
        if not raw.strip():
            continue
        try:
            events.append(json.loads(raw))
        except json.JSONDecodeError:
            return {"ok": False, "reason": "unparseable", "events": events}
    return {"ok": True, "reason": None, "events": events}


def push_if_ahead(project_dir: Path) -> dict:
    """Push the current branch when it is ahead of its upstream; otherwise do nothing.

    Decision 2 of the same task: the dispatcher pushes what it commits, and a failed push is
    retried by the next pass whenever the branch is still ahead. "Ahead" is read from git
    (`rev-list --count @{u}..HEAD`), never remembered, so the retry needs no state of its own.
    Returns `{pushed, reason, ahead, stderr?}`; `reason` is `None`, `up_to_date`,
    `no_upstream` or `push_failed`. Never raises: an offline machine is an ordinary state.
    """
    count = git(project_dir, "rev-list", "--count", "@{u}..HEAD")
    if count.returncode != 0:
        return {"pushed": False, "reason": "no_upstream", "ahead": None,
                "stderr": count.stderr.strip()}
    ahead = int(count.stdout.strip() or 0)
    if ahead == 0:
        return {"pushed": False, "reason": "up_to_date", "ahead": 0}
    # `GIT_TERMINAL_PROMPT=0`: a launchd pass has no terminal, and a credential prompt would
    # hang the pass until the next one collided with its lease.
    done = subprocess.run(["git", "push", "--quiet"], cwd=project_dir, capture_output=True,
                          text=True, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if done.returncode != 0:
        return {"pushed": False, "reason": "push_failed", "ahead": ahead,
                "stderr": (done.stderr or done.stdout).strip()}
    return {"pushed": True, "reason": None, "ahead": ahead}


# ------------------------------------------------------- a cross-repo task's other repositories (DISP-004R)

#: The header that names the repositories a task works in, and its L4 clause (commit, merge, push) where they are.
HEADER_REPO = "Repo"

#: Where a bare repository name in the Repo line is looked for: `dispatch.cross_repo_root`, relative to the project.
#: Every governed repository is a sibling checkout of seldon's (`seldon.yaml prior_art.internal_roots` reads them
#: the same way), so the default is the project's parent directory.
CROSS_REPO_ROOT_DEFAULT = ".."

#: The branch a named repository must be on for its push (`dispatch.cross_repo_branch`). Sessions commit on a
#: sibling's main by path (AD-036-R12); a sibling on another branch is someone's work in progress, never pushed.
CROSS_REPO_BRANCH_DEFAULT = "main"

#: The L4 clause: from `L4:` to the end of its sentence (a period followed by whitespace or the end of the value).
_L4_RE = re.compile(r"\bL4\s*:(?P<clause>.*?)(?:\.(?=\s)|\.?$)", re.S)
#: A clause segment that quantifies over every repository the line names ("in all three", "in every repo touched").
_EVERY_RE = re.compile(r"\b(?:every|all|each|both)\b", re.I)
_PUSH_RE = re.compile(r"\bpush", re.I)
#: A bare word that may be a sibling checkout's directory name.
_REPO_WORD_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*")
#: An absolute path, as the Repo lines write cross-repo targets (`/Users/brock/GitHub/arnold`).
_ABS_PATH_RE = re.compile(r"(?<![\w.])/[^\s`'\"(),;]+")


def _is_checkout(path: Path) -> bool:
    return (path / ".git").exists()


def _named_repos(text: str, root: Path) -> list:
    """The git checkouts `text` names, in order of first mention: absolute paths, and bare words that are the
    directory name of a checkout under `root`. A word that names no checkout is prose and is ignored."""
    hits = []
    for m in _ABS_PATH_RE.finditer(text):
        path = Path(m.group(0).rstrip(".:"))
        if _is_checkout(path):
            hits.append((m.start(), path.resolve()))
    for m in _REPO_WORD_RE.finditer(text):
        word = m.group(0).rstrip(".")
        if word and _is_checkout(root / word):
            hits.append((m.start(), (root / word).resolve()))
    out = []
    for _, path in sorted(hits, key=lambda h: h[0]):
        if path not in out:
            out.append(path)
    return out


def repo_push_targets(value: str | None, project_dir: Path, root: Path) -> list:
    """The OTHER repositories whose main a task's `**Repo:**` line says to push (AD-034-R12), as resolved paths.

    The line is prose (`seldon (primary); squiddy and ai-readiness-kg (...). L4: commit, merge, push in all three.`),
    so the reading is deliberately narrow, and what it cannot read pushes nothing:

    * only the `L4:` clause decides, up to the end of its sentence, and within it only the `;`-separated segments
      that say `push` (`push in squiddy; the hazbrief graph release commits in hazbrief-mcp` pushes squiddy alone);
    * a push segment that names repositories pushes those;
    * a push segment that names none pushes every repository the line names up to the end of the L4 clause, and only
      when it quantifies (`all`, `every`, `each`, `both`); a bare `L4: commit, merge, push.` is the primary's alone,
      so a repository the line names as evidence ("read only") is never pushed by it, and neither is one named in
      a sentence after the clause;
    * "every repo touched" is read at the finish, where a named repository whose HEAD did not move is not pushed;
    * the project itself is left out: its own main is pushed by the dispatcher as before.
    """
    if not value:
        return []
    m = _L4_RE.search(value)
    if m is None:
        return []
    segments = [s for s in m.group("clause").split(";") if _PUSH_RE.search(s)]
    named = []
    for seg in segments:
        named += _named_repos(seg, root)
    if not named and any(_EVERY_RE.search(seg) for seg in segments):
        named = _named_repos(value[:m.end()], root)
    own = Path(project_dir).resolve()
    out = []
    for path in named:
        if path != own and path not in out:
            out.append(path)
    return out


def cross_repo_launch(project_dir: Path, cfg: dict, task_text: str) -> list:
    """At launch: each repository the task's Repo line says to push, with its HEAD now, for the finish to compare.
    `[{"repo": <path>, "head_at_launch": <sha or None>}]`; empty for a task that names no other repository."""
    root = config_path(project_dir, cfg["cross_repo_root"]).resolve()
    return [{"repo": str(path), "head_at_launch": WT.rev(path, "HEAD")}
            for path in repo_push_targets(_header_value(task_text, HEADER_REPO), project_dir, root)]


#: A cross-repo push reading's `push` values that are not a success and not "nothing to do": each one alarms.
CROSS_REPO_REFUSALS = ("missing", "read_error", "wrong_branch", "dirty_tree", "no_upstream", "push_failed")


def push_cross_repo(entry: dict, branch: str) -> dict:
    """At a merged finish: push one named repository's main when its HEAD moved since launch and its tree is clean.

    Returns the entry with `head_at_finish` and `push`: `unmoved` (nothing this session did there), `pushed`,
    `up_to_date`, or one of `CROSS_REPO_REFUSALS`. A dirty tree refuses the push, as c7 refuses a dispatch: what is
    uncommitted there is someone's work in progress, and pushing past it would publish a main nobody has looked at
    whole. Never raises (an offline machine is an ordinary state, as in `push_if_ahead`)."""
    repo = Path(entry["repo"])
    out = {"repo": entry["repo"], "head_at_launch": entry.get("head_at_launch")}
    if not _is_checkout(repo):
        return {**out, "head_at_finish": None, "push": "missing"}
    head = WT.rev(repo, "HEAD")
    out["head_at_finish"] = head
    if head == entry.get("head_at_launch"):
        return {**out, "push": "unmoved"}
    state = tree_state(repo)
    if state.get("read_error"):
        return {**out, "push": "read_error", "error": state["read_error"]}
    if state["branch"] != branch:
        return {**out, "push": "wrong_branch", "branch": state["branch"]}
    if state["dirty"]:
        return {**out, "push": "dirty_tree", "dirty_paths": state["dirty_paths"][:10],
                "dirty_count": state["dirty_count"]}
    pushed = push_if_ahead(repo)
    if pushed["pushed"]:
        return {**out, "push": "pushed", "ahead": pushed["ahead"]}
    res = {**out, "push": pushed["reason"], "ahead": pushed["ahead"]}
    if pushed.get("stderr"):
        res["stderr"] = pushed["stderr"][:500]
    return res


def lease_is_held(project_dir: Path, cfg: dict) -> bool:
    """Is a dispatcher pass — and therefore possibly a dispatched session — working here?

    Read from the lease's RECORD plus PID liveness, never from age: the DD-022 orphan rule,
    which `reap_lease` already follows. A stale body naming a dead PID is not a held lease.
    """
    body = read_lease(config_path(project_dir, cfg["lease_file"]))
    if not body or body.get("holder") is None:
        return False
    pid = body.get("pid")
    return not isinstance(pid, int) or pid_alive(pid)


def commit_journal_append(project_dir: Path, config: dict, by: str, actor: str = "desktop") -> dict:
    """Commit the lines `by` just appended to the tracked event store, path-scoped.

    ADDENDUM_01 decision 6a to
    `ai-readiness-kg/cc_tasks/2026-09-19_seldon_hygiene_superseded_cadence_after.md`.

    **What it closes.** `seldon cc register` has committed its own footprint since
    `2026-09-18_registration_commits`, for a reason that is not special to registration: the
    event store is a TRACKED file in this project, and a write to it that nobody commits keeps
    c7 false for the WHOLE queue — not for the task that was touched, for every task behind it.
    Every other MCP write tool appends to the same file and committed nothing. `_record_own_lines`
    then refuses the file, by name, as "not dispatcher-only (also written by desktop)".

    **Deferred, never forced.** Nothing is committed while a lease is held: a `git commit`
    beside a working dispatched session is DD-019's class and an `index.lock` collision
    besides. The next pass that holds the lease reconciles what it finds (AD-038-R1). Nothing is
    committed either when the project has no `dispatch:` block (the dispatcher is opt-in per
    project and this is its hygiene), or when the store is untracked or not append-only. The
    lines may be anyone's: with no lease held no session is working here, which is the DD-019
    guard the retired actor allowlist stood for.

    Returns:
        `{committed, reason, ...}` — `reason` one of `None`, `no_dispatch_block`,
        `lease_held`, `wrong_branch`, or whatever `appended_events` / `commit_paths`
        reported. **Never raises**: a tool that did its work must not fail on its bookkeeping.
    """
    from seldon.core.events import store_in_tree, store_relpath
    if not store_in_tree(Path(project_dir), config):
        # SEL-096 (AD-040-R1): the store is in git's common directory, not the tree: no line of it is ever committed.
        return {"committed": False, "reason": "store_not_in_tree"}
    try:
        cfg = load_dispatch_config(Path(project_dir), config)
    except (DispatchConfigError, OSError):
        return {"committed": False, "reason": "no_dispatch_block"}
    store = store_relpath(config)
    if lease_is_held(project_dir, cfg):
        return {"committed": False, "reason": "lease_held"}
    if current_branch(project_dir) != cfg["branch"]:
        return {"committed": False, "reason": "wrong_branch"}
    own = appended_events(Path(project_dir), store)
    if not own["ok"]:
        return {"committed": False, "reason": own["reason"]}
    types = list(dict.fromkeys(e.get("event_type") for e in own["events"]))
    ids = list(dict.fromkeys(
        str(pl.get("task_id") or pl.get("artifact_id") or pl.get("id"))[:8]
        for pl in ((e.get("payload") or {}) for e in own["events"])
        if pl.get("task_id") or pl.get("artifact_id") or pl.get("id")))
    message = (f"{actor}: {', '.join(types)} {', '.join(ids) or '-'} — "
               f"{len(own['events'])} line(s) written by {by}")
    return commit_paths(Path(project_dir), [store], message)


# ------------------------------------------------------------------- the stuck-queue alarm

def stuck_state_path(project_dir: Path, cfg: dict) -> Path:
    """Where the streaks are kept: `$SELDON_DISPATCH_STUCK_STATE` when set, else beside the
    lease. The one place the path is computed, so a reader and a writer cannot disagree."""
    override = os.environ.get(STUCK_STATE_ENV)
    if override:
        return Path(override).expanduser()
    return config_path(project_dir, cfg["lease_file"]).parent / STUCK_STATE_FILE


def read_stuck_state(project_dir: Path, cfg: dict) -> dict:
    path = stuck_state_path(project_dir, cfg)
    if not path.is_file():
        return {}
    try:
        body = json.loads(path.read_text(encoding="utf-8") or "{}")
    except json.JSONDecodeError:
        # A corrupt streak file re-arms the alarm rather than silencing it: the failure
        # direction of a staleness alarm must be "tell them again", never "stay quiet".
        return {}
    return body if isinstance(body, dict) else {}


def write_stuck_state(project_dir: Path, cfg: dict, state: dict) -> None:
    path = stuck_state_path(project_dir, cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def held_state_path(project_dir: Path, cfg: dict) -> Path:
    """Where the held rings are kept (SEL-052): `$SELDON_DISPATCH_HELD_STATE` when set, else beside the lease."""
    override = os.environ.get(HELD_STATE_ENV)
    if override:
        return Path(override).expanduser()
    return config_path(project_dir, cfg["lease_file"]).parent / HELD_STATE_FILE


def read_held_state(project_dir: Path, cfg: dict) -> dict:
    """The held rings so far. A missing or corrupt file is empty: like the streak file, the failure direction is
    "tell them again", never "stay quiet"."""
    path = held_state_path(project_dir, cfg)
    if not path.is_file():
        return {}
    try:
        body = json.loads(path.read_text(encoding="utf-8") or "{}")
    except json.JSONDecodeError:
        return {}
    return body if isinstance(body, dict) else {}


def write_held_state(project_dir: Path, cfg: dict, state: dict) -> None:
    path = held_state_path(project_dir, cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def advance_held(previous: dict, blocked: dict, now: datetime, after_s: float, repeat_s: float) -> tuple:
    """One pass's blocked tasks against the rings so far: `(state, rings)` (SEL-052). Pure, like `advance_stuck`.

    Args:
        previous: The held-state file's contents, `{task_id: {"blocked_at", "reason", "rings", "last_rung_at"}}`.
        blocked: `{task_id: {"blocked_at": ISO timestamp, "reason": str}}` for every task blocked now.
        now: The pass's clock.
        after_s: `dispatch.held_alarm_after_s`.
        repeat_s: `dispatch.held_repeat_s`; 0 rings once per block.

    Returns:
        The state to persist, and `[(task_id, age_s)]` to ring for in this pass.

    A block is identified by its `blocked_at`: a task unblocked and blocked again is a new block and rings again; a
    task no longer blocked drops out. A block whose time is unknown is aged from the first pass that saw it.
    """
    state, rings = {}, []
    stamp = now.isoformat().replace("+00:00", "Z")
    for task_id, row in blocked.items():
        prior = previous.get(task_id) or {}
        at = row.get("blocked_at") or prior.get("blocked_at") or stamp
        same = prior.get("blocked_at") == at
        entry = {"blocked_at": at, "reason": row.get("reason"),
                 "rings": prior.get("rings", 0) if same else 0,
                 "last_rung_at": prior.get("last_rung_at") if same else None}
        started = _parse_ts(at) or now
        age = max(0.0, (now - started).total_seconds())
        last = _parse_ts(entry["last_rung_at"])
        due = (age >= after_s) if entry["rings"] == 0 else (
            bool(repeat_s) and last is not None and (now - last).total_seconds() >= repeat_s)
        if due:
            entry["rings"] += 1
            entry["last_rung_at"] = stamp
            rings.append((task_id, age))
        state[task_id] = entry
    return state, rings


#: SEL-083 (REVIEW-006 F-07): how `_finish_merged_unreturned` wrote its block reason before SEL-083, by hand and with
#: the merge first (`dispatcher: merged, return_unfiled: ...`). Blocks written then are still in graphs; `held_remedy`
#: reads them as `return_unfiled` too.
BLOCK_REASON_MERGED_LEGACY = "merged, "
#: SEL-328 (AD-034 ADDENDUM 59): what opens the detail of a `return_unfiled` block whose return is now filed and whose
#: completion is refused for another reason (`dispatch_worktree.complete_returned`).
RETURN_IS_FILED = "its return is filed; "


#: SEL-232 (AD-034-R67, factory filing `c9b931e4`): the first words of the line that says a project dispatches with no
#: merge gate, wherever it is said (adoption, `--enable`, `seldon go`, a registration's notice), so a reader can find
#: every one of them by the same words.
NO_MERGE_GATE_PREFIX = "no merge gate:"
#: SEL-232: the property, on the task's `artifact_created`, that records the notice its registration printed. It is
#: what AD-034-R67's monitoring number reads: an `ungated` finish whose task's registration recorded none.
MERGE_GATE_NOTICE_PROPERTY = "merge_gate_notice"
#: The merge reason the round records when nothing is evidence and main declares no gate
#: (`dispatch_worktree.UNGATED`, repeated here so this module, which that one imports, need not import it back).
MERGE_REASON_UNGATED = "ungated"


def has_merge_gate(block: dict) -> bool:
    """SEL-232: whether main's `dispatch` block declares a merge gate, `gate_command` or `gate_record`: the two keys
    whose absence makes a finish with no evidence check blocked `ungated` (AD-034-R26), read where the merge round
    reads them."""
    return bool((block or {}).get("gate_command")) or bool((block or {}).get("gate_record"))


def evidence_commands_words(templates) -> str:
    """The project's evidence command templates as a reader writes them: "`pytest`", "`uv run pytest` or `seldon gate
    run`". `templates` as `load_evidence_commands` returns them; None is the default."""
    templates = DEFAULT_EVIDENCE_COMMANDS if templates is None else templates
    words = [f"`{' '.join(t)}`" for t in templates]
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + f" or {words[-1]}"


def no_merge_gate_line(block: dict) -> str | None:
    """SEL-232 (AD-034-R67): the one line adoption and `--enable` print, and `seldon go` warns with, when `block`
    declares neither `gate_command` nor `gate_record`; None when it declares either. It names what will be blocked and
    what clears it, so it is enough to act on (RFC 9457 section 3.1.4, `detail`: "focused on helping the client
    correct the problem"; requires verification, not held). It refuses nothing (FRICTION-002)."""
    if has_merge_gate(block):
        return None
    cmds = evidence_commands_words((block or {}).get(EVIDENCE_COMMANDS_KEY))
    return (f"{NO_MERGE_GATE_PREFIX} this project declares neither `dispatch.gate_command` nor `dispatch.gate_record`, "
            f"so a finish whose Stop gate ran no check beginning with an evidence command ({cmds}) is blocked "
            f"`ungated` and does not merge (AD-034-R26). What clears it: declare `dispatch.gate_command` (the "
            f"project's test suite) on main, or give each task a check that begins with {cmds}.")


def finish_merge_reasons(events: list, task_ids) -> dict:
    """SEL-232 Part B: `{task_id: merge reason or None}`, from each task's last `dispatch_finished`. The block reason
    the graph stores (`commands.dispatch.block_reason`) carries the finish's outcome and not its merge reason, so a
    hold reads the reason from the finish that set the block. A task with no finish in `events` is absent."""
    want = set(task_ids)
    out = {}
    for e in events:
        if e.get("event_type") != EVENT_FINISHED:
            continue
        p = e.get("payload") or {}
        tid = p.get("task_id")
        if tid in want:
            out[tid] = (p.get("merge") or {}).get("reason")
    return out


#: SEL-386 (AD-037-R39): how the reason of a merged task opens when every Part it lacks was left undone on purpose: the
#: outcome, as every dispatcher block does, then whether an open task carries the rest. `held_remedy`, c2's reading
#: (`commands.dispatch._tasks`) and `dispatch_worktree.settle_left_parts` all read the block by these openings.
LEFT_OPENING = "parts_not_in_merge (merged): left on purpose, "
LEFT_CARRIED = f"{LEFT_OPENING}carried: "
LEFT_OWED = f"{LEFT_OPENING}owed: "
#: How much of a session's own words for leaving a Part a block's reason holds; the RESULT holds the rest.
LEFT_REASON_CHARS = 200


def carrier_words(carrier: dict) -> str:
    return f"{carrier.get('name') or '?'} ({str(carrier.get('task_id'))[:8]})"


def left_block_reason(task_id: str, readings: list) -> str:
    """The reason of a block whose missing Parts were all left on purpose. `readings` has one row per Part: `{part,
    reason, open, done, gone}`, the last three the carrying tasks (`{task_id, name, state}`) by how each stands."""
    owed, said = False, []
    for r in readings:
        why = " ".join(str(r.get("reason") or "").split())[:LEFT_REASON_CHARS]
        if r["done"]:
            how = f"done by {carrier_words(r['done'][0])}"
        elif r["open"]:
            how = f"carried by {', '.join(carrier_words(c) for c in r['open'])}"
        else:
            owed = True
            how = "".join(f"{carrier_words(c)}, which carried it, is {c.get('state') or 'not in the graph'}; "
                          for c in r["gone"]) + "no task carries it"
        said.append(f"Part {r['part']}: {how} (left because: {why})")
    tail = (f"a task that does the rest is owed, with `**Lands:** {task_id[:8]}` in its header; a redrive meets the "
            f"same stop" if owed else "the pass ends this block when the carrying work completes")
    return f"{BLOCK_REASON_PREFIX}{LEFT_OWED if owed else LEFT_CARRIED}{'; '.join(said)}. {tail}"


#: SEL-384: a block of one of these two outcomes whose reason goes on to name the model the vendor refused, as
#: `dispatch_worktree._finish_unmerged` writes it (SEL-373). Every other outcome has its own answer, refused model or not.
_REFUSED_MODEL = re.compile(rf"(stop_gate_unpassed|session_failed): {models.UNAVAILABLE}: the vendor refused (\S+)")


def held_remedy(task_id: str, reason: str | None, source_file: str | None = None, *, merge_reason: str | None = None,
                evidence_commands=None) -> str:
    """What clears a block, said in the ring itself so the banner alone is enough to act on (SEL-052).

    Every block reason the dispatcher stores leads with its outcome after `BLOCK_REASON_PREFIX`
    (`commands.dispatch.block_reason`, and `dispatch_worktree._finish_merged_unreturned` for `return_unfiled` since
    SEL-083), so the outcome is the reason's first word: the same field an RFC 7807 problem's `type` is beside its
    `detail`, read from the one property the graph stores (`block_reason`, AD-038-R7) rather than a second one.

    SEL-232 Part B (AD-034-R67): `merge_reason` is the merge's own reason, read by the caller from the finish that set
    the block (`finish_merge_reasons`), which the stored reason does not carry. For `ungated` a redrive alone launches
    the same checks against the same main and blocks the same way (DIAG-009 section 4), so the remedy names what
    clears it; every other `merge_blocked` keeps its remedy.

    SEL-384: a session whose model the vendor refused is answered by a usable model and a redrive (AD-035 ADDENDUM 05: a
    launch never falls back to another). The reason does not say whether the refusal came late, with the RESULT already
    committed, and a redrive of `stop_gate_unpassed` starts again from main; so that outcome's remedy names the regate
    of the kept branch too (AD-034-R10)."""
    from seldon.core.returns import RETURN_UNFILED
    short = str(task_id)[:8]
    r = reason or ""
    # SEL-074 (factory b5456536): the dispatcher writes its block reasons as `dispatcher: <outcome> (exit ...)`
    # (`commands.dispatch.block_reason`), so a match on the bare outcome never fired and every ring showed the generic
    # remedy. The prefix is the writer's, not the outcome's; it is read past.
    r = r.removeprefix(BLOCK_REASON_PREFIX)
    if r.startswith("merge_blocked") and merge_reason == MERGE_REASON_UNGATED:
        cmds = evidence_commands_words(evidence_commands)
        return (f"its merge was refused `ungated`: main declares no merge gate and its Stop gate ran no check that "
                f"begins with an evidence command ({cmds}), so a redrive alone blocks the same way. Either declare "
                f"`dispatch.gate_command` in main's seldon.yaml, then `seldon dispatch redrive {short}`; or file a "
                f"task that carries the kept branch with an evidence check (`check: {cmds.split('`')[1]} ...`) and "
                f"let it land")
    if r.startswith("merge_blocked"):
        return (f"resolve what its merge_blocked Issue names in the kept worktree, then "
                f"`seldon dispatch redrive {short}`")
    if refused := _REFUSED_MODEL.match(r):
        kept = (f"; if its kept branch already holds the committed RESULT, `seldon dispatch regate {short}` takes that "
                f"up instead, with no session" if refused[1] == "stop_gate_unpassed" else "")
        return (f"the vendor refused {refused[2]}, so make a usable model available for the task's role (`seldon models "
                f"show` names each role's model), then `seldon dispatch redrive {short}`{kept}")
    if r.startswith("stop_gate_unpassed"):
        return f"make the RESULT and its checks pass in the kept worktree, then `seldon dispatch regate {short}`"
    if r.startswith(LEFT_CARRIED):
        return "nothing to do: the task that carries the rest completes, and the next pass then ends this one"
    if r.startswith(LEFT_OWED):
        return (f"register the task that does the rest, with `**Lands:** {short}` in its header (or, for one that is "
                f"registered, `seldon link create <its full id> lands {task_id}`); this block then ends when that "
                f"task completes")
    if r.startswith(f"{RETURN_UNFILED} (merged): {RETURN_IS_FILED}"):
        return (f"its merge stands and its return is filed; what is left is what the reason says. When that is evidence, "
                f"`seldon gate main`, then `seldon cc complete {source_file or '<its task file>'}` while main has not "
                f"moved")
    if r.startswith(RETURN_UNFILED) or r.startswith(BLOCK_REASON_MERGED_LEGACY):
        # SEL-083 (REVIEW-006 F-07): merged, its return not filed. A redrive would launch merged work again; the fix
        # is the return, then the completion (`_finish_merged_unreturned`'s own words), which the next pass makes.
        return (f"its merge stands; file its return with `seldon cc return {short}`; the next pass then completes it, "
                f"or `seldon cc complete {source_file or '<its task file>'}` does at once")
    return f"clear the cause, then `seldon dispatch redrive {short}` (`seldon dispatch status` shows the block)"


def landed_remedy(landers: list) -> str:
    """SEL-142 Part B: what clears a block that a registered task lands (`filing.landed_by`'s rows): that task's
    landing. It launches first (AD-034 ADDENDUM 30); a redrive of the blocked task would block the same way."""
    named = ", ".join(f"{(x.get('name') or '?')} ({str(x['task_id'])[:8]})" for x in landers)
    return (f"its replay {named} lands its kept branch and launches first; let it land, then supersede this task "
            f"(`seldon task supersede`); do not redrive it")


def human_age(seconds: float) -> str:
    s = int(seconds)
    if s >= 86400:
        return f"{s // 86400}d{(s % 86400) // 3600}h"
    if s >= 3600:
        return f"{s // 3600}h{(s % 3600) // 60}m"
    return f"{s // 60}m"


def stuck_threshold(cfg: dict, criterion: str) -> int:
    """Passes before the alarm for this criterion: its override, else `stuck_after_passes`."""
    return (cfg.get("stuck_after_passes_by_criterion") or {}).get(criterion,
                                                                  cfg["stuck_after_passes"])


def last_pass_path(project_dir: Path, cfg: dict) -> Path:
    override = os.environ.get(LAST_PASS_ENV)
    if override:
        return Path(override).expanduser()
    return config_path(project_dir, cfg["lease_file"]).parent / LAST_PASS_FILE


def write_last_pass(project_dir: Path, cfg: dict, body: dict) -> None:
    path = last_pass_path(project_dir, cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(body, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def read_last_pass(project_dir: Path, cfg: dict) -> dict | None:
    """The last pass's record, or None when no pass has written one. Raises on a corrupt file:
    `seldon go` reports that rather than showing an empty queue."""
    path = last_pass_path(project_dir, cfg)
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


#: SEL-343 (DN-006 ADDENDUM 10): the wait of a task behind an in-place claim this pass cannot show to be dead (one made
#: on another host). The other reasons are `plan_launches`' and the lane's own (`lane.DEFERRED_LANE_SLOTS`).
WAIT_IN_PLACE_CLAIM = "in_place_claim"
#: SEL-343: a chosen task held back because the pass's one launch is a usage-limit hold's trial (SEL-237).
WAIT_USAGE_LIMIT_TRIAL = "usage_limit_trial"


def wait_entry(row: dict, reason: str, holders, overlap=()) -> dict:
    """One waiting task as the last-pass record's `deferred` lists it, without its `since` (`waits_since`)."""
    return {"task_id": row["task_id"], "source_file": row.get("source_file"), "reason": reason,
            "with": [h for h in holders if h], "overlap": list(overlap)}


def concurrency_waits(rows: list) -> list:
    """SEL-343 (DN-006 ADDENDUM 10): the candidates held by c6 and nothing else, in order, as `wait_entry` rows. A task
    another criterion also fails is a refusal, and `refused` names it by that one.

    c6 fails in three ways, and only the first was ever a deferral of the plan: the plan wrote one into the row
    (`dispatch_worktree._apply_plan`); a lane row found its lane full before the plan (`lane.lane_c6`), so it was never
    planned (filing 3131b993); a claim is in flight in place."""
    out = []
    for r in rows:
        if not r.get("candidate") or r.get("failed") != ["c6"]:
            continue
        c6 = r["criteria"]["c6"]
        why = c6.get("deferred")
        if why:
            out.append(wait_entry(r, why["reason"], why["with"], why["overlap"]))
        elif c6.get("lane"):
            out.append(wait_entry(r, c6["reason"], c6["lane_running"]))
        else:
            claim = c6.get("in_place_claim") or c6.get("in_progress_claim") or {}
            out.append(wait_entry(r, WAIT_IN_PLACE_CLAIM, [claim.get("artifact_id")]))
    return out


def waits_since(waits: list, previous, now: str) -> list:
    """`waits` with `since`, when each was first seen: the previous record's time while the task still waits for the same
    reason (its holders may change), else `now`."""
    seen = {(w.get("task_id"), w.get("reason")): w.get("since") for w in previous or () if isinstance(w, dict)}
    return [{**w, "since": seen.get((w["task_id"], w["reason"])) or now} for w in waits]


def wait_line(wait: dict) -> str:
    """The pass log's line for one wait. Factory's pass reader matches it by pattern, so its form is fixed."""
    return (f"  {wait['task_id'][:8]} waits ({wait['reason']}) on {', '.join(str(w)[:8] for w in wait['with'])}"
            + (f": {', '.join(wait['overlap'])}" if wait["overlap"] else "") + f"  {wait['source_file']}")


def advance_stuck(previous: dict, refusals: dict, threshold, now: str) -> tuple:
    """One pass's refusals against the previous streaks: `(state, alarms)`.

    Pure, so the whole re-arm rule is testable without a clock, a graph or a notifier.

    Args:
        previous: The state file's contents.
        refusals: `{task_id: {"criterion": str, "detail": ...}}` for this pass.
        threshold: `dispatch.stuck_after_passes`, or a callable `criterion -> passes`
            (`stuck_threshold`, so a dirty tree can alarm on its first pass).
        now: Timestamp stamped on a new streak and on the alarm.

    Returns:
        The state to persist, and the task ids to raise the alarm for in this pass.

    A streak re-arms when the criterion CHANGES or CLEARS — a task that stops being refused
    drops out of the state entirely, so the same criterion recurring later alarms again. The
    alarm fires exactly once per streak: that is the difference between a staleness alarm and
    the per-pass refusal logging DN-006 decision 7 forbids.
    """
    state, alarms = {}, []
    for task_id, row in refusals.items():
        prior = previous.get(task_id) or {}
        same = prior.get("criterion") == row["criterion"]
        passes = (prior.get("passes", 0) + 1) if same else 1
        notified = bool(prior.get("notified")) if same else False
        entry = {"criterion": row["criterion"], "passes": passes, "notified": notified,
                 "first_seen": prior.get("first_seen", now) if same else now}
        need = threshold(row["criterion"]) if callable(threshold) else threshold
        if passes >= need and not notified:
            entry["notified"] = True
            entry["notified_at"] = now
            alarms.append(task_id)
        elif same and prior.get("notified_at"):
            entry["notified_at"] = prior["notified_at"]
        state[task_id] = entry
    return state, alarms


def is_tracked(project_dir: Path, path: Path) -> bool:
    try:
        rel = path.relative_to(project_dir)
    except ValueError:
        return False
    r = git(project_dir, "ls-files", "--error-unmatch", str(rel))
    return r.returncode == 0


# ------------------------------------------------------------------------------- the lease

def holder_id(pid: int | None = None) -> str:
    return f"dispatcher:{socket.gethostname()}:{pid or os.getpid()}"


def pid_alive(pid: int) -> bool:
    """PID liveness, the DD-022 orphan-reap rule adopted unchanged (DN-006 §5).

    Never age. A reservation — or here a lease — is orphaned when its holder is gone, and a
    long-running holder is not an orphan however long it runs.
    """
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


class LeaseHeld(RuntimeError):
    """Another dispatcher holds the flock. Not an error condition: a second pass exits 0."""

    def __init__(self, body: dict):
        self.body = body
        super().__init__(f"lease held by {body.get('holder')!r}")


#: SEL-043 (AD-037-R17): what the pass lease's holder is doing, recorded on the lease so another project's station (a)
#: can tell a holder that is changing its primary checkout from one that is not. Part A measured where a producer's
#: primary changes under its dispatcher: in a pass (journal commits, reconcile, the claim) and in the merge round
#: outside its gate (rebase checks, the fast-forward, numbering, the finish's commits). The session works in its own
#: worktree (AD-034) and the gate runs there too, so neither changes the primary, except where the session writes
#: another repository by path (the lease's `writes`, from the task's Repo line, DISP-004R).
PHASE_PASS = "pass"
PHASE_SESSION = "session"
PHASE_GATE = "gate"
PHASE_MERGE = "merge"
LEASE_PHASES = (PHASE_PASS, PHASE_SESSION, PHASE_GATE, PHASE_MERGE)


def mark_phase(path: Path, phase: str, *, task: str | None = None, gate: dict | None = None,
               writes: list | None = None) -> str | None:
    """Record `phase` (and `phase_since`, now) on the pass lease at `path` when THIS process holds it; returns the
    phase it replaced, or None when the lease is not this process's (a parallel supervisor that does not hold the pass
    lease, a released lease). `gate` is the running gate (`{call_site, log, offset, started_at}`) and is cleared by
    any mark that does not give one; `task` and `writes` are kept unless given.

    Rewritten in place (same inode): the holder's flock is on the file. Readers take no lock (`read_lease`), so the
    body is written whole in one `write`, as `Lease.write` does.

    Raises:
        ValueError: `phase` is not one of `LEASE_PHASES`.
    """
    if phase not in LEASE_PHASES:
        raise ValueError(f"lease phase must be one of {LEASE_PHASES}, got {phase!r}")
    path = Path(path)
    body = read_lease(path)
    if not body.get("holder") or body.get("pid") != os.getpid():
        return None
    prev = body.get("phase")
    # SEL-218: a phase change ends any stretch of the phase it leaves (`mark_stretch`).
    body.update({"phase": phase, "phase_since": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                 "gate": gate, "stretch": None})
    if task is not None:
        body["task"] = task
    if writes is not None:
        body["writes"] = list(writes)
    _rewrite_lease(path, body)
    return prev


def _rewrite_lease(path: Path, body: dict) -> None:
    """The lease body written whole, in place (same inode: the holder's flock is on the file), in one `write`."""
    with path.open("r+", encoding="utf-8") as fh:
        fh.seek(0)
        fh.truncate()
        fh.write(json.dumps(body, indent=1) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


#: SEL-218 (AD-037 ADDENDUM 16, Amendment 16.2 of AD-037-R17): a named stretch of the `pass` phase that writes nothing
#: under the producer's primary checkout. The lease keeps its phase (`pass`), so a reader that does not know the
#: `stretch` field holds as before (fail-safe); `stations._holds` lets a consumer pinned to a release through.
#: `release`: seldon's release step (`seldon.commands.release.promote_if_due`: build, smoke, promote, retain), which
#: writes the releases home, the consumers' first links and `current`, and records events. On 2026-12-09 it held the
#: lease 440 s, 932 s and 1,545 s and fell under 5 of factory's 16 refused passes (docs/evidence/pass_phase_holds/).
STRETCH_RELEASE = "release"
#: SEL-375 (AD-037 ADDENDUM 23): the stretches of a pass that change no file another repository's launch reads, so they
#: hold no consumer, pinned or not. `opening`: the reading of whether a second lane is open. `sweep`: the removal of this project's own ended worktrees, their branches and scratch folders. `queue`: the
#: queue's evaluation and the alarms. `launch`: from the usage-limit gate to the pass's end, its closing push included,
#: up to the phase an in-place launch marks for its session. What they write is the project's own runtime state, event
#: lines, and seldon's model lock, which is replaced whole (docs/evidence/pass_hold_rest/reading.md). A step that merges,
#: or commits a file a consumer reads, belongs in none: a stretch is named only where that was read, so a new step
#: outside them holds.
STRETCH_OPENING = "opening"
STRETCH_SWEEP = "sweep"
STRETCH_QUEUE = "queue"
STRETCH_LAUNCH = "launch"
PASS_STRETCHES = (STRETCH_RELEASE, STRETCH_OPENING, STRETCH_SWEEP, STRETCH_QUEUE, STRETCH_LAUNCH)


def mark_stretch(path: Path, stretch: str | None) -> bool:
    """Name (or with None, end) a stretch of the `pass` phase on the pass lease at `path` when THIS process holds it and
    the lease is in `pass`. True when written; False when the lease is not this process's or is in another phase.

    Raises:
        ValueError: `stretch` is not None or one of `PASS_STRETCHES`.
    """
    if stretch is not None and stretch not in PASS_STRETCHES:
        raise ValueError(f"lease stretch must be one of {PASS_STRETCHES} or None, got {stretch!r}")
    path = Path(path)
    body = read_lease(path)
    if not body.get("holder") or body.get("pid") != os.getpid() or body.get("phase") != PHASE_PASS:
        return False
    body["stretch"] = stretch
    _rewrite_lease(path, body)
    return True


@contextmanager
def in_stretch(path: Path, stretch: str):
    """`mark_stretch(path, stretch)` for the block, ended after it whatever it raised. A lease this process does not
    hold, or one not in `pass`, is left as it is."""
    marked = mark_stretch(path, stretch)
    try:
        yield marked
    finally:
        if marked:
            mark_stretch(path, None)


#: SEL-094 Part B: the dispatcher's three locks, as the lock journal names them. The merge lock is
#: the pass lease taken waiting (`dispatch_worktree._pass_lease`, up to `merge_lock_timeout_s`) by a merge round, a
#: re-gate or a reconcile; the pass lease is a pass's own non-waiting take; the worktree lease is a supervisor's.
LOCK_PASS_LEASE, LOCK_MERGE, LOCK_WORKTREE_LEASE = "pass_lease", "merge_lock", "worktree_lease"
LOCK_KINDS = (LOCK_PASS_LEASE, LOCK_MERGE, LOCK_WORKTREE_LEASE)
#: The lock journal: one JSON row per request, acquisition, refusal and release, and (SEL-314) per step finished inside a
#: pass's or a supervisor's hold, appended beside the pass lease (`.seldon/`, ignored runtime state). Enough to compute
#: each lock's wait (acquired - requested) and hold (released - acquired), which factory DN-013 section 4.6 found no
#: record of ("SEL-079 measured holds once, by hand").
LOCK_JOURNAL_FILE = "lock_journal.jsonl"


def lock_journal_path(project_dir: Path, cfg: dict) -> Path:
    """The project's lock journal, beside its pass lease."""
    return config_path(project_dir, cfg["lease_file"]).parent / LOCK_JOURNAL_FILE


class Lease:
    """`fcntl.flock` on `<project>/.seldon/dispatch.lock`, with an identified holder.

    The flock is the guard; the JSON body is the *record* of who holds it and what is in
    flight, so `status` and `lease reap` can answer without taking the lock. DD-019 is why the
    guard is hard rather than advisory: two runners on one queue is the batch-identity defect
    at runner grain, and that one cost 22.0M tokens against a 12M ceiling.
    """

    def __init__(self, path: Path, extra: dict | None = None, *, kind: str | None = None,
                 journal: Path | None = None):
        self.path = path
        self._fh = None
        #: Fields every body this lease writes carries, including the release record. A
        #: per-worktree lease (SEL-004 decision 2) keeps its task, worktree and branch here so
        #: a released or orphaned lease still says which task it was; the global lease has
        #: none, and its bodies are byte-for-byte what they were before.
        self.extra = dict(extra or {})
        #: SEL-094 Part B: which of the dispatcher's locks this is (`LOCK_KINDS`) and the lock
        #: journal its waits and holds go to (beside the lease when not given). A lease given no kind (a test's, the
        #: filing lock's) journals nothing.
        if kind is not None and kind not in LOCK_KINDS:
            raise ValueError(f"lease kind must be one of {LOCK_KINDS}, got {kind!r}")
        self.kind = kind
        self.journal = Path(journal) if journal is not None else (
            Path(path).parent / LOCK_JOURNAL_FILE if kind else None)
        self._request: dict | None = None
        self._acquired_mono: float | None = None

    def _log(self, event: str, **fields) -> None:
        """Append one row to the lock journal: which lock, `requested` / `acquired` / `refused` / `released`, when
        (wall clock, microseconds), who (holder id and pid), the task a worktree lease guards, and the request it
        belongs to. Bookkeeping: a journal that cannot be written is said on stderr and never fails the lock."""
        if not self.kind:
            return
        now = STEPS.clock()
        if event == "requested":
            self._request = {"id": uuid.uuid4().hex, "mono": now}
        if event == "acquired":
            self._acquired_mono = now
        row = {"lock": self.kind, "event": event, "request_id": (self._request or {}).get("id"),
               "at": datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z"),
               "holder": holder_id(), "pid": os.getpid(), "path": str(self.path),
               "task": self.extra.get("worktree_task"), **fields}
        self._append(row)

    def step(self, name: str, seconds: float, **fields) -> None:
        """SEL-314: one finished step of this lease's holder, as a `step` row (`seldon.core.step_times`): the step, its
        own seconds (without the steps inside it), when it ended, and the task and what it raised where it has them. The
        rows of one `request_id` up to its `released` row add up to that row's `held_s`; a supervisor's removals come
        after it. The holder and its pid are on the `acquired` row of the same request, so they are not repeated on some
        twenty rows a pass. Not synced: a killed process loses no line it has written, and only a crash of the machine
        does."""
        if not self.kind:
            return
        row = {"lock": self.kind, "event": "step", "request_id": (self._request or {}).get("id"),
               "at": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
               "step": name, "seconds": seconds}
        task = self.extra.get("worktree_task")
        self._append({**row, **({"task": task} if task else {}), **fields}, sync=False)

    def _append(self, row: dict, sync: bool = True) -> None:
        """One row on the lock journal. A journal that cannot be written is said on stderr and never fails the lock."""
        try:
            self.journal.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(self.journal, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
            try:
                os.write(fd, (json.dumps(row, sort_keys=True) + "\n").encode("utf-8"))
                if sync:
                    os.fsync(fd)
            finally:
                os.close(fd)
        except OSError as exc:
            print(f"lease: the lock journal {self.journal} was not written ({exc}); the lock itself is unaffected",
                  file=sys.stderr)

    def _since(self, mono: float | None) -> float | None:
        return None if mono is None else round(STEPS.clock() - mono, 6)

    def __enter__(self) -> "Lease":
        self._log("requested")
        try:
            self._take()
        except LeaseHeld as held:
            self._log("refused", held_by=held.body.get("holder"),
                      waited_s=self._since((self._request or {}).get("mono")))
            raise
        self._log("acquired", waited_s=self._since((self._request or {}).get("mono")))
        return self

    def _take(self) -> None:
        """One non-blocking try at the flock; on success the body names this process. Raises `LeaseHeld`."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = self.path.open("a+", encoding="utf-8")
        try:
            fcntl.flock(self._fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            self._fh.close()
            self._fh = None
            raise LeaseHeld(read_lease(self.path)) from exc
        now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        from seldon.core.events import store_code
        # SEL-043 (AD-037-R17): a lease starts in the pass phase; the holder marks the others (`mark_phase`).
        # SEL-101 (REVIEW-008 F-14): and names the store write-path code it runs, for `seldon go` to compare with disk.
        self.write({"holder": holder_id(), "pid": os.getpid(), "acquired_at": now,
                    "heartbeat_at": now, "task": None, "phase": PHASE_PASS, "phase_since": now,
                    "store_code": store_code(), **self.extra})

    def write(self, body: dict) -> None:
        self._fh.seek(0)
        self._fh.truncate()
        self._fh.write(json.dumps(body, indent=1) + "\n")
        self._fh.flush()
        os.fsync(self._fh.fileno())

    def heartbeat(self, task: str | None = None) -> None:
        body = read_lease(self.path)
        body["heartbeat_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        if task is not None:
            body["task"] = task
        self.write(body)

    def __exit__(self, *exc) -> bool:
        if self._fh is not None:
            # RECORD THE RELEASE, do not just drop the flock. The file is the lease's *record*
            # and the flock is its *guard*; leaving the body naming a holder whose process has
            # since exited makes every reader — `status`, `seldon go` — report a lease held by
            # a dead PID and tell the operator to run `lease reap`. That is a false alarm after
            # every ordinary pass, and an operator who is told to reap a healthy lease twelve
            # times an hour will reap a real one without looking.
            #
            # The file is kept rather than unlinked so the flock has a stable inode: two passes
            # racing on a path that is deleted between them can each open a different file and
            # each take "the" lock.
            body = read_lease(self.path)
            self.write({"holder": None, "pid": None, "task": None,
                        "last_holder": body.get("holder"),
                        "acquired_at": body.get("acquired_at"),
                        "released_at": datetime.now(timezone.utc).isoformat()
                        .replace("+00:00", "Z"), **self.extra})
            # SEL-094: journaled before the flock drops, so a release never reads after the next holder's acquire.
            self._log("released", held_s=self._since(self._acquired_mono))
            fcntl.flock(self._fh.fileno(), fcntl.LOCK_UN)
            self._fh.close()
            self._fh = None
        return False


def acquire_waiting(path: Path, timeout_s: float, poll_s: float = 0.5,
                    extra: dict | None = None, *, kind: str | None = None,
                    journal: Path | None = None) -> "Lease":
    """Take a lease, waiting up to `timeout_s` for its holder to release it.

    For the worktree supervisor's finish (SEL-004 decision 3): the merge into main, the events
    and the commits must not interleave with a pass's, and a pass lasts seconds, so the
    supervisor waits for the pass rather than refusing. A pass never waits; it still exits on
    `LeaseHeld`, as decision 6 has it.

    Raises:
        LeaseHeld: the lease was still held when `timeout_s` ran out.
    """
    deadline = time.monotonic() + timeout_s
    # SEL-094 Part B: one `requested` row for the whole wait, then `acquired` or `refused`, never a row per poll.
    lease = Lease(path, extra=extra, kind=kind, journal=journal)
    lease._log("requested")
    while True:
        try:
            lease._take()
            lease._log("acquired", waited_s=lease._since(lease._request and lease._request["mono"]))
            return lease
        except LeaseHeld as held:
            if time.monotonic() >= deadline:
                lease._log("refused", held_by=held.body.get("holder"),
                           waited_s=lease._since(lease._request and lease._request["mono"]))
                raise
            time.sleep(poll_s)


def worktree_lease_path(project_dir: Path, cfg: dict, stem: str) -> Path:
    """`<lease_dir>/<stem>.lock`: one lease per worktree (SEL-004 decision 2)."""
    return config_path(project_dir, cfg.get("lease_dir", ".seldon/leases")) / f"{stem}.lock"


def flock_held(path: Path) -> bool:
    """Does some process hold the flock on `path`? Probed with LOCK_NB and released at once.

    The kernel drops a flock when its holder dies, so for a holder known to have taken it this
    is an exact liveness test, immune to the PID reuse a `kill(pid, 0)` probe is not.
    """
    if not Path(path).is_file():
        return False
    with Path(path).open("a+", encoding="utf-8") as fh:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        return False


#: SEL-313 (AD-034-R76): beside the worktree leases, one claim for each launch whose finish is removing its tree and its
#: scratch folder with the pass lease given back. Not `.lock`, so no reader of the leases takes it for a session.
REMOVAL_CLAIM_SUFFIX = ".removing"


def _removal_claim_path(project_dir: Path, cfg: dict, child_session_id: str) -> Path:
    return config_path(project_dir, cfg.get("lease_dir", ".seldon/leases")) / f"{child_session_id}{REMOVAL_CLAIM_SUFFIX}"


def claim_removal(project_dir: Path, cfg: dict, child_session_id: str) -> "Lease":
    """Claim one launch's removals: a flock, so a finish that dies gives it back. Taken under the pass lease and read
    under it (`removal_claimed`), so no pass can look between the pass lease's release and the claim."""
    return Lease(_removal_claim_path(project_dir, cfg, child_session_id),
                 extra={"child_session_id": child_session_id}).__enter__()


def release_removal(claim: "Lease") -> None:
    """Give a claim back and leave no file. Unlinked while still held: a reader that opened the file before finds the
    flock held or, after it, the tree and the folder already gone."""
    claim.path.unlink(missing_ok=True)
    claim.__exit__(None, None, None)


def removal_claimed(project_dir: Path, cfg: dict, child_session_id: str | None) -> bool:
    """Is a live finish removing this launch's tree and folder?"""
    return bool(child_session_id) and flock_held(_removal_claim_path(project_dir, cfg, child_session_id))


def forget_dead_removals(project_dir: Path, cfg: dict) -> None:
    """Remove the claim files of finishes that died before they were done. Under the pass lease only: no claim can be
    taken meanwhile, so a file whose flock is free has no owner."""
    d = config_path(project_dir, cfg.get("lease_dir", ".seldon/leases"))
    for path in d.glob(f"*{REMOVAL_CLAIM_SUFFIX}") if d.is_dir() else []:
        if not flock_held(path):
            path.unlink(missing_ok=True)


def worktree_holder_alive(path: Path, body: dict) -> bool:
    """A worktree lease's holder is alive (SEL-004, AD-034-R9).

    Once the supervisor has recorded `supervising: true` it holds the flock for its whole
    life, so the flock decides. Before that (the moment between the pass starting it and its
    taking the flock) the PID recorded by the pass is all there is; DD-022's rule applies.
    """
    if body.get("holder") is None:
        return False
    if body.get("supervising"):
        return flock_held(path)
    pid = body.get("pid")
    return isinstance(pid, int) and pid_alive(pid)


def worktree_leases(project_dir: Path, cfg: dict) -> list:
    """Every per-worktree lease body on disk, with its path, for `status`, `go` and reap."""
    d = config_path(project_dir, cfg.get("lease_dir", ".seldon/leases"))
    out = []
    for path in sorted(d.glob("*.lock")) if d.is_dir() else []:
        body = read_lease(path)
        out.append({"path": str(path.relative_to(WT.anchor(Path(project_dir)))), "stem": path.stem,
                    "body": body, "held": body.get("holder") is not None,
                    "alive": worktree_holder_alive(path, body)})
    return out


def worktree_state(project_dir: Path, cfg: dict) -> dict:
    """c11's raw material: is the CLI's worktree directory ignored, so a worktree inside the checkout is not c7's
    dirt.

    DISP-001R Part A: the CLI names each worktree (`--worktree` with no name), so there is no path or branch to
    find taken before the launch; the name is learned from the session's `init` record. A probe path under the
    directory stands for every name the CLI could choose.
    """
    probe = f"{CLI_WORKTREE_DIR}/{CLI_NAME_PROBE}"
    ignored = git(project_dir, "check-ignore", "-q", "--", probe).returncode == 0
    return {"worktree_dir": CLI_WORKTREE_DIR, "named_by": "cli", "ignored": ignored, "ok": ignored}


#: The name `worktree_state` asks `git check-ignore` about: any name stands for all of them, since the CLI's names
#: are one path segment under `CLI_WORKTREE_DIR`.
CLI_NAME_PROBE = "cli-named"


def pass_lease_task(project_dir: Path, cfg: dict) -> str | None:
    """The task the pass lease names while its holder is alive, or None (SEL-086, REVIEW-007 F-01).

    A serial launch writes no per-worktree lease: its pass names the task on the pass lease (`Lease.heartbeat(task=)`)
    and holds that lease for the session's whole run. Liveness is the status view's rule for this lease (a holder and
    a live PID, `seldon go`; DD-022: never age), so a body left by a killed holder names nothing live."""
    body = read_lease(config_path(project_dir, cfg["lease_file"]))
    pid = body.get("pid")
    if body.get("holder") and isinstance(pid, int) and pid_alive(pid):
        return body.get("task")
    return None


def read_lease(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8") or "{}")
    except json.JSONDecodeError:
        return {"unparseable": True}


def reap_lease(path: Path) -> dict:
    """The only release path other than process exit, and it refuses a live holder.

    No age-based auto-reap, for the reason DD-022 gives: an age threshold releases a lease a
    healthy long-running holder still needs, and the whole class of defect that guards against
    is two writers believing they are one.
    """
    body = read_lease(path)
    if not body:
        return {"reaped": False, "reason": "no_lease_file", "holder": None}
    if body.get("holder") is None and not body.get("unparseable"):
        # Released cleanly by its holder on exit. There is nothing to reap, and saying so is
        # not the same as saying there is no lease file — an operator who asked to reap wants
        # to know which of the two they are looking at.
        return {"reaped": False, "reason": "not_held", "holder": None,
                "last_holder": body.get("last_holder"),
                "released_at": body.get("released_at")}
    pid = body.get("pid")
    if isinstance(pid, int) and pid_alive(pid):
        return {"reaped": False, "reason": "holder_alive", "holder": body.get("holder"),
                "pid": pid}
    path.unlink()
    return {"reaped": True, "reason": "holder_gone", "holder": body.get("holder"), "pid": pid}


# ------------------------------------------------------------------------------- free space (c12)

#: `dispatch.disk_need_factor` when absent. SQ-010 ADDENDUM 02 D3.4: a launch needs its measured peak footprint
#: "times 2", not squiddy's machine-wide floor (`squiddy/disk.yaml` `floor_gb_default`, squiddy R-163). The factor is
#: the addendum's margin, not a measurement.
DISK_NEED_FACTOR_DEFAULT = 2

#: The free-space probe's fake. When set (to a whole number of bytes) the probe reports it for every volume and
#: never reads the disk: DN-043 R-184 says no test reads the machine's state, and conftest sets it for every test,
#: in-process and in every child the test starts. The probe's name for itself is recorded in c12, so a production
#: pass that ever ran under it says so in its own record.
DISK_FREE_ENV = "SELDON_DISK_FREE_BYTES"


def free_bytes(path: Path) -> tuple[int, str]:
    """`(free bytes, what measured them)` on the volume holding `path`; a path not made yet is measured on its
    nearest existing parent's volume. The one place the dispatcher reads free space."""
    fake = os.environ.get(DISK_FREE_ENV)
    if fake is not None:
        if not fake.strip().isdigit():
            raise DispatchConfigError(f"{DISK_FREE_ENV}={fake!r} is not a whole number of bytes")
        return int(fake), f"env {DISK_FREE_ENV}"
    q = Path(path)
    while not q.exists() and q != q.parent:
        q = q.parent
    return shutil.disk_usage(q).free, "statvfs"


def tree_bytes(project_dir: Path, ref: str) -> int:
    """The bytes a checkout of `ref` writes: the sum of its blobs' sizes (`git ls-tree -r -l`). Submodule
    entries carry no size and count 0. Raises `RuntimeError` when git cannot read the ref."""
    r = git(project_dir, "ls-tree", "-r", "-l", "-z", ref)
    if r.returncode != 0:
        raise RuntimeError(f"git ls-tree {ref}: {r.stderr.strip()[:200]}")
    total = 0
    for entry in r.stdout.split("\0"):
        if not entry:
            continue
        meta = entry.split("\t", 1)[0].split()
        if len(meta) == 4 and meta[1] == "blob" and meta[3].isdigit():
            total += int(meta[3])
    return total


def disk_reserved(events: list, live: set | None = None) -> dict:
    """SEL-075 (AD-037-R9 as amended, ADDENDUM 10): the disk the launches still running may yet write.

    A launch's c12 reading admitted it with `need_bytes`, its allowance (`disk_in_run`). A launch is running while its
    task's newest `dispatch_launched` has no later `dispatch_finished`. `{bytes, by_task, unmeasured, stale}`: the sum
    of the running launches' allowances, each task's, the running tasks whose launch recorded no need (launched
    before c12; they reserve nothing, and are named so the reading says so), and the stale ones below.

    `live` (SEL-083, REVIEW-006 F-05): the tasks the pass itself sees running, a dispatcher claim in flight or a live
    worktree lease (`commands.dispatch.live_launches`). The store alone cannot tell a running launch from one that
    ended with no `dispatch_finished` (a dispatcher killed after `dispatch_launched`, a task walked by hand), and such
    a launch would reserve its allowance on every later pass. With `live` given, a launch the store calls running but
    the pass does not see is `stale`: named, and reserving nothing. The Kubernetes scheduler reconciles the same way: a
    bound pod's request is released once the pod is gone, whatever was last written about it. `live=None` reads the
    store alone, as before.

    Each running allowance is reserved whole, although the session has already written part of it (that part is
    gone from the volume's free space too). That over-reserves by what the running sessions have written, which errs
    toward a launch waiting for a later pass, never toward two sessions sharing the same free space. The Kubernetes
    scheduler places a pod against the node's allocatable less the requests of the pods already bound, not against
    their current use, for the same reason."""
    last_launch: dict = {}
    finished_after: dict = {}
    for e in events:
        p = e.get("payload") or {}
        tid = p.get("task_id")
        if not tid:
            continue
        if e.get("event_type") == EVENT_LAUNCHED:
            last_launch[tid] = p
            finished_after[tid] = False
        elif e.get("event_type") == EVENT_FINISHED and tid in last_launch:
            finished_after[tid] = True
    by_task, unmeasured, stale = {}, [], []
    for tid, p in last_launch.items():
        if finished_after[tid]:
            continue
        if live is not None and tid not in live:
            stale.append(tid)
            continue
        need = ((p.get("criteria") or {}).get("c12") or {}).get("need_bytes")
        if isinstance(need, int):
            by_task[tid] = need
        else:
            unmeasured.append(tid)
    return {"bytes": sum(by_task.values()), "by_task": by_task, "unmeasured": unmeasured, "stale": stale}


def disk_state(project_dir: Path, cfg: dict, worktree: bool, reserved_bytes: int | None = None,
               reserved_stale: list | None = None) -> dict:
    """Criterion c12: is there room for this launch? SQ-010 ADDENDUM 02 D3.4.

    **What a launch writes, measured at launch time.** A worktree launch (SEL-004; every launch since
    FRICTION-002) checks out the configured branch into `.claude/worktrees/`: its footprint is that tree, measured
    exactly from git, and the volume is the worktree directory's. `worktree=False` (a task whose declaration does
    not parse, which c10 refuses anyway) measures the project's own volume. What a session will write beyond its
    tree cannot be measured before it runs, and the decision taken here, on the grounding below, is that its
    footprint is the same measured tree:

    * The tree is the unit a session's disk use is made of. The incident this answers
      (squiddy/docs/evidence/sq010/disk_incident.md, 2026-10-11) was one in-place session that made two
      worktrees and a clean-run clone of its repository, about 4.4 GB on a 1.1 GB tree: copies of the tree.
    * It is measured, from the commit, every pass, so it follows the repository as it grows; a constant would
      be a guess, and a fixed machine-wide floor (squiddy's lives in `squiddy/disk.yaml` `floor_gb_default`,
      squiddy R-163) would refuse a 2 MB repository's launch for a reason that is not that launch's.
    * It is a lower bound, not the session's peak: a session that copies the tree more than `factor` times
      can still exhaust the disk. That is why each tool that writes copies checks its own need before it runs
      (D3.4: squiddy's record-pass and governed repin), rather than the dispatcher pretending to know the
      session's.

    A tree git cannot measure refuses (`disk_unmeasured`) rather than assuming a need of zero.

    `reserved_bytes` (SEL-075, AD-037-R9 as amended): under `max_parallel` above 1 the caller passes
    `disk_reserved(...)["bytes"]`, the allowances of the launches still running, and the launch is admitted only when
    `free - reserved >= need`. The serial pass passes None and its reading is unchanged (no `reserved_bytes` key):
    the one session it runs is the one being admitted.

    `reserved_stale` (SEL-083, REVIEW-006 F-05): the launches the store calls running that the pass does not see
    (`disk_reserved(..., live)["stale"]`). They reserve nothing; a non-empty list is shown as `reserved_stale` so the
    reading says what it left out."""
    factor = cfg.get("disk_need_factor", DISK_NEED_FACTOR_DEFAULT)
    ref = cfg["branch"]
    where = Path(project_dir) / CLI_WORKTREE_DIR if worktree \
        else Path(project_dir)
    out = {"launch": "worktree" if worktree else "in_place", "ref": ref, "path": str(where),
           "factor": factor}
    try:
        footprint = tree_bytes(Path(project_dir), ref)
    except RuntimeError as exc:
        return {**out, "read_error": str(exc), "ok": False}
    free, probe = free_bytes(where)
    need = int(footprint * factor)
    if reserved_bytes is None:
        return {**out, "footprint_bytes": footprint, "need_bytes": need, "free_bytes": free, "probe": probe,
                "ok": free >= need}
    stale = {"reserved_stale": list(reserved_stale)} if reserved_stale else {}
    return {**out, "footprint_bytes": footprint, "need_bytes": need, "free_bytes": free, "probe": probe,
            "reserved_bytes": reserved_bytes, **stale, "ok": free - reserved_bytes >= need}


def disk_in_run(now: dict, launch: dict | None) -> dict:
    """SEL-042 Part B (AD-034-R28): the disk station's reading of a RUNNING session, against what it was admitted with.

    `now` is `disk_state` as the station reads it during the run; `launch` is the c12 reading the launch recorded
    (`dispatch_launched.criteria.c12`). At launch the dispatcher admitted the run because `free >= need`, which is the
    run's allowance: the disk its own work may use. During the run the station measures what the volume has lost since
    launch (`consumed_bytes`, an upper bound on the run's own use: anything else writing to the volume counts too) and
    stops the run only when it has used more than its allowance AND free space is below `need`, the stop as it was.
    Inside its allowance the run is never stopped for disk it is using itself (`within_allowance`).

    Kubernetes' node-pressure eviction separates the same two things: a pod's own ephemeral-storage limit, counted
    against the pod, from the node's thresholds. The station has no per-run accounting, so the volume's loss since
    launch stands in for the pod's usage. A launch with no c12 reading (recorded before c12, or unmeasured) is read
    as before this ruling: `free >= need`."""
    out = dict(now)
    if not launch or not isinstance(launch.get("free_bytes"), int) or not isinstance(launch.get("need_bytes"), int) \
            or not isinstance(now.get("free_bytes"), int):
        return out
    consumed = max(0, launch["free_bytes"] - now["free_bytes"])
    allowance = launch["need_bytes"]
    within = consumed <= allowance
    out.update(launch_free_bytes=launch["free_bytes"], allowance_bytes=allowance, consumed_bytes=consumed,
               within_allowance=within, ok=bool(now.get("ok", True)) or within)
    return out


# ------------------------------------------------------------- the OODA between chained tasks (c18)
#
# SEL-010R2 Part A (AD-038-R10) built c18 as a wait for a Desktop's reading of task N's RESULT, released by a record or
# by the project's grace. SEL-014R (AD-038-R16, R17) moved the reading into the machine: a knowledge source the
# dispatcher launches on every completed task with an open successor (`seldon.core.ooda`,
# `seldon.commands.dispatch_ooda`), ending in one of four records. R17 makes the OODA advisory: c18 holds N+1 only
# while N's OODA is due (the machine's own session, this pass or the next) or its latest record is `ooda_blocked`.
# The grace no longer releases or holds anything; `ooda_grace_s` is the OODA session's timeout.
#
# Prior art (R17): a manual-approval gate between pipeline stages that resumes on approval or on a timeout (Argo
# `suspend` with `duration`, Jenkins `input` inside `timeout`, GitHub Actions required reviewers) was R10's model.
# R17 departs from it: the stage's check is automated, and only a check that declares it cannot decide holds.

#: `dispatch.ooda_grace_s` when absent. Under AD-038-R17 it is the OODA session's timeout, required above 0 when
#: `dispatch.ooda.enabled` is true (`ooda.load_config`); it holds and releases nothing.
OODA_GRACE_S_DEFAULT = 0

#: The event a Desktop OODA writes for task N (`seldon dispatch ooda record`), payload `{task_id, by, note}`. Under
#: R17 it releases, and it is how a Desktop answers an `ooda_blocked` record.
EVENT_OODA_RECORDED = "ooda_recorded"

#: The file form of a Desktop's record: `<N's stem>_OODA.md` beside N's task file, committed. A file that is not
#: tracked does not count: the successor's worktree is cut from main's HEAD and would not see it.
OODA_FILE_SUFFIX = "_OODA.md"

#: The predecessor states that produce a RESULT to read. A superseded, withdrawn or rejected predecessor satisfies c2
#: (AD-029 section 3) but left nothing to orient on, so it does not hold its successor here.
OODA_PREDECESSOR_STATES = ("completed", "verified")


def ooda_file(source_file: str | None) -> str | None:
    """The OODA record's path for a task whose file is `source_file` (relative to the project)."""
    if not source_file:
        return None
    p = Path(source_file)
    return str(p.with_name(p.stem + OODA_FILE_SUFFIX))


def ooda_index(events: list) -> dict:
    """c18's raw material from the ledger, read once per pass: `{recorded: {task_id: event}, latest: {task_id:
    record}, completed_at: {task_id: timestamp}}`. `latest` is the newest of the four knowledge-source records and a
    Desktop's `ooda_recorded` (`ooda.record_index`). `completed_at` is the LAST move into `completed`: a task redriven
    and completed again has a newer RESULT, and its OODA reads that one."""
    from seldon.core import ooda as O
    recorded, completed = {}, {}
    for e in events:
        kind, p = e.get("event_type"), e.get("payload") or {}
        if kind == EVENT_OODA_RECORDED and p.get("task_id"):
            recorded[p["task_id"]] = {"at": e.get("timestamp"), "by": p.get("by"), "note": p.get("note")}
        elif (kind == "artifact_state_changed" and p.get("to_state") == "completed"
              and p.get("artifact_id")):
            completed[p["artifact_id"]] = e.get("timestamp")
    return {"recorded": recorded, "latest": O.record_index(events), "completed_at": completed}


def _ooda_file_state(project_dir: Path, source_file: str | None) -> tuple:
    rel = ooda_file(source_file)
    path = Path(project_dir) / rel if rel else None
    exists = bool(path and path.is_file())
    return rel, exists, bool(exists and is_tracked(project_dir, path))


def ooda_waits(project_dir: Path, tasks: list, cfg: dict, index: dict, now: datetime) -> dict:
    """c18 (AD-038-R17) for every task it applies to: `{task_id: criterion}`. Empty when the knowledge source is off
    (`dispatch.ooda.enabled` false): nothing then waits, whatever `ooda_grace_s` says. A task applies when at least one
    `precedes` predecessor is `completed` or `verified`; its criterion is present whether it passes or not, so
    `dispatch_launched` records which record released it.

    Per predecessor, `released_by` is the latest record's kind (`ooda_ok`, `ooda_amended`, `ooda_expired`), or
    `ooda_event` (a Desktop's record), or `ooda_file` (a committed `_OODA.md` with no record), or None: `held` then
    says why, `due` (no record yet: the knowledge source runs on it this pass or the next) or `blocked` (the latest
    record is `ooda_blocked`, with its question)."""
    from seldon.core import ooda as O
    if not (cfg.get("ooda") or {}).get("enabled"):
        return {}
    latest = index.get("latest") or {}
    out = {}
    for t in tasks:
        preds = [p for p in (t.get("predecessors") or []) if p.get("state") in OODA_PREDECESSOR_STATES]
        if not preds:
            continue
        rows = []
        for p in preds:
            pid = p.get("artifact_id")
            rel, exists, tracked = _ooda_file_state(project_dir, p.get("source_file"))
            rec = latest.get(pid)
            kind = rec["kind"] if rec else None
            released = O.released_by(kind) if rec else ("ooda_file" if tracked else None)
            row = {"predecessor": pid, "name": p.get("name"), "state": p.get("state"),
                   "record": kind, "record_at": rec["at"] if rec else None,
                   "ooda_file": rel, "ooda_file_exists": exists, "ooda_file_tracked": tracked,
                   "completed_at": index["completed_at"].get(pid) or p.get("updated_at"),
                   "released_by": released}
            if released is None:
                row["held"] = "blocked" if kind == O.OODA_BLOCKED else "due"
                if kind == O.OODA_BLOCKED:
                    row["question"] = rec["payload"].get("question")
                    row["answering_note"] = rec["payload"].get("answering_note")
            rows.append(row)
        out[t.get("artifact_id")] = {"predecessors": rows, "ok": all(r["released_by"] for r in rows)}
    return out


def ooda_pending(project_dir: Path, tasks: list, cfg: dict, index: dict, now: datetime) -> list:
    """`seldon dispatch ooda pending` / `seldon_ooda_pending` (AD-038-R17): one row per (predecessor whose latest
    record is `ooda_blocked`, open successor), with the question, the note that would answer it, the RESULT and the
    successor. The only OODA a person reads; every other record is the machine's. Listed whether or not the
    knowledge source is enabled now, because a block written while it was is still unanswered."""
    from seldon.core import ooda as O
    gates = ooda_waits(project_dir, tasks, {**cfg, "ooda": {**(cfg.get("ooda") or {}), "enabled": True}}, index, now)
    by_id = {t.get("artifact_id"): t for t in tasks}
    rows = []
    for tid, g in gates.items():
        for w in g["predecessors"]:
            if w.get("held") != "blocked":
                continue
            src = next((p.get("source_file") for p in by_id[tid].get("predecessors") or []
                        if p.get("artifact_id") == w["predecessor"]), None)
            rows.append({"predecessor": w["predecessor"], "predecessor_name": w["name"],
                         "result": O.result_path(src) if src else None,
                         "successor": tid, "successor_file": by_id[tid].get("source_file"),
                         "question": w.get("question"), "answering_note": w.get("answering_note"),
                         "blocked_at": w["record_at"], "completed_at": w["completed_at"]})
    return rows


def ooda_pending_lines(rows: list) -> list:
    """The text both surfaces print for `ooda_pending`'s rows."""
    if not rows:
        return ["ooda: nothing pending"]
    out = []
    for r in rows:
        out.append(f"{r['predecessor'][:8]} {r['predecessor_name'] or ''} blocked {r['blocked_at'] or '?'}")
        out.append(f"  question: {r['question']}")
        out.append(f"  answer in: {r['answering_note']}")
        out.append(f"  read:     {r['result']}")
        out.append(f"  holds:    {r['successor_file']} ({r['successor'][:8]})")
        out.append(f"  release:  amend, block or supersede the successor, then "
                   f"`seldon dispatch ooda record {r['predecessor'][:8]}`")
    return out


def ooda_record_event(task_id: str, state: str | None, by: str, note: str | None) -> dict:
    """The `ooda_recorded` payload for completed `task_id`; ValueError for a task with no RESULT to have read."""
    if state not in OODA_PREDECESSOR_STATES:
        raise ValueError(f"{task_id[:8]} is {state}; an OODA record answers a completed task's RESULT "
                         f"({', '.join(OODA_PREDECESSOR_STATES)})")
    return {"task_id": task_id, "by": by, "note": note}


# ------------------------------------------------------------------------------- evaluation

def union_state(project_dir: Path) -> dict:
    """Criterion c16's raw material (AD-034 ADDENDUM 05): the project's append-only logs and those git does not merge
    by union. `{required, missing, ok}`, plus `read_error` when the list cannot be made (fail closed: a launch whose
    rebase may conflict on every log is the launch this criterion exists to stop). Read once per pass, like c7's tree.
    """
    from seldon.core import hooks as H

    try:
        path = Path(project_dir) / "seldon.yaml"
        config = WP.parsed_yaml(path.read_text(encoding="utf-8")) if path.is_file() else {}
        required = H.append_only_paths(project_dir, config or {})
        missing = H.union_missing(project_dir, config or {})
    except (H.HookError, OSError, yaml.YAMLError) as exc:
        return {"required": [], "missing": [], "ok": False, "read_error": str(exc)}
    return {"required": required, "missing": missing, "ok": not missing}


def c2_criterion(preds: list) -> dict:
    """c2 (DN-006 decision 2): every predecessor the task waits on is satisfied.

    SEL-097 (AD-034-R48): a `writes` edge is an output dependence, not an order, so c2 does not wait for that
    predecessor's completion; `plan_launches` holds the two apart instead. `reads` and `order`, and an edge with no
    kind, keep finish-to-start. `writes_not_waited` is present only when the task has a `writes` predecessor, so a
    task with none records c2 exactly as before.

    SEL-386 (AD-037-R39): nor does it wait for a merged task whose left Parts it carries (`carried_here`, set by
    `commands.dispatch._tasks`): that task ends when this one completes, so each would wait on the other.
    """
    from seldon.core.precedence import KIND_WRITES, edge_kind
    writes_preds = [p for p in preds if edge_kind(p.get("kind")) == KIND_WRITES]
    carried = [p for p in preds if p.get("carried_here")]
    unsatisfied = [p for p in preds if p.get("state") not in PREDECESSOR_SATISFIED and p not in writes_preds
                   and p not in carried]
    out = {"predecessors": len(preds),
           "unsatisfied": [{"id": p.get("artifact_id"), "state": p.get("state")} for p in unsatisfied],
           "ok": not unsatisfied}
    if writes_preds:
        out["writes_not_waited"] = [{"id": p.get("artifact_id"), "state": p.get("state")} for p in writes_preds]
    if carried:
        out["carried_not_waited"] = [{"id": p.get("artifact_id"), "state": p.get("state")} for p in carried]
    return out


def predecessors_unfinished(preds: list, c2: dict) -> list:
    """SEL-241 (DN-006 ADDENDUM 09): the predecessors c2 waits on, each `{id, code, state}`, for the refusal line.

    Exactly c2's `unsatisfied` list, so a `writes` predecessor (AD-034-R48) is never named. `code` is the task code in
    the predecessor's file stem (`SEL-163`), None when the stem carries none. Carried on the row, outside the criteria,
    so c2's recorded value is the one every launch and the serial transcript already hold.
    """
    from seldon.core.recall import task_code
    by_id = {p.get("artifact_id"): p for p in preds}
    out = []
    for u in c2.get("unsatisfied") or []:
        source = (by_id.get(u["id"]) or {}).get("source_file")
        out.append({"id": u["id"], "code": task_code(Path(source).stem) if source else None, "state": u["state"]})
    return out


def evaluate(project_dir: Path, task: dict, cfg: dict, band: int, tree: dict,
             claim_in_flight: dict | None, lease_body: dict, running=None,
             premise_holds: dict | None = None, launch_holds: dict | None = None,
             union: dict | None = None, cross_waits: dict | None = None,
             ooda: dict | None = None, disk_reserved: int | None = None,
             disk_stale: list | None = None) -> dict:
    """The eight criteria of DN-006 decision 2, each evaluated to a recorded VALUE.

    Never a boolean summary: a pass that says "ineligible" and nothing else is a pass a
    stranger cannot replay, and DD-065 is that every assertion the project makes carries the
    grounds it was made on.
    """
    source = task.get("source_file")
    task_file = project_dir / source if source else None
    if is_future(task.get("description")):
        # TRIAGE-001 Part B: a parked idea (rule 4's `FUTURE` prefix) is never a candidate, even
        # with a task file. `_tasks` already leaves these out of a pass; this holds for any caller.
        cand = {"candidate": False, "reason": "future", "message": None, "headers": {}}
    elif task.get("task_kind") == KIND_FILING:
        # SEL-023 (AD-036-R17): the graph's kind is read first, so a filing registered before the header existed and
        # retagged with `seldon task update --kind filing` lists as a filing, not as `no_source_file` or `no_header`.
        cand = {"candidate": False, "reason": FILING_REASON, "message": FILING_MESSAGE, "headers": {}}
    elif task.get("dispatch_mode") == DISPATCH_HAND:
        # AD-038-R19: recorded at registration (or by `task update --dispatch hand`), so a hand task stays the
        # operator's even if its file is later unreadable.
        launcher = task.get("dispatch_launcher")
        cand = {"candidate": False, "reason": DISPATCH_HAND_REASON, "message": hand_message(launcher), "headers": {}}
    else:
        # SEL-011 (AD-038-R12): the static checks are the ones `seldon cc register` refuses on, by the same function.
        cand = (static_checks(task_file, cfg, project_dir) if task_file
                else {"candidate": False, "reason": "no_source_file", "message": None, "headers": {}})
    # `created_at` is carried through because `fifo` sorts on it (decision 9). It was dropped
    # here until SEL-004, so every pass sorted by `("", task_id)`: a random uuid order.
    out = {"task_id": task.get("artifact_id"), "name": task.get("name"),
           "state": task.get("state"), "source_file": source,
           "created_at": task.get("created_at"),
           "candidate": cand["candidate"], "not_a_candidate_reason": cand["reason"],
           # SEL-011 Part B: the grammar or rule the reason stands for, printed under the reason line.
           "not_a_candidate_message": cand.get("message"),
           "framework_layer": cand["headers"].get(HEADER_LAYER),
           # AD-035: what the header asked for (a role, an id) and, when refused, why.
           "model": cand.get("model")}
    if task.get("writes_with"):
        # SEL-097 (AD-034-R48): the tasks a `writes` edge joins to this one, which `plan_launches` never runs beside
        # it. Absent when there are none, so every row without such an edge is the row it was.
        out["writes_with"] = list(task["writes_with"])
    if not cand["candidate"]:
        out["criteria"] = {}
        out["eligible"] = False
        return out

    headers = cand["headers"]
    sup = superseding_addendum(task_file)
    tokens = cand["tokens"]
    # SEL-237 (AD-038 ADDENDUM 28): the project's own stop file, else the machine's.
    stop = present_stop(project_dir, cfg) or config_path(project_dir, cfg["stop_file"])

    c = {}
    c["c1"] = {"state": task["state"], "source_file": source,
               "file_exists": task_file.is_file(),
               "git_tracked": is_tracked(project_dir, task_file),
               "ok": (task["state"] in DISPATCHABLE_STATES and task_file.is_file()
                      and is_tracked(project_dir, task_file))}
    c["c2"] = c2_criterion(task.get("predecessors") or [])
    if not c["c2"]["ok"]:
        # SEL-241 (DN-006 ADDENDUM 09): who the task waits on, named in its refusal line. Absent when c2 holds.
        out["predecessors_unfinished"] = predecessors_unfinished(task.get("predecessors") or [], c["c2"])
    c["c3"] = {"addenda": [p.name for p in addenda_for(task_file)],
               "superseding": sup.name if sup else None, "ok": sup is None}
    c["c4"] = {"spend_header": headers[HEADER_SPEND], "declared_tokens": tokens,
               "standing_band": band, "band_ref": cfg["standing_band_ref"],
               "ok": tokens is not None and tokens <= band}
    if tokens is None:
        c["c4"]["message"] = (f"Spend header {headers[HEADER_SPEND]!r} names neither `zero` nor a token count; "
                              f"expected {SPEND_GRAMMAR}")
    elif tokens > band:
        # SEL-140: the same text registration refuses with, for a band that moved down after registration.
        c["c4"]["message"] = above_band_message(tokens, band, cfg["standing_band_ref"])
    net = cand["network"]
    c["c5"] = {"network_header": headers[HEADER_NETWORK], "network_kind": net["kind"],
               "network_allowlist": net["hosts"], "ok": net["kind"] is not None}
    if net["error"]:
        c["c5"]["message"] = net["error"]
    c["c6"] = {"in_progress_claim": claim_in_flight,
               "lease_task": lease_body.get("task"),
               "lease_holder": lease_body.get("holder"),
               "ok": claim_in_flight is None}
    c["c7"] = {"branch": tree["branch"], "configured_branch": cfg["branch"],
               "dirty": tree["dirty"], "dirty_count": tree["dirty_count"],
               "dirty_paths": tree["dirty_paths"],
               "ok": (tree["branch"] == cfg["branch"] and not tree["dirty"]
                      and not tree.get("read_error"))}
    if tree.get("read_error"):
        c["c7"]["read_error"] = tree["read_error"]
    if tree.get("dirty") and tree.get("unreconciled"):
        # AD-038-R1: the paths the reconciler could not or may not commit, and why. Absent on a clean
        # tree, so the criteria vector the serial transcript holds for a launch is unchanged.
        c["c7"]["unreconciled"] = tree["unreconciled"]
    c["c8"] = {"enabled": cfg["enabled"], "stop_file": str(cfg["stop_file"]),
               "stop_file_present": stop.exists(),
               "ok": bool(cfg["enabled"]) and not stop.exists()}
    #: ADDENDUM_01's criterion, numbered beyond DN-006's table rather than renumbering it: the
    #: note's decision 2 is cited by id elsewhere and a c-number that means two things in two
    #: documents is worse than a table with a ninth row.
    c["c9"] = {"framework_layer": headers[HEADER_LAYER], "ok": True}

    # SEL-004 (AD-034). For a serial pass and a task with neither header c6 keeps its meaning and c10
    # is absent; c11 is present for every task since FRICTION-002 (below).
    parallel = cfg.get("max_parallel", MAX_PARALLEL_DEFAULT) > 1
    conc = cand["concurrency"]
    out["concurrency"] = conc
    if parallel:
        # c6 in parallel mode: no claim in flight IN THIS CHECKOUT (an exclusive task runs
        # here); claims in worktrees are the running set, and whether this task may run beside
        # them is decided by `plan_launches`, which updates this criterion.
        c["c6"] = {"in_place_claim": claim_in_flight, "running": list(running or []),
                   "max_parallel": cfg["max_parallel"],
                   "lease_holder": lease_body.get("holder"), "ok": claim_in_flight is None}
    optimistic = cfg.get("concurrency") == "optimistic"
    if conc["declared"] or parallel or optimistic:
        c["c10"] = {"declared": conc["declared"], "exclusive": conc["exclusive"],
                    "resources": conc["resources"], "paths": conc["paths"],
                    "ok": conc["error"] is None}
        if optimistic:
            # SEL-098 (AD-034-R45): said only under `optimistic`, so a `declared` project's c10 is the one it was.
            c["c10"]["concurrency"] = "optimistic"
        if conc["error"]:
            c["c10"]["message"] = conc["error"]
    # FRICTION-002 Part B (AD-034 ADDENDUM 01): every task runs in its own worktree, exclusive or not and at any
    # `max_parallel`, so c11 (the worktree path and branch are free and ignored) is every task's criterion.
    # `Exclusive:` decides only whether a task may run beside others, never where it runs.
    if conc["error"] is None:
        c["c11"] = worktree_state(project_dir, cfg)
    # SQ-010 ADDENDUM 02 D3.4: free space against this launch's own measured need, before any claim. Every
    # launch checks a tree out into a worktree. SEL-075 (AD-037-R9 as amended): under parallel dispatch the caller
    # passes the allowances of the launches still running (`disk_reserved`); the serial pass passes None. SEL-083
    # (REVIEW-006 F-04, F-05): any evaluation with a launch running passes it, and the stale launches it left out.
    c["c12"] = disk_state(project_dir, cfg, worktree=conc["error"] is None, reserved_bytes=disk_reserved,
                          reserved_stale=disk_stale)

    # QC-002 (AD-037-R6 a): a task whose last premise review filed an Issue that is still open waits on it. Absent
    # for every other task, so the criteria vector the serial transcript holds is unchanged.
    hold = (premise_holds or {}).get(task.get("artifact_id"))
    if hold:
        c["c13"] = {**hold, "ok": False}
    # SEL-130 (AD-036-R44, ADDENDUM 25): a governing note without a passing verdict no longer holds the task that
    # cites it. c14 (DESK-001, AD-036 ADDENDUM 05) re-ran the authoring gate at every launch of every citing task,
    # and since SEL-095 over the note's whole family, so a receipt line committed weeks earlier held work that designs
    # nothing. The gate acts where a note is written (R43); here the note is only carried on the row, outside the
    # criteria, for the status view and the listing (R45). No criterion is added, so the vector is unchanged.
    unverified = governing_unverified(project_dir, task_file)
    if unverified:
        out["governing_unverified"] = unverified
    # DISP-001R Part A step 2: a task whose last launch ended before any model turn waits until the launcher or
    # the task changes (`seldon.commands.dispatch._launch_holds`). Absent otherwise, like c13.
    failed_launch = (launch_holds or {}).get(task.get("artifact_id"))
    if failed_launch:
        c["c15"] = {**failed_launch, "ok": False}
    # ATTR-001 (AD-034 ADDENDUM 05): every task merges back through a rebase, and an append-only log git does not
    # merge by union conflicts on that rebase whenever main gained a line meanwhile (squiddy SQ-021, 2026-10-23). The
    # pass reads `union_state` once and passes it; absent unless it fails, like c13, so the criteria vector is unchanged.
    if union is not None and not union["ok"]:
        c["c16"] = {**union, "ok": False}
    # SEL-008 (AD-038-R8): a task that waits on a task in ANOTHER project's graph is not ready until that task reaches
    # terminal success, and a wait whose graph could not be read is not ready either (fail closed, like c14). The
    # caller reads the other graphs once per pass (`seldon.core.cross_project.unsatisfied_waits`) and passes only the
    # unsatisfied waits; absent unless it fails, like c13, so the criteria vector is unchanged for every other task.
    waits = (cross_waits or {}).get(task.get("artifact_id"))
    if waits:
        c["c17"] = {"waits_on": waits, "ok": False}
    # SEL-010R2 (AD-038-R10) as AD-038-R17 rules it (SEL-014R): a chained task waits while the OODA on its completed
    # predecessor is due or blocked. The caller reads the ledger once per pass (`ooda_waits`); present only for a task
    # with a completed predecessor in a project whose knowledge source is enabled, so every other vector, and the
    # serial transcript, are unchanged.
    gate = (ooda or {}).get(task.get("artifact_id"))
    if gate:
        c["c18"] = gate

    out["criteria"] = c
    out["eligible"] = all(v["ok"] for v in c.values())
    out["failed"] = [k for k, v in c.items() if not v["ok"]]
    return out


def first_refusal_reason(row: dict) -> str | None:
    """The refusal reason DN-006 decision 7 names, for a row that failed. Ordered so the
    SYSTEM-wide conditions are reported ahead of the task-specific ones: `disabled` and
    `stop_file` are facts about the pass, and reporting a per-task reason instead would put a
    task's name on a refusal that had nothing to do with it."""
    c = row.get("criteria") or {}
    if not c.get("c8", {}).get("ok", True):
        return "stop_file" if c["c8"]["stop_file_present"] else "disabled"
    # Free space is a fact about the machine, not the task: reported ahead of the task-specific reasons.
    if not c.get("c12", {}).get("ok", True):
        return "disk_unmeasured" if c["c12"].get("read_error") else "disk_short"
    if not c.get("c7", {}).get("ok", True):
        return c7_reason(c["c7"])
    # A fact about the checkout, like c7, so reported ahead of the task-specific reasons.
    if not c.get("c16", {}).get("ok", True):
        return "union_attribute_missing"
    if not c.get("c4", {}).get("ok", True):
        return "spend_unreadable" if c["c4"].get("declared_tokens") is None else "above_band"
    if not c.get("c5", {}).get("ok", True):
        return "network_undeclared"
    if not c.get("c10", {}).get("ok", True):
        return "concurrency_undeclared"
    if not c.get("c11", {}).get("ok", True):
        return "worktree_unavailable"
    if not c.get("c13", {}).get("ok", True):
        return "premise_false"
    # c14 (`governing_unverified`) is no longer a criterion (SEL-130, AD-036-R44); the reason stays known to the alarm
    # configuration because records written before it name it.
    if not c.get("c15", {}).get("ok", True):
        return "launch_failed"
    # SEL-241 (DN-006 ADDENDUM 09): a `precedes` predecessor that has not finished. After the task's own defects, so
    # one of them is fixed while the task waits; ahead of c17 (the same wait on another graph) and c18 (the OODA that
    # runs on the predecessor once it has finished).
    if not c.get("c2", {}).get("ok", True):
        return "predecessor_unfinished"
    if not c.get("c17", {}).get("ok", True):
        return ("waits_on_unreachable" if any(w.get("error") and w.get("state") is None
                                              and w.get("error") != "no longer resolves"
                                              for w in c["c17"]["waits_on"])
                else "waits_on_unsatisfied")
    if not c.get("c18", {}).get("ok", True):
        return ("ooda_blocked" if any(w.get("held") == "blocked" for w in c["c18"]["predecessors"])
                else "ooda_pending")
    # SEL-236 (AD-037-R37): the task's own declared dependency on seldon, ahead of the repository-wide c19.
    if not c.get("c20", {}).get("ok", True):
        return "release_lacks_change"
    # SEL-213 (AD-034 ADDENDUM 36): last, so a task another criterion holds is reported by that one.
    if not c.get("c19", {}).get("ok", True):
        return "recurring_class_hold"
    return None


def governing_unverified(project_dir: Path, task_file: Path) -> list:
    """The task's governing notes with no passing prior-art verdict (DESK-001), carried on its row and listed, never
    a hold (SEL-130, AD-036-R44: what was criterion c14).

    `[{"note", "why"}]`, empty when every one passes or the project declares no `prior_art:`
    block. A gate that cannot be evaluated is one row naming why, so the status view says it could not be read.
    """
    from seldon.core import prior_art as pa

    try:
        path = Path(project_dir) / "seldon.yaml"
        config = WP.parsed_yaml(path.read_text(encoding="utf-8")) if path.is_file() else {}
        rows = pa.registration_holds(task_file, Path(project_dir), config or {})
    except (pa.PriorArtError, OSError, yaml.YAMLError) as exc:
        return [{"note": None, "why": f"the prior-art gate cannot be evaluated: {exc}"}]
    return [{"note": r["note"], "why": r["why"]} for r in rows]


def c7_reason(c7: dict) -> str:
    """Which half of c7 failed. **`dirty_tree` only when there is a path to name**
    (ai-readiness-kg/cc_tasks/2026-10-09_main_green_dispatch_stuck_without_a_path.md decision 3).

    The incident: the daily suite's worktree is a detached HEAD, so c7 failed on its branch half
    with a clean tree, and the pass reported `dirty_tree`, printed `dirty: (branch)`, and after
    three passes wrote a `dispatch_stuck` whose `dirty_paths` was `[]`. A refusal that names no
    dirt sends the reader looking for dirt. A dirty tree on the wrong branch is reported as dirty,
    because the paths are the more specific evidence."""
    if c7.get("read_error"):
        return "tree_unreadable"
    if c7.get("dirty"):
        return "dirty_tree"
    return "wrong_branch"


def fifo(rows: list, lane: dict | None = None, first=(), fixes=()) -> list:
    """DN-006 decision 9: FIFO by `created_at` among eligible tasks, and nothing else. The
    Desktop orders work with `precedes` edges; a priority field would be a value nobody
    measured.

    SEL-054 (AD-038-R40): with a `dispatch.coordination_lane`, the tasks its pattern names go first, FIFO among
    themselves. A class named once in configuration, not a value an author sets per task.

    SEL-098 (AD-034-R46): `first` names the tasks whose redrive goes first among launches, a kept branch's under
    `optimistic` (`optimistic.redrive_first`), FIFO among themselves. Measured, not set: the branch holds paths now.

    SEL-142 (AD-034 ADDENDUM 30, factory filing 4584424b): under `declared`, `first` is `finished_first`, the finished
    work waiting to land. A `declared` project with none orders exactly as before.

    SEL-162 (AD-034 ADDENDUM 35): `fixes` names the fixes for a fault that has recurred (`fix_first.annotate`, the
    class `dispatch.recurring_fix_first` names once), which go next after `first`, FIFO among themselves. A task in
    both is in `first`. A project without the key passes none and orders exactly as before.

    SEL-295 (AD-034 ADDENDUM 52): the rows `asked_first.annotate` marked, work he asked for, go next after `fixes`. Read
    from the row, not an argument, because the mark is the judgement's own record and callers pin this signature.

    Each row leaves with `ORDER_KEY`, the class that put it where it is (`ORDER_CLASSES`)."""
    from seldon.core import asked_first as AF
    from seldon.core import lane as LN
    first = set(first or ())
    fixes = set(fixes or ())
    for r in rows:
        tid = r.get("task_id")
        r[ORDER_KEY] = (ORDER_LANE if LN.is_lane(r.get("name"), lane) else ORDER_FINISHED if tid in first
                        else ORDER_FIX if tid in fixes else ORDER_ASKED if r.get(AF.ROW_KEY) else ORDER_FILED)
    # Within the lane, finished work and the fixes still go first, as before.
    return sorted(rows, key=lambda r: (r[ORDER_KEY] != ORDER_LANE, r.get("task_id") not in first,
                                       r.get("task_id") not in fixes, not r.get(AF.ROW_KEY),
                                       r.get("created_at") or "", r.get("task_id") or ""))


#: SEL-295 (AD-034 ADDENDUM 52): the classes `fifo` orders by, first to last, as `dispatch status`, the pass's lines and
#: a row's `ORDER_KEY` name them.
ORDER_KEY = "order_class"
ORDER_LANE, ORDER_FINISHED, ORDER_FIX = "coordination_lane", "finished_work", "recurring_fix"
ORDER_ASKED, ORDER_FILED = "asked_for", "first_filed"
ORDER_CLASSES = (ORDER_LANE, ORDER_FINISHED, ORDER_FIX, ORDER_ASKED, ORDER_FILED)


def order_line(rows: list) -> str | None:
    """The pass's one line on its order: each class ahead of first filed, first to last, with its candidates. None when
    every candidate is ordered by when it was filed."""
    ahead = [(c, [str(r.get("task_id"))[:8] for r in rows if r.get("candidate") and r.get(ORDER_KEY) == c])
             for c in ORDER_CLASSES[:-1]]
    said = [f"{c} {', '.join(ids)}" for c, ids in ahead if ids]
    if not said:
        return None
    rest = sum(1 for r in rows if r.get("candidate") and r.get(ORDER_KEY) == ORDER_FILED)
    return f"order: {'; '.join(said)}; then {rest} by when they were filed (AD-034 ADDENDUM 52)"


def finished_first(events: list, landing, branch_exists) -> set:
    """SEL-142 Part A (AD-034 ADDENDUM 30): the tasks whose launch goes first under `declared`, finished work waiting to
    land. Each is (a) a task whose newest `dispatch_finished` did not land and named a branch that still exists (its
    redrive lands a kept branch; `optimistic.kept_candidates`' reading), or (b) a task in `landing`, the open tasks
    carrying a `lands` edge to a blocked task (`filing.landing_tasks`, Part B).

    Why first: shortest remaining processing time (Schrage 1968) minimises mean time in system on one server by serving
    the job with least remaining work, and a finished, kept branch has the least of any queued task; factory's
    measurement (DIAG-003: 521.6 h block-to-landing against 284.2 h to first act over 33 landings; FAC-155 ADDENDUM 01
    section 3: conflicts 0, 2, 8 with each wait) is the cost of not doing so. `docs/evidence/finished_work_first/`.

    Args:
        events: The project's event store.
        landing: Task ids carrying a `lands` edge.
        branch_exists: ``branch -> bool``, whether `refs/heads/<branch>` is there now.
    """
    from seldon.core import optimistic as OP
    out = set(landing or ())
    last: dict = {}
    for e in events:
        if e.get("event_type") == EVENT_FINISHED:
            p = e.get("payload") or {}
            if p.get("task_id"):
                last[p["task_id"]] = p
    for tid in OP.kept_candidates(events):
        if branch_exists(last[tid]["branch"]):
            out.add(tid)
    return out


def api_key_present(env: dict | None = None) -> str | None:
    """The name of the first API-key variable set, or None. DD-007."""
    env = os.environ if env is None else env
    for var in API_KEY_VARS:
        if env.get(var):
            return var
    return None
