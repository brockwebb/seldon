"""`seldon project new`: a directory becomes a seldon project, with a dispatcher and a squiddy graph, in one
command (SEL-019).

**Why.** Three consumer projects were adopted by hand: squiddy, hazbrief-mcp (SEL-016, 2026-10-29) and
aacps-ai-policy (AP-02, 2026-11-01, aacps commit 8869c47), each by the same sequence typed again: `seldon init`,
`seldon hooks install`, the environment the dispatcher's premise reads, `seldon dispatch adopt`, the plist symlinked
and bootstrapped, `dispatch.enabled` set true, the lot committed, and, for the two with a graph, `squiddy init` from
a `graph.yaml`. aacps ran its first task and its corpus acquisition before any of that existed, which is the failure
this command removes: the next consumer repository starts under seldon, never beside it.

**Composition, not re-implementation.** Every step is an existing command's own function: `seldon init`
(`seldon.commands.init.initialize_project`), `seldon hooks install` (`hooks.install`, `hooks.declare_union`),
`seldon dispatch adopt` (`adopt.adoption`, `adopt.write_adoption`, unchanged) and `squiddy init` (squiddy's CLI, run
as a subprocess, never imported: squiddy is another repository with its own interpreter). What is new here is only
what the hand adoptions typed after those commands: the environment block, the stations' `environment_ref`, the
FC-02 secret scan, an optional declared interpreter, loading the plist, the enable flip and the commit.

**Prior art: idempotent convergence.** The step model is configuration management's (CFEngine's convergent
operators, Burgess 2004, "A tiny overview of cfengine: convergent maintenance agent"; Ansible's per-task `ok` /
`changed` result): each step reads the state it would produce, acts only on the difference, and reports which it
was, so a second run on a finished project changes nothing and says so. The scaffolding half (one seed file, every
other artifact generated) is cookiecutter's and the OBO ODK's, already adopted by `squiddy init` (K-001); this
command does not template anything squiddy or seldon already generate.

**Where each value comes from.** The kit's (the primary seldon checkout's) `seldon.yaml`: `project_new:` for the
environment packages, the squiddy command and the LaunchAgents directory; `desktop_commit.scan` for the secret scan;
`dispatch:` and `jobs.dispatch` through `adopt` as before. A key the project already has is never rewritten (adopt's
rule, kept for every block this module adds).

**SEL-057 (aacps AP-03's filing).** Two more steps a project at the factory's spec needs and no command wrote: the
`prior_art:` block by reference with the project's own baseline (AD-036 ADDENDUM 03), and `docs.projections` with
its marked files (AD-013-R2), from the kit's `project_new.prior_art_baseline` and `project_new.projections`. They
are steps here, not a subcommand of their own, because this is the command that converges a repository to spec and
is already re-run on existing projects (aacps, factory); a second command would be a second place to look. And the
command is right in a dispatched worktree: every value it writes is the primary checkout's (`repository_dir`), and
the launchd job is never loaded from the transient tree.
"""
from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from seldon.core import adopt as A

#: The kit `project new` reads its block from: the same primary checkout `adopt` reads (`adopt._kit_dir`).
KIT_DIR = A.KIT_DIR

#: The skeleton `graph.yaml` written when `--graph` names a graph with no spec yet. Its required fields are blank:
#: the scope is the operator's words (squiddy DN-028 R-129) and is never guessed here.
GRAPH_SPEC_TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "graph_spec" / "squiddy_graph.yaml"

#: Where a consumer's graphs live (hazbrief-mcp `graphs/hazbrief-corpus`, aacps `graphs/aacps-policy-dm`).
GRAPHS_DIR = "graphs"

#: The record `squiddy init` writes into a graph it initialized (squiddy/init.py `RECORD`); its presence is the
#: state the graph step converges to.
SQUIDDY_INIT_RECORD = ".squiddy_init.json"

#: The skeleton's blank fields, each the operator's to write (the template's "Required" comments; squiddy's
#: `SPEC_REQUIRED` title and description, and F-001c's scope topic), as dotted paths into the spec. A refusal while
#: one is blank is reported as "fill these"; a refusal once all are filled is squiddy's own and is reported as such
#: (SEL-053: SQ-146's emitter refusal was reported as "fill title, description, scope.topic" on a filled spec).
GRAPH_SPEC_OPERATOR_FIELDS = ("title", "description", "scope.topic")

#: The commit `project new` makes of everything it wrote.
COMMIT_MESSAGE = "project: `seldon project new` (SEL-019)\n\n{body}\n"
ENABLE_COMMIT_MESSAGE = "dispatch: enabled by `seldon project new --enable` once its plist is loaded (SEL-019)\n"


class ProjectNewError(ValueError):
    """A step cannot run; the message names the step and what to do."""


@dataclass
class Step:
    """One step's outcome: `changed` (it acted), `ok` (already in the state it produces), `skipped` (not asked
    for) or `refused` (it could not act; `detail` says why and what to do)."""
    name: str
    status: str
    detail: str = ""
    wrote: list = field(default_factory=list)


def project_new_config(kit_dir: Path = KIT_DIR) -> dict:
    """The kit's `project_new:` block, validated. Every key is required: the code has no defaults."""
    kit = A.kit_config(kit_dir)
    block = kit.get("project_new")
    if not isinstance(block, dict):
        raise ProjectNewError(f"{kit_dir / 'seldon.yaml'} has no `project_new:` block")
    need = ("environment_packages", "squiddy_command", "launch_agents_dir", "prior_art_baseline", "projections")
    missing = [k for k in need if k not in block]
    if missing:
        raise ProjectNewError(f"{kit_dir / 'seldon.yaml'} project_new lacks {missing}")
    if not (isinstance(block["environment_packages"], list) and block["environment_packages"]):
        raise ProjectNewError("project_new.environment_packages must be a non-empty list of sibling repository names")
    if not (isinstance(block["squiddy_command"], list) and block["squiddy_command"]):
        raise ProjectNewError("project_new.squiddy_command must be a non-empty list")
    if not (isinstance(block["prior_art_baseline"], str) and block["prior_art_baseline"].strip()):
        raise ProjectNewError("project_new.prior_art_baseline must be a project-relative path")
    projections = block["projections"]
    if not (isinstance(projections, list) and projections
            and all(isinstance(p, dict) and p.get("title") and p.get("path") for p in projections)):
        raise ProjectNewError("project_new.projections must be a non-empty list of docs.projections entries, each "
                              "with a `title` and a `path`")
    return {**block, "_kit": kit}


# ───────────────────────────────────────────────────────────────── the repository, not the worktree

def repository_dir(project_dir: Path) -> Path:
    """The directory every value `project new` writes into `seldon.yaml` is relative to, and whose name is the
    project's: the PRIMARY checkout (`worktree.anchor`), so a run from a dispatched worktree
    (`<primary>/.claude/worktrees/<name>`) writes what a run from the primary writes (SEL-057).

    The rule is SEL-018's for reading: a relative path in `seldon.yaml` is joined to the primary checkout
    (`dispatch.config_path`, `prior_art.corpus_anchor`), because it is written for the checkout the operator works in,
    and a worktree has no siblings. Writing must agree with reading. git's own model names the primary from a linked
    worktree: `git rev-parse --git-common-dir` is the main repository's `.git`, `--show-toplevel` the worktree.
    Outside a git work tree, or in the primary itself, it is `project_dir`."""
    return A.repository(project_dir)


def in_linked_worktree(project_dir: Path) -> bool:
    return repository_dir(project_dir) != Path(project_dir).resolve()


def kit_relative(value: str, kit_dir: Path) -> str:
    """A path written relative to the kit, made absolute; anything not path-shaped (a bare program name) as is."""
    if "/" not in value or os.path.isabs(value):
        return value
    return str((Path(kit_dir) / value).resolve())


def squiddy_command(cfg: dict, kit_dir: Path) -> list:
    return [kit_relative(str(cfg["squiddy_command"][0]), kit_dir)] + [str(x) for x in cfg["squiddy_command"][1:]]


# ───────────────────────────────────────────────────────────────── git

def _git(project_dir: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    out = subprocess.run(["git", *args], cwd=project_dir, capture_output=True, text=True)
    if check and out.returncode != 0:
        raise ProjectNewError(f"git {' '.join(args)} failed in {project_dir}: {(out.stderr or out.stdout).strip()}")
    return out


def is_repo_top(project_dir: Path) -> bool:
    out = _git(project_dir, "rev-parse", "--show-toplevel", check=False)
    return out.returncode == 0 and Path(out.stdout.strip()).resolve() == Path(project_dir).resolve()


def ensure_repo(project_dir: Path, branch: str) -> Step:
    """A git repository whose top is `project_dir`, on `branch` when it is created here. A directory inside some
    other repository is refused: a project is a repository of its own (each system has its own record)."""
    project_dir.mkdir(parents=True, exist_ok=True)
    if is_repo_top(project_dir):
        return Step("git", "ok", "already a git repository")
    inside = _git(project_dir, "rev-parse", "--show-toplevel", check=False)
    if inside.returncode == 0:
        raise ProjectNewError(f"{project_dir} is inside the repository {inside.stdout.strip()}; a seldon project "
                              f"is a repository of its own. Choose a directory outside it.")
    _git(project_dir, "init", "-b", branch)
    return Step("git", "changed", f"git init -b {branch}")


def dirty_paths(project_dir: Path) -> set:
    """Every path git would commit now (modified, staged or untracked, ignores honoured), one per file."""
    out = _git(project_dir, "status", "--porcelain", "-uall", "-z")
    paths = set()
    entries = out.stdout.split("\0")
    i = 0
    while i < len(entries):
        e = entries[i]
        if not e:
            i += 1
            continue
        code, path = e[:2], e[3:]
        paths.add(path)
        if "R" in code or "C" in code:
            i += 1          # the rename's source follows as its own entry
        i += 1
    return paths


def commit_paths(project_dir: Path, paths: list, message: str) -> str | None:
    """Commit exactly `paths`, through the hooks (never `--no-verify`); returns the short sha, or None when there
    is nothing to commit."""
    if not paths:
        return None
    _git(project_dir, "add", "--", *paths)
    staged = _git(project_dir, "diff", "--cached", "--name-only").stdout.split()
    if not staged:
        return None
    done = _git(project_dir, "commit", "-q", "-m", message, "--", *paths, check=False)
    if done.returncode != 0:
        _git(project_dir, "reset", "-q", "--", *paths, check=False)
        raise ProjectNewError(f"the commit of {', '.join(sorted(paths))} was refused: "
                              f"{(done.stderr or done.stdout).strip()}")
    return _git(project_dir, "rev-parse", "--short", "HEAD").stdout.strip()


# ───────────────────────────────────────────────────────────────── the session-state ignore line

#: Seldon's per-machine session state (`seldon init` step 3 makes the directory; the dispatcher's lease, leases
#: directory and stuck streak, the hooks' and the MCP's runtime files live under it). Never a record.
SESSION_STATE_LINE = ".seldon/"
SESSION_STATE_COMMENT = ("# Seldon's per-machine session state (lease, stuck streak, runtime logs); never a record "
                         "(SEL-020).")

#: macOS Finder's per-folder view file, written into any folder it opens. An untracked one is a path the reconciler
#: names in no class, so c7 refuses every task until a person acts (seldon DIAG-005 P10: critical-thinking-ai,
#: 2026-12-08, six passes, 1,580 s; SEL-212). No other operating-system file is on record as having refused a queue.
OS_FILE_LINE = ".DS_Store"
OS_FILE_COMMENT = "# macOS Finder's per-folder file; never a record (SEL-212)."

#: Each line the ignore step keeps in the project's tracked `.gitignore`: `(line, probes, comment)`. A line is
#: appended, with its comment, only when no tracked rule already ignores every probe; the probes are paths the rule
#: must cover (`.DS_Store` at the root and one level down, since Finder writes it at any depth).
TRACKED_IGNORE_LINES = (
    (SESSION_STATE_LINE, (SESSION_STATE_LINE + "x",), SESSION_STATE_COMMENT),
    (OS_FILE_LINE, (OS_FILE_LINE, "docs/" + OS_FILE_LINE), OS_FILE_COMMENT),
)


def _tracked_ignore_rule(project_dir: Path, probe: str) -> bool:
    """Whether a `.gitignore` inside the repository ignores `probe`. `.git/info/exclude` and the global excludes
    file do not count: no clone or dispatched worktree inherits them from the record (aacps carried `.seldon/` in
    its `info/exclude`, SEL-020)."""
    out = subprocess.run(["git", "check-ignore", "-v", "--no-index", probe], cwd=project_dir,
                         capture_output=True, text=True)
    if out.returncode != 0:
        return False
    source = out.stdout.split(":", 1)[0]
    return not os.path.isabs(source) and Path(source).name == ".gitignore"


def refspec_step(project_dir: Path) -> Step:
    """SEL-096 (AD-040-R3): the fetch refspec for `refs/seldon/*` on the store's remote, so a clone or another machine
    fetches the store's sealed history by name (git-clone(1): a ref outside branches and tags needs its own refspec).
    With no remote yet there is nothing to write it on; the step says so and is re-run by `seldon project new` once
    the remote exists. It writes no tracked file."""
    from seldon.core import event_ref as ER
    out = ER.ensure_refspec(project_dir)
    if out["reason"] == "no_remote":
        return Step("refspec", "skipped", f"no remote {out['remote']!r} yet; once it exists, re-run `seldon project "
                                          f"new` or `git config --add remote.{out['remote']}.fetch '{out['refspec']}'`")
    if out["reason"] == "present":
        return Step("refspec", "ok", f"remote.{out['remote']}.fetch carries {out['refspec']}")
    if out["added"]:
        return Step("refspec", "changed", f"remote.{out['remote']}.fetch += {out['refspec']}")
    return Step("refspec", "refused", f"could not add {out['refspec']} to remote.{out['remote']}.fetch: "
                                      f"{out.get('stderr', '')}")


def ignore_step(project_dir: Path) -> Step:
    """Each of `TRACKED_IGNORE_LINES` ignored by the project's own `.gitignore`, appended with its comment when
    absent (SEL-020 Part A for `.seldon/`, SEL-212 for `.DS_Store`). Without them, the first dispatcher pass leaves
    `.seldon/` files untracked, or a Finder visit leaves `.DS_Store`, and a dirty tree holds every task (c7)."""
    missing = [(line, comment) for line, probes, comment in TRACKED_IGNORE_LINES
               if not all(_tracked_ignore_rule(project_dir, p) for p in probes)]
    if not missing:
        return Step("ignore", "ok", ", ".join(line for line, _p, _c in TRACKED_IGNORE_LINES) + " ignored")
    gi = project_dir / ".gitignore"
    old = gi.read_text(encoding="utf-8") if gi.is_file() else ""
    text = old + ("" if not old or old.endswith("\n") else "\n")
    for line, comment in missing:
        text += ("\n" if text else "") + comment + "\n" + line + "\n"
    gi.write_text(text, encoding="utf-8")
    return Step("ignore", "changed", ".gitignore + " + ", ".join(line for line, _c in missing), [".gitignore"])


# ───────────────────────────────────────────────────────────────── seldon.yaml additions

def _load(project_dir: Path) -> tuple:
    text = (project_dir / "seldon.yaml").read_text(encoding="utf-8")
    return text, (yaml.safe_load(text) or {})


def _block_lines(values: dict, indent: str, comments: dict) -> list:
    lines = []
    for key, value in values.items():
        for c in comments.get(key, "").splitlines():
            lines.append(f"{indent}# {c}")
        dumped = yaml.safe_dump({key: value}, default_flow_style=False, sort_keys=False, width=10_000).rstrip("\n")
        lines.extend(indent + ln for ln in dumped.splitlines())
    return lines


ENVIRONMENT_COMMENT = (
    "The sibling repositories this project's runs depend on, read by `dispatch.stations.environment_ref`\n"
    "(hazbrief-mcp's and aacps-ai-policy's form, seldon SEL-016). Written by `seldon project new` (SEL-019) from\n"
    "the kit's `project_new.environment_packages`.")
SCAN_COMMENT = (
    "FC-02 (constitution 6.1): every handoff is run through the secret scanner before it is committed. Copied by\n"
    "`seldon project new` (SEL-019) from the kit's `desktop_commit.scan`, its program re-rooted at this project.")
ENV_REF_COMMENT = (
    "AD-037-R6 (a): the dispatcher's premise on every task, that no other project's dispatcher holds its lease on a\n"
    "repository this project's environment names (SEL-016's form; written by `seldon project new`, SEL-019).")
INTERPRETER_COMMENT = (
    "AD-037-R15: the interpreter this project's checks and dispatched sessions run under. Declared by `seldon\n"
    "project new --interpreter` (SEL-019) only after it imported seldon, since a check's `seldon` runs as\n"
    "`<interpreter> -m seldon`.")


def environment_text(project_dir: Path, cfg: dict, kit_dir: Path, dispatch: bool,
                     interpreter: str | None) -> tuple:
    """The `seldon.yaml` text with what the hand adoptions added after `adopt`, each only when absent:
    `environment.packages`, `desktop_commit.scan` and, with `dispatch`, `dispatch.stations.environment_ref` and the
    declared interpreter. Returns `(new_text or None, [added key paths])`."""
    text, config = _load(project_dir)
    added = []
    if "environment" not in config:
        text = A.insert_into_block(text, ("environment",),
                                   _block_lines({"packages": list(cfg["environment_packages"])}, "  ", {}))
        text = text.replace("\nenvironment:\n", "\n" + "\n".join(f"# {c}" for c in ENVIRONMENT_COMMENT.splitlines())
                            + "\nenvironment:\n", 1)
        added.append("environment.packages")
    scan = ((cfg["_kit"].get("desktop_commit") or {}).get("scan") or {})
    if scan and not ((config.get("desktop_commit") or {}).get("scan")):
        command = [str(c) for c in scan.get("command") or []]
        if command and "/" in command[0] and not os.path.isabs(command[0]):
            # Lexically, never resolve() on the program: a venv's `bin/python` is a symlink to a bare CPython that
            # runs outside the venv and cannot import the scanner (DESK-003; found again adopting factory, SEL-020).
            # Relative to the repository, where it is read (SEL-057), never to a dispatched worktree.
            command[0] = os.path.relpath(os.path.normpath(Path(kit_dir).resolve() / command[0]),
                                         repository_dir(project_dir))
        text = A.insert_into_block(text, ("desktop_commit", "scan"),
                                   _block_lines({"roots": list(scan.get("roots") or []), "command": command},
                                                "    ", {"roots": SCAN_COMMENT}))
        added.append("desktop_commit.scan")
    if dispatch:
        stations = ((config.get("dispatch") or {}).get("stations") or {})
        values = {}
        if "environment_ref" not in stations:
            values["environment_ref"] = "seldon.yaml#environment.packages"
        if interpreter and "interpreter" not in stations:
            values["interpreter"] = interpreter
        if values:
            text = A.insert_into_block(text, ("dispatch", "stations"),
                                       _block_lines(values, "    ", {"environment_ref": ENV_REF_COMMENT,
                                                                     "interpreter": INTERPRETER_COMMENT}))
            added.extend(f"dispatch.stations.{k}" for k in values)
    if not added:
        return None, []
    try:
        yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ProjectNewError(f"the seldon.yaml `project new` would write does not parse; nothing written: {exc}")
    return text, added


DECISIONS_COMMENT = (
    "AD-033: the decision register. Records are YAML files under docs/decisions/register/, one per record event,\n"
    "written only by `seldon decision`; docs/decisions/REGISTER.md is rendered. Declared by `seldon project new`\n"
    "(AD-033-R13, SEL-033): a project with none has no record of its rulings, and `seldon go` and `seldon verify`\n"
    "say so.")


def decisions_text(project_dir: Path) -> tuple:
    """The `seldon.yaml` text with a `decisions:` block (`repository: <the repository's name>`) when it has none
    (AD-033-R13). Returns `(new_text or None, repository or None)`.

    The name is the primary checkout's (`repository_dir`): from a dispatched worktree the directory's own name is
    the worktree's (`cozy-inventing-diffie`, aacps AP-03, SEL-057 item 1)."""
    text, config = _load(project_dir)
    if config.get("decisions"):
        return None, None
    if "decisions" in config:
        raise ProjectNewError("seldon.yaml has an empty `decisions:` key; give it `repository: <name>` or remove it")
    name = repository_dir(project_dir).name
    block = "\n".join(f"# {c}" for c in DECISIONS_COMMENT.splitlines()) + "\n" + "\n".join(
        _block_lines({"decisions": {"repository": name}}, "", {}))
    new = text.rstrip("\n") + "\n" + block + "\n"
    try:
        yaml.safe_load(new)
    except yaml.YAMLError as exc:
        raise ProjectNewError(f"the seldon.yaml `project new` would write does not parse; nothing written: {exc}")
    return new, name


PRIOR_ART_COMMENT = (
    "AD-036 (seldon): the prior-art receipts gate, by REFERENCE to seldon's one definition, never a copy (SQ-010\n"
    "Part 0; seldon docs/design/AD-036_ADDENDUM_03_prior_art_by_reference.md). The corpus paths resolve from seldon's\n"
    "file; the log, the design directory, the baseline and the verdict ledger resolve from this repository. Only the\n"
    "baseline is this repository's own: the notes on its branch when the gate reached it, grandfathered. Written by\n"
    "`seldon project new` (SEL-057).")

BASELINE_HEADER = (
    "# AD-036-R4 baseline for {repo}: every gated design note this repository tracked when the prior-art gate reached\n"
    "# it ({where}; read from `git ls-files {design_dir}`, so an untracked note is not baseline). Written by `seldon\n"
    "# project new` (SEL-057). These are grandfathered, not re-litigated: the gate (the commit hook, `seldon verify`,\n"
    "# `seldon cc register`) applies to a note NOT listed here. Addenda and errata are exempt by the definition's\n"
    "# `prior_art.gate.exempt_globs` and not listed. Never extended: a note added after this list needs a passing\n"
    "# `seldon prior-art verify`.\n")


def prior_art_step(project_dir: Path, cfg: dict, kit_dir: Path) -> Step:
    """AD-036 ADDENDUM 03's block, `prior_art: {ref: <the kit's seldon.yaml>#prior_art, gate: {baseline: ...}}`,
    when the project has no `prior_art:` key; then the baseline file the block names, when it is absent.

    The ref is the kit's file re-rooted at the repository (`../seldon/seldon.yaml#prior_art` for a sibling), as
    `resolve_block` reads it. The baseline lists the gated notes the branch TRACKS (`git ls-files`; AP-03's and
    factory's rule), judged by the definition's own `is_gated`, so addenda and errata are left out as the gate leaves
    them out. A project that defines its own block (seldon) or already references one is left alone; only a missing
    baseline file is written for it. Nothing is ever overwritten.

    Raises:
        ProjectNewError: the kit defines no `prior_art:` block, or the block written would not resolve.
    """
    from seldon.core import prior_art as PA

    text, config = _load(project_dir)
    wrote = []
    new_block = "prior_art" not in config
    if new_block:
        kit_block = cfg["_kit"].get("prior_art")
        if not isinstance(kit_block, dict) or PA.REF_KEY in kit_block:
            raise ProjectNewError(f"the kit's {Path(kit_dir) / 'seldon.yaml'} has no `prior_art:` definition to "
                                  f"reference (AD-036 ADDENDUM 03)")
        ref = A.rerooted_ref("seldon.yaml#prior_art", kit_dir, repository_dir(project_dir))
        block = {"prior_art": {PA.REF_KEY: ref, "gate": {"baseline": str(cfg["prior_art_baseline"])}}}
        text = (text.rstrip("\n") + "\n\n" + "\n".join(f"# {c}" for c in PRIOR_ART_COMMENT.splitlines()) + "\n"
                + "\n".join(_block_lines(block, "", {})) + "\n")
        try:
            config = yaml.safe_load(text) or {}
        except yaml.YAMLError as exc:
            raise ProjectNewError(f"the seldon.yaml `project new` would write does not parse; nothing written: {exc}")
    elif not isinstance(config["prior_art"], dict):
        raise ProjectNewError("seldon.yaml has a `prior_art:` key that is not a mapping; give it AD-036 ADDENDUM 03's "
                              "`ref` and `gate.baseline`, or remove it")
    try:
        s = PA.settings(project_dir, config)
    except PA.PriorArtError as exc:
        raise ProjectNewError(f"the prior_art block would not resolve; nothing written: {exc}") from exc
    if new_block:
        (project_dir / "seldon.yaml").write_text(text, encoding="utf-8")
        wrote.append("seldon.yaml")
    if not s.baseline.is_file():
        listed = _git(project_dir, "ls-files", "-z", "--", s.design_dir).stdout.split("\0")
        notes = sorted(p for p in listed if p and PA.is_gated(s, p))
        head = _git(project_dir, "rev-parse", "--short", "HEAD", check=False)
        where = f"HEAD {head.stdout.strip()}" if head.returncode == 0 else "before its first commit"
        s.baseline.parent.mkdir(parents=True, exist_ok=True)
        s.baseline.write_text(BASELINE_HEADER.format(repo=repository_dir(project_dir).name, where=where,
                                                     design_dir=s.design_dir)
                              + "".join(f"{n}\n" for n in notes), encoding="utf-8")
        wrote.append(s.baseline.relative_to(Path(project_dir).resolve()).as_posix())
    if not wrote:
        return Step("prior_art", "ok", "prior_art block and its baseline present")
    return Step("prior_art", "changed", f"{' + '.join(wrote)}", wrote)


RECALL_COMMENT = (
    "RECALL-001 / AD-031-R5: `seldon cc register` hands each task the hits from this repository's history (and its\n"
    "`decisions.repositories` siblings') it has reason to open, by REFERENCE to seldon's one block (AD-031-R6); a key\n"
    "written here overrides the referenced one. The served arm is off: the kit's `served.graphs` names the kit's\n"
    "siblings, and the `touch` selection does not run it. Written by `seldon project new` (SEL-060).")

#: AD-031-R6: what overrides the kit's `served:` in a written block (the four keys `settings` requires).
RECALL_SERVED_OFF = {"enabled": False, "k": 20, "rrf_k": 60, "graphs": {}}


def recall_step(project_dir: Path, cfg: dict, kit_dir: Path) -> Step:
    """AD-031-R6: `recall: {ref: <the kit's seldon.yaml>#recall, served: {enabled: false, ...}}` when the project has
    no `recall:` key; a project with one (its own values or a reference) is left alone. The written block is resolved
    and validated before anything is written.

    Skipped when the kit has no `recall:` block.

    Raises:
        ProjectNewError: the kit's block is itself a reference, or the block written would not resolve.
    """
    from seldon.core import recall as RC

    text, config = _load(project_dir)
    if "recall" in config:
        return Step("recall", "ok", "recall block present")
    kit_block = cfg["_kit"].get("recall")
    if kit_block is None:
        # A kit that has not turned recall on offers nothing to reference; the project stays as it is (RECALL-001: no
        # block, no recall), and the step says so rather than refusing every other step's convergence.
        return Step("recall", "skipped", f"the kit's {Path(kit_dir) / 'seldon.yaml'} has no `recall:` block")
    if not isinstance(kit_block, dict) or RC.REF_KEY in kit_block:
        raise ProjectNewError(f"the kit's {Path(kit_dir) / 'seldon.yaml'} `recall:` block is not a definition to "
                              f"reference (AD-031-R6)")
    ref = A.rerooted_ref("seldon.yaml#recall", kit_dir, repository_dir(project_dir))
    block = {"recall": {RC.REF_KEY: ref, "served": dict(RECALL_SERVED_OFF)}}
    new = (text.rstrip("\n") + "\n\n" + "\n".join(f"# {c}" for c in RECALL_COMMENT.splitlines()) + "\n"
           + "\n".join(_block_lines(block, "", {})) + "\n")
    try:
        RC.settings(yaml.safe_load(new) or {}, project_dir)
    except (yaml.YAMLError, RC.RecallError) as exc:
        raise ProjectNewError(f"the recall block would not resolve; nothing written: {exc}") from exc
    (project_dir / "seldon.yaml").write_text(new, encoding="utf-8")
    return Step("recall", "changed", f"seldon.yaml + recall.ref {ref}", ["seldon.yaml"])


#: Keys of a kit `project_new.projections` entry that are the kit's, not `docs.projections`': the file's title and
#: the documents whose requirements its first blocks show (default: the file itself).
PROJECTION_KIT_KEYS = ("title", "documents")

PROJECTIONS_COMMENT = (
    "AD-013-R2: the systems-engineering documents, projections of this project's SRS_Requirement nodes, rendered by\n"
    "`seldon docs generate requirements|rtm` between seldon:projection markers. Declared by `seldon project new`\n"
    "(SEL-057) from the kit's `project_new.projections`. The requirements are the operator's needs, authored with\n"
    "`seldon req add --document <path>`; the command writes none.")

SKELETON = """# {title}

The tables below are generated. Each row is an `SRS_Requirement` in this project's Seldon graph, authored once with
`seldon req add --document {doc}` and changed only with `seldon req update` (seldon AD-013-R1 to R6); `seldon docs
generate {kind}` renders the blocks between the `seldon:projection` markers, and an edit inside them is refused at the
next render. The prose outside the markers is authored. Written by `seldon project new` (SEL-057), which authors no
requirement: they are the operator's needs.
{blocks}"""


def _skeleton(entry: dict, kit_entry: dict | None) -> str:
    """A new projection file: a title, the authored note, and for each document it shows a counts block and a
    table block, so the renderer has markers to fill (a file rendered whole with no requirement has none, and
    could not be re-rendered)."""
    path, kind = entry["path"], entry.get("kind", "requirements")
    title = (kit_entry or {}).get("title") or ("Requirements" if kind == "requirements"
                                               else "Requirements traceability matrix")
    docs = list((kit_entry or {}).get("documents") or [path])
    blocks = []
    for doc in docs:
        attr = "" if doc == path else f' document="{doc}"'
        heading = "" if doc == path else f"\n## {doc}\n"
        blocks.append(f"{heading}\n<!-- seldon:projection view=\"counts\"{attr} -->\n<!-- /seldon:projection -->\n\n"
                      f"<!-- seldon:projection view=\"table\"{attr} -->\n<!-- /seldon:projection -->\n")
    doc = path if docs == [path] else "<the document its section names>"
    return SKELETON.format(title=title, doc=doc, kind=kind, blocks="".join(blocks))


def projections_step(project_dir: Path, cfg: dict, load_nodes) -> Step:
    """`docs.projections` declared from the kit's `project_new.projections` when the project declares none, then
    every declared projection whose file is absent written: its skeleton, rendered from the graph by the same
    renderer `seldon docs generate` runs, so a fresh render changes nothing (AD-013-R3).

    `load_nodes()` returns the project's requirements (`requirements.load_requirements`); it is called only when a
    file must be written, and a failure to read the graph refuses the step with its cause and writes nothing. An
    existing file, marked or not, is never touched: it is the operator's, or `seldon docs generate`'s to render. An
    existing declaration is never rewritten. No requirement is authored here (the operator's needs, F-014)."""
    from seldon.core import requirements as RQ

    text, config = _load(project_dir)
    docs = config.get("docs")
    if docs is not None and not isinstance(docs, dict):
        raise ProjectNewError("seldon.yaml `docs:` is not a mapping; `project new` cannot declare docs.projections")
    wrote = []
    if "projections" not in (docs or {}):
        entries = [{k: v for k, v in e.items() if k not in PROJECTION_KIT_KEYS} for e in cfg["projections"]]
        text = A.insert_into_block(text, ("docs",), _block_lines({"projections": entries}, "  ",
                                                                  {"projections": PROJECTIONS_COMMENT}))
        try:
            config = yaml.safe_load(text) or {}
        except yaml.YAMLError as exc:
            raise ProjectNewError(f"the seldon.yaml `project new` would write does not parse; nothing written: {exc}")
        wrote.append("seldon.yaml")
    try:
        s = RQ.settings(config)
    except RQ.RequirementsError as exc:
        raise ProjectNewError(f"docs.projections would not validate; nothing written: {exc}") from exc
    missing = [p for p in s.projections if not (Path(project_dir) / p["path"]).exists()]
    nodes = []
    if missing:
        from neo4j.exceptions import DriverError, Neo4jError
        try:
            nodes = load_nodes()
        except (DriverError, Neo4jError, OSError) as exc:
            return Step("projections", "refused",
                        f"the graph could not be read to render {', '.join(p['path'] for p in missing)} "
                        f"({type(exc).__name__}: {exc}); nothing written. Start Neo4j and re-run `seldon project "
                        f"new`.")
    if wrote:
        (project_dir / "seldon.yaml").write_text(text, encoding="utf-8")
    kit_by_path = {e["path"]: e for e in cfg["projections"]}
    for p in missing:
        f = Path(project_dir) / p["path"]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(_skeleton(p, kit_by_path.get(p["path"])), encoding="utf-8")
        f.write_text(RQ.render_projection(project_dir, p, nodes, s).text, encoding="utf-8")
        wrote.append(p["path"])
    if not wrote:
        return Step("projections", "ok", "docs.projections declared and their files present")
    return Step("projections", "changed", f"{' + '.join(wrote)}", wrote)


def marker_step(project_dir: Path) -> Step:
    """Register the `verifies` pytest marker (AD-013-R5, SEL-035) in the project's pytest configuration, so a test
    that declares the requirements it verifies is not an unknown mark.

    `pyproject.toml` with or without a `[tool.pytest.ini_options]` table gets a `markers` entry (inserted into an
    existing `markers = [` list, else a new line under the table, else a new table); with no pyproject, a
    `pytest.ini` that exists gets a `markers =` line under `[pytest]`, and one that does not is written. A pytest.ini
    is never created beside a pyproject: pytest reads pytest.ini first, so it would silently replace the project's
    pyproject configuration. Anything else (tox.ini, setup.cfg) is `refused` with the line to add by hand.
    """
    from seldon.core.req_trace import MARKER_LINE

    pyproject, ini = project_dir / "pyproject.toml", project_dir / "pytest.ini"
    for p in (pyproject, ini, project_dir / "tox.ini", project_dir / "setup.cfg"):
        if p.is_file() and "verifies(" in p.read_text(encoding="utf-8"):
            return Step("marker", "ok", f"`verifies` marker registered in {p.name}")
    entry = f'"{MARKER_LINE}"'
    if ini.is_file() or not pyproject.is_file():
        if any((project_dir / f).is_file() for f in ("tox.ini", "setup.cfg")) and not ini.is_file():
            return Step("marker", "refused", f"no pyproject.toml or pytest.ini; add `verifies` to the pytest "
                                              f"markers yourself: `{MARKER_LINE}`")
        text = ini.read_text(encoding="utf-8") if ini.is_file() else "[pytest]\n"
        lines = text.split("\n")
        at = next((i for i, l in enumerate(lines) if l.strip() == "[pytest]"), None)
        if at is None:
            return Step("marker", "refused", f"pytest.ini has no [pytest] section; add `{MARKER_LINE}` under its "
                                              f"markers yourself")
        m = next((i for i in range(at + 1, len(lines)) if re.match(r"^markers\s*=", lines[i])), None)
        lines.insert((m + 1) if m is not None else at + 1, f"    {MARKER_LINE}" if m is not None
                     else f"markers =\n    {MARKER_LINE}")
        ini.write_text("\n".join(lines), encoding="utf-8")
        return Step("marker", "changed", "pytest.ini + markers verifies", ["pytest.ini"])
    text = pyproject.read_text(encoding="utf-8")
    lines = text.split("\n")
    at = next((i for i, l in enumerate(lines) if l.strip() == "[tool.pytest.ini_options]"), None)
    if at is None:
        new = text.rstrip("\n") + f"\n\n[tool.pytest.ini_options]\nmarkers = [{entry}]\n"
    else:
        end = next((i for i in range(at + 1, len(lines)) if lines[i].startswith("[")), len(lines))
        m = next((i for i in range(at + 1, end) if re.match(r"^markers\s*=\s*\[", lines[i])), None)
        if m is None:
            lines.insert(at + 1, f"markers = [{entry}]")
        elif lines[m].rstrip().endswith("]"):          # a one-line list: append inside its brackets
            line = lines[m].rstrip()
            head, inner = line[:line.index("[") + 1], line[line.index("[") + 1:-1].strip().rstrip(",")
            lines[m] = head + (inner + ", " if inner else "") + entry + "]"
        else:                                           # a multi-line list: a new first item
            lines.insert(m + 1, f"    {entry},")
        new = "\n".join(lines)
    import tomllib
    try:
        markers = tomllib.loads(new).get("tool", {}).get("pytest", {}).get("ini_options", {}).get("markers", [])
    except tomllib.TOMLDecodeError as exc:
        return Step("marker", "refused", f"the pyproject.toml this step would write does not parse ({exc}); "
                                          f"nothing written; add `{MARKER_LINE}` to its pytest markers yourself")
    if MARKER_LINE not in markers:
        return Step("marker", "refused", f"could not place the marker in pyproject.toml; add `{MARKER_LINE}` to "
                                          f"[tool.pytest.ini_options] markers yourself")
    pyproject.write_text(new, encoding="utf-8")
    return Step("marker", "changed", "pyproject.toml + pytest markers verifies", ["pyproject.toml"])


def check_interpreter(interpreter: str) -> None:
    """AD-037-R15: a declared interpreter must import seldon, or every check's `seldon` fails under it (SEL-016
    left hazbrief's undeclared for exactly this reason)."""
    try:
        out = subprocess.run([interpreter, "-c", "import seldon"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ProjectNewError(f"--interpreter {interpreter} cannot run: {exc}") from exc
    if out.returncode != 0:
        raise ProjectNewError(f"--interpreter {interpreter} cannot import seldon ({out.stderr.strip()[-200:]}); a "
                              f"check's `seldon` runs as `<interpreter> -m seldon` (AD-037-R15). Install seldon in "
                              f"it, or leave it undeclared as hazbrief does (SEL-016).")


def missing_siblings(project_dir: Path, packages: list) -> list:
    """Environment packages with no sibling directory: the premise would name a repository that is not there.
    Siblings sit beside the primary checkout, never beside a dispatched worktree (SEL-057 item 2)."""
    return [p for p in packages if not (repository_dir(project_dir).parent / str(p)).is_dir()]


_ENABLED_RE = re.compile(r"^(  enabled:[ \t]*)false\b", re.MULTILINE)


def enabled_text(text: str) -> str | None:
    """`dispatch.enabled: false` flipped to true, the one line, comments kept; None when there is nothing to flip.
    Only the line inside the top-level `dispatch:` block is touched."""
    m = re.search(r"^dispatch:[ \t]*\n((?:[ \t]+.*\n|[ \t]*\n)*)", text, re.MULTILINE)
    if not m:
        return None
    body = m.group(1)
    flipped, n = _ENABLED_RE.subn(r"\1true", body, count=1)
    if not n:
        return None
    return text[:m.start(1)] + flipped + text[m.end(1):]


# ───────────────────────────────────────────────────────────────── the plist

def launchctl(*args: str) -> subprocess.CompletedProcess:
    """The one place `launchctl` runs (tests replace it)."""
    return subprocess.run(["launchctl", *args], capture_output=True, text=True)


def load_plist(plist_path: Path, label: str, launch_agents_dir: Path, uid: int | None = None) -> Step:
    """Install the job by SYMLINK (never a copy: the tracked plist stays the one the wrapper's interval check reads)
    and bootstrap it into the user's GUI domain, each only when not already so. A different file already at the
    link is refused, never overwritten."""
    uid = os.getuid() if uid is None else uid
    link = Path(launch_agents_dir).expanduser() / f"{label}.plist"
    acted = []
    if link.is_symlink() or link.exists():
        if not (link.is_symlink() and Path(os.readlink(link)).resolve() == Path(plist_path).resolve()):
            raise ProjectNewError(f"{link} exists and is not a symlink to {plist_path}; read it, remove it if it is "
                                  f"stale, and re-run")
    else:
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(Path(plist_path).resolve())
        acted.append(f"ln -s {plist_path} {link}")
    domain = f"gui/{uid}"
    if launchctl("print", f"{domain}/{label}").returncode != 0:
        out = launchctl("bootstrap", domain, str(link))
        if out.returncode != 0:
            raise ProjectNewError(f"launchctl bootstrap {domain} {link} exited {out.returncode}: "
                                  f"{(out.stderr or out.stdout).strip()}")
        acted.append(f"launchctl bootstrap {domain} {link}")
    if acted:
        return Step("plist", "changed", "; ".join(acted))
    return Step("plist", "ok", f"{label} already loaded from {link}")


# ───────────────────────────────────────────────────────────────── the graph

def graph_spec_name(graph: str) -> str:
    """squiddy's spec `name` (lowercase, digits, underscores) for a graph directory name: `aacps-policy-dm` ->
    `aacps_policy_dm`, as aacps wrote it."""
    name = re.sub(r"[^a-z0-9_]", "_", graph.lower())
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        raise ProjectNewError(f"--graph {graph!r} does not make a squiddy spec name (a letter, then letters, digits "
                              f"and underscores)")
    return name


def graph_step(project_dir: Path, graph: str, command: list) -> Step:
    """`graphs/<graph>/` initialized by `squiddy init` from its own `graph.yaml`. With no spec there, the skeleton
    is written and the step is refused until the operator fills it: the scope is his words, never guessed (squiddy
    DN-028 R-129). A graph squiddy already initialized is left alone."""
    gdir = project_dir / GRAPHS_DIR / graph
    spec = gdir / "graph.yaml"
    if (gdir / SQUIDDY_INIT_RECORD).is_file():
        return Step("graph", "ok", f"{gdir.relative_to(project_dir)} already initialized by squiddy")
    wrote = []
    if not spec.is_file():
        gdir.mkdir(parents=True, exist_ok=True)
        spec.write_text(GRAPH_SPEC_TEMPLATE.read_text(encoding="utf-8").replace("{name}", graph_spec_name(graph))
                        .replace("{graph}", graph), encoding="utf-8")
        wrote.append(str(spec.relative_to(project_dir)))
    rel = str(gdir.relative_to(project_dir))
    try:
        out = subprocess.run([*command, "init", rel, "--spec", str(spec.relative_to(project_dir))],
                             cwd=project_dir, capture_output=True, text=True)
    except OSError as exc:
        raise ProjectNewError(f"squiddy cannot run ({' '.join(command)}): {exc}; check the kit's "
                              f"project_new.squiddy_command") from exc
    if out.returncode != 0:
        why = (out.stderr or out.stdout).strip().splitlines()
        line = why[-1].rstrip('.') if why else f"exit {out.returncode}"
        blank = blank_operator_fields(spec)
        if blank:
            return Step("graph", "refused",
                        f"squiddy init refused: {line}. Fill {spec.relative_to(project_dir)} ({', '.join(blank)} in "
                        f"the operator's words) and re-run `seldon project new`.", wrote)
        return Step("graph", "refused", f"squiddy init refused {spec.relative_to(project_dir)}: {line}.", wrote)
    return Step("graph", "changed", f"squiddy init {rel} --spec {spec.relative_to(project_dir)}", wrote)


def blank_operator_fields(spec: Path) -> list[str]:
    """The `GRAPH_SPEC_OPERATOR_FIELDS` the spec leaves blank, in that order. A spec that does not parse as a mapping
    is not the skeleton anymore; squiddy's refusal of it is reported as squiddy wrote it, so nothing is blank here."""
    try:
        data = yaml.safe_load(spec.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        return []
    if not isinstance(data, dict):
        return []
    blank = []
    for path in GRAPH_SPEC_OPERATOR_FIELDS:
        node = data
        for key in path.split("."):
            node = node.get(key) if isinstance(node, dict) else None
        if node is None or (isinstance(node, str) and not node.strip()):
            blank.append(path)
    return blank
