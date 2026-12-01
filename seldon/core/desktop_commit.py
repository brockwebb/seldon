"""The tool that writes a governed file commits it (DESK-001).

    seldon commit-governed <path> [<path> ...] [--project DIR]   # CLI
    seldon_commit_governed(project_dir, paths)                     # MCP, for Desktop

**The condition.** A Desktop session writes design notes, addenda and task files through the
Filesystem MCP. It has no shell and so no commit path. `seldon cc register` commits the task file
and its governing note (d6a1f467, SEL-006) and nothing else, so every other note Desktop wrote left
the tree dirty, the dispatcher refused every candidate on c7 every five minutes, and the operator
found out hours later: 2026-09-22 (DN-008, 3 hours), 2026-10-12 (MODEL-003, 36 hours, Issue
7e70aeb0), 2026-10-14 (DN-014 ADDENDUM 01, 14 hours). AD-036-R11 already rules that "an automatic
writer commits what it writes"; this is the commit path for the writer that had none.

**What it does.** Commits exactly the named paths, through the hooks (never `--no-verify`), with a
message `desktop: <kind>: <basename>`. It refuses, before staging anything:
  - a path outside the configured roots (`desktop_commit.roots`; default `DEFAULT_ROOTS`), or, in a project
    that declares `desktop_commit.paths` (SEL-020), outside that list;
  - a path that escapes the project, does not exist, is gitignored, or has nothing to commit;
  - a file under a scanned root (`desktop_commit.scan`) the secret scanner flags (FC-02: each
    handoff is scanned before it is committed; seldon's `.gitignore`).
A hook refusal is returned with the hook's text verbatim, and everything this call staged is
unstaged again. It never runs `git add -A` and never commits a path it was not given: the commit
is pathspec-limited (`dispatch.commit_paths`), so another session's staged or dirty files stay
exactly as they were.

**A ruling's record commits with its note, and only with it (DESK-002).** The register files
(`decisions.register_dir`, `*.yaml`) and the rendered `REGISTER.md` are outside the roots: AD-033-R2
makes `seldon decision` their one writer. But the commit gate refuses a design note whose label has
no record in the staged register, and a Desktop session writes that record itself
(`seldon_decision_accept`) while writing the note. So a register file is accepted in the SAME call as
a design note one of whose labels it carries an event about, and `REGISTER.md` with such a file;
alone, or beside a note that does not label it, each still refuses as `outside_roots` (Issue 5c689098).

**The verdict ledger commits with its note, and only with it (SEL-029 Part B, AD-036-R20).** The same shape for the
prior-art verdict ledger (`prior_art.verdict_ledger`: the governed ledger, or `gate.verdict_ledger_without_governed`).
The commit gate (AD-036-R4) reads a note's verdict from the STAGED ledger and tells the caller to stage it, so a
verified note was uncommittable through this tool (SEL-026, hazbrief-mcp DN-022). The ledger is accepted in a call
naming a design note or addendum whose current bytes have a verdict in it; alone, or beside files it holds no verdict
for, it refuses as `outside_roots`. It is not named in the message (`desktop: design: <basename>`).

**A task addendum carries no candidacy header (SEL-029 Part C, AD-038-R24).** A `cc_tasks/*_ADDENDUM_*.md` carrying
`**Spend:**`, `**Network:**`, `**Framework layer served:**` or `**Exclusive:**` refuses as `addendum_carries_header`:
the dispatcher reads those from the task file only (AD-038-R11), so the addendum's value would be silently ignored.

**A per-project allowlist (SEL-020).** A project whose Desktop writes are not seldon's layout (the
factory repository: `decisions.md`, `friction-log.md`, `reviews/`) declares `desktop_commit.paths`, a
list of exact files and of directories written with a trailing `/` (gitignore(5)'s own convention for
"this names a directory"). Declared, it REPLACES the fixed roots; absent, nothing changes. Two rules keep
the wider list from loosening the gate: every path such a call commits is secret-scanned (not only those
under `scan.roots`), so the list is refused without `scan.command`; and the hooks and the register rule
apply as before. `roots` and `paths` together are refused: one project has one allowlist. Directories
named by a default root keep its kind in the message (`task`, `handoff`); any other directory is named by
itself (`docs`), an exact file by `file`.

**A glob in the declared list (SEL-066, factory 687837e8).** An entry holding `*`, `?` or `[` is a git `wildmatch`
pattern, read by the one matcher AD-038-R49 names (`seldon.core.wildmatch`: `*` does not cross `/`, `**` does), so
`for_operator/[0-9]*.md` takes the dated items the tick files and leaves `for_operator/done/` out. Every exact file
and `dir/` entry means what it meant: an entry is matched as an exact path first.

**A tracked deletion (SEL-066, factory 7647be0f; AD-038-R51, SEL-070).** A path that git tracks and the working tree
has deleted is committed as a deletion (`git rm --cached`) in the same pathspec-limited commit as the call's other
paths, so an operator's move to `done/` is one governed commit, ONLY when a declared `desktop_commit.deletable`
pattern (git `wildmatch`, R49's matcher) names it. REVIEW-002 F-01: SEL-066 admitted any tracked path under the roots,
so a Desktop session could commit the deletion of a gated AD note, a registered task file or a RESULT with no judge,
and the pre-commit hook reads additions only. Never deletable, whatever is declared: a path under the governed roots
(`DEFAULT_ROOTS`, the record itself; a `deletable` pattern that can reach one refuses at load), a gated design note,
and a registered artifact's `source_file` (read from the graph; a graph that cannot be read refuses the deletion,
since nothing then shows the path is not one). A deletion has no bytes, so it is not scanned, read or registered; a
path git does not track still refuses as `not_found`. The hook's filter is unchanged: it guards every commit, the
operator's own `git rm` included, and that deletion is the operator's authority (git keeps the bytes).

**Drafts.** A gated design note with no passing prior-art verdict for its bytes is committed with
`draft:` in the subject (`desktop: draft: design: <name>`), which the commit-msg hook admits
(AD-036 ADDENDUM 05). Verification is not run here: it costs library searches, and registration
runs it for the notes a task names (SEL-006). The return says which notes went in as drafts and the
command that clears each.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

from seldon.core import dispatch as D

#: The roots a Desktop write may be committed from, and the kind each names in the message. The
#: task's list (DESK-001 Part A step 1): what Desktop writes, and nothing a session's code lives in.
DEFAULT_ROOTS = {
    "docs/design/": "design",
    "cc_tasks/": "task",
    "handoffs/": "handoff",
    "issues/": "issue",
    "ontology/": "ontology",
}

# Refusal reasons: the first token of a refusal, so callers and tests branch on one vocabulary.
OUTSIDE_ROOTS = "outside_roots"
OUTSIDE_PROJECT = "outside_project"
NOT_FOUND = "not_found"
IGNORED = "ignored"
UNCHANGED = "unchanged"
SECRET_FOUND = "secret_found"
SCAN_FAILED = "scan_failed"
HOOK_REFUSED = "hook_refused"
NO_PATHS = "no_paths"
#: SEL-070 (AD-038-R51): a tracked deletion no declaration admits, or one of a governed record.
DELETION_REFUSED = "deletion_refused"

#: The kind a register file or REGISTER.md is named by in the commit message (DESK-002).
REGISTER_KIND = "register"

#: The kind an exact file of a declared `desktop_commit.paths` list is named by in the message (SEL-020).
FILE_KIND = "file"

#: The trailer `squiddy.secret_scan` prints as its last line (`scanned N file(s); exit 1`). Exit 1
#: is a finding only with it: a scanner that never started (an import error, a missing module)
#: also exits 1, and that is SCAN_FAILED, not SECRET_FOUND (DESK-003, Issue cf57b8e5).
SCAN_FOUND_TRAILER = re.compile(r"^scanned \d+ file\(s\); exit 1$", re.MULTILINE)


class CommitConfigError(ValueError):
    """`desktop_commit:` in seldon.yaml does not parse."""


@dataclass
class Settings:
    roots: dict                                   # {"docs/design/": "design", ...}
    scan_roots: list = field(default_factory=list)
    scan_command: list = field(default_factory=list)
    files: dict = field(default_factory=dict)     # {"decisions.md": "file"}; declared `paths` only (SEL-020)
    scan_all: bool = False                        # declared `paths`: every committed path is scanned
    globs: dict = field(default_factory=dict)     # {"for_operator/[0-9]*.md": "for_operator"}; SEL-066 (687837e8)
    deletable: list = field(default_factory=list)  # wildmatch patterns a tracked deletion may match; SEL-070 (R51)


def settings(project_dir: Path, config: dict) -> Settings:
    """The `desktop_commit:` block, with defaults. Raises CommitConfigError on a malformed one."""
    block = (config or {}).get("desktop_commit") or {}
    if not isinstance(block, dict):
        raise CommitConfigError("desktop_commit must be a mapping")
    files: dict = {}
    globs: dict = {}
    declared = "paths" in block
    if declared:
        if "roots" in block:
            raise CommitConfigError("desktop_commit declares both `paths` and `roots`; one project has one "
                                    "allowlist, so keep `paths` (SEL-020) or `roots`, not both")
        roots, files, globs = _declared_paths(project_dir, block["paths"])
    else:
        roots = block.get("roots", DEFAULT_ROOTS)
        if not isinstance(roots, dict) or not roots or not all(
                isinstance(k, str) and isinstance(v, str) and v for k, v in roots.items()):
            raise CommitConfigError("desktop_commit.roots must map a directory to a kind name")
        roots = {k.rstrip("/") + "/": v for k, v in roots.items()}
    scan = block.get("scan") or {}
    if not isinstance(scan, dict):
        raise CommitConfigError("desktop_commit.scan must be a mapping {roots, command}")
    scan_roots = [r.rstrip("/") + "/" for r in scan.get("roots") or []]
    command = scan.get("command") or []
    if scan_roots and (not isinstance(command, list) or not command):
        raise CommitConfigError("desktop_commit.scan.command must be a non-empty list when "
                                "scan.roots is set")
    if declared and (not isinstance(command, list) or not command):
        raise CommitConfigError("desktop_commit.paths needs desktop_commit.scan.command: every path a declared "
                                "list commits is secret-scanned (FC-02), so the wider list never commits unscanned")
    # A relative program path is relative to the project (seldon.yaml's own convention for
    # sibling repositories, e.g. `../squiddy/...`); a bare name is looked up on PATH. Absolutized
    # lexically, never with resolve(): a venv's `bin/python` is a symlink, and following it lands
    # on the bare interpreter, which runs outside the venv (DESK-003).
    if command:
        # SEL-071 (REVIEW-002 F-21): against the PRIMARY checkout (`worktree.anchor`), not `project_dir`: from a
        # worktree under `.claude/worktrees/`, `../squiddy/...` named a directory that does not exist. The resolver is
        # the hive's (`hive.resolve_argv`): lexical, so the venv interpreter's symlink is kept (DESK-003).
        from seldon.core import hive as HV
        from seldon.core import worktree as WT
        command = HV.resolve_argv(list(command), WT.anchor(Path(project_dir)),
                                  "desktop_commit.scan.command")
    return Settings(roots=roots, scan_roots=scan_roots, scan_command=[str(c) for c in command],
                    files=files, scan_all=declared, globs=globs, deletable=_deletable(block.get("deletable")))


def _deletable(value) -> list:
    """`desktop_commit.deletable` (SEL-070, AD-038-R51): git `wildmatch` patterns of the tracked paths whose deletion
    this tool may commit. Absent is none. A pattern that may match a path under a governed root (`DEFAULT_ROOTS`) is
    refused here: the overlap test is `dispatch.globs_may_overlap`, sound and one-sided, so a doubtful pattern refuses
    rather than admitting a record's deletion."""
    from seldon.core import wildmatch as WM
    if value is None:
        return []
    if not isinstance(value, list) or not value or not all(isinstance(x, str) and x.strip() for x in value):
        raise CommitConfigError(f"desktop_commit.deletable must be a non-empty list of project-relative wildmatch "
                                f"patterns, got {value!r}")
    for pattern in value:
        if Path(pattern).is_absolute() or ".." in Path(pattern).parts:
            raise CommitConfigError(f"desktop_commit.deletable entry {pattern!r} must be inside the project")
        try:
            WM.compile_pattern(pattern)
        except WM.PatternError as exc:
            raise CommitConfigError(f"desktop_commit.deletable entry: {exc}") from exc
        hit = [root for root in DEFAULT_ROOTS if D.globs_may_overlap(pattern, root)]
        if hit:
            raise CommitConfigError(f"desktop_commit.deletable entry {pattern!r} may match a path under {hit[0]}, a "
                                    f"governed record no Desktop deletion may remove (AD-038-R51)")
    return list(value)


def _declared_paths(project_dir: Path, paths) -> tuple:
    """`desktop_commit.paths` as `(directory roots {dir/: kind}, exact files {path: "file"}, globs {pattern: kind})`.
    Each entry is a project-relative path; a directory is written with a trailing `/`, and one written without it is
    refused (it would match only a file of that name, so every write under it would refuse as outside_roots).

    SEL-066 (factory 687837e8): an entry holding `*`, `?` or `[` is also a git `wildmatch` pattern, read by R49's one
    matcher (`seldon.core.wildmatch`: `*` does not cross `/`, `**` does), so `for_operator/[0-9]*.md` takes the dated
    items and leaves `for_operator/done/` out. It stays an exact file as well, so a name that holds a glob character
    and was committed as itself before still is. A glob written as a directory (`a/*/`) is refused: a pattern names
    files, and `a/*/**` says the other thing explicitly."""
    from seldon.core import wildmatch as WM
    if not isinstance(paths, list) or not paths:
        raise CommitConfigError("desktop_commit.paths must be a non-empty list of project-relative paths")
    roots: dict = {}
    files: dict = {}
    globs: dict = {}
    for entry in paths:
        if not isinstance(entry, str) or not entry.strip("/ "):
            raise CommitConfigError(f"desktop_commit.paths entry {entry!r} is not a path")
        if Path(entry).is_absolute() or ".." in Path(entry).parts:
            raise CommitConfigError(f"desktop_commit.paths entry {entry!r} must be inside the project, "
                                    f"relative to it")
        if WM.is_glob(entry):
            if entry.endswith("/"):
                raise CommitConfigError(f"desktop_commit.paths entry {entry!r} is a glob written as a directory; a "
                                        f"pattern names files: write {entry}** for everything below it")
            try:
                WM.compile_pattern(entry)
            except WM.PatternError as exc:
                raise CommitConfigError(f"desktop_commit.paths entry: {exc}") from exc
            files[entry] = FILE_KIND
            globs[entry] = _glob_kind(entry)
        elif entry.endswith("/"):
            roots[entry] = DEFAULT_ROOTS.get(entry, entry.rstrip("/"))
        elif (Path(project_dir) / entry).is_dir():
            raise CommitConfigError(f"desktop_commit.paths entry {entry!r} is a directory: write it {entry}/")
        else:
            files[entry] = FILE_KIND
    return roots, files, globs


def _glob_kind(pattern: str) -> str:
    """The kind a glob's files are named by in the message: the default root's kind when the pattern lies under one,
    else its literal leading directory (`for_operator`), as a declared directory is named by itself; `file` when the
    glob is at the top level."""
    head = pattern.split("/")
    literal = []
    for part in head[:-1]:
        if any(c in part for c in "*?["):
            break
        literal.append(part)
    if not literal:
        return FILE_KIND
    root = "/".join(literal) + "/"
    for known, kind in DEFAULT_ROOTS.items():
        if root.startswith(known):
            return kind
    return "/".join(literal)


@dataclass
class Outcome:
    committed: bool
    sha: Optional[str] = None
    message: Optional[str] = None
    paths: list = field(default_factory=list)
    drafts: list = field(default_factory=list)      # [{"note", "why"}]
    refusal: Optional[str] = None                   # reason token
    detail: str = ""                                # human text; the hook's verbatim on HOOK_REFUSED
    registered: list = field(default_factory=list)  # [{"path", "artifact_id"}], SEL-023 Part C (AD-038-R20)
    unregistered: list = field(default_factory=list)  # [{"path", "refusal"}]: committed, registration refused
    deleted: list = field(default_factory=list)     # tracked deletions the commit carries (SEL-066, 7647be0f)

    def as_dict(self) -> dict:
        return dict(self.__dict__)


def _refuse(reason: str, detail: str, paths=()) -> Outcome:
    return Outcome(committed=False, refusal=reason, detail=f"{reason}: {detail}", paths=list(paths))


def _normalize(project_dir: Path, raw: str) -> Optional[str]:
    """The project-relative posix path, or None when it escapes the project."""
    p = Path(raw).expanduser()
    full = p if p.is_absolute() else project_dir / p
    try:
        return full.resolve().relative_to(project_dir).as_posix()
    except ValueError:
        return None


def kind_of(rel: str, s: Settings) -> Optional[str]:
    """The kind name of the root `rel` is under (or of the declared file it is), longest root first; None
    outside every root."""
    if rel in s.files:
        return s.files[rel]
    for root in sorted(s.roots, key=len, reverse=True):
        if rel.startswith(root):
            return s.roots[root]
    if s.globs:
        from seldon.core import wildmatch as WM
        for pattern, kind in s.globs.items():
            if WM.match(pattern, rel):
                return kind
    return None


def message_for(rels: list, s: Settings, draft: bool) -> str:
    """`desktop: <kind>: <basename>[, <basename>]; <kind>: ...`, `draft: ` after `desktop: `."""
    groups: dict = {}
    for rel in rels:
        groups.setdefault(kind_of(rel, s) or REGISTER_KIND, []).append(Path(rel).name)
    body = "; ".join(f"{k}: {', '.join(names)}" for k, names in groups.items())
    return f"desktop: {'draft: ' if draft else ''}{body}"


def unverified_notes(project_dir: Path, config: dict, rels: list) -> list[dict]:
    """The gated design notes among `rels` with no passing prior-art verdict for their bytes."""
    from seldon.core import prior_art as pa

    if not isinstance(config.get("prior_art"), dict):
        return []
    s = pa.settings(project_dir, config)
    notes = [r for r in rels if pa.is_gated(s, r)]
    return [{"note": r["note"], "why": r["why"]}
            for r in pa.gate_status(project_dir, config, notes) if not r["ok"]]


def _scan(project_dir: Path, s: Settings, rels: list) -> Optional[Outcome]:
    targets = [r for r in rels if s.scan_all or any(r.startswith(root) for root in s.scan_roots)]
    if not targets:
        return None
    try:
        r = subprocess.run([*s.scan_command, *targets], cwd=project_dir, capture_output=True,
                           text=True)
    except OSError as exc:
        return _refuse(SCAN_FAILED, f"the secret scan could not run ({' '.join(s.scan_command)}): "
                                    f"{exc}", targets)
    if r.returncode == 1 and SCAN_FOUND_TRAILER.search(r.stdout or ""):
        return _refuse(SECRET_FOUND, f"the secret scan flagged {', '.join(targets)}; nothing was "
                                     f"staged: {(r.stdout or r.stderr).strip()}", targets)
    if r.returncode != 0:
        return _refuse(SCAN_FAILED, f"the secret scan exited {r.returncode} without a finding: "
                                    f"{(r.stderr or r.stdout).strip()}", targets)
    return None


def _register_refusal(project_dir: Path, config: dict, rels: list, register_rels: list) -> Optional[Outcome]:
    """None when every register path in the call answers a label of a design note in the call."""
    from seldon.core import decisions as dr

    def refuse(rel: str, why: str) -> Outcome:
        return _refuse(OUTSIDE_ROOTS, f"{rel}: {why}; a register file or REGISTER.md commits through this "
                                      f"tool only with the design note whose label it answers, in the same "
                                      f"call (DESK-002, AD-033-R2)", [rel])
    try:
        ds = dr.settings(project_dir, config)
    except dr.RegisterError as exc:
        return _refuse("config_invalid", str(exc))
    labels: dict = {}
    for rel in rels:
        if ds is not None and dr.is_design_note(ds, rel):
            for qid in dr.labeled_ids_in(ds, rel, (project_dir / rel).read_text(encoding="utf-8")):
                labels.setdefault(qid, rel)
    records = [r for r in register_rels if r.endswith(".yaml")]
    for rel in records:
        try:
            qid = (yaml.safe_load((project_dir / rel).read_text(encoding="utf-8")) or {}).get("id")
        except yaml.YAMLError as exc:
            return refuse(rel, f"not YAML ({exc})")
        if qid not in labels:
            return refuse(rel, f"it is about {qid}, which no design note in this call labels"
                               + (f" (they label {', '.join(sorted(labels))})" if labels else ""))
    for rel in register_rels:
        if rel not in records and not records:
            return refuse(rel, "no register record in this call")
    return None


def _ledger_rel(project_dir: Path, config: dict) -> Optional[str]:
    """The project-relative path of this project's prior-art verdict ledger (`prior_art.verdict_ledger`), or None
    when the project has no prior-art gate or the ledger lies outside it. A `prior_art:` block that does not parse
    gives None here: the ledger then refuses as `outside_roots`, as it did before SEL-029, and the commit hook names
    the configuration error itself."""
    from seldon.core import prior_art as pa

    if not isinstance((config or {}).get("prior_art"), dict):
        return None
    try:
        ledger = pa.verdict_ledger(project_dir, config)
    except pa.PriorArtError:
        return None
    return _normalize(project_dir, str(ledger))


def _ledger_refusal(project_dir: Path, config: dict, rels: list, ledger_rel: str) -> Optional[Outcome]:
    """None when a design note or addendum in this call has a verdict for its current bytes in the ledger being
    committed (SEL-029 Part B, AD-036-R20); else `outside_roots`, saying why. Mirrors DESK-002's register exception:
    the ledger is the proof the commit gate (AD-036-R4) reads from the index, so it commits with the note it proves,
    and never alone."""
    from seldon.core import prior_art as pa

    def refuse(why: str) -> Outcome:
        return _refuse(OUTSIDE_ROOTS, f"{ledger_rel}: {why}; the verdict ledger commits through this tool only beside "
                                      f"a design note or addendum it holds a verdict for, in the same call (SEL-029, "
                                      f"AD-036-R20)", [ledger_rel])
    try:
        have = pa.verdicts_from_lines((project_dir / ledger_rel).read_text(encoding="utf-8").splitlines(), ledger_rel)
    except (OSError, UnicodeDecodeError, pa.PriorArtError) as exc:
        return refuse(f"it cannot be read ({exc})")
    addenda = {(a.get("path"), a.get("sha256")) for by_sha in have.values() for v in by_sha.values()
               for a in (v.get("addenda") or []) if isinstance(a, dict)}
    others = [r for r in rels if r != ledger_rel]
    for rel in others:
        sha = pa._sha((project_dir / rel).read_bytes())
        if sha in (have.get(rel) or {}) or (rel, sha) in addenda:
            return None
    return refuse("it holds no verdict for the current bytes of " + (", ".join(others) if others else
                                                                      "any file in this call (it was named alone)"))


def _addendum_refusal(project_dir: Path, s: Settings, rels: list) -> Optional[Outcome]:
    """`addendum_carries_header` for the first task addendum in the call that carries a candidacy header
    (SEL-029 Part C, AD-038-R24)."""
    for rel in rels:
        if kind_of(rel, s) == DEFAULT_ROOTS["cc_tasks/"] and D.is_addendum_name(rel):
            why = D.addendum_header_refusal((project_dir / rel).read_text(encoding="utf-8", errors="surrogateescape"))
            if why:
                return Outcome(committed=False, refusal=D.ADDENDUM_CARRIES_HEADER, detail=f"{why}: {rel}",
                               paths=[rel])
    return None


def _register_path(project_dir: Path, config: dict, rel: str) -> bool:
    """`rel` is a file of this project's register, or its rendered REGISTER.md."""
    from seldon.core import decisions as dr

    try:
        ds = dr.settings(project_dir, config)
    except dr.RegisterError:
        return False
    if ds is None:
        return False
    prefix = ds.register_dir.rstrip("/") + "/"
    return rel == ds.rendered or (rel.startswith(prefix) and rel.endswith(".yaml")
                                  and "/" not in rel[len(prefix):])


def _tracked(project_dir: Path, rel: str) -> bool:
    """`rel` is in the index or in HEAD: a deletion of it is a change git can commit (a `git rm` already staged
    leaves it in HEAD only)."""
    if D.git(project_dir, "ls-files", "--error-unmatch", "--", rel).returncode == 0:
        return True
    return D.git(project_dir, "cat-file", "-e", f"HEAD:{rel}").returncode == 0


def registered_source(project_dir: Path, config: dict, rel: str) -> Optional[str]:
    """The id of an artifact whose `source_file` is `rel` in this project's graph, or None. A project with no `neo4j:`
    block has no graph, so nothing in it is registered. Raises when the graph is declared and cannot be read: the
    caller refuses the deletion rather than guess (SEL-070, AD-038-R51)."""
    if not (config or {}).get("neo4j"):
        return None
    from seldon.config import get_neo4j_driver
    driver = get_neo4j_driver(config)
    try:
        with driver.session(database=config["neo4j"]["database"]) as s:
            # `:Artifact`, every Seldon node's label (AD-029 addendum: a co-tenant's node is never read as ours).
            rec = s.run("MATCH (a:Artifact) WHERE a.source_file = $rel RETURN a.artifact_id AS id LIMIT 1",
                        rel=rel).single()
    finally:
        driver.close()
    return rec["id"] if rec else None


def deletion_refusal(project_dir: Path, config: dict, s: Settings, rel: str) -> Optional[str]:
    """Why this tool may not commit the deletion of tracked `rel`, or None (SEL-070, AD-038-R51; REVIEW-002 F-01)."""
    from seldon.core import wildmatch as WM
    root = next((r for r in DEFAULT_ROOTS if rel.startswith(r)), None)
    if root is not None:
        return (f"{rel} is under {root}, the governed record (a task file, its RESULT, a design note, a handoff); "
                f"its deletion is not committed through this tool, whose judges read additions only. Restore it "
                f"(`git restore -- {rel}`), or retire it through its own command (AD-038-R51)")
    if not any(WM.match(p, rel) for p in s.deletable):
        return (f"{rel} matches no `desktop_commit.deletable` pattern"
                + (f" ({', '.join(s.deletable)})" if s.deletable else " (none is declared)")
                + "; a tracked deletion is committed here only for a path the project declared deletable "
                  "(AD-038-R51)")
    gated = _gated_note(project_dir, config, rel)
    if gated:
        return f"{rel} is a gated design note; its deletion is a decision's, not this tool's (AD-038-R51)"
    try:
        aid = registered_source(project_dir, config, rel)
    except Exception as exc:                                         # noqa: BLE001 -- returned as the refusal
        return (f"the graph could not be read to show {rel} is not a registered artifact's source file "
                f"({type(exc).__name__}: {exc}); nothing is deleted (AD-038-R51)")
    if aid:
        return (f"{rel} is the source file of registered artifact {aid}; the graph would keep a `source_file` that no "
                f"longer exists, so its deletion is not committed through this tool (AD-038-R51)")
    return None


def _gated_note(project_dir: Path, config: dict, rel: str) -> bool:
    """Whether `rel` is a design note the prior-art gate governs (AD-036). No `prior_art:` block is no gate."""
    from seldon.core import prior_art as pa
    if not isinstance((config or {}).get("prior_art"), dict):
        return False
    return bool(pa.is_gated(pa.settings(project_dir, config), rel))


def _unstage(project_dir: Path, rels: list) -> None:
    """Put the index back for exactly these paths after a refused commit."""
    if D.git(project_dir, "rev-parse", "--verify", "-q", "HEAD").returncode == 0:
        D.git(project_dir, "reset", "-q", "--", *rels)
    else:
        D.git(project_dir, "rm", "--cached", "-q", "--ignore-unmatch", "--", *rels)


#: A cc_tasks file that is a task's base file: not an addendum, a RESULT, a SUBRESULT or an OODA record, each of
#: which belongs to a registered task and is never registered on its own.
_BASE_TASK_RE = re.compile(r"^cc_tasks/(?!.*_ADDENDUM)(?!.*_(?:SUB)?RESULT)(?!.*\.ooda)[^/]+\.md$")


def is_base_task_file(rel: str) -> bool:
    return bool(_BASE_TASK_RE.match(rel))


def register_committed_tasks(project_dir: Path, config: dict, rels: list, actor: str,
                             on_behalf_of: Optional[str] = None) -> tuple:
    """SEL-023 Part C (AD-038-R20): register each committed base task file no task holds yet.

    Called after the commit, so a refusal leaves a committed, unregistered file (a clean tree, nothing dispatchable)
    rather than an untracked one that stalls the queue on c7, which is what a refusal before the commit did
    (DESK-001). Returns `(registered, unregistered)`; a registration that cannot run at all (the graph down) is one
    `unregistered` row per file carrying the error, never an exception that would hide the commit that landed.
    `on_behalf_of` names the writer `actor` registers for (SEL-081 F-06; `register_task_file`).
    """
    rels = [r for r in rels if is_base_task_file(r)]
    if not rels:
        return [], []
    registered, unregistered = [], []
    try:
        from seldon.commands.cc import _find_existing, _get_domain_config, register_task_file
        from seldon.config import get_neo4j_driver
        driver = get_neo4j_driver(config)
    except Exception as exc:                                        # noqa: BLE001 -- reported per file, below
        return [], [{"path": r, "refusal": f"the graph cannot be opened ({type(exc).__name__}: {exc})"} for r in rels]
    database = config["neo4j"]["database"]
    try:
        for rel in rels:
            try:
                if _find_existing(driver, database, rel):
                    continue
                out = register_task_file(project_dir=project_dir, config=config, driver=driver, database=database,
                                         domain_config=_get_domain_config(config), session_id=None,
                                         task_path=project_dir / rel, actor=actor, on_behalf_of=on_behalf_of)
                registered.append({"path": rel, "artifact_id": out["artifact_id"]})
            except (ValueError, FileNotFoundError) as exc:
                unregistered.append({"path": rel, "refusal": str(exc)})
    finally:
        driver.close()
    return registered, unregistered


def commit_governed(project_dir: Path, paths: list, config: Optional[dict] = None,
                    register_tasks: bool = False, actor: str = "desktop") -> Outcome:
    """Commit exactly `paths` through the hooks. See the module docstring for every refusal.

    Args:
        project_dir: The project (repository top level) the paths belong to.
        paths: Project-relative or absolute paths of files under the configured roots.
        config: Parsed seldon.yaml; read from `project_dir` when None.
        register_tasks: After the commit, register each committed base task file under cc_tasks/ that is not yet
            registered (SEL-023 Part C, AD-038-R20), as `actor`. The MCP tool and the CLI pass True.
        actor: Recorded as the registration's created_by.

    Returns:
        An `Outcome`. `sha` is the full commit sha when `committed`.
    """
    project_dir = Path(project_dir).expanduser().resolve()
    if config is None:
        from seldon.config import load_project_config
        config = load_project_config(project_dir)
    try:
        s = settings(project_dir, config)
    except CommitConfigError as exc:
        return _refuse("config_invalid", str(exc))
    if not paths:
        return _refuse(NO_PATHS, "name at least one path")
    rels, register_rels, ledger_rels, deleted = [], [], [], []
    ledger = _ledger_rel(project_dir, config)
    for raw in paths:
        rel = _normalize(project_dir, str(raw))
        if rel is None:
            return _refuse(OUTSIDE_PROJECT, f"{raw} is not inside {project_dir}", [raw])
        if kind_of(rel, s) is None and _register_path(project_dir, config, rel):
            register_rels.append(rel)      # judged below, against the notes of this call
        elif kind_of(rel, s) is None and rel == ledger:
            ledger_rels.append(rel)        # judged below, against the notes of this call (SEL-029 Part B)
        elif kind_of(rel, s) is None:
            return _refuse(OUTSIDE_ROOTS, f"{rel} is under none of {', '.join([*s.files, *s.roots])}; this tool "
                                          f"commits only what a Desktop session writes", [rel])
        if not (project_dir / rel).is_file():
            # SEL-066 (factory 7647be0f): a path git tracks and the working tree has deleted is a deletion to commit,
            # under the same roots. It is not read, scanned or registered (there are no bytes), and it is staged with
            # `git rm --cached` in the same pathspec-limited commit, so an operator's move is one governed commit.
            if not (project_dir / rel).exists() and _tracked(project_dir, rel):
                if kind_of(rel, s) is None:
                    return _refuse(NOT_FOUND, f"{rel} is deleted; a register file or the verdict ledger is not "
                                              f"deleted through this tool (AD-033-R2: `seldon decision` writes them)",
                                   [rel])
                why = deletion_refusal(project_dir, config, s, rel)
                if why:
                    return _refuse(DELETION_REFUSED, why, [rel])
                deleted.append(rel)
                rels.append(rel)
                continue
            why = "" if (project_dir / rel).exists() else ", and git does not track it"
            return _refuse(NOT_FOUND, f"{rel} is not a file{why}", [rel])
        if D.git(project_dir, "check-ignore", "-q", "--", rel).returncode == 0:
            return _refuse(IGNORED, f"{rel} is gitignored; the project has said it does not track it",
                           [rel])
        if not D.git(project_dir, "status", "--porcelain", "--untracked-files=all", "--",
                     rel).stdout.strip():
            return _refuse(UNCHANGED, f"{rel} has nothing to commit (git holds these bytes)", [rel])
        rels.append(rel)
    rels = list(dict.fromkeys(rels))
    present = [r for r in rels if r not in deleted]   # every check below reads bytes; a deletion has none
    refused = _addendum_refusal(project_dir, s, present)
    if refused is not None:
        return refused
    if register_rels:
        refused = _register_refusal(project_dir, config, present, register_rels)
        if refused is not None:
            return refused
    if ledger_rels:
        refused = _ledger_refusal(project_dir, config, present, ledger_rels[0])
        if refused is not None:
            return refused
    scanned = _scan(project_dir, s, present)
    if scanned is not None:
        return scanned
    drafts = unverified_notes(project_dir, config, present)
    # The ledger travels with its note but is not named in the message: `desktop: design: <basename>` (SEL-029 B).
    message = message_for([r for r in rels if r not in ledger_rels], s, draft=bool(drafts))
    out = D.commit_paths(project_dir, rels, message, deletions=tuple(deleted))
    if not out.get("committed"):
        _unstage(project_dir, rels)
        return Outcome(committed=False, refusal=HOOK_REFUSED, paths=rels, drafts=drafts,
                       message=message, deleted=deleted,
                       detail=f"{HOOK_REFUSED}: {out.get('reason')}: {out.get('stderr', '')}".rstrip())
    sha = D.git(project_dir, "rev-parse", "HEAD").stdout.strip()
    registered, unregistered = (register_committed_tasks(project_dir, config, present, actor) if register_tasks
                                else ([], []))
    return Outcome(committed=True, sha=sha, message=message, paths=rels, drafts=drafts, registered=registered,
                   unregistered=unregistered, deleted=deleted)


def render(outcome: Outcome) -> str:
    """The text the CLI prints and the MCP tool returns."""
    if not outcome.committed:
        return f"REFUSED {outcome.detail}"
    lines = [f"committed {outcome.sha[:12]} {outcome.message}"]
    for d in outcome.drafts:
        lines.append(f"  draft: {d['note']}: {d['why']}. A task governed by it is held at "
                     f"registration and dispatch until it passes (AD-036 ADDENDUM 05).")
    for r in outcome.registered:
        lines.append(f"  registered: {r['path']} (task {r['artifact_id'][:8]}; AD-038-R20)")
    for r in outcome.unregistered:
        lines.append(f"  NOT registered: {r['path']}: {r['refusal']} (the file is committed, so the tree is clean; "
                     f"fix it with a new task file, or `seldon_cc_register` once the cause is gone)")
    return "\n".join(lines)
