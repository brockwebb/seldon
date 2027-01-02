"""SEL-041 (AD-034 ADDENDUM 12, AD-034-R29 to R37): the gate runs what a change touched, and the whole suite only at
declared points.

SEL-293 (AD-034 ADDENDUM 51): no merge gate falls back to the whole suite. Where R32 below made the gate full because
the planner could not judge a change, the plan is now bounded (`gate_budget.apply`), names each cause in `owed`, and
brings main's scheduled whole run forward (`scheduled_due`). The full tier runs before a merge only when the task's
header asks for it, or when the gate command gives the planner nothing to choose from (`unbounded`).

A project's gate has two tiers (R29). The **full** tier is `dispatch.gate_command`, as before. The **scoped** tier is
planned here from what the branch changed against main: the slices a project declares in `dispatch.gate.slices`
(R30) name, for each set of paths, the tests and commands those paths require, or `tests: none`; the test files the
branch added or changed always run, and the files that failed in the last recorded gate are candidates of every plan,
first inside the budget (R31 as amended by SEL-337); and anything selection cannot vouch for is on the record in
`owed` (R32): a path no slice names, a change to the gate's own configuration, a lock or project file, a `conftest.py`,
or a slice whose tests match nothing. A request (`--full`, `**Gate:** full`) makes the gate full.

Every run is one `gate_run` record (R33): tier, reason, call site, commit and tree, test files selected of the total,
tests run, wall seconds, outcome, the files that failed, and the escapes a full gate found against the last scoped
gate on the same change set. A passing record for a clean tree is merge evidence under AD-034-R26 (R34). `seldon
verify`, `seldon go` and `seldon qc chart` read the same records (R36).

SEL-055 (AD-034 ADDENDUM 13, R38 to R40). The cadence no longer promotes a task's gate: the full suite runs on main on
a schedule (`scheduled_due`, run by `seldon.commands.dispatch_gate`, call site `scheduled`). While the newest scheduled
run is red (`main_red`), the merge round's plans are closed (`plan(..., closure=...)`): a plan that selects anything
also runs the red run's failed files, or is owed (`main_red`) when it named none; a plan whose every path is declared
`tests: none` is inert and is not closed. A lane branch is planned like any other (R40); its record says `lane`.

Prior art (the addendum's section 2): test impact analysis as Fowler's page reports it (new and previously failing
tests always run; resources listed by hand; periodic full runs against a reference build), the build systems' declared
dependencies (Bazel, Buck, Pants), and fail-safe defaults (Saltzer and Schroeder): a test is skipped only where a
declaration permits it.

This module imports no dispatcher module at load, so `seldon.core.dispatch` can validate the block through it.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import posixpath
import re
import secrets
import shlex
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import yaml

from seldon.core import gate_budget as GB
from seldon.core import gate_reach as GR
from seldon.core import host_load
from seldon.core import worktree as WT
# SEL-141 (AD-034 ADDENDUM 29): R39's "merged" is "landed on main", the one predicate SEL-135 made. `stations` imports
# no dispatcher module at load (criteria and timestamps only), so this keeps the module docstring's promise.
from seldon.core.stations import finish_landed

CONFIG_KEY = "gate"
EVENT_GATE_RUN = "gate_run"
TIER_SCOPED, TIER_FULL = "scoped", "full"
OUTCOME_PASS, OUTCOME_FAIL, OUTCOME_TIMEOUT = "pass", "fail", "timeout"
#: The call sites a record names (R35). `cli` is `seldon gate run` by hand or from a session.
#: SEL-055 (AD-034-R38): `scheduled` is the full suite on main's head, run by the dispatcher's pass or `seldon gate main`.
#: SEL-214 (AD-034 ADDENDUM 40): `red_alone` is a red merge gate's failed files run alone, on the merged tip or on main's
#: base, in a throwaway checkout. Such a record is never evidence and never a gate of a change: `runs` leaves it out
#: unless asked (`alone=True`), and only `red_class`'s base reading asks.
CALL_SITES = ("cli", "stop_gate", "regate", "merge_gate", "scheduled", "red_alone")
CALL_SITE_SCHEDULED = "scheduled"
CALL_SITE_RED_ALONE = "red_alone"
#: R30: `dispatch.gate.coverage_map` is `none` (SEL-041 Part C measured testmon on seldon's suite and did not ship it)
#: or, since SEL-171 (AD-034 ADDENDUM 32), a mapping that names a reach table; `gate_reach.load_map_config` checks it.
#: The task-file header that asks for the full tier (R29).
HEADER_GATE = "Gate"
#: The project file that holds the gate's configuration; a change to its `dispatch.gate_command` or `dispatch.gate`
#: is a cause in `owed` (R32 as amended by Amendment 51.1).
CONFIG_FILE = "seldon.yaml"

#: Every key of `dispatch.gate` and its default, each with its basis in the file (SEL-293, AD-034-R37 as amended). A
#: project gets them with nothing declared; a key it declares wins.
DEFAULTS_FILE = Path(__file__).with_name("gate_defaults.yaml")
DEFAULTS = yaml.safe_load(DEFAULTS_FILE.read_text(encoding="utf-8"))
#: The plan's and the record's field for a gate that runs the gate command because there was nothing to choose from.
UNBOUNDED = "unbounded"
#: R36's window: "the median scoped gate over its last ten runs".
WARN_WINDOW = 10
#: How many unmatched paths and reasons a record lists (the counts are recorded whole): hazbrief HB-186 changed
#: 2,978 files, and a record is one line of the event store.
RECORD_LIST_CAP = 50
#: How many bytes of a failing gate's output a record and a Stop-gate refusal carry.
TAIL_BYTES = 2000

_SLICE_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
_FAILED_RE = re.compile(r"^(?:FAILED|ERROR) ([^\s:]+?\.py)(?:::|\s|$)", re.M)
_COUNT_RE = re.compile(r"(\d+) (passed|failed|errors?|xfailed|xpassed)\b")
_SUMMARY_RE = re.compile(r"^=*\s*(?:\d+ (?:passed|failed|errors?|skipped|xfailed|xpassed|deselected|warnings?)"
                         r"(?:, )?)+.* in [0-9.]+s", re.M)


class GateConfigError(ValueError):
    """`dispatch.gate` does not load: the message names the key and what it holds."""


# ================================================================================================ configuration

def _str_list(value, where: str, allow_empty: bool = True) -> list:
    if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value) \
            or (not allow_empty and not value):
        raise GateConfigError(f"{where} must be a list of non-empty strings, got {value!r}")
    return list(value)


def _relative(globs: list, where: str) -> list:
    for g in globs:
        if g.startswith("/") or ".." in g.split("/"):
            raise GateConfigError(f"{where} entry {g!r} is not repository-relative")
    return globs


#: pytest's short options whose value is the next word when the option ends its cluster (`-p no:x`, `-n 6`, `-qk expr`).
_PYTEST_VALUE_SHORTS = "kmrWcpon"
_SHELL_OPERATOR_RE = re.compile(r"^[;&|<>()]+$")

#: SEL-303 (AD-034 ADDENDUM 55, Amendment 55.1): the options whose meaning rests on the whole suite, by pytest's and
#: pytest-cov's own documentation. A command that carries one is not derived: run on the files a planner chose, it
#: would do something else.
WHOLE_SUITE_OPTIONS = frozenset({
    # What the suite leaves out. `--ignore` and `--ignore-glob` are read while a directory is collected: a file named
    # on the command line runs all the same, live or paid tests among them. A file whose every test is deselected
    # collects nothing, which is exit 5.
    "--ignore", "--ignore-glob", "--deselect",
    # A floor on what the whole suite covers: a part of it fails with every test passing.
    "--cov-fail-under",
    # What the last run left in pytest's cache, which a run of another part of the suite has written over.
    "--lf", "--last-failed", "--lfnf", "--last-failed-no-failures", "--ff", "--failed-first", "--nf", "--new-first",
    "--sw", "--stepwise", "--sw-skip", "--stepwise-skip", "--sw-reset", "--stepwise-reset",
})
_WHOLE_SUITE_RE = re.compile(r"(?<![\w-])(" + "|".join(sorted(map(re.escape, WHOLE_SUITE_OPTIONS))) + r")(?![\w-])")


def derive_test_command(gate_command: str | None) -> tuple:
    """SEL-293 (AD-034-R37 as amended by Amendment 51.2): `(test_command, test_root, None)` when `gate_command` is one
    pytest call on one test directory, that directory replaced by `{tests}`; else `(None, None, why)`.

    Read as words, never run. Anything that leaves a doubt is not derived: a second command, a redirection, no `pytest`
    word, no directory or more than one, a test file or a node id, a word after a long option written without `=`
    (it may be that option's value), or one of `WHOLE_SUITE_OPTIONS`, as `--x=v` or `--x v`, given to pytest itself or
    inside `PYTEST_ADDOPTS` or `-o addopts=`."""
    if not gate_command or not gate_command.strip():
        return None, None, "no gate command is declared"
    try:
        lex = shlex.shlex(gate_command, posix=True, punctuation_chars=";&|<>()")
        lex.whitespace_split = True
        lex.commenters = ""
        words = list(lex)
    except ValueError as exc:
        return None, None, f"the gate command cannot be read as words ({exc})"
    if "\n" in gate_command.strip() or any(_SHELL_OPERATOR_RE.match(w) for w in words):
        return None, None, "the gate command is more than one command"
    at = [i for i, w in enumerate(words) if posixpath.basename(w) == "pytest"]
    if len(at) != 1:
        return None, None, "the gate command is not one pytest call"
    whole = _WHOLE_SUITE_RE.search(" ".join(words))
    if whole:
        return None, None, f"the pytest call's `{whole[1]}` means something only for the whole suite"
    dirs, prev = [], ""
    for w in words[at[0] + 1:]:
        takes = re.match(r"^-[A-Za-z]+$", prev) and prev[-1] in _PYTEST_VALUE_SHORTS \
            and not set(prev[1:-1]) & set(_PYTEST_VALUE_SHORTS)
        if not w.startswith("-") and not takes:
            if prev.startswith("--") and "=" not in prev:
                return None, None, f"`{w}` may be the value of `{prev}` or the test directory"
            dirs.append(w)
        prev = w
    if len(dirs) != 1:
        return None, None, f"the pytest call names {len(dirs)} test paths, not one directory"
    root = dirs[0]
    if not re.match(r"^[A-Za-z0-9_./-]+$", root) or root.startswith("/") or ".." in root.split("/") \
            or root.endswith(".py"):
        return None, None, f"the pytest call's `{root}` is not a test directory of the repository"
    head, tail = re.split(r"(?<=pytest)(?=\s)", gate_command, maxsplit=1)
    tail, n = re.subn(rf"(?<=\s){re.escape(root)}(?=\s|$)", "{tests}", tail)
    if n != 1:
        return None, None, f"the pytest call's `{root}` cannot be replaced once in the gate command"
    return head + tail, posixpath.normpath(root), None


def can_deselect(command: str | None) -> bool:
    """SEL-318 (REVIEW-021 F-06): whether the pytest call of `command` carries `-m` or `-k`, given to pytest itself, in a
    cluster (`-qm slow`, `-k'x'`), or inside `PYTEST_ADDOPTS` or `-o addopts=`. Only words after `pytest` are its
    options, so `python -m pytest` is not caught. What cannot be read as words is False: its exit 5 stays red."""
    def selects(options: list) -> bool:
        for w in options:
            for c in (w[1:] if re.match(r"^-[A-Za-z]", w) else ""):
                if c in "mk":
                    return True
                if c in _PYTEST_VALUE_SHORTS:
                    break                       # the rest of the word is this option's value
        return False
    try:
        words = shlex.split(command or "")
        added = [x for w in words for m in [re.match(r"^(?:PYTEST_ADDOPTS|(?:-o)?addopts)=(.*)$", w, re.S)] if m
                 for x in shlex.split(m[1])]
    except ValueError:
        return False
    at = [i for i, w in enumerate(words) if posixpath.basename(w) == "pytest"]
    return bool(at) and (selects(words[at[0] + 1:]) or selects(added))


def _none_collected_passes(gcfg: dict, gate_command: str | None) -> bool:
    """Whether pytest's exit 5 (no test collected) of a plan's chosen files can be nothing to run and not a red. SEL-318:
    it can when the test command is the one derived from a gate command that carries `-m` or `-k`. The whole suite would
    have left the same tests out, and no other exit is read so. A command the project wrote itself is its own statement.
    SEL-326: whether it is, `_without_tests` says of each run: every chosen file must have had a test deselected."""
    return can_deselect(gate_command) and derive_test_command(gate_command)[0] == gcfg.get("test_command")


def load_gate_config(block, gate_command: str | None, record_full: bool = False) -> dict:
    """`dispatch.gate`, validated, with every default filled in (`gate_defaults.yaml`). Absent is the defaults: no
    slices, the budget, and a test command derived from `gate_command` where it can be (SEL-293, AD-034-R37 as amended).
    The result also carries `unbounded`: None where the gate is planned (`declared`), else why it cannot be.

    SEL-266 Part B (filing e4bb351d): `record_full` is True when the project's full tier is its declared pass record
    (`dispatch.gate_record.at: scheduled`, `gate_record_rule.full_tier`), which stands for `gate_command` below.

    Refuses (GateConfigError) a slice without a name, paths or a `tests` value; a duplicate name; slices with no
    `test_command` (a branch's changed test files always run, R31, and need a command); slices with no
    `gate_command` (the full tier has nothing to run, and R32 sends every unvouched change there); an unknown key;
    and a coverage map SEL-041 did not ship."""
    if block is None:
        block = {}
    if not isinstance(block, dict):
        raise GateConfigError(f"dispatch.gate must be a mapping, got {block!r}")
    unknown = sorted(set(block) - set(DEFAULTS))
    if unknown:
        raise GateConfigError(f"dispatch.gate has unknown key(s) {unknown}; the keys are {sorted(DEFAULTS)}")
    out = {**copy.deepcopy(DEFAULTS), **block}
    derived_why = None
    if out["test_command"] is None:
        out["test_command"], root, derived_why = derive_test_command(gate_command)
        if root is not None:
            if "test_root" not in block:
                out["test_root"] = root
            if "test_globs" not in block and root != ".":
                # What the gate command collects is under the directory it names.
                out["test_globs"] = [f"{root}/{g}" for g in DEFAULTS["test_globs"]]
    slices = out["slices"] if out["slices"] is not None else []
    if not isinstance(slices, list):
        raise GateConfigError(f"dispatch.gate.slices must be a list, got {slices!r}")
    seen, parsed = set(), []
    for i, s in enumerate(slices):
        where = f"dispatch.gate.slices[{i}]"
        if not isinstance(s, dict):
            raise GateConfigError(f"{where} must be a mapping with name, paths and tests, got {s!r}")
        extra = sorted(set(s) - {"name", "paths", "tests", "commands", "basis"})
        if extra:
            raise GateConfigError(f"{where} has unknown key(s) {extra}; a slice has name, paths, tests, commands, basis")
        name = s.get("name")
        if not isinstance(name, str) or not _SLICE_NAME_RE.match(name):
            raise GateConfigError(f"{where}.name must be a bare word ({_SLICE_NAME_RE.pattern}), got {name!r}")
        if name in seen:
            raise GateConfigError(f"dispatch.gate.slices: the name {name!r} is declared twice")
        seen.add(name)
        paths = _relative(_str_list(s.get("paths"), f"{where}.paths", allow_empty=False), f"{where}.paths")
        tests = s.get("tests")
        if tests == "none":
            tests = []
        elif isinstance(tests, list) and tests:
            tests = _str_list(tests, f"{where}.tests")
            _relative([t for t in tests if not t.startswith("marker:")], f"{where}.tests")
            for t in tests:
                if t.startswith("marker:") and not t[len("marker:"):].strip():
                    raise GateConfigError(f"{where}.tests entry {t!r} names no marker expression")
        else:
            raise GateConfigError(f"{where}.tests must be `none` or a non-empty list of test paths and "
                                  f"`marker:<expression>` entries, got {tests!r}: a slice states what its paths "
                                  f"require, and `none` is a statement too (R30)")
        commands = _str_list(s.get("commands") or [], f"{where}.commands")
        parsed.append({"name": name, "paths": paths, "tests": tests, "commands": commands})
    out["slices"] = parsed
    for key in ("test_globs", "full_paths"):
        out[key] = _relative(_str_list(out[key], f"dispatch.gate.{key}", allow_empty=False), f"dispatch.gate.{key}")
    if not isinstance(out["test_root"], str) or not out["test_root"].strip():
        raise GateConfigError(f"dispatch.gate.test_root must be a non-empty path, got {out['test_root']!r}")
    tc = out["test_command"]
    if tc is not None and (not isinstance(tc, str) or "{tests}" not in tc):
        raise GateConfigError(f"dispatch.gate.test_command must be a shell command containing `{{tests}}`, got {tc!r}")
    for key in ("full_every_s", "full_overdue_s", "owed_every_s"):
        v = out[key]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0:
            raise GateConfigError(f"dispatch.gate.{key} must be a positive number of seconds, got {v!r}")
    redraw = out["reach_redraw_s"]
    if isinstance(redraw, bool) or not isinstance(redraw, (int, float)) or redraw < 0:
        raise GateConfigError(f"dispatch.gate.reach_redraw_s must be a number of seconds, 0 or more, got {redraw!r}")
    nice, factor = out["main_nice"], out["main_limit_factor"]
    if isinstance(nice, bool) or not isinstance(nice, int) or not 0 <= nice <= 20:
        raise GateConfigError(f"dispatch.gate.main_nice must be an integer from 0 to 20, got {nice!r}")
    if isinstance(factor, bool) or not isinstance(factor, (int, float)) or factor < 1:
        raise GateConfigError(f"dispatch.gate.main_limit_factor must be a number of at least 1, got {factor!r}")
    sw = out["scheduled_worktree"]
    if not isinstance(sw, str) or not sw.strip():
        raise GateConfigError(f"dispatch.gate.scheduled_worktree must be a non-empty repository-relative path, got {sw!r}")
    _relative([sw], "dispatch.gate.scheduled_worktree")
    if posixpath.normpath(sw.strip()) == ".":
        # REVIEW-001 F-01: the scheduled run removes its checkout before and after each run, so a value naming the
        # checkout itself would name the primary for removal. `dispatch_gate._clear` also refuses any path the run's
        # own marker does not claim; this refuses the one value no project can mean.
        raise GateConfigError(f"dispatch.gate.scheduled_worktree {sw!r} names the checkout itself; it must name a "
                              f"scratch path inside it, such as the default {DEFAULTS['scheduled_worktree']!r}")
    fc = out["file_cost_s"]
    if isinstance(fc, bool) or not isinstance(fc, (int, float)) or fc <= 0:
        raise GateConfigError(f"dispatch.gate.file_cost_s must be a positive number of seconds, got {fc!r}")
    w = out["warn_seconds"]
    if w is not None and (isinstance(w, bool) or not isinstance(w, (int, float)) or w <= 0):
        raise GateConfigError(f"dispatch.gate.warn_seconds must be a positive number of seconds or absent, got {w!r}")
    try:
        # None for `none`; the checked mapping when a project names a reach table (SEL-171, R30 as amended).
        out["coverage_map"] = GR.load_map_config(out["coverage_map"])
    except GR.ReachConfigError as exc:
        raise GateConfigError(str(exc)) from exc
    try:
        # AD-034-R37 as amended: `none` is the default budget, not the absence of one, since every plan is bounded.
        # SEL-303 (Amendment 55.1): each key of a declared budget has its own default, as each key of the block has.
        own = out["budget"]
        out["budget"] = GB.load_config({**DEFAULTS["budget"], **own} if isinstance(own, dict) else own) \
            or GB.load_config(DEFAULTS["budget"])
    except GB.BudgetConfigError as exc:
        raise GateConfigError(str(exc)) from exc
    out["red_alone"] = load_red_alone(out["red_alone"], tc)
    if parsed:
        if not gate_command and not record_full:
            raise GateConfigError("dispatch.gate.slices needs dispatch.gate_command, or dispatch.gate_record with `at: "
                                  "scheduled`: it is the full tier, which every change selection cannot vouch for "
                                  "runs (AD-034-R29, R32; SEL-266)")
        if tc is None:
            raise GateConfigError(f"dispatch.gate.slices needs dispatch.gate.test_command (with `{{tests}}`): a "
                                  f"branch's added or changed test files always run (AD-034-R31), and none can be "
                                  f"derived: {derived_why}")
    out[UNBOUNDED] = None
    if out["test_command"] is None:
        out[UNBOUNDED] = f"no test command can be derived: {derived_why}"
    elif not gate_command and not record_full:
        out[UNBOUNDED] = "no full tier is declared"
    return out


def declared(gcfg: dict | None) -> bool:
    """Whether the project's gate is planned, the condition for the scoped tier and the planner's call sites (R35). It
    is where slices are declared or a test command is known (SEL-293, AD-034-R37 as amended); before, slices alone."""
    gcfg = gcfg or {}
    return bool(gcfg.get("slices") or (gcfg.get("test_command") and not gcfg.get(UNBOUNDED)))


# ================================================================================================ the planner

def _glob_re(pattern: str) -> re.Pattern:
    """A path glob as a regex over a repository-relative POSIX path: `*` and `?` stay inside one directory, `**`
    crosses directories (`a/**/b` matches `a/b`), and a pattern ending in `/` is the directory's whole subtree."""
    if pattern.endswith("/"):
        pattern += "**"
    out, i = [], 0
    while i < len(pattern):
        c = pattern[i]
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif c == "*":
            out.append("[^/]*")
            i += 1
        elif c == "?":
            out.append("[^/]")
            i += 1
        elif c == "[":
            j = pattern.find("]", i + 1)
            if j == -1:
                out.append(re.escape(c))
                i += 1
            else:
                out.append(pattern[i:j + 1])
                i = j + 1
        else:
            out.append(re.escape(c))
            i += 1
    return re.compile("^" + "".join(out) + "$")


_GLOB_CACHE: dict = {}


def glob_match(path: str, pattern: str) -> bool:
    rx = _GLOB_CACHE.get(pattern)
    if rx is None:
        rx = _GLOB_CACHE[pattern] = _glob_re(pattern)
    return bool(rx.match(path))


def _any(path: str, globs) -> bool:
    return any(glob_match(path, g) for g in globs)


def _files(tree: Path) -> list:
    """The tree's files as git sees them: tracked, plus untracked and not ignored (a session's new test file counts
    before it is committed)."""
    r = WT.git(tree, "ls-files", "-co", "--exclude-standard")
    if r.returncode != 0:
        raise GateConfigError(f"git ls-files failed in {tree}: {r.stderr.strip()}")
    return sorted(set(p for p in r.stdout.splitlines() if p))


def _gate_conf(text: str | None) -> tuple:
    """`(gate_command, gate)` as one `seldon.yaml` text declares them; `(None, None)` for no text or no block."""
    if not text:
        return None, None
    try:
        doc = yaml.safe_load(text) or {}
    except yaml.YAMLError:
        return ("<unparseable>", "<unparseable>")
    d = (doc.get("dispatch") or {}) if isinstance(doc, dict) else {}
    return d.get("gate_command"), d.get(CONFIG_KEY)


#: SEL-352 (AD-034-R79): the settings a merge gate takes from main when it starts, by their path in the loaded
#: `dispatch` block. They say what the gate runs, for how long and under which python, so they belong to the tree the
#: gate runs on. Everything else in the block belongs to the session and stays as its process loaded it.
GATE_SETTINGS = (("gate_command",), ("gate_timeout_s",), (CONFIG_KEY,), ("gate_record",), ("stations", "interpreter"))
#: Where a gate's record, and the settings a merge round runs under, say how they differ from the session's.
SETTINGS_KEY = "gate_settings"
SETTINGS_FROM_MAIN, SETTINGS_FROM_SESSION = "main", "session"


def _setting(cfg: dict, path: tuple):
    for key in path:
        cfg = (cfg or {}).get(key)
    return cfg


def _moved(name: str, session, main) -> dict:
    """The leaves at which two loaded values differ, `{dotted name: {session, main}}`. A list is one leaf."""
    if isinstance(session, dict) and isinstance(main, dict):
        out = {}
        for key in sorted({*session, *main}, key=str):
            out.update(_moved(f"{name}.{key}", session.get(key), main.get(key)))
        return out
    return {} if session == main else {name: {"session": session, "main": main}}


def with_gate_settings(session: dict, main: dict) -> tuple[dict, dict]:
    """`(cfg, moved)`: the session's loaded `dispatch` block with main's `GATE_SETTINGS`, and what that changed. Pure;
    neither argument is written to."""
    cfg, moved = dict(session), {}
    for path in GATE_SETTINGS:
        old, new = _setting(session, path), _setting(main, path)
        diff = _moved(".".join(path), old, new)
        if not diff:
            continue
        moved.update(diff)
        if len(path) == 1:
            cfg[path[0]] = new
        else:
            cfg[path[0]] = {**(cfg.get(path[0]) or {}), path[1]: new}
    return cfg, moved


def _change_set(branch: str | None, paths: list) -> str:
    return hashlib.sha256(("\n".join([branch or ""] + sorted(paths))).encode("utf-8")).hexdigest()[:16]


def _ts(e: dict) -> datetime | None:
    raw = str(e.get("timestamp") or "")
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def runs(events: list, alone: bool = False) -> list:
    """Every `gate_run` event, oldest first. SEL-214: a `red_alone` record (a red's failed files run alone) only when
    `alone` is asked: it ran a few named files, so it is no gate of a change, no evidence and no full or scoped tier any
    reader of this list counts."""
    return [e for e in events if e.get("event_type") == EVENT_GATE_RUN
            and (alone or (e.get("payload") or {}).get("call_site") != CALL_SITE_RED_ALONE)]


def clean_pass(q: dict) -> bool:
    """SEL-401: whether the `gate_run` payload `q` passed on a tree with no uncommitted files. The one condition for
    every reader that takes a pass as proof of a commit, or that a red was answered (AD-034-R34, Amendments 72.2 to
    72.5). A record names the commit its tree stands on, which does not hold what was uncommitted."""
    return q.get("outcome") == OUTCOME_PASS and not q.get("dirty")


def last_full_pass(events: list) -> dict | None:
    """The newest full gate that is a `clean_pass`, or None."""
    for e in reversed(runs(events)):
        p = e.get("payload") or {}
        if p.get("tier") == TIER_FULL and clean_pass(p):
            return e
    return None


def last_failed_files(events: list) -> list:
    """R31: the files that failed in the project's last recorded gate of a change (empty when it passed). SEL-055
    (AD-034-R39): a scheduled run on main is not a change's gate; its failures are the closure's, which the merge round
    applies and the Stop gate does not."""
    rr = [e for e in runs(events) if (e.get("payload") or {}).get("call_site") != CALL_SITE_SCHEDULED]
    if not rr:
        return []
    p = rr[-1].get("payload") or {}
    return list(p.get("failed_files") or []) if p.get("outcome") != OUTCOME_PASS else []


#: SEL-391 (Amendment 72.1): the plan's `always` key for the files of `own_reds`; written only when there are any.
OWN_RED = "own_red"


def own_reds(events: list, branch: str | None, primary: Path) -> list:
    """SEL-391 (R31 as amended by Amendment 72.1): the test files a gate of `branch` failed on that no later gate of
    `branch` has run and passed, whatever other branches' gates did between (`last_failed_files` reads the newest gate
    of any change, so with two lanes another branch's pass emptied it).

    A file is shown to have passed by a passing gate that ran tests and lists it, by a passing whole run, or by the
    rows a red gate's pytest wrote (`files_passed`, read under `primary`): under `-x` a red gate stops early, so not
    being named as failed shows nothing. The branch's name is the key, not the task's id: a relaunch starts a new
    branch, whose tree is not the one that was red, and a kept branch keeps its name (ADDENDUM 72 section 3). `HEAD`
    names no branch.

    SEL-396 (Amendment 72.2): a gate on a tree with uncommitted files answers nothing, passed or red, because the
    session can discard what made a file pass. What it failed on is a red all the same."""
    if not branch or branch == "HEAD":
        return []
    left: set = set()
    for e in runs(events):
        p = e.get("payload") or {}
        if p.get("branch") != branch or p.get("call_site") == CALL_SITE_SCHEDULED:
            continue
        if p.get("outcome") != OUTCOME_PASS:
            if left and not p.get("dirty"):
                left -= files_passed(e, primary)
            left |= set(p.get("failed_files") or [])
        elif left and clean_pass(p) and GB.ran_tests(p):
            left = set() if p.get("tier") == TIER_FULL else left - set(p.get("tests") or [])
    return sorted(left)


def _add_earlier_reds(tree: Path, out: dict, selected: set, events: list, branch: str | None, primary: Path) -> None:
    """R31: the last gate's failed files, and the branch's own reds still unanswered, that exist in `tree`. Adds to
    `selected` and writes `always.last_failed` and `always.own_red`; the budget takes both first (Amendment 62.1)."""
    out["always"]["last_failed"] = [f for f in last_failed_files(events) if (tree / f).is_file()]
    own = [f for f in own_reds(events, branch, primary) if (tree / f).is_file()]
    if own:
        out["always"][OWN_RED] = own
    selected.update(out["always"]["last_failed"], own)


# ================================================================================ SEL-055: the schedule and the closure

#: The dispatcher's finish (`dispatch.EVENT_FINISHED`), named here so this module imports no dispatcher module.
_EVENT_FINISHED = "dispatch_finished"


def _scheduled(e: dict) -> bool:
    return e.get("event_type") == EVENT_GATE_RUN and (e.get("payload") or {}).get("call_site") == CALL_SITE_SCHEDULED


def last_scheduled(events: list) -> dict | None:
    """The newest scheduled run's event (R38), whatever its outcome, or None."""
    for e in reversed(events):
        if _scheduled(e):
            return e
    return None


def _merged_on_full_pass(e: dict) -> bool:
    """A landed finish whose gate evidence is a passing full gate of the tip that became main (R39's second exit): the
    round's own full re-gate or evidence gate, a full `gate_run` record, or a declared pass record (a kit's full run).
    SEL-141 (AD-034 ADDENDUM 29): "landed" is `stations.finish_landed` (`merged`, `return_unfiled`,
    `parts_not_in_merge`); each fast-forwarded main to the tip its gate evidence tested."""
    p = e.get("payload") or {}
    if e.get("event_type") != _EVENT_FINISHED or not finish_landed(p):
        return False
    return full_pass_evidence((p.get("merge") or {}).get("gate_evidence") or {})


def full_pass_evidence(ev: dict) -> bool:
    """Whether a merge's R26 `gate_evidence` is a passing full gate of the tip it merged: the round's own full re-gate
    or evidence gate, a full `gate_run` record, or a declared pass record covering the whole tree (a kit's full run).
    R39's second exit reads it of a landed finish (SEL-141); SEL-125 (AD-034-R41 as amended by ADDENDUM 27) reads it
    of a finish that merged and was then blocked (`return_unfiled (merged)`)."""
    ev = ev if isinstance(ev, dict) else {}
    src = ev.get("source")
    if src in ("merge_gate", "regate"):
        g = ev.get("gate") or {}
        return g.get("tier") == TIER_FULL and bool(g.get("ok"))
    if src == "gate_run":
        return ev.get("tier") == TIER_FULL
    # SEL-062 (AD-034-R39 as amended, REVIEW-001 F-19): a pass record counts only when it covers the whole tree.
    return src == "gate_record" and not ev.get("scoped")


def _closures(events: list) -> tuple:
    """R39's closures, read once for both questions asked of them: `(reds, ended)`. `reds` are the red scheduled runs of
    the closure that holds, oldest first, empty when main is not red. `ended` is `[(reds, ended_by)]` for each that no
    longer does, `ended_by` the passing scheduled run (a `clean_pass`, SEL-401) or the landing on a passing full gate
    that ended it."""
    reds, ended = [], []
    for e in events:
        if _scheduled(e) and (e.get("payload") or {}).get("outcome") != OUTCOME_PASS:
            reds.append(e)
        elif reds and ((_scheduled(e) and clean_pass(e.get("payload") or {})) or _merged_on_full_pass(e)):
            ended.append((reds, e))
            reds = []
    return reds, ended


def main_red(events: list) -> dict | None:
    """R39: the red scheduled run whose closure holds, or None. It holds from a scheduled run that did not pass until a
    later scheduled run passes or a branch merges on a passing full gate of its tip. The newest, when there are
    several."""
    reds, _ended = _closures(events)
    return reds[-1] if reds else None


def ended_reds(events: list) -> dict:
    """SEL-345 (Amendment 65.1): `{event id of a red scheduled run: the event that ended its closure}`, for every
    closure that has ended. Every red run of a closure is a key, because its Issue names the first of them."""
    return {red.get("event_id"): by for reds, by in _closures(events)[1] for red in reds}


#: SEL-294 (AD-034-R72): on a scheduled run's record, the event ids of the finishes, recorded before it, whose merge
#: commit the tested commit does not hold: those that landed while the run was on. A record without the key was made
#: when nothing could land during a run.
LANDED_DURING = "landed_during"


def landed_during(scheduled: dict) -> set:
    """The finishes recorded before `scheduled` (a scheduled run's event) that its commit did not hold."""
    return set((scheduled.get("payload") or {}).get(LANDED_DURING) or [])


def landings_not_held(events: list, since: datetime, held) -> list:
    """SEL-294: what a scheduled run about to be recorded writes under `LANDED_DURING`: the finishes recorded at or after
    `since` (the moment before main's head was read) whose merge commit the tested commit does not hold. `held(commit)`
    asks git. One recorded before `since` had moved main already. A finish that names no merge commit is taken as not
    held: the cost is one more run."""
    out = []
    for e in events:
        p = e.get("payload") or {}
        if e.get("event_type") == _EVENT_FINISHED and finish_landed(p) and (_ts(e) or since) >= since:
            sha = (p.get("merge") or {}).get("commit")
            if e.get("event_id") and not (sha and held(sha)):
                out.append(e["event_id"])
    return out


def merged_after(events: list, event: dict) -> bool:
    """Whether any task's branch landed on main after `event` (R39: after a merge under closure the schedule is due at
    once), or while it was on (SEL-294, Amendment 53.2: the run's record names those). SEL-141 (AD-034 ADDENDUM 29): a
    landing is any finish `stations.finish_landed` admits, since a
    `return_unfiled` or `parts_not_in_merge` finish moved main as a `merged` one does."""
    if landed_during(event):
        return True
    seen = False
    for e in events:
        if e is event or (event.get("event_id") and e.get("event_id") == event.get("event_id")):
            seen = True
            continue
        if seen and e.get("event_type") == _EVENT_FINISHED and finish_landed(e.get("payload")):
            return True
    return False


def repair_landed(events: list) -> dict | None:
    """SEL-339 (Amendment 63.2): the newest finish that landed a branch R42 re-gated as the repair of main's red
    (`repairs`) and that no scheduled run has covered, or None. A run covers a landing as `owed_landings` says."""
    out = None
    for e in events:
        p = e.get("payload") or {}
        if _scheduled(e):
            if out is not None and out.get("event_id") not in landed_during(e):
                out = None
        elif (e.get("event_type") == _EVENT_FINISHED and finish_landed(p)
              and (p.get(R42_FINISH_KEY) or {}).get("repairs")):
            out = e
    return out


def owed_landings(events: list) -> list:
    """SEL-293 (AD-034-R38 as amended by Amendment 51.3): the changes that landed on main on a gate that named what it
    could not judge (`owed`) and that no scheduled run has covered, oldest first: `{at, task_id, owed}`. A scheduled run
    covers every change that landed before it started, whatever its outcome (a red one is R39's). SEL-294 (Amendment
    53.1): its record names the landings its commit did not hold; without that key, those after its gate started."""
    gates, out = {}, []
    for e in events:
        p = e.get("payload") or {}
        if e.get("event_type") == EVENT_GATE_RUN:
            if p.get("owed"):
                gates[e.get("event_id")] = p["owed"]
            if _scheduled(e):
                if LANDED_DURING in p:
                    out = [x for x in out if x["finish"] in landed_during(e)]
                    continue
                began = _ts({"timestamp": p.get("started_at")}) or _ts(e)
                out = [x for x in out if began is None or x["at"] >= began]
        elif e.get("event_type") == _EVENT_FINISHED and finish_landed(p):
            ev = (p.get("merge") or {}).get("gate_evidence") or {}
            owed = gates.get(ev.get("event_id") or (ev.get("gate") or {}).get("gate_run"))
            at = _ts(e)
            if owed and at is not None:
                out.append({"at": at, "task_id": p.get("task_id"), "owed": owed, "finish": e.get("event_id")})
    return out


def scheduled_due(events: list, gcfg: dict | None, *, idle: bool, now: datetime | None = None) -> str | None:
    """R38: why the scheduled run on main is due on this pass, or None.

    Only where the gate is planned (`declared`; elsewhere every gate runs the gate command, R37). The anchor is the
    newest full gate on record: the newest scheduled run, whatever its outcome, or the newest passing full gate at any
    call site on a tree with no uncommitted files (a task's full gate tested main with the task's change on top;
    SEL-401, Amendment 72.3). Due on an idle pass (nothing eligible to launch) once
    `full_every_s` has passed since the anchor, or when no full gate is recorded at all; due on any pass once
    `full_overdue_s` has passed. SEL-293 (Amendment 51.3): also due where a change landed on a gate with `owed` causes
    and no scheduled run has started since (`owed_landings`), on an idle pass, or on any pass once the oldest such
    landing is older than `full_every_s`; on the idle pass only once `owed_every_s` has passed since the last scheduled
    run started (SEL-294, Amendment 53.1), so a landing does not start a run each time. Also due when main is red and a
    task's branch
    landed on main after the red run (R39; landed is `stations.finish_landed`, SEL-141). The reason code stays `main_red_merged`, the word records already hold.
    SEL-339 (Amendment 63.2): also at once when a branch R42 re-gated as a repair has landed (`repair_landed`).

    The reach table's age is not asked (SEL-297, AD-034 ADDENDUM 54, which ends ADDENDUM 35's rule)."""
    if not declared(gcfg):
        return None
    now = now or datetime.now(timezone.utc)
    red = main_red(events)
    if red is not None and merged_after(events, red):
        return (f"main_red_merged: a task's branch landed on main after the red scheduled run "
                f"{str(red.get('event_id'))[:8]} ({red.get('timestamp')})")
    repaired = repair_landed(events)
    if repaired is not None:
        rp = repaired["payload"]
        return (f"main_repaired: {str(rp.get('task_id'))[:8]} landed the repair of "
                f"{', '.join(sorted(rp[R42_FINISH_KEY]['repairs']))} on a bounded gate, and the blocks that wait for a "
                f"green main wait for this run")
    owed = owed_landings(events)
    last = last_scheduled(events) or {}
    began = _ts({"timestamp": (last.get("payload") or {}).get("started_at")}) or _ts(last)
    spaced = began is None or (now - began).total_seconds() > gcfg["owed_every_s"]
    if owed and ((idle and spaced) or (now - owed[0]["at"]).total_seconds() > gcfg["full_every_s"]):
        return (f"owed: {len(owed)} change(s) landed on a gate that named what it could not judge, the first "
                f"{str(owed[0]['task_id'])[:8]} ({owed[0]['owed'][0]})")
    stamps = [x for x in (_ts(last_scheduled(events) or {}), _ts(last_full_pass(events) or {})) if x is not None]
    if not stamps:
        return "never: no full gate is recorded" if idle else None
    anchor = max(stamps)
    age = (now - anchor).total_seconds()
    if age > gcfg["full_overdue_s"]:
        return (f"overdue: the newest full gate was at {anchor.isoformat()}, {age:.0f} s ago, past "
                f"full_overdue_s {gcfg['full_overdue_s']:g}")
    if idle and age > gcfg["full_every_s"]:
        return (f"due: the newest full gate was at {anchor.isoformat()}, {age:.0f} s ago, past "
                f"full_every_s {gcfg['full_every_s']:g}")
    return None


# ================================================= SEL-163: a red shared with main is main's, and R42 re-gates by code
#
# AD-034 ADDENDUM 38 (Amendment 38.1 of AD-034-R42). R42 redrove a `regate_red` only on a recorded `main_red`, which
# only a red scheduled run makes, and a scheduled run is due only where slices are declared: in a project with none
# (critical-thinking-ai's CTAI-078) a red that was main's waited for a hand. Two readings close that, both over the
# records the store already holds. `red_class` classes a red at the merge gate as main's when every failed file is one
# the branch did not change and that failed on main's base, in the red scheduled run the closure holds, or in another
# task's gate inside `dispatch.red_shared_window_s`. `r42_due` reads "main is green" from any later passing full gate
# whose tree holds the red's base and is on main, so a project with no schedule has the reading too.
#
# Prior art (the addendum's section 2): culprit finding on a red trunk (Memon and others 2017, Google TAP), a submit
# queue that never charges a change for its base (Ananthanarayanan and others 2019, Uber), and "every failure on main
# is a flake, by definition" (matklad, "Catch Flakes On Main", 2026). A red shared across unrelated changes is the
# signature those sources give of a base or test-infrastructure fault (Gruber and others 2021: 28% of Python flaky
# tests are infrastructure) rather than of either change.

#: The class of a red at the merge gate (`red_class`): main's (another red names every failed file), the branch's (it
#: changed a failed file), unshared (failed files named, none the branch's, not every one named elsewhere), or
#: unclassed (the gate named no failed file: a timeout, a gate that ran no test, a crash).
RED_MAIN, RED_BRANCH, RED_UNSHARED, RED_UNCLASSED = "main", "branch", "unshared", "unclassed"
#: SEL-214 (AD-034 ADDENDUM 40): the failed files passed when run alone on the merged tip (`alone_class`): the red did
#: not repeat. Recorded per test file (`EVENT_RED_FLAKE`) and re-gated by R42 as `unshared` was.
RED_FLAKE = "flake"
#: The classes R42 re-gates once main is green. `unshared` is CTAI-078's (filing 3d50239c): the branch changed no
#: failed file and nothing else was recorded red on it, yet main was red at the base; a later green main is the
#: reading that tells (the filing's first shape). `branch` and `unclassed` wait for a person.
#: SEL-214 (Amendment 40.1): `flake` too, decided in ADDENDUM 40 section 3 (a re-gate after main's next green reading
#: is not a retry of the same draw, and it runs once). A `branch` class read from the two runs is never re-gated.
R42_CLASSES = (RED_MAIN, RED_UNSHARED, RED_FLAKE)
#: What showed a failed file was main's: a recorded run on main's base, the red scheduled run the closure holds, or
#: another task's gate inside the window. Read in that order; the first that names the file is recorded.
RED_BY_BASE_RUN, RED_BY_CLOSURE, RED_BY_OTHER_TASK = "base_run", "scheduled_red", "other_task"
#: The record of one R42 re-gate (`dispatch_worktree.regate_main_red`): which block it answers, which green reading
#: let it run, and why. `r42_due` counts them, so the rule redrives a task once.
EVENT_MAIN_RED_REGATED = "dispatch_main_red_regated"
#: The regate key a finish carries when R42 re-merges it: the round must then gate the tip itself.
R42_FINISH_KEY = "main_red_regate"
#: SEL-339 (Amendment 63.1): why a block R42 would re-gate never will be (`refused` on its `EVENT_MAIN_RED_REGATED`
#: record): the kept worktree is gone, or main no longer holds the block's base, so no green reading can hold it either.
REFUSED_WORKTREE_GONE, REFUSED_BASE_NOT_ON_MAIN = "worktree_gone", "base_not_on_main"


def _failed_in(e: dict) -> set:
    p = e.get("payload") or {}
    return set(p.get("failed_files") or []) if p.get("outcome") != OUTCOME_PASS else set()


def red_class(events: list, *, task_id: str | None, failed_files, writes, base: str | None, at: datetime,
              window_s: float, closure: dict | None = None) -> dict:
    """SEL-163 (AD-034-R42 as amended by ADDENDUM 38): the class of a red at the merge gate, from the records alone.

    `branch` when a failed file is one the branch changed (`writes`, fork..tip): the red may be the change's own.
    `main` when every failed file is explained by a red run that is not this branch's: a `gate_run` on `base` (main's
    tip the round rebased onto), the red scheduled run `closure` holds (R39), or another task's gate at most
    `window_s` before `at`. `unshared` when failed files are named, none is the branch's, and not every one is
    explained; `unclassed` when the gate named no failed file. Returns `{class, files, evidence, why}`, and `main_red`
    (the event id of the first evidence) when the class is `main`; `unexplained` lists the files no reading named."""
    failed = sorted(set(failed_files or []))
    if not failed:
        return {"class": RED_UNCLASSED, "files": [], "evidence": {},
                "why": "the gate named no failed test file (a timeout, a gate that ran no test, or a crash)"}
    own = [f for f in failed if f in set(writes or [])]
    if own:
        return {"class": RED_BRANCH, "files": own, "evidence": {},
                "why": f"the branch changed the failed file(s) {', '.join(own)}: the red is the branch's to answer"}
    lo = at.timestamp() - float(window_s)
    readings = []
    for e in reversed(runs(events, alone=True)):
        p = e.get("payload") or {}
        bad = _failed_in(e)
        if not bad:
            continue
        if base and p.get("commit") == base:
            readings.append((0, RED_BY_BASE_RUN, e, bad))
        if p.get("call_site") == CALL_SITE_RED_ALONE:
            # SEL-214: a file run alone is read only as a run on the base; off the base it is a tip's, not main's.
            continue
        t = _ts(e)
        if (p.get("task_id") and p.get("task_id") != task_id and t is not None and lo <= t.timestamp() <= at.timestamp()):
            readings.append((2, RED_BY_OTHER_TASK, e, bad))
    if closure is not None:
        readings.append((1, RED_BY_CLOSURE, closure, _failed_in(closure)))
    readings.sort(key=lambda r: r[0])           # stable: within a kind, newest first
    evidence = {}
    for f in failed:
        for _rank, by, e, bad in readings:
            if f in bad:
                evidence[f] = {"by": by, "event_id": e.get("event_id"), "task_id": (e.get("payload") or {}).get("task_id"),
                               "at": e.get("timestamp")}
                break
    unexplained = [f for f in failed if f not in evidence]
    if unexplained:
        return {"class": RED_UNSHARED, "files": failed, "evidence": evidence, "unexplained": unexplained,
                "why": f"the branch changed no failed file, and no red on main's base and no other task's red "
                       f"inside {float(window_s):g} s names {', '.join(unexplained)}: whose red it is waits for "
                       f"main's next whole-suite pass (AD-034-R42 as amended by ADDENDUM 38)"}
    first = evidence[failed[0]]
    named = "; ".join(f"{f}: {v['by']} {str(v['event_id'])[:8]}" + (f" (task {v['task_id']})" if v["task_id"] else "")
                      for f, v in evidence.items())
    return {"class": RED_MAIN, "files": failed, "evidence": evidence, "main_red": first["event_id"],
            "why": f"main's red, not the branch's: the branch changed no failed file, and each failed elsewhere "
                   f"({named}) (AD-034-R42 as amended by ADDENDUM 38)"}


def _green_reading(e: dict, block_at: datetime, base: str, is_ancestor, main: str) -> bool:
    """Whether `e`, after the block, is a passing full gate of a tree that holds `base` and is on `main`.

    A gate on a tree with uncommitted files is not (SEL-401, Amendment 72.5): a session that has not committed has
    main's commit as its HEAD, and its pass is of that commit with its own repair on top."""
    t = _ts(e)
    if t is None or t <= block_at:
        return False
    p = e.get("payload") or {}
    if e.get("event_type") == EVENT_GATE_RUN:
        commit = p.get("commit")
        if p.get("tier") != TIER_FULL or not clean_pass(p) or not commit:
            return False
    elif e.get("event_type") == _EVENT_FINISHED:
        if not _merged_on_full_pass(e):
            return False
        commit = (p.get("merge") or {}).get("commit")
        if not commit:
            return False
    else:
        return False
    # Main first: a gated tip that never landed is in time dropped by git, and then only main's side can answer.
    return bool(is_ancestor(commit, main) and is_ancestor(base, commit))


#: pytest's exit codes for a run that reached its end: all passed, or some failed. Any other was cut short.
_RAN_TO_ITS_END = (0, 1)


def files_passed(run: dict, primary: Path) -> set:
    """SEL-339 (Amendment 63.1): the test files the `gate_run` event `run` is shown to have run and passed: those with
    a row for a passed test and none for a failed one in the per-test record its pytest wrote (`per_test`, SEL-094).

    `failed_files` cannot show it: a bounded gate's file that is not named there may never have run. A run that timed
    out, whose record is partial or gone, whose rows are not the bytes the event names, or whose pytest was cut short
    shows nothing, and neither does a gate that is no pytest call. The files are the runner's, under `logs/`, and may be
    cleared."""
    p = run.get("payload") or {}
    per_test = p.get("per_test") or {}
    if p.get("outcome") == OUTCOME_TIMEOUT or per_test.get("status") != PER_TEST_RECORDED:
        return set()
    good, bad = set(), set()
    for q in per_test.get("processes") or []:
        order = q.get("order") or {}
        path = Path(primary) / order["path"] if order.get("path") else None
        if (q.get("exitstatus") not in _RAN_TO_ITS_END or path is None or not order.get("sha256")
                or _sha256(path) != order["sha256"]):
            return set()
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            f = str(row["nodeid"]).split("::")[0]
            if row["outcome"] == "passed":
                good.add(f)
            elif row["outcome"] != "skipped":
                bad.add(f)
    return good - bad


def _landed_gate(e: dict) -> str | None:
    """The event id of the `gate_run` a landed finish `e` merged on, or None."""
    p = e.get("payload") or {}
    if e.get("event_type") != _EVENT_FINISHED or not finish_landed(p):
        return None
    ev = (p.get("merge") or {}).get("gate_evidence") or {}
    return ev.get("event_id") or (ev.get("gate") or {}).get("gate_run")


def _answers(events: list, files, *, at: datetime, commit: str, by_id: dict, is_ancestor, main: str, passed) -> dict:
    """Which of `files`, red on main's `commit` at `at`, something later on main has answered: `{file: the event}`.

    What answers a file is an event after `at` on a commit of main that holds `commit`: a passing full gate
    (`_green_reading`, every file), a base run that passed the file, or a branch that landed on a gate that began after
    `at` and passed the file (`passed(gate_run event)`, a set of files), or that R42 re-gated as the repair of that
    file. `by_id` is the `gate_run` events by their ids."""
    later = [e for e in events if (_ts(e) or at) > at]
    green = next((e for e in reversed(later) if _green_reading(e, at, commit, is_ancestor, main)), None)
    if green is not None:
        return {f: green for f in files}
    left, out = set(files), {}
    for e in later:
        if not left:
            break
        p = e.get("payload") or {}
        if (e.get("event_type") == EVENT_GATE_RUN and p.get("call_site") == CALL_SITE_RED_ALONE
                and p.get("commit") == p.get("base") and clean_pass(p)):
            on, ran = p.get("commit"), set(p.get("tests") or [])
        else:
            gate = by_id.get(_landed_gate(e))
            if gate is None:
                continue
            on = (p.get("merge") or {}).get("commit")
            ran = set((p.get(R42_FINISH_KEY) or {}).get("repairs") or {})
            began = _ts({"timestamp": (gate.get("payload") or {}).get("started_at")})
            if left - ran and began is not None and began >= at:
                ran |= passed(gate)
        if left & ran and on and is_ancestor(on, main) and is_ancestor(commit, on):
            out.update(dict.fromkeys(left & ran, e))
            left -= ran
    return out


def _gate_runs_by_id(events: list) -> dict:
    return {e.get("event_id"): e for e in events if e.get("event_type") == EVENT_GATE_RUN}


def _main_reds(events: list, *, is_ancestor, main: str, passed) -> tuple:
    """`(left, answered)`: the files main is recorded red on, `{file: [red events, oldest first]}`, and those whose red
    something later answered, `{file: the event that did}`, the last when a file was red more than once.

    SEL-396: the run that holds R39's closure is never passed over. When its commit is missing or not on `main`, or it
    has no time, nothing can be shown to have answered it, so it is in `left` under None, as a closure that named no file
    is, and every reader waits."""
    closure = main_red(events)
    reds = [e for e in events if (e is closure) or (
        e.get("event_type") == EVENT_GATE_RUN and (e.get("payload") or {}).get("call_site") == CALL_SITE_RED_ALONE
        and e["payload"].get("commit") == e["payload"].get("base") and _failed_in(e))]
    by_id = _gate_runs_by_id(events)
    left: dict = {}
    answered: dict = {}
    for red in reds:
        at, commit = _ts(red), (red.get("payload") or {}).get("commit")
        if at is None or not commit or not is_ancestor(commit, main):
            if red is closure:
                left.setdefault(None, []).append(red)
            continue
        files = _failed_in(red) or {None}
        got = _answers(events, files, at=at, commit=commit, by_id=by_id, is_ancestor=is_ancestor, main=main,
                       passed=passed)
        answered.update(got)
        for f in files - set(got):
            left.setdefault(f, []).append(red)
    return left, answered


def main_reds(events: list, *, is_ancestor, main: str, passed) -> dict:
    """SEL-339 (Amendment 63.1): the test files main is recorded red on and nothing since has answered, `{file: [red
    events, oldest first]}`. A red is the base run of a block's two alone runs (`red_alone`, a commit of main), or the
    scheduled red that holds R39's closure. It is answered, file by file, by what came after it (`_answers`). A closure
    that named no file, or whose commit cannot be placed on `main`, is the key None."""
    return _main_reds(events, is_ancestor=is_ancestor, main=main, passed=passed)[0]


def reds_answered(events: list, block: dict, *, is_ancestor, main: str, passed) -> dict:
    """SEL-390 (Amendment 71.1): `{test file: event id of what answered it}` when a block classed main's waits for
    nothing more, else `{}`.

    That is when every file its own gate failed on has been answered on main since the block (`_answers`), and main is
    recorded red on no file (`main_reds`). The first is asked by itself because a file only another task's gate met
    (`RED_BY_OTHER_TASK`) is on no record as main's red. The second, because the next gate runs main's red files too and
    the re-gate is the only one. The answer names the block's files, and every other file main was red on that was
    answered after the block. The block's class is `main` alone: what a `flake` or `unshared` red waits for is not
    known to be a file of main's."""
    merge = (block.get("payload") or {}).get("merge") or {}
    failed, base, at = set((merge.get("gate") or {}).get("failed_files") or []), merge.get("base"), _ts(block)
    if (merge.get("red_class") or {}).get("class") != RED_MAIN or not failed or not base or at is None:
        return {}
    own = _answers(events, failed, at=at, commit=base, by_id=_gate_runs_by_id(events), is_ancestor=is_ancestor,
                   main=main, passed=passed)
    if failed - set(own):
        return {}
    left, answered = _main_reds(events, is_ancestor=is_ancestor, main=main, passed=passed)
    if left:
        return {}
    since = {f: e for f, e in answered.items() if f is not None and _ts(e) > at}
    return {f: e.get("event_id") for f, e in sorted({**since, **own}.items())}


def repairs(events: list, block: dict, *, is_ancestor, main: str, passed) -> dict:
    """SEL-339 (Amendment 63.1): `{test file: event id of the red}` when the blocked branch holds the repair of main's
    red, else `{}`.

    Shown when main is recorded red (`main_reds`) and, for every file it is red on, the gate that blocked the branch
    ran the file and it passed (`passed`), on a tree that holds a commit the file was red on, in a gate that began
    after that red was recorded. Every file, because the next gate runs them all and the re-gate is the only one. After
    the red, because what turned main red may be outside the repository (squiddy's checkout, on 2026-12-24): a pass
    from before it says nothing."""
    merge = (block.get("payload") or {}).get("merge") or {}
    gate_id, base = (merge.get("gate") or {}).get("gate_run"), merge.get("base")
    gate = next((e for e in events if gate_id and e.get("event_id") == gate_id), None)
    gp = (gate or {}).get("payload") or {}
    began = _ts({"timestamp": gp.get("started_at")})
    if gate is None or began is None or not base or gp.get("fork") != base:
        return {}
    reds = main_reds(events, is_ancestor=is_ancestor, main=main, passed=passed)
    if not reds or None in reds or set(reds) - passed(gate):
        return {}
    out = {}
    for f, found in sorted(reds.items()):
        held = [r for r in found if _ts(r) <= began and is_ancestor(r["payload"]["commit"], base)]
        if not held:
            return {}
        out[f] = held[-1].get("event_id")
    return out


def r42_due(events: list, task_id: str, *, is_ancestor, main: str, passed=None) -> dict:
    """SEL-163 (AD-034-R42 as amended by ADDENDUM 38): whether the pass re-gates this task's kept branch now.

    Due when the task's newest finish is `merge_blocked` `regate_red` classed `main` or `unshared` (`red_class`,
    `R42_CLASSES`), no
    `EVENT_MAIN_RED_REGATED` has answered any block of the task (the rule redrives once: red again stays a park, factory
    F-027 item 2), no red scheduled run holds R39's closure, and main is green: after the block, a passing full gate
    at any call site, or a landed finish on one, of a commit that holds the block's base and is an ancestor of `main`.
    `is_ancestor(a, b)` is git's `merge-base --is-ancestor a b`; it raises when git gives no answer, and so does this.
    Returns `{due, why, block, green}`.

    SEL-339 (Amendment 63.1): also due, with no green main, when the block's own gate ran and passed every test file
    main is recorded red on (`repairs`, with `passed` as it takes it); the result then has `repairs`, `{test file: the
    event of the red}`, and no `green`.

    SEL-390 (Amendment 71.1): also due, for a block classed `main`, with no green main and under a closure too, when each
    file its own gate failed on, and each main is recorded red on, has been answered on main (`reds_answered`); the
    result then has `answered`, `{test file: the event that answered it}`, and no `green`.

    A block that is not due yet but may become so has `waiting: True`; one that never
    can has `refused`, a reason code."""
    block = None
    for e in events:
        if e.get("event_type") == _EVENT_FINISHED and (e.get("payload") or {}).get("task_id") == task_id:
            block = e
    p = (block or {}).get("payload") or {}
    merge = p.get("merge") or {}
    if (block is None or p.get("outcome") != "merge_blocked" or merge.get("reason") != "regate_red"
            or (merge.get("red_class") or {}).get("class") not in R42_CLASSES):
        return {"due": False, "why": "the task's newest finish is not a regate_red classed main's or unshared",
                "block": None, "green": None}
    if any(e.get("event_type") == EVENT_MAIN_RED_REGATED and (e.get("payload") or {}).get("task_id") == task_id
           for e in events):
        return {"due": False, "why": "AD-034-R42 re-gated this task once already; red again is a park for a person",
                "block": block, "green": None}
    base, at = merge.get("base"), _ts(block)
    if not base or at is None or not is_ancestor(base, main):
        return {"due": False, "refused": REFUSED_BASE_NOT_ON_MAIN, "block": block, "green": None,
                "why": f"main does not hold the block's base {str(base)[:12]}, so no later green main can answer it"}
    held = repairs(events, block, is_ancestor=is_ancestor, main=main, passed=passed) if passed is not None else {}
    if held:
        named = ", ".join(f"{f} (red {str(eid)[:8]})" for f, eid in held.items())
        return {"due": True, "block": block, "green": None, "repairs": held,
                "why": f"the branch repairs main's red: its own gate ran and passed {named} on a tree that holds the red "
                       f"commit, and nothing on main has answered it since; the block was classed "
                       f"{merge['red_class']['class']}, so the kept branch is re-gated once with no green main "
                       f"(AD-034-R42 as amended by ADDENDUM 63)"}
    red = main_red(events)
    green = None if red is not None else next(
        (e for e in events if _green_reading(e, at, base, is_ancestor, main)), None)
    if green is not None:
        return {"due": True, "block": block, "green": green,
                "why": (f"main is green: {green.get('event_type')} {str(green.get('event_id'))[:8]} at "
                        f"{green.get('timestamp')} passed in full on a main holding the red's base {base[:8]}; the "
                        f"red was classed {merge['red_class']['class']}"
                        + (f" (main_red {str(merge.get('main_red'))[:8]})" if merge.get("main_red") else "")
                        + ", so the kept branch is re-gated once (AD-034-R42 as amended by ADDENDUM 38)")}
    since = (reds_answered(events, block, is_ancestor=is_ancestor, main=main, passed=passed) if passed is not None
             else {})
    if since:
        named = ", ".join(f"{f} (event {str(eid)[:8]})" for f, eid in since.items())
        return {"due": True, "block": block, "green": None, "answered": since,
                "why": f"the red files have passed on main since the block: {named}, and main is recorded red on no other; "
                       f"the block was classed {RED_MAIN}, so the kept branch is re-gated once with no whole pass on "
                       f"main (AD-034-R42 as amended by ADDENDUM 71)"}
    if red is not None:
        return {"due": False, "why": f"main is red: scheduled run {str(red.get('event_id'))[:8]} holds the closure",
                "block": block, "green": None, "waiting": True}
    return {"due": False, "why": "no passing full gate on main since the block", "block": block, "green": None,
            "waiting": True}


# =========================================== SEL-214: a red's failed files run alone on the merged tip and on main's base
#
# AD-034 ADDENDUM 40 (Amendment 40.1 of AD-034-R42). `red_class` reads only the records, so a red the branch caused in a
# file it did not change was `unshared` (SEL-168R, SEL-204), a test that failed a bound in seconds once looked like
# main's red, and a main's red was found only when another task had met it first. Where `dispatch.gate.red_alone` is
# declared, the round runs the failed files alone, once at the merged tip and once at main's base, each in a throwaway
# checkout, and reads the class from the pair (`alone_class`):
#
#     tip alone red,   base alone green  -> the branch's     (a file the base does not hold counts as green there)
#     tip alone red,   base alone red    -> main's           (the base run is a `gate_run` `red_class` reads as base_run)
#     tip alone green, base either       -> a flake          (one `EVENT_RED_FLAKE` record per test file)
#
# A run past its ceiling, a run that names none of the files it ran, or a checkout git refuses leaves the class as
# `red_class` gives it. Prior art (the addendum's section 2): the rerun on the same code that Luo and others 2014 report
# of Google (a test that passes on a rerun is labelled flaky, never passing), the "with patch, without patch" rerun
# named for Chromium's commit queue (named from memory, not verified), and DeFlaker (Bell and others 2018, not held).

#: Where a class read from the two runs says it came from (`red_class` result's `by`).
RED_BY_ALONE = "alone_runs"
#: One record per test file whose red did not repeat alone on the tip: what factory's register keys to that file.
EVENT_RED_FLAKE = "gate_red_flake"
#: The temp-directory prefix of a throwaway checkout: never the primary, never a session's kept worktree.
ALONE_CHECKOUT_PREFIX = "seldon-red-alone-"
RED_ALONE_KEYS = ("timeout_s", "test_command")


def load_red_alone(value, test_command: str | None) -> dict | None:
    """`dispatch.gate.red_alone`, checked: None for absent or `none` (the round behaves exactly as before), else
    `{timeout_s, test_command}`. `timeout_s` is each run's ceiling; `test_command` (with `{tests}`) defaults to
    `dispatch.gate.test_command`, and a project with neither is refused."""
    if value is None or value == "none":
        return None
    if not isinstance(value, dict):
        raise GateConfigError(f"dispatch.gate.red_alone must be `none` or a mapping with timeout_s and test_command, "
                              f"got {value!r}")
    unknown = sorted(set(value) - set(RED_ALONE_KEYS))
    if unknown:
        raise GateConfigError(f"dispatch.gate.red_alone has unknown key(s) {unknown}; the keys are {list(RED_ALONE_KEYS)}")
    t = value.get("timeout_s")
    if isinstance(t, bool) or not isinstance(t, (int, float)) or not (0 < t < float("inf")):
        raise GateConfigError(f"dispatch.gate.red_alone.timeout_s must be a positive number of seconds (each alone "
                              f"run's ceiling), got {t!r}")
    tc = value.get("test_command", test_command)
    if tc is None:
        raise GateConfigError("dispatch.gate.red_alone needs a test_command containing `{tests}`: its own, or "
                              "dispatch.gate.test_command")
    if not isinstance(tc, str) or "{tests}" not in tc:
        raise GateConfigError(f"dispatch.gate.red_alone.test_command must be a shell command containing `{{tests}}`, "
                              f"got {tc!r}")
    return {"timeout_s": float(t), "test_command": tc}


def _reads(r: dict | None, files) -> bool:
    """Whether an alone run says anything of `files`: it finished inside its ceiling and passed, or failed naming at
    least one of them. A red naming none (a collection error elsewhere, a crash) is no reading."""
    if not r or r.get("error") or r.get("timed_out"):
        return False
    if r.get("outcome") == OUTCOME_PASS:
        return True
    return bool(set(r.get("failed_files") or []) & set(files))


def alone_class(failed, *, tip: dict | None, base: dict | None, absent_on_base) -> dict | None:
    """The class the two alone runs give a red's `failed` files, or None when they give none (the caller keeps
    `red_class`'s). Per file: `flake` when it passed alone on the tip; `branch` when it failed alone on the tip and
    passed alone on the base, or the base does not hold it; `main` when it failed alone on both. The block is `branch`
    when any file is, else `main` when any file is, else `flake`. `{class, files, per_file, flakes}`."""
    failed = sorted(set(failed or []))
    if not failed or not _reads(tip, failed):
        return None
    tip_bad = set(tip.get("failed_files") or []) if tip.get("outcome") != OUTCOME_PASS else set()
    absent = set(absent_on_base or [])
    on_base = [f for f in failed if f in tip_bad and f not in absent]
    if on_base and not _reads(base, on_base):
        return None
    base_bad = set((base or {}).get("failed_files") or []) if (base or {}).get("outcome") != OUTCOME_PASS else set()
    per = {}
    for f in failed:
        if f not in tip_bad:
            per[f] = RED_FLAKE
        elif f in absent or f not in base_bad:
            per[f] = RED_BRANCH
        else:
            per[f] = RED_MAIN
    cls = RED_BRANCH if RED_BRANCH in per.values() else RED_MAIN if RED_MAIN in per.values() else RED_FLAKE
    return {"class": cls, "files": [f for f in failed if per[f] == cls], "per_file": per,
            "flakes": [f for f in failed if per[f] == RED_FLAKE]}


def alone_plan(tree: Path, commit: str, files, base: str | None, why: str) -> dict:
    """The plan of one alone run: a scoped plan whose tests are `files`, so `run` and `record_payload` take it as they
    take any plan. Its call site (`red_alone`) is what keeps it from every reader of gate records."""
    tree_hash = WT.git(Path(tree), "rev-parse", "HEAD^{tree}").stdout.strip() or None
    reason = f"red_alone: {why}"
    return {"base": base, "fork": None, "commit": commit, "tree": tree_hash, "dirty": False, "changed": [],
            "change_set": None, "slices": {}, "unmatched": [], "tests": sorted(set(files)), "markers": [],
            "commands": [], "always": {"changed_tests": [], "last_failed": []}, "files_total": len(set(files)),
            "files_selected": len(set(files)), "reasons": [reason], "tier": TIER_SCOPED, "reason": reason}


def _drop_checkout(primary: Path, root: Path, tree: Path) -> None:
    """Remove a throwaway checkout: git's worktree, the directory, git's record of it. A failure is said, not hidden."""
    r = WT.git(Path(primary), "worktree", "remove", "--force", str(tree))
    if r.returncode != 0 and tree.exists():
        print(f"red_alone: git worktree remove {tree} failed: {(r.stderr or r.stdout).strip()}", file=sys.stderr)
    try:
        shutil.rmtree(root)
    except FileNotFoundError:
        pass
    except OSError as exc:
        print(f"red_alone: the throwaway checkout {root} was not removed ({exc})", file=sys.stderr)
    WT.git(Path(primary), "worktree", "prune")


def run_alone(primary: Path, *, commit: str, files, ra: dict, gcfg: dict, base: str | None, why: str,
              log_path: Path, links=(), env: dict | None = None, interpreter: str | None = None) -> dict:
    """Run `files` alone at `commit` in a throwaway checkout made and removed here (`git worktree add --detach` under a
    fresh temp directory, `links` linked in from `primary`), under `ra["timeout_s"]`. `{plan, result}`, or `{error}`
    when git will not check the commit out. Writes no record: the caller records it (`record_payload`, call site
    `red_alone`) or, in a replay, does not."""
    primary = Path(primary)
    root = Path(tempfile.mkdtemp(prefix=ALONE_CHECKOUT_PREFIX))
    tree = root / "tree"
    try:
        r = WT.git(primary, "worktree", "add", "-q", "--detach", str(tree), commit)
        if r.returncode != 0:
            return {"error": f"git worktree add --detach {commit[:12]} failed: {(r.stderr or r.stdout).strip()[:300]}"}
        WT.link(primary, tree, list(links))
        plan = alone_plan(tree, commit, files, base, why)
        result = run(tree, plan, {**gcfg, "test_command": ra["test_command"]}, gate_command=None,
                     timeout_s=ra["timeout_s"], log_path=log_path, primary=primary, env=env, interpreter=interpreter)
        return {"plan": plan, "result": result}
    finally:
        _drop_checkout(primary, root, tree)


def _summary(commit: str, out: dict, event_id: str | None) -> dict:
    if out.get("error"):
        return {"commit": commit, "error": out["error"]}
    res = out["result"]
    return {"commit": commit, "tree": out["plan"]["tree"], "outcome": res["outcome"], "timed_out": res["timed_out"],
            "failed_files": list(res.get("failed_files") or []), "seconds": res["seconds"],
            "tests_run": res.get("tests_run"), "gate_run": event_id, "run_id": res.get("run_id"),
            # SEL-154: a red that fails a bound in seconds follows the machine's load, so each run says what it was.
            "load1_start": res.get("load1_start"), "load1_end": res.get("load1_end")}


def absent_at(primary: Path, commit: str, files) -> list:
    """The files `commit` does not hold (a test the branch added has no run on the base)."""
    return [f for f in sorted(set(files))
            if WT.git(Path(primary), "cat-file", "-e", f"{commit}:{f}").returncode != 0]


def alone_pair(primary: Path, *, tip: str, base: str, files, ra: dict, gcfg: dict, log_path: Path, links=(),
               record=None, env: dict | None = None, interpreter: str | None = None) -> dict:
    """The two alone runs of a red's failed `files`: at `tip`, then at `base` (skipped when the tip's run gave no
    reading, or the base holds none of the files). `record(plan, result)` writes a run's record and returns its event
    (the round), or is None (a replay). `{tip, base, absent_on_base, timeout_s, seconds, why}`."""
    files = sorted(set(files))
    t0 = time.monotonic()
    tip_out = run_alone(primary, commit=tip, files=files, ra=ra, gcfg=gcfg, base=base, log_path=log_path,
                        links=links, env=env, interpreter=interpreter,
                        why=f"the red's failed files alone on the merged tip {tip[:12]}")
    tip_ev = record(tip_out["plan"], tip_out["result"]) if record and not tip_out.get("error") else None
    tip_s = _summary(tip, tip_out, (tip_ev or {}).get("event_id"))
    absent = absent_at(primary, base, files)
    base_s, why = None, None
    if not _reads(tip_s, files):
        why = ("the tip's run passed its ceiling of " f"{ra['timeout_s']:g} s" if tip_s.get("timed_out")
               else tip_s.get("error") or "the tip's run named none of the failed files")
        why += "; the base was not run and the class is the records' (AD-034 ADDENDUM 40)"
    elif not [f for f in files if f not in absent]:
        why = "main's base holds none of the failed files; the base was not run"
    else:
        on_base = [f for f in files if f not in absent]
        base_out = run_alone(primary, commit=base, files=on_base, ra=ra, gcfg=gcfg, base=base, log_path=log_path,
                             links=links, env=env, interpreter=interpreter,
                             why=f"the red's failed files alone on main's base {base[:12]}")
        base_ev = record(base_out["plan"], base_out["result"]) if record and not base_out.get("error") else None
        base_s = _summary(base, base_out, (base_ev or {}).get("event_id"))
        if base_s.get("timed_out"):
            why = (f"the base's run passed its ceiling of {ra['timeout_s']:g} s; the class is the records' "
                   f"(AD-034 ADDENDUM 40)")
    return {"tip": tip_s, "base": base_s, "absent_on_base": absent, "timeout_s": ra["timeout_s"],
            "seconds": round(time.monotonic() - t0, 3), "why": why}


def class_from_alone(records: dict, pair: dict, failed, events: list, *, task_id: str | None, base: str,
                     at: datetime, window_s: float) -> dict:
    """The red's class once the two runs are in: `alone_class`'s, with `by: alone_runs` and `records_class` (what
    `red_class` gave from the records), or `records` unchanged when the runs give none. A `main` class carries the
    evidence `red_class`'s base reading gives over `events` (which hold the base run's record), and `main_red`."""
    ac = alone_class(failed, tip=pair.get("tip"), base=pair.get("base"), absent_on_base=pair.get("absent_on_base"))
    if ac is None:
        return records
    out = {"class": ac["class"], "files": ac["files"], "by": RED_BY_ALONE, "records_class": records.get("class"),
           "per_file": ac["per_file"], "flakes": ac["flakes"], "evidence": {}}
    tip_run, base_run = (pair.get("tip") or {}).get("gate_run"), (pair.get("base") or {}).get("gate_run")
    if ac["class"] == RED_MAIN:
        rc = red_class(events, task_id=task_id, failed_files=ac["files"], writes=(), base=base, at=at,
                       window_s=window_s)
        ev = {f: v for f, v in (rc.get("evidence") or {}).items() if v.get("by") == RED_BY_BASE_RUN}
        if len(ev) == len(ac["files"]):
            out["evidence"], out["main_red"] = ev, ev[ac["files"][0]]["event_id"]
        out["why"] = (f"main's red: {', '.join(ac['files'])} failed alone on the merged tip and alone on main's base "
                      f"{base[:12]} (base run {str(base_run)[:8]}) (AD-034-R42 as amended by ADDENDUM 40)")
    elif ac["class"] == RED_BRANCH:
        out["why"] = (f"the branch's red: {', '.join(ac['files'])} failed alone on the merged tip (run "
                      f"{str(tip_run)[:8]}) and passed alone on main's base or is not on it, whatever the branch "
                      f"changed (AD-034-R42 as amended by ADDENDUM 40)")
    else:
        out["why"] = (f"a red that did not repeat: {', '.join(ac['flakes'])} passed alone on the merged tip (run "
                      f"{str(tip_run)[:8]}); recorded per file as {EVENT_RED_FLAKE}, never as a pass, and re-gated "
                      f"once main is green (AD-034-R42 as amended by ADDENDUM 40)")
    return out


def flake_payloads(cls: dict, pair: dict, *, task_id: str | None, branch: str | None, gate_run: str | None) -> list:
    """One `EVENT_RED_FLAKE` payload per test file a class read from the runs names as not repeating."""
    if cls.get("by") != RED_BY_ALONE:
        return []
    tip, base = pair.get("tip") or {}, pair.get("base") or {}
    base_bad = set(base.get("failed_files") or [])
    absent = set(pair.get("absent_on_base") or [])
    out = []
    for f in cls.get("flakes") or []:
        on_base = ("absent" if f in absent else None if not base or base.get("error") or base.get("timed_out")
                   else OUTCOME_FAIL if f in base_bad and base.get("outcome") != OUTCOME_PASS else OUTCOME_PASS)
        out.append({"task_id": task_id, "branch": branch, "test_file": f, "gate_run": gate_run,
                    "tip_run": tip.get("gate_run"), "base_run": base.get("gate_run"), "commit": tip.get("commit"),
                    "base": base.get("commit"), "on_base": on_base, "class": cls.get("class")})
    return out


def emit_flakes(primary: Path, payloads: list, actor: str) -> list:
    """Append each `EVENT_RED_FLAKE` record to the primary checkout's store."""
    from seldon.core.events import append_event, make_event
    out = []
    for p in payloads:
        ev = make_event(event_type=EVENT_RED_FLAKE, actor=actor, authority="accepted", payload=p)
        append_event(Path(primary), ev)
        out.append(ev)
    return out


# ================================================================== the reach table's age, for `seldon dispatch status`


def reach_age(tree: Path, gcfg: dict | None, branch: str) -> dict | None:
    """SEL-208: the reach table's age on the planner's own clock, or None where the coverage map declares no `record`
    (or there is no map, or no slices): a project whose table nothing re-records has no schedule for it.

    The age is `gate_reach.load`'s, with main's head standing for the fork: the commit time of `branch`'s head less the
    commit time of the commit the table was recorded on. On a day main does not move the age does not grow, and no
    fork can meet an older table than that head does. `{table, recorded_on, recorded_to, later, head, age_s, redraw_s,
    untrusted}`: `recorded_on` is the last whole drawing's commit, `recorded_to` the last recording's, `later` how many
    rows were made since that drawing, and `untrusted` None, or why the table has no age or its rows cannot be read. The
    age makes no run due (SEL-297, AD-034 ADDENDUM 54); a passing run past `redraw_s` draws the whole map."""
    if not declared(gcfg):
        return None
    cmap = (gcfg or {}).get("coverage_map")
    if not isinstance(cmap, dict) or "record" not in cmap:
        return None
    tree = Path(tree)
    out = {"table": cmap["table"], "recorded_on": None, "head": WT.rev(tree, branch), "age_s": None,
           "recorded_to": None, "later": 0, "redraw_s": gcfg["reach_redraw_s"], "untrusted": None}
    path = tree / cmap["table"]
    if not path.is_file():
        out["untrusted"] = f"coverage_map_missing: {cmap['table']}"
        return out
    try:
        table = GR.read_table(path)
    except GR.ReachTableError as exc:
        out["untrusted"] = f"coverage_map_unreadable: {exc}"[:300]
        return out
    out.update({"recorded_on": table.commit, "recorded_to": table.recorded_to, "later": len(table.later)})
    t_table = GR._commit_time(tree, table.commit)
    t_head = GR._commit_time(tree, out["head"]) if out["head"] else None
    if t_table is None or t_head is None:
        out["untrusted"] = (f"coverage_map_stale: the commit dates of {table.commit[:10]} and {branch} "
                            f"{str(out['head'])[:10]} cannot be read")
        return out
    out["age_s"] = t_head - t_table
    out["untrusted"] = GR.row_format_mismatch(table, cmap["table"])
    return out


def full_gate_age(events: list, gcfg: dict | None, *, now: datetime | None = None) -> dict:
    """SEL-062 (AD-034-R38 as amended by ADDENDUM 15, REVIEW-001 F-18): the newest full gate's time and age against the
    schedule's thresholds, for `seldon dispatch status`. The anchor is `scheduled_due`'s: the newer of the newest
    scheduled run and the newest passing full gate. `state` is `no_schedule` (the gate is not planned, and `unbounded`
    says why: SEL-303), `never`, `ok`, `due` (past `full_every_s`) or `overdue` (past `full_overdue_s`), by
    `scheduled_due`'s own comparisons."""
    if not declared(gcfg):
        return {"state": "no_schedule", "anchor": None, "age_s": None, UNBOUNDED: _why_unbounded(gcfg)}
    now = now or datetime.now(timezone.utc)
    newest = [e for e in (last_scheduled(events), last_full_pass(events)) if e is not None and _ts(e) is not None]
    out = {"full_every_s": gcfg["full_every_s"], "full_overdue_s": gcfg["full_overdue_s"]}
    if not newest:
        return {**out, "state": "never", "anchor": None, "age_s": None}
    anchor = max(newest, key=_ts)
    age = int((now - _ts(anchor)).total_seconds())
    state = "overdue" if age > gcfg["full_overdue_s"] else ("due" if age > gcfg["full_every_s"] else "ok")
    return {**out, "state": state, "anchor": anchor.get("timestamp"), "age_s": age,
            "event_id": anchor.get("event_id"), "outcome": (anchor.get("payload") or {}).get("outcome")}


def scheduled_plan(tree: Path, gcfg: dict, why: str, branch: str | None) -> dict:
    """The full plan of a scheduled run (R38): main's head in `tree`, every test file, the reason `scheduled: <why>`."""
    tree = Path(tree)
    head = WT.rev(tree, "HEAD")
    tree_hash = WT.git(tree, "rev-parse", "HEAD^{tree}").stdout.strip() or None
    total = len([f for f in _files(tree) if _any(f, gcfg["test_globs"])])
    reason = f"scheduled: {why}"
    return {"base": branch, "fork": head, "commit": head, "tree": tree_hash, "dirty": False, "changed": [],
            "change_set": _change_set(branch, []), "slices": {}, "unmatched": [], "tests": [], "markers": [],
            "commands": [], "always": {"changed_tests": [], "last_failed": []}, "files_total": total,
            "files_selected": total, "reasons": [reason], "tier": TIER_FULL, "reason": reason}


def closure_admits(evidence: dict | None, red: dict | None) -> bool:
    """R39: whether merge evidence found by `gate_evidence` stands while `red` (a `main_red` event) holds. A declared
    pass record and the round's own re-gate stand (the round's gates apply the closure); a `gate_run` record stands when
    it was full, declared inert, or planned under this same closure; a kept regate's and a Stop gate's checks do not."""
    if red is None or evidence is None:
        return True
    src = evidence.get("source")
    if src == "gate_record":
        # SEL-062 (F-19): a record scoped by `tree_paths` never ran the red run's failed files outside its scope.
        return not evidence.get("scoped")
    if src in ("regate", "merge_gate"):
        return True
    if src == "gate_run":
        if evidence.get("tier") == TIER_FULL or str(evidence.get("reason") or "").startswith("declared_none"):
            return True
        return evidence.get("main_red") == red.get("event_id")
    return False


def task_requests_full(task_text: str | None) -> bool:
    """`**Gate:** full` in the task file's header block (R29)."""
    if not task_text:
        return False
    from seldon.core import dispatch as D
    v = D._header_value(task_text, HEADER_GATE)
    return bool(v) and v.strip().strip("`").split()[0].lower() == "full"


#: SEL-264: the plan's key for what a deleted test file selects (`out["deleted_tests"]`, per deleted path) and R31's
#: always-run list of those files (`out["always"]["deleted_tests"]`), which the budget keeps as it keeps a changed test.
DELETED_TESTS = "deleted_tests"


def _deleted_tests(tree: Path, deleted: list, files: list, test_files: list, cmap: dict | None, table, out: dict,
                   unjudged) -> set:
    """SEL-264 (filing 6dc2072b; R31 as amended): what a branch that deletes the test files `deleted` must run. For each
    deleted path: the declared `source_readers` entries whose globs name it (SEL-259's matcher, from the declaration
    alone, never the table), and the test files that import its module, directly or through other modules
    (`gate_reach.importers_of`, a static read of import statements, closed transitively as static regression test
    selection closes its dependency graph: the table holds no row for a test importing a test, the recorder omitting
    test files). The import graph's nodes are the Python files on disk under the table's test roots, or the test files
    where there is no table; only test files are selected. A reader or importer the branch also deleted has nothing to
    run. A file that cannot be parsed is selected (where it is a test file) and recorded, since running it is the one
    way to learn whether it imported the deleted module. A `conftest.py` that reaches the deleted module fails every
    test under it, so it is a cause the planner cannot judge (R32's conftest rule, `unjudged`). Records `out["deleted_tests"]`,
    `out["always"]["deleted_tests"]` and, with a coverage map, `reach.paths[<deleted>]`.
    Decision: `docs/evidence/deleted_test_file_readers/decision.md`."""
    tests = {f for f in test_files if (tree / f).is_file()}
    pool = files if table is not None else test_files
    nodes = [f for f in pool if f.endswith(".py") and (tree / f).is_file()
             and (table is None or table.in_test_roots(f))]
    cache: dict = {}
    got_all: set = set()
    out[DELETED_TESTS] = {}
    for p in deleted:
        readers = sorted(f for f in (GR.source_readers_of(p, cmap) if cmap is not None else set())
                         if (tree / f).is_file())
        reached, unparsed, frontier = set(), set(), [p]
        while frontier:
            q = frontier.pop()
            imp, bad = GR.importers_of(tree, q, nodes, cache)
            unparsed |= set(bad)
            # A file that cannot be parsed may import `q`: it is taken as reached, so what imports it is reached too.
            for f in imp + bad:
                if f not in reached and f != p:
                    reached.add(f)
                    frontier.append(f)
        for f in sorted(reached):
            if Path(f).name == "conftest.py":
                unjudged(f"conftest_imports_deleted: {f} imports {p}", f)
        importers = sorted((reached - unparsed) & tests)
        unparsed = sorted(unparsed)
        out[DELETED_TESTS][p] = {"readers": readers, "importers": importers, "unparsed": unparsed}
        got = set(readers) | set(importers) | (set(unparsed) & tests)
        if got and cmap is not None:
            by = ((["source_reader"] if readers else []) + (["imports"] if importers else [])
                  + (["unparsed"] if unparsed else []))
            out["reach"]["paths"][p] = {"by": by, "tests": len(got)}
        got_all |= got
    if got_all:
        out["always"][DELETED_TESTS] = sorted(got_all)
    return got_all


#: SEL-266 Part A (filing 12f7057b; R32 as amended): the cause in `owed` that a change to the root's listing is.
NEW_TOP_LEVEL = "coverage_forced: new top-level entry"


def new_top_level_entries(changed, main_top, branch_top) -> list:
    """SEL-266 Part A (filing 12f7057b, squiddy SQ-230 seed S12): the top-level entries a change adds to or removes
    from the repository root's listing, each once, in path order.

    A changed path whose first segment `main_top` (main's root listing) lacks adds an entry; a changed path whose first
    segment `branch_top` (the branch's root listing, tracked and untracked-not-ignored) lacks removed one. Either
    changes the input of every test that lists the root or the tracked tree, which the reach table cannot see (its
    recorder does not see a `git ls-files` child, and `gate_reach.Table.readers` never asks for the root's listing)
    and no glob can name. Yoo and Harman 2010: a safe selection holds only while everything but the code is constant;
    what it cannot cover is forced. An edit under an entry both sides have changes no listing of the root."""
    out = []
    for p in changed:
        first = p.split("/", 1)[0]
        if first and (first not in main_top or first not in branch_top) and first not in out:
            out.append(first)
    return out


def _top_level(tree: Path, rev: str) -> set:
    """The names in `rev`'s root tree. Raises GateConfigError when git cannot list it (the caller's plan is `unplanned`)."""
    r = WT.git(tree, "ls-tree", "--name-only", rev)
    if r.returncode != 0:
        raise GateConfigError(f"git ls-tree {rev} failed in {tree}: {r.stderr.strip()}")
    return {x for x in r.stdout.splitlines() if x}


def _requests(full: bool, task_text: str | None) -> list:
    """R29: who asked for the whole suite before this merge, the one thing that makes a planned gate full."""
    return ((["requested: --full"] if full else [])
            + ([f"requested: **{HEADER_GATE}:** full"] if task_requests_full(task_text) else []))


def _whole(out: dict) -> dict:
    """The plan `out` as the full tier its `reasons` ask for. The whole suite runs, so nothing is owed."""
    out.update({"tier": TIER_FULL, "reason": out["reasons"][0], "files_selected": out["files_total"], "owed": []})
    return out


def _close(tree: Path, out: dict, closure: dict, selected: set, own: bool, unjudged) -> None:
    """R39: main's newest scheduled run is red. A plan that selects anything (`own`) also runs the files that run failed,
    so only a change that leaves them passing merges; a red run that named none is a cause in `owed`. A plan that selects
    nothing (every path declared `tests: none`) is inert by the project's declarations and is not closed. Adds to
    `selected` and writes `always.main_red` and `main_red`."""
    rp = closure.get("payload") or {}
    red = {"event_id": closure.get("event_id"), "timestamp": closure.get("timestamp"),
           "commit": rp.get("commit"), "outcome": rp.get("outcome")}
    if not own:
        red["applied"] = "inert"
    elif not rp.get("failed_files"):
        red["applied"] = "bounded"
        unjudged(f"main_red: the scheduled run {str(closure.get('event_id'))[:8]} on main is "
                 f"{rp.get('outcome')} and named no failed file")
    else:
        red["applied"] = "failed_files"
        out["always"]["main_red"] = [f for f in rp["failed_files"] if (tree / f).is_file()]
        selected.update(out["always"]["main_red"])
    out["main_red"] = red


def plan(tree: Path, gcfg: dict, *, base: str, gate_command: str | None, events: list, full: bool = False,
         task_text: str | None = None, branch: str | None = None, exclude=(), now: datetime | None = None,
         closure: dict | None = None, primary: Path | None = None) -> dict:
    """What the gate runs for `tree` (a checkout of the branch) against `base` (main), and why.

    `closure` (SEL-055, AD-034-R39) is `main_red(events)` where the caller applies it (the merge round and `seldon gate
    run`; never the Stop gate): the red scheduled run whose failed files the plan must also run. `now` is kept for
    callers that pass it; since R38 the plan reads no clock.

    The changed paths are the branch's commits since its fork from `base` plus the tree's uncommitted paths (`dirty`
    is recorded, and a dirty run is never merge evidence, R34). Returns the plan the runner and the record read:
    `tier`, `reason` (the first cause) and `reasons` (all), the slices matched with their paths, the paths no slice
    matched, the selected test files, marker expressions and commands, R31's always-run files, and the counts.

    SEL-293 (AD-034-R32 as amended by Amendment 51.1): `reasons` holds only what makes the tier full, a request; what
    the planner cannot judge goes into `owed`, and the plan is bounded over the test files the cause makes candidates
    (`gate_budget.apply`). `primary` is the checkout whose gate logs hold the newest whole run's per-test times (the
    costs without a table); None reads `tree`."""
    tree = Path(tree)
    now = now or datetime.now(timezone.utc)
    fork = WT.git(tree, "merge-base", "HEAD", base).stdout.strip()
    if not fork:
        raise GateConfigError(f"no merge base between HEAD and {base!r} in {tree}")
    head = WT.rev(tree, "HEAD")
    tree_hash = WT.git(tree, "rev-parse", "HEAD^{tree}").stdout.strip()
    committed = WT.changed_files(tree, fork, "HEAD")
    dirt = [p.rstrip("/") for p in WT.dirty_paths(tree, exclude=exclude)]
    changed = sorted(set(committed) | set(dirt))
    out = {"base": base, "fork": fork, "commit": head, "tree": tree_hash, "dirty": bool(dirt), "changed": changed,
           # The change set is what the branch committed (R33): a gate run's own records, written to a primary
           # checkout's store, must not make two gates of the same commits two change sets.
           "change_set": _change_set(branch, committed), "slices": {}, "unmatched": [], "tests": [], "markers": [],
           "commands": [], "always": {"changed_tests": [], "last_failed": []}, "files_total": 0,
           "files_selected": 0, "reasons": [], "owed": []}
    files = _files(tree)
    test_files = [f for f in files if _any(f, gcfg["test_globs"])]
    out["files_total"] = len(test_files)
    reasons = out["reasons"]
    if not declared(gcfg):
        # AD-034-R37 as amended: nothing to choose from, so the gate command runs as it is, and the record says why.
        return _unbounded(out, _why_unbounded(gcfg))
    suite = _suite(gcfg, test_files)
    owed, pool = out["owed"], set()

    def unjudged(cause: str, conftest: str | None = None) -> None:
        """One cause the planner cannot judge: named in `owed`, with the test files it makes candidates (those under a
        `conftest.py`'s directory, else the whole suite)."""
        owed.append(cause)
        under = posixpath.dirname(conftest) if conftest else ""
        pool.update(f for f in suite if not under or f.startswith(under + "/"))

    reasons += _requests(full, task_text)
    if CONFIG_FILE in changed:
        before = WT.show(tree, fork, CONFIG_FILE)
        after_path = tree / CONFIG_FILE
        after = after_path.read_text(encoding="utf-8") if after_path.is_file() else None
        if _gate_conf(before.decode("utf-8", "replace") if before else None) != _gate_conf(after):
            unjudged(f"gate_config_changed: {CONFIG_FILE}")
    # SEL-266 Part A (R32 as amended): a change to the root's listing is forced, whatever a slice or the table says of
    # the path itself. Compared with `base` (main), not the fork: an entry main gained since the fork is not new.
    new_top = new_top_level_entries(changed, _top_level(tree, base), {f.split("/", 1)[0] for f in files})
    for name in new_top:
        unjudged(f"{NEW_TOP_LEVEL} {name}")
    selected, markers, commands = set(), [], []
    # SEL-171 (AD-034 ADDENDUM 32, R30 to R32 as amended): where the project names a reach table, a path no slice
    # names is planned from the table (code by the functions and names its lines touch, anything else by the test
    # files that read it) instead of leaving it unjudged. SEL-209R2 (AD-034 ADDENDUM 37): a table that cannot be
    # trusted is a cause only when a changed path would be planned from it (`to_table` below); its causes go in at
    # `untrusted_at`, before those of the paths. SEL-293: it still chooses and still gives the costs when it can be read.
    cmap = gcfg.get("coverage_map")
    table, reach_sel, rstate, untrusted, to_table = None, set(), {}, [], []
    if cmap is not None:
        table, untrusted = GR.load(tree, cmap, fork)
        untrusted_at = len(owed)
        out["selection"] = GR.KIND
        out["reach"] = {"table": cmap["table"], "table_commit": table.commit if table else None, "paths": {},
                        "widened": []}
        if untrusted:
            # The table's state is recorded whatever the tier: a field, not a reason (Amendment 37.1).
            out["reach"]["untrusted"] = list(untrusted)
    deleted = []
    for p in changed:
        if Path(p).name == "conftest.py":
            unjudged(f"conftest: {p}", p)
            continue
        known = False
        if _any(p, gcfg["full_paths"]):
            unjudged(f"full_path: {p}")
            known = True
        elif cmap is not None and (p == cmap["table"] or _any(p, cmap["forced"])):
            # R32 as amended: what the table cannot see (its recorder, the table itself, code run by no Python
            # process) is in the named forced set.
            unjudged(f"coverage_forced: {p}")
            known = True
        # A path already named in `owed` is still asked of the slices and of the table: what they do say comes first.
        hit = False
        for s in gcfg["slices"]:
            if _any(p, s["paths"]):
                hit = True
                out["slices"].setdefault(s["name"], []).append(p)
        if _any(p, gcfg["test_globs"]):
            # A test file the branch added or changed always runs (R31); one it deleted runs its readers and importers
            # (R31 as amended by SEL-264), below.
            hit = True
            if not (tree / p).is_file():
                deleted.append(p)
            else:
                selected.add(p)
                out["always"]["changed_tests"].append(p)
                if cmap is not None:
                    # SEL-259 (filing 7d2348b1): a test file is also an input a declared reader reads as text. Its
                    # readers are asked here, from the declaration alone: the path is never sent to the table, and
                    # only readers whose globs name it are added (decision: docs/evidence/source_reader_of_test_files/).
                    readers = GR.source_readers_of(p, cmap)
                    if readers:
                        out["reach"]["paths"][p] = {"by": ["source_reader"], "tests": len(readers)}
                        reach_sel |= readers
        if not hit and not known and cmap is not None:
            # R30 as amended sends this path to the table: no slice names it, it is no test file, and it is in no
            # forced set.
            to_table.append(p)
        if not hit and table is not None and p != cmap["table"]:
            hit = True
            if table.is_code(p):
                got = GR.select_code(tree, fork, p, table, cmap, rstate)
                out["reach"]["widened"] += [f"{p}:{q}" for q in got["widened"]]
                info = {"by": got["by"], "skipped": got["skipped"]}
                got = got["tests"]
                if table.held is not None:
                    # SEL-303 (Amendment 55.2): what is still known of a file whose row was refused selects it. Asked
                    # second: `rstate` then holds the one name index, which covers both.
                    held = GR.select_code(tree, fork, p, table.held, cmap, rstate)["tests"] & set(table.held.units)
                    if held - got:
                        got = got | held
                        info["by"] = [*info["by"], "held_reach"]
            else:
                # SEL-284 (filing b7971d42): the table has no row for a file the branch adds, and none for a listing of
                # `scripts`, so a declared reader is asked for this path too, as for code and test files (SEL-259).
                read, declared_by = table.readers(p), GR.source_readers_of(p, cmap)
                got = read | declared_by
                info = {"by": ((["reads"] if read else []) + (["source_reader"] if declared_by else [])
                               or ["unread"])}
            info["tests"] = len(got)
            out["reach"]["paths"][p] = info
            reach_sel |= got
        if not hit and not known and (gcfg["slices"] or cmap is not None):
            out["unmatched"].append(p)
    if not gcfg["slices"] and cmap is None:
        # Nothing is declared, so nothing is matched: one cause, not one per path.
        unjudged("no_slices")
    for p in out["unmatched"]:
        unjudged(f"unmatched: {p}")
    if deleted:
        selected |= _deleted_tests(tree, deleted, files, test_files, cmap, table, out, unjudged)
    if untrusted and to_table:
        # R32 as amended: a path was planned from a table that cannot be trusted. One that can be read still chose the
        # tests (it is old, not empty); with none, the path is `unmatched` too and the whole suite is the candidate set.
        owed[untrusted_at:untrusted_at] = untrusted
    # SEL-209R2: a table nothing was planned from adds no test files of its own (those it does not hold).
    unheld = table is not None and not (untrusted and not to_table)
    for s in gcfg["slices"]:
        if s["name"] not in out["slices"]:
            continue
        for t in s["tests"]:
            if t.startswith("marker:"):
                expr = t[len("marker:"):].strip()
                if expr not in markers:
                    markers.append(expr)
                continue
            got = [f for f in test_files if glob_match(f, t)]
            if not got:
                unjudged(f"slice_tests_missing: {s['name']}: {t}")
            selected |= set(got)
        for c in s["commands"]:
            if c not in commands:
                commands.append(c)
    selected |= {f for f in reach_sel if (tree / f).is_file()}
    # R39: whether the branch's own paths select anything, before R31's last-failed files are added: a branch whose
    # every path is declared `tests: none` is inert, whatever another branch's gate left failing.
    own = bool(selected or markers or commands or owed)
    if unheld:
        # R31 as amended: a test file the table does not hold yet (new since it was recorded) is a candidate too.
        # SEL-289: so does one left out of it because its row was refused, by name: it was recorded by `unit_glob`,
        # which `test_globs` need not match.
        new = sorted({f for f in test_files if table.in_test_roots(f) and f not in table.units}
                     | {f for f in table.refused_rows if (tree / f).is_file()})
        out["always"]["not_in_table"] = new
        # SEL-303 (Amendment 55.3): the refused files nothing above chose. The budget takes them after those it did.
        alone = sorted(set(new) & set(table.refused_rows) - selected)
        if alone:
            out["always"][GB.REFUSED_UNCONNECTED] = alone
        # SEL-329 (Amendment 60.1): the new files whose declared source this change edits. The budget takes them first.
        readers = {f for p in changed for f in GR.source_readers_of(p, cmap)}
        named = sorted(readers & set(new) - set(table.refused_rows))
        if named:
            out["always"][GB.NEW_NAMED] = named
        selected |= set(new)
    _add_earlier_reds(tree, out, selected, events, branch, primary or tree)
    # SEL-055 (AD-034-R38): no cadence here. The full suite's schedule runs on main (`scheduled_due`), so a task's gate
    # is never promoted to full by the day it happens to merge on (SEL-051 paid two full gates for one RESULT file).
    if closure is not None and not reasons:
        _close(tree, out, closure, selected, own, unjudged)
    out["tests"], out["markers"], out["commands"] = sorted(selected), markers, commands
    out["files_selected"] = len(out["tests"])
    if reasons:
        return _whole(out)
    if owed and not (selected or pool or markers or commands):
        # R26: a gate that ran nothing is not evidence, and the planner found no test file to run for what it cannot
        # judge. The gate command is what is left.
        return _unbounded(out, f"no test file is found for what the plan cannot judge ({owed[0]})")
    out["tier"] = TIER_SCOPED
    if out["tests"] or pool:
        # R56 (SEL-174R, Amendment 51.5): what the budget leaves out is named in the plan and runs in main's whole run.
        costs = GB.costs_of(set(out["tests"]) | pool, table, events, primary or tree, gcfg["file_cost_s"])
        block = GB.apply(out, table, events, gcfg["budget"], now=now, pool=pool, costs=costs)
        if block["always_left_out"]:
            owed.append(f"budget: {len(block['always_left_out'])} file(s) with a claim to run did not fit "
                        f"{block['seconds']:g} test-seconds")
    if owed:
        out["reason"] = f"bounded: {owed[0]}"
    else:
        by = (sorted(out["slices"]) + ([GR.KIND] if out.get("reach", {}).get("paths") else [])
              + ([DELETED_TESTS] if out["always"].get(DELETED_TESTS) else []))
        if out["tests"] or out["markers"] or out["commands"]:
            out["reason"] = "scoped: " + ", ".join(by) if by else "scoped: changed tests"
        elif out.get("reach", {}).get("paths"):
            out["reason"] = ("reach_none: no test file executed or read what changed, by the table "
                             f"{out['reach']['table']} ({str(out['reach']['table_commit'])[:10]})")
        else:
            out["reason"] = "declared_none: every changed path matched a slice declared `tests: none`"
    return out


def _suite(gcfg: dict, test_files: list) -> list:
    """The test files the whole suite is taken to hold: those under `test_root`, or all of them when none is there."""
    root = posixpath.normpath(gcfg["test_root"])
    under = [f for f in test_files if root == "." or f.startswith(root + "/")]
    return under or list(test_files)


def _why_unbounded(gcfg: dict | None) -> str:
    return (gcfg or {}).get(UNBOUNDED) or "the gate is not planned"


def _unbounded(out: dict, why: str) -> dict:
    """AD-034-R37 as amended: the gate command run as it is, because there is nothing to choose from. The record's
    `unbounded` says why, so that such gates are counted."""
    out.update({UNBOUNDED: why, "tier": TIER_FULL, "reason": f"{UNBOUNDED}: {why}",
                "files_selected": out["files_total"], "owed": []})
    out["reasons"].append(out["reason"])
    return out


def unplanned(tree: Path, base: str, why: str, branch: str | None = None, *, gcfg: dict | None = None,
              events: list = (), now: datetime | None = None, primary: Path | None = None, full: bool = False,
              task_text: str | None = None, closure: dict | None = None) -> dict:
    """The plan for a tree the planner could not read (no merge base, git refused). SEL-293 (AD-034-R32 as amended): it
    is a cause like the others, `plan_failed` in `owed`, and the plan is bounded over the whole suite by the record
    alone. The gate command runs (`unbounded`) only where the gate is not planned or no test file is found.

    SEL-303 (AD-034 ADDENDUM 55): `full`, `task_text` and `closure` are `plan`'s, read by the same code. They need no
    changed path, so a plan that could not be made drops neither a request for the whole suite nor main's red files."""
    tree, events = Path(tree), list(events)
    tree_hash = WT.git(tree, "rev-parse", "HEAD^{tree}").stdout.strip() or None
    cause = f"plan_failed: {why}"
    out = {"base": base, "fork": None, "commit": WT.rev(tree, "HEAD"), "tree": tree_hash, "dirty": True,
           "changed": [], "change_set": _change_set(branch, []), "slices": {}, "unmatched": [], "tests": [],
           "markers": [], "commands": [], "always": {"changed_tests": [], "last_failed": []}, "files_total": 0,
           "files_selected": 0, "reasons": [], "owed": [cause]}
    if not declared(gcfg):
        return _unbounded(out, (gcfg or {}).get(UNBOUNDED) or cause)
    try:
        test_files = [f for f in _files(tree) if _any(f, gcfg["test_globs"])]
    except GateConfigError as exc:
        return _unbounded(out, f"{cause}; {exc}")
    suite = _suite(gcfg, test_files)
    out["files_total"] = len(test_files)
    if not suite:
        return _unbounded(out, f"no test file is found for what the plan cannot judge ({cause})")
    out["reasons"] += _requests(full, task_text)
    if out["reasons"]:
        return _whole(out)
    selected: set = set()
    _add_earlier_reds(tree, out, selected, events, branch, primary or tree)
    if closure is not None:
        _close(tree, out, closure, selected, True, out["owed"].append)
    out["tests"] = sorted(selected)
    GB.apply(out, None, events, gcfg["budget"], now=now, pool=suite,
             costs=GB.costs_of(selected | set(suite), None, events, primary or tree, gcfg["file_cost_s"]))
    out.update({"tier": TIER_SCOPED, "reason": f"bounded: {cause}"})
    return out


# ================================================================================================ the runner

def _steps(p: dict, gcfg: dict, gate_command: str | None) -> list:
    """The shell commands a plan runs, in order: `[(kind, command)]`."""
    if p["tier"] == TIER_FULL:
        if not gate_command:
            raise GateConfigError("the plan is full and the project declares no dispatch.gate_command to run")
        return [("full", gate_command)]
    steps = []
    tc = gcfg["test_command"]
    if p["tests"]:
        steps.append(("tests", tc.replace("{tests}", " ".join(shlex.quote(t) for t in p["tests"]))))
    if p["markers"]:
        expr = " or ".join(f"({m})" for m in p["markers"])
        steps.append(("markers", tc.replace("{tests}", f"{shlex.quote(gcfg['test_root'])} -m {shlex.quote(expr)}")))
    steps += [("command", c) for c in p["commands"]]
    return steps


def under_interpreter(command: str, interpreter: str | None) -> str:
    """A step's shell command under the project's declared interpreter (AD-037-R15, SEL-324): the first word as
    `stations.check_argv` gives it, the rest as written, since a step is a shell line (`$NAME`, `&&`) and not an argv.
    A first word that rule does not name (an assignment, a launcher, a path) is the shell's to resolve, on the PATH
    `stations.interpreter_env` leads with the interpreter's `bin`. Undeclared, the command unchanged."""
    from seldon.core import stations as Q
    m = re.match(r"\s*(\S+)", command)
    if not interpreter or m is None or m[1] not in (*Q.MODULE_COMMANDS, *Q.PYTHON_COMMANDS):
        return command
    return shlex.join(Q.check_argv(m[1], interpreter)) + command[m.end():]


def _read_from(path: Path, offset: int) -> str:
    with path.open("rb") as fh:
        fh.seek(offset)
        return fh.read().decode("utf-8", "replace")


def parse_output(text: str) -> dict:
    """The test files pytest named as failed or errored (`FAILED`/`ERROR` lines of its short summary, on by default
    since pytest 6), and the tests run, summed over the summary lines (`N passed, M failed ... in S s`)."""
    failed = sorted(set(_FAILED_RE.findall(text)))
    ran = 0
    for line in _SUMMARY_RE.findall(text):
        ran += sum(int(n) for n, _ in _COUNT_RE.findall(line))
    return {"failed_files": failed, "tests_run": ran if _SUMMARY_RE.search(text) else None}


#: SEL-094: the module name the recorder is copied under, alone in a scratch directory that the
#: runner puts first on the gate's `PYTHONPATH`, so nothing else of seldon becomes importable by a top-level name.
RECORDER_MODULE = "seldon_gate_recorder"
#: The recorder's source. Read as a file, never imported here: it imports pytest, which the dispatcher's own interpreter
#: need not have. Its environment names are repeated below and pinned equal by a test (`test_sel094_gate_records`).
RECORDER_SOURCE = Path(__file__).with_name("gate_recorder_plugin.py")
REC_PREFIX_ENV = "SELDON_GATE_RECORD_PREFIX"
REC_SEED_ENV = "SELDON_GATE_SEED"
REC_ORIG_ADDOPTS_ENV = "SELDON_GATE_ORIG_PYTEST_ADDOPTS"
REC_ORIG_PYTHONPATH_ENV = "SELDON_GATE_ORIG_PYTHONPATH"
REC_UNSET = "<seldon:unset>"
#: The second header line of each run in a gate log: the run's boundary (Part A step 3), which `gate_run` names.
RUN_LINE = "gate run"
PER_TEST_RECORDED, PER_TEST_PARTIAL, PER_TEST_UNAVAILABLE = "recorded", "partial", "unavailable"


def new_run_id(stamp: str) -> str:
    """A gate run's id: its start, to the second, and 8 random hex digits. Sorts by time; unique per run."""
    return f"{stamp[:19].replace('-', '').replace(':', '')}Z-{uuid.uuid4().hex[:8]}"


def record_prefix(log_path: Path, run_id: str) -> Path:
    """Where a run's per-test files go: beside its log, `<log name without .log>.<run id>`. A gate log lives in the
    project's `dispatch.log_dir`, which is ignored runtime state, so the files are never committed."""
    log_path = Path(log_path)
    stem = log_path.name[:-4] if log_path.name.endswith(".log") else log_path.name
    return log_path.parent / f"{stem}.{run_id}"


def _recorder_env(env: dict, plugdir: Path, prefix: Path, seed: int) -> dict:
    """The gate's environment with the recorder loaded into every pytest it starts (`PYTEST_ADDOPTS`, `PYTHONPATH`),
    and what both held before, which the recorder restores in its controller (`gate_recorder_plugin`)."""
    out = dict(env)
    addopts, pypath = env.get("PYTEST_ADDOPTS"), env.get("PYTHONPATH")
    out[REC_ORIG_ADDOPTS_ENV] = REC_UNSET if addopts is None else addopts
    out[REC_ORIG_PYTHONPATH_ENV] = REC_UNSET if pypath is None else pypath
    out["PYTEST_ADDOPTS"] = " ".join(x for x in (addopts, f"-p {RECORDER_MODULE}") if x)
    out["PYTHONPATH"] = os.pathsep.join(x for x in (str(plugdir), pypath) if x)
    out[REC_PREFIX_ENV] = str(prefix)
    out[REC_SEED_ENV] = str(seed)
    return out


def _sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_per_test(prefix: Path, steps_run: int) -> dict:
    """What the recorder left for one run: `{status, reason, processes}`, one process per pytest the gate started.

    `unavailable` (with the reason) when no step ran or no pytest loaded the recorder, never a silent absence (Part A
    step 1). `partial` when a process's JUnit XML is missing (a gate killed at its deadline: pytest writes the XML at
    its end, while the order file is written test by test and survives) or its meta file does not read."""
    if not steps_run:
        return {"status": PER_TEST_UNAVAILABLE, "reason": "no step ran: the plan selected nothing to run",
                "processes": []}
    prefix = Path(prefix)
    metas = sorted(prefix.parent.glob(f"{prefix.name}.p*.meta.json"))
    if not metas:
        return {"status": PER_TEST_UNAVAILABLE,
                "reason": "no pytest process loaded the gate's recorder: the gate command ran no pytest, or started "
                          "it in an environment without the runner's PYTEST_ADDOPTS or PYTHONPATH",
                "processes": []}
    procs, partial = [], False
    for meta_path in metas:
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            procs.append({"meta": str(meta_path), "error": f"meta unreadable: {exc}"})
            partial = True
            continue
        base = str(meta_path)[:-len(".meta.json")]
        junit = Path((meta.get("junit") or {}).get("path") or f"{base}.junit.xml")
        order = Path(f"{base}.order.jsonl")
        junit_sha = _sha256(junit)
        rows = sum(1 for ln in order.read_text(encoding="utf-8").splitlines() if ln.strip()) \
            if order.is_file() else 0
        partial = partial or junit_sha is None
        procs.append({"pid": meta.get("pid"), "args": meta.get("args"), "exitstatus": meta.get("exitstatus"),
                      "junit": {"path": str(junit), "sha256": junit_sha,
                                "set_by": (meta.get("junit") or {}).get("set_by")},
                      "order": {"path": str(order), "sha256": _sha256(order), "rows": rows},
                      "seed": meta.get("seed"), "seed_source": meta.get("seed_source"),
                      "workers": meta.get("workers"), "worker_ids": meta.get("worker_ids") or [],
                      "meta": str(meta_path)})
    out = {"status": PER_TEST_PARTIAL if partial else PER_TEST_RECORDED, "processes": procs}
    if partial:
        out["reason"] = "a pytest process left no JUnit XML (killed before its end) or an unreadable meta file"
    return out


def seed_record(per_test: dict, chosen: int) -> dict:
    """ADDENDUM 01 step 1a: the seed the run's pytest used and who chose it, read from what the recorder saw, never
    the runner's choice assumed. `{seed, source}`: `runner`, `gate_command` (the command set one, or `last`),
    `randomly_not_loaded` (`-p no:randomly`, or no randomly installed: no seed), `no_pytest`. Several pytest processes
    that agree read as one; several that disagree are `mixed`, each process's own in `per_test.processes`."""
    seen = {(q.get("seed"), q.get("seed_source")) for q in per_test.get("processes") or [] if "seed_source" in q}
    if not seen:
        return {"seed": None, "source": "no_pytest"}
    if len(seen) == 1:
        seed, source = next(iter(seen))
        return {"seed": seed, "source": source}
    return {"seed": None, "source": "mixed", "runner_seed": chosen}


def run(tree: Path, p: dict, gcfg: dict, *, gate_command: str | None, timeout_s: float, log_path: Path,
        primary: Path, env: dict | None = None, interpreter: str | None = None) -> dict:
    """Run a plan's steps in `tree`, appending their output to `log_path`. Every step runs, in order, until one fails
    or the shared deadline passes: `{ok, outcome, exit_code, timed_out, seconds, steps, tests_run, failed_files,
    tail, log_path}`. A scoped plan with nothing to run passes at once (R34's `declared_none`). pytest's exit 5 (no
    test collected) passes a marker step: the marker selected nothing, which is what the slice said. It passes the chosen
    files' step too where `_none_collected_passes` says so (SEL-318) and every chosen file had a test deselected
    (SEL-326); that step then says `none_collected`, and one that stays red for it names the files in `without_tests`.

    SEL-094: each run has a run id, written as its second header line (`=== <time> | gate run |
    <id>`); `log_offset` is where the run's first header starts, its boundary in a log several runs share. Every pytest
    the steps start loads the recorder (`gate_recorder_plugin`), which writes the JUnit XML, each worker's order and
    the pytest-randomly seed (chosen here) beside the log: `per_test` and `randomly_seed`. `load1_start`, `load1_end`
    and `cpu_count` are the machine's load around the run.

    SEL-161 (AD-037-R34): `env` replaces this process's environment as the steps' base (a release trial gives the
    candidate's); None, every other caller, is this process's, as before.

    SEL-324 (AD-037-R15): `interpreter` is the project's declared python (`stations.interpreter_kw`), which every caller
    passes: the steps run under it as a check does (`under_interpreter`, `stations.interpreter_env`), whatever PATH
    the caller has, and the result names it. None is a project that declares none: the caller's PATH, as before."""
    from seldon.core import stations as Q
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    env = {**(os.environ if env is None else env), WT.PRIMARY_CHECKOUT_ENV: str(primary)}
    if interpreter:
        env.update(Q.interpreter_env(interpreter, env))
    steps = [(kind, under_interpreter(cmd, interpreter)) for kind, cmd in _steps(p, gcfg, gate_command)]
    load = host_load.start()
    start = time.monotonic()
    deadline = start + timeout_s
    offset = log_path.stat().st_size if log_path.is_file() else 0
    done = []
    stamp = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    run_id = new_run_id(stamp)
    prefix = record_prefix(log_path, run_id)
    seed = secrets.randbits(32)
    plugdir = Path(tempfile.mkdtemp(prefix="seldon-gate-recorder-"))
    try:
        shutil.copyfile(RECORDER_SOURCE, plugdir / f"{RECORDER_MODULE}.py")
        env = _recorder_env(env, plugdir, prefix, seed)
        code, timed_out = _run_steps(tree, p, steps, env, deadline, log_path, stamp, run_id, gate_command, done,
                                     none_collected_passes=_none_collected_passes(gcfg, gate_command), scratch=plugdir)
    finally:
        try:
            shutil.rmtree(plugdir)
        except OSError as exc:
            # Said, not swallowed: a scratch copy left in the temp directory costs nothing the gate's verdict needs.
            print(f"gate: the recorder's scratch directory {plugdir} was not removed ({exc})", file=sys.stderr)
    seconds = round(time.monotonic() - start, 3)
    load = host_load.end(load)
    text = _read_from(log_path, offset)
    parsed = parse_output(text)
    ok = code == 0 and not timed_out
    per_test = collect_per_test(prefix, len(done))
    # SEL-043 (AD-037-R21): `seconds` is monotonic and leaves out sleep; the wall clock and the power log's sleep are
    # recorded beside it, and wall time is what a person is shown.
    wall = Q.wall_fields(stamp, Q._iso_now(), seconds)
    return {"ok": ok, "outcome": OUTCOME_PASS if ok else (OUTCOME_TIMEOUT if timed_out else OUTCOME_FAIL),
            "exit_code": code, "timed_out": timed_out, "seconds": seconds, **wall, "steps": done,
            "tests_run": parsed["tests_run"], "failed_files": parsed["failed_files"],
            "tail": "" if ok else text[-TAIL_BYTES:], "log_path": str(log_path), "run_id": run_id,
            "log_offset": offset, "per_test": per_test, "randomly_seed": seed_record(per_test, seed), **load,
            **({"interpreter": interpreter} if interpreter else {})}


def _without_tests(tree: Path, cmd: str, chosen: list, env: dict, scratch: Path, deadline: float, fh) -> list:
    """SEL-326 (REVIEW-022 F-01): of the `chosen` test files of a step that ended with pytest's exit 5, those of which no
    test was deselected. pytest's exit 5 is "no tests collected" for both: a file whose every test `-m` left out, and a
    file that holds none.

    The step's command `cmd` is asked again with `--collect-only`, which runs no test, and the recorder's meta (in
    `scratch`, not among the run's own records) says what was deselected. A second process because xdist's workers
    collect without the recorder, and `--collect-only` is never distributed; `cmd` is one pytest call with nothing after
    its options (`derive_test_command`), so the option can be added. An answer that does not come, in the gate's own
    time, names no deselected file, and the step stays red."""
    prefix = Path(scratch) / "collect"
    fh.write("--- none collected: which files had a test deselected\n")
    fh.flush()
    proc = subprocess.Popen(["/bin/sh", "-c", f"{cmd} --collect-only"], cwd=tree,
                            env={**env, REC_PREFIX_ENV: str(prefix)}, stdin=subprocess.DEVNULL, stdout=fh,
                            stderr=subprocess.STDOUT, start_new_session=True)
    try:
        proc.wait(timeout=max(1.0, deadline - time.monotonic()))
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.wait()
    deselected = set()
    for path in prefix.parent.glob(f"{prefix.name}.p*.meta.json"):
        try:
            deselected.update(json.loads(path.read_text(encoding="utf-8")).get("deselected_files") or [])
        except (OSError, json.JSONDecodeError) as exc:
            fh.write(f"--- {path.name} does not read ({exc}); what was deselected is unknown\n")
    deselected = {str(Path(f).resolve()) for f in deselected}
    empty = [f for f in chosen if str((Path(tree) / f).resolve()) not in deselected]
    if empty:
        fh.write(f"--- red: no test was deselected in {', '.join(empty)}, so nothing explains that none was collected "
                 f"there\n")
    return empty


def _run_steps(tree, p, steps, env, deadline, log_path, stamp, run_id, gate_command, done, *, scratch: Path,
               none_collected_passes: bool = False) -> tuple:
    """The steps, in order, until one fails or the deadline passes, appended to the log: `(exit code, timed_out)`.
    Each finished step is appended to `done`."""
    code, timed_out = 0, False
    with log_path.open("a", encoding="utf-8") as fh:
        if p["tier"] == TIER_FULL:
            # The full tier's log is the gate log as it was before the addendum: one header line naming the command.
            fh.write(f"=== {stamp} | gate | {gate_command}\n")
        else:
            fh.write(f"=== {stamp} | gate scoped | {p['reason']}\n")
        # SEL-094 Part A step 3: the run's boundary, a header line (`=== `) so the log's readers skip it as one.
        fh.write(f"=== {stamp} | {RUN_LINE} | {run_id}\n")
        for kind, cmd in steps:
            if kind != "full":
                fh.write(f"--- {kind}: {cmd}\n")
            fh.flush()
            t0 = time.monotonic()
            proc = subprocess.Popen(["/bin/sh", "-c", cmd], cwd=tree, env=env, stdin=subprocess.DEVNULL, stdout=fh,
                                    stderr=subprocess.STDOUT, start_new_session=True)
            try:
                code = proc.wait(timeout=max(1.0, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                code, timed_out = proc.wait(), True
            seconds = round(time.monotonic() - t0, 3)
            can_be_nothing = kind == "tests" and code == 5 and none_collected_passes and not timed_out
            empty = (_without_tests(tree, cmd, p["tests"], env, scratch, deadline, fh) if can_be_nothing else [])
            nothing = can_be_nothing and not empty
            if nothing or (kind == "markers" and code == 5):
                code = 0
            done.append({"kind": kind, "command": cmd, "exit": code, "seconds": seconds,
                         **({"none_collected": True} if nothing else {}),
                         **({"without_tests": empty} if empty else {})})
            if code != 0 or timed_out:
                break
        fh.write(f"\nEXIT={code}\n")
    return code, timed_out


# ================================================================================================ the record

def escapes(events: list, p: dict, result: dict) -> list:
    """R33: of the files a full gate failed, those the last scoped gate on the same change set did not select."""
    if p["tier"] != TIER_FULL or not result.get("failed_files"):
        return []
    for e in reversed(runs(events)):
        q = e.get("payload") or {}
        if q.get("tier") == TIER_SCOPED and q.get("change_set") == p["change_set"]:
            chosen = set(q.get("tests") or [])
            return [f for f in result["failed_files"] if f not in chosen]
    return []


def record_payload(p: dict, result: dict, *, call_site: str, events: list, task_id: str | None = None,
                   branch: str | None = None, log_rel: str | None = None, lane: bool = False,
                   settings: dict | None = None) -> dict:
    """The `gate_run` payload (R33). SEL-055: `main_red` (R39, the closure the plan applied) and `lane` (R40) are
    written only when they hold, so a record of a project that uses neither is unchanged. SEL-352: so is `settings`,
    how the gate's settings differ from those the session started with (`SETTINGS_KEY`)."""
    if call_site not in CALL_SITES:
        raise ValueError(f"call_site must be one of {CALL_SITES}, got {call_site!r}")
    extra = {}
    if p.get("main_red"):
        extra["main_red"] = p["main_red"]
    if lane:
        extra["lane"] = True
    if settings:
        extra[SETTINGS_KEY] = settings
    if result.get("interpreter"):
        # SEL-324 (AD-037-R15): the declared interpreter the steps ran under, as a check's row names its own.
        extra["interpreter"] = result["interpreter"]
    if result.get("failed_reading"):
        # SEL-325: a red run whose full tier is a declared record: what its ledger line named beside `failed_files`.
        extra["failed_reading"] = result["failed_reading"]
    if p.get("selection"):
        # SEL-171: the selection kind and the table it read, with what each path selected (capped like the lists).
        r = p.get("reach") or {}
        paths = r.get("paths") or {}
        extra["selection"] = p["selection"]
        extra["reach"] = {"table": r.get("table"), "table_commit": r.get("table_commit"),
                          "widened": (r.get("widened") or [])[:RECORD_LIST_CAP],
                          "paths": dict(list(paths.items())[:RECORD_LIST_CAP]), "paths_count": len(paths)}
        if r.get("untrusted"):
            # SEL-209R2 (Amendment 37.1 of R32): why the table was not trusted, whether or not it made the plan full.
            extra["reach"]["untrusted"] = r["untrusted"]
    if p.get("owed"):
        # SEL-293 (Amendment 51.1): what the plan could not judge. Main's whole run is owed for it (`owed_landings`).
        extra["owed"] = p["owed"][:RECORD_LIST_CAP]
    if p.get(UNBOUNDED):
        extra[UNBOUNDED] = p[UNBOUNDED]
    if p.get("budget"):
        # SEL-174R (AD-034-R56, R58): the budget and every file it left out, by name (not capped: the escape sensor
        # reads the whole list, and it is bounded by the suite's test files).
        extra["budget"] = p["budget"]
    # SEL-368: the plan holds paths as git gave them, bytes and all; the record is strict UTF-8.
    return WT.spelled({**extra, "task_id": task_id, "branch": branch, "call_site": call_site, "tier": p["tier"], "reason": p["reason"],
            "reasons": p["reasons"][:RECORD_LIST_CAP], "commit": p["commit"], "tree": p["tree"], "dirty": p["dirty"],
            "base": p["base"], "fork": p["fork"], "change_set": p["change_set"], "changed": len(p["changed"]),
            "slices": sorted(p["slices"]), "unmatched": p["unmatched"][:RECORD_LIST_CAP],
            "unmatched_count": len(p["unmatched"]),
            "tests": p["tests"] if p["tier"] == TIER_SCOPED else [], "markers": p["markers"],
            "commands": p["commands"], "always": p["always"], "files_selected": p["files_selected"],
            "files_total": p["files_total"], "tests_run": result.get("tests_run"), "seconds": result["seconds"],
            "started_at": result.get("started_at"), "ended_at": result.get("ended_at"),
            "wall_seconds": result.get("wall_seconds"), "asleep_s": result.get("asleep_s"),
            "steps": result.get("steps") or [], "outcome": result["outcome"], "exit_code": result["exit_code"],
            "failed_files": result.get("failed_files") or [], "log_path": log_rel or result.get("log_path"),
            "escapes": escapes(events, p, result),
            # SEL-094: the run's boundary in its log, its per-test record, its seed and the load.
            "run_id": result.get("run_id"), "log_offset": result.get("log_offset"),
            "per_test": _per_test_rel(result.get("per_test"), result.get("log_path"), log_rel),
            "randomly_seed": result.get("randomly_seed"),
            "load1_start": result.get("load1_start"), "load1_end": result.get("load1_end"),
            "cpu_count": result.get("cpu_count")})


def _per_test_rel(per_test: dict | None, log_path: str | None, log_rel: str | None) -> dict:
    """`per_test` with each file named as the record names its log: beside `log_rel` when one is given (the files
    are written beside the log), else as written. A file a gate command put elsewhere keeps its own path."""
    if per_test is None:
        return {"status": PER_TEST_UNAVAILABLE, "reason": "the runner returned no per-test record", "processes": []}
    if not (log_rel and log_path):
        return per_test
    here, there = Path(log_path).parent, Path(log_rel).parent

    def rel(path: str | None) -> str | None:
        if not path or Path(path).parent != here:
            return path
        return str(there / Path(path).name)
    procs = []
    for q in per_test.get("processes") or []:
        q = dict(q)
        for k in ("junit", "order"):
            if isinstance(q.get(k), dict):
                q[k] = {**q[k], "path": rel(q[k].get("path"))}
        if "meta" in q:
            q["meta"] = rel(q["meta"])
        procs.append(q)
    return {**per_test, "processes": procs}


def emit(primary: Path, payload: dict, actor: str, session_id: str | None = None) -> dict:
    """Append the `gate_run` record to the primary checkout's store (AD-038-R4: a worktree's records go where the
    dispatcher reads them)."""
    from seldon.core.events import append_event, make_event
    ev = make_event(event_type=EVENT_GATE_RUN, actor=actor, authority="accepted", payload=payload,
                    session_id=session_id)
    append_event(Path(primary), ev)
    return ev


def passing_record(events: list, tree_hash: str) -> dict | None:
    """R34: the newest passing `gate_run` event for `tree_hash`, run on a clean tree, or None."""
    for e in reversed(runs(events)):
        q = e.get("payload") or {}
        if q.get("tree") == tree_hash and clean_pass(q):
            return e
    return None


def completion_evidence(primary: Path, branch: str, events: list) -> dict | None:
    """SEL-058 (AD-034-R41): the passing, clean `gate_run` of `branch`'s tip tree in `primary`, or None.

    What `seldon cc complete` needs before it completes a task the dispatcher blocked: whatever reached main by hand,
    the tree main holds now has passed a gate (a scheduled run, `seldon gate main`, or a full `seldon gate run`).
    None when the branch cannot be read: no evidence is not evidence.

    REVIEW-001 F-03: only a FULL gate counts, as R41 names (the scheduled run is full). A scoped `seldon gate run` of
    main's clean tree selects nothing (its change set is empty, `declared_none`) and passes at once, and R26 says a gate
    that ran nothing is not evidence."""
    out = subprocess.run(["git", "-C", str(primary), "rev-parse", f"{branch}^{{tree}}"], capture_output=True,
                         text=True)
    if out.returncode != 0:
        return None
    full = [e for e in events if (e.get("payload") or {}).get("tier") == TIER_FULL]
    return passing_record(full, out.stdout.strip())


def evidence(e: dict) -> dict:
    """What a merge record's `gate_evidence` says of the `gate_run` it merged on."""
    q = e.get("payload") or {}
    out = {"source": "gate_run", "event_id": e.get("event_id"), "tier": q.get("tier"), "reason": q.get("reason"),
           "call_site": q.get("call_site"), "seconds": q.get("seconds")}
    if (q.get("main_red") or {}).get("event_id"):
        # SEL-055 (R39): the closure the record was planned under, which `closure_admits` compares.
        out["main_red"] = q["main_red"]["event_id"]
    return out


# ================================================================================================ R36: telling

def scoped_seconds(events: list, n: int = WARN_WINDOW) -> list:
    """Monotonic seconds of the last `n` scoped gates. Deliberately not wall time (SEL-043): the warning is about how
    much the slices select, and a host that slept through a gate did not make the gate slow."""
    return [float((e.get("payload") or {}).get("seconds") or 0) for e in runs(events)
            if (e.get("payload") or {}).get("tier") == TIER_SCOPED][-n:]


def _sample_path(glob: str) -> str:
    """A path a glob matches, to ask whether another set of globs covers it (R40's warning): `**` as one directory,
    `*` and `?` as one letter, a trailing `/` as a file in the directory."""
    if glob.endswith("/"):
        glob += "x"
    return re.sub(r"\*\*/?", "x/", glob).replace("*", "x").replace("?", "x").rstrip("/") or "x"


def lane_uncovered(gcfg: dict | None, lane: dict | None) -> list:
    """R40: the lane's `writes` globs no declared slice covers (what a lane branch writes there is a cause in `owed`)."""
    if not lane:
        return []
    slices = (gcfg or {}).get("slices") or []
    return [w for w in lane.get("writes") or []
            if not any(_any(_sample_path(w), s["paths"]) for s in slices)]


def warnings(gcfg: dict | None, gate_command: str | None, events: list, lane: dict | None = None) -> list:
    """R36's warnings, never failures: a gate command with no slices, and a median scoped gate over the threshold.
    SEL-055 (R40): a coordination lane whose `writes` no slice covers, where the project has a gate command."""
    out = []
    gcfg = gcfg or DEFAULTS
    uncovered = lane_uncovered(gcfg, lane) if gate_command else []
    if uncovered:
        out.append(f"dispatch.coordination_lane.writes {uncovered} match no dispatch.gate.slices entry: a lane branch "
                   f"that writes there is gated on tests chosen from the whole suite, inside the budget. Declare a slice for them (`tests: none`, or the "
                   f"tests that read them) (AD-034-R40).")
    if gate_command and not declared(gcfg):
        out.append(f"every merge gate runs the whole of dispatch.gate_command: {gcfg.get(UNBOUNDED) or 'not planned'}. "
                   f"Declare `dispatch.gate.test_command` with `{{tests}}` (AD-034-R37 as amended by ADDENDUM 51; "
                   f"`seldon gate plan` shows what a branch would run).")
    w = gcfg.get("warn_seconds")
    secs = scoped_seconds(events)
    if w and secs:
        med = statistics.median(secs)
        if med > w:
            out.append(f"the median of the last {len(secs)} scoped gate(s) is {med:.0f} s, over "
                       f"dispatch.gate.warn_seconds ({w:g} s): the slices select too much, or the suite's selected "
                       f"tests are slow (AD-034-R36)")
    return out


def by_week(events: list) -> list:
    """`seldon qc chart`'s gate line (R36): per ISO week, runs, median and total seconds per tier, and escapes."""
    weeks: dict = {}
    for e in runs(events):
        at = _ts(e)
        if at is None:
            continue
        y, w, _ = at.isocalendar()
        key = f"{y}-W{w:02d}"
        q = e.get("payload") or {}
        row = weeks.setdefault(key, {"week": key, TIER_SCOPED: [], TIER_FULL: [], "escapes": 0, "failed": 0})
        # SEL-043 (AD-037-R21): a person is shown wall time; a record from before R21 has only monotonic seconds.
        row.setdefault(q.get("tier") or TIER_FULL, []).append(float(q.get("wall_seconds") or q.get("seconds") or 0))
        row["escapes"] += len(q.get("escapes") or [])
        row["failed"] += q.get("outcome") != OUTCOME_PASS
    out = []
    for key in sorted(weeks):
        row = weeks[key]
        item = {"week": key, "escapes": row["escapes"], "failed": row["failed"]}
        for tier in (TIER_SCOPED, TIER_FULL):
            xs = row[tier]
            item[tier] = {"n": len(xs), "median_s": round(statistics.median(xs), 1) if xs else None,
                          "total_s": round(sum(xs), 1)}
        out.append(item)
    return out


def summary(p: dict) -> str:
    """One line for a plan: what `seldon gate plan` prints first and a refusal names."""
    if p["tier"] == TIER_FULL:
        more = f" (+{len(p['reasons']) - 1} more)" if len(p["reasons"]) > 1 else ""
        return f"full: {p['reason']}{more}"
    return (f"scoped: {p['files_selected']} of {p['files_total']} test files"
            + (f", markers {p['markers']}" if p["markers"] else "")
            + (f", {len(p['commands'])} command(s)" if p["commands"] else "")
            + f"; {p['reason']}")


def as_json(p: dict) -> str:
    return json.dumps(p, indent=1, sort_keys=True)
