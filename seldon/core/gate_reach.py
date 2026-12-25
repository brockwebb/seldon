"""SEL-171 (AD-034 ADDENDUM 32, amending AD-034-R30 to R32): the reach table, and the tests a code change reaches.

The table is a record of what each test file executed and read, built by running the tests: one pytest process per
test file, coverage.py measuring that process and every Python descendant, each executed line mapped to the innermost
function whose body holds it (`<module>` for a line outside every function body). It is SEL-169's recorder
(`docs/evidence/sel163/tools/reach_run.py`, moved into this module's last section by SEL-175, AD-034 ADDENDUM 33),
and its method is Ekstazi's (Gligoric 2015) at NameRTS's grain (Wang, Pradel and Liu 2026), as
`docs/design/2026-12-06_SEL-169_how_the_field_selects_tests_for_a_code_change_and_what_seldons_suite_measured.md`
sections 5 and 7 set out. This module reads the table and answers, for one change, which test files it reaches.
`seldon.core.gate_plan.plan` calls it when a project names a table in `dispatch.gate.coverage_map`; with `none` (the
default) nothing here runs. R38's scheduled run calls `record` and `table_from_checkpoint` when the map declares
`record` (`seldon.commands.dispatch_gate.record_reach`).

Selection (note section 7 (a); the addendum's R30 as amended):

- a changed line inside a function selects the test files that executed that function. A function the file did not
  define when the table was recorded has no row yet: it selects every test file that ran the module's import-time
  block (the table cannot describe code it never saw);
- a changed line outside every function selects by the names its statement binds: the test files that executed a
  function loading one of them, in the same file or a file importing it, and the importers of a file whose
  module-level code loads one (NameRTS's global nodes). A statement with an import-time side effect (a bare call, a
  `__future__` import) selects every test file that ran the module's import-time block. Any module-level change also
  runs the cheapest test file that ran that block, so a broken import is seen;
- blank and comment lines select nothing (a line inside a string is code, SEL-274);
- a test file that read the changed file's source itself, or listed the directory a file was added to or deleted
  from, is selected (SEL-274; row format 3);
- a declared `source_readers` test file is selected when a module it reads as text changes (note section 7 (d));
- a non-code path no slice names selects the test files whose process trees read it, or listed a directory above it.

What makes a plan full instead (`forced`, `stale`) and what the planner still adds (R31) are `gate_plan`'s.
This module imports no dispatcher module.
"""
from __future__ import annotations

import ast
import gzip
import io
import json
import re
import tokenize
from pathlib import Path

from seldon.core import worktree as WT

#: The table file's format word. A table of another format is stale (the planner cannot read what it records).
TABLE_FORMAT = "seldon-reach-table/1"
#: The keys of `dispatch.gate.coverage_map` when it names a table. Every one is required: each is a statement the
#: project makes on the record (R30), and an absent one would be a silent default.
MAP_KEYS = ("table", "copies", "forced", "source_readers")
#: SEL-175 (AD-034 ADDENDUM 33): `record` says how R38's scheduled run re-records the table; a map without it is never
#: re-recorded by the machine. SEL-297 (AD-034 ADDENDUM 54): nothing reads `max_age_s` any more. It is still accepted,
#: and checked, because a release before that one refuses a map without it.
MAP_OPTIONAL_KEYS = ("record", "max_age_s")
#: The keys of `coverage_map.record`. Every one is required when the block is present, for MAP_KEYS' reason.
#: - `code_roots`: top directories under the tree whose Python files coverage measures (SEL-169's `CODE_DIRS`);
#: - `copy_roots`: package directories whose COPIES elsewhere (a test's tmp_path) are measured and mapped back by their
#:   tail from that directory (row format 2);
#: - `test_roots`, `unit_glob`: the units, `<test root>/<unit_glob>`, non-recursive (SEL-169's `tests/test_*.py`);
#: - `unit_command`: the shell command one unit runs, with `{python}`, `{unit}` and `{junit}`. `{python}` is the
#:   project's declared `dispatch.stations.interpreter` when it declares one (SEL-267, as SEL-266 runs the gate and the
#:   record command), and the interpreter running seldon when it declares none;
#: - `workers`, `pilot`, `progress_s`, `unit_timeout_s`, `wall_ceiling_s`, `retries`: CLAUDE.md section 15's settings;
#: - `exclude`: first path segments whose reads are not recorded;
#: - `scratch`: repository-relative directory (ignored) for the checkpoint, the unit logs and the progress log.
RECORD_KEYS = ("code_roots", "copy_roots", "test_roots", "unit_glob", "unit_command", "workers", "pilot", "progress_s",
               "unit_timeout_s", "wall_ceiling_s", "retries", "exclude", "scratch")
#: The planner's name for this selection kind on a plan and its record.
KIND = "reach"

_HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


class ReachConfigError(ValueError):
    """`dispatch.gate.coverage_map` does not load: the message names the key and what it holds."""


class ReachTableError(ValueError):
    """The table file cannot be read as a reach table."""


# ================================================================================================ configuration

def _rel(value, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ReachConfigError(f"{where} must be a non-empty repository-relative path, got {value!r}")
    if value.startswith("/") or ".." in value.split("/"):
        raise ReachConfigError(f"{where} {value!r} is not repository-relative")
    return value


def load_map_config(value) -> dict | None:
    """`dispatch.gate.coverage_map`, validated: None for `none`, else the mapping with every key checked.

    - `table`: the reach table, a tracked repository-relative file (gzip JSON of `TABLE_FORMAT`);
    - `copies`: `{copy's file name: tracked file it copies}`, the code the tests run from a copy under another name
      (note section 7 (d)). It must equal the list the table was recorded with, or the table is stale;
    - `forced`: path globs whose change is a cause in `owed`, beyond R32's own (code the recorder cannot see);
    - `source_readers`: `{test file: [source path globs]}`, test files that read code as text (`inspect.getsource`)
      and so must run when that code changes;
    - `max_age_s` (optional): read by releases before SEL-297 only."""
    if value is None or value == "none":
        return None
    if not isinstance(value, dict):
        raise ReachConfigError(f"dispatch.gate.coverage_map must be `none` or a mapping with keys {list(MAP_KEYS)}, "
                               f"got {value!r}")
    unknown = sorted(set(value) - set(MAP_KEYS) - set(MAP_OPTIONAL_KEYS))
    missing = [k for k in MAP_KEYS if k not in value]
    if unknown or missing:
        raise ReachConfigError(f"dispatch.gate.coverage_map: unknown key(s) {unknown}, missing key(s) {missing}; "
                               f"the keys are {list(MAP_KEYS)} and each is required (AD-034-R30 as amended), and "
                               f"{list(MAP_OPTIONAL_KEYS)} may be added (AD-034 ADDENDA 33 and 54)")
    out = {"table": _rel(value["table"], "dispatch.gate.coverage_map.table")}
    copies = value["copies"] if value["copies"] is not None else {}
    if not isinstance(copies, dict):
        raise ReachConfigError(f"dispatch.gate.coverage_map.copies must be a mapping (empty when the tests copy no "
                               f"code), got {copies!r}")
    for k, v in copies.items():
        if not isinstance(k, str) or not k.strip() or "/" in k:
            raise ReachConfigError(f"dispatch.gate.coverage_map.copies key {k!r} must be a bare file name")
        _rel(v, f"dispatch.gate.coverage_map.copies[{k!r}]")
    out["copies"] = dict(copies)
    forced = value["forced"] if value["forced"] is not None else []
    if not isinstance(forced, list):
        raise ReachConfigError(f"dispatch.gate.coverage_map.forced must be a list of path globs, got {forced!r}")
    out["forced"] = [_rel(g, "dispatch.gate.coverage_map.forced entry") for g in forced]
    readers = value["source_readers"] if value["source_readers"] is not None else {}
    if not isinstance(readers, dict):
        raise ReachConfigError(f"dispatch.gate.coverage_map.source_readers must be a mapping of test file to source "
                               f"globs, got {readers!r}")
    out["source_readers"] = {}
    for t, globs in readers.items():
        _rel(t, "dispatch.gate.coverage_map.source_readers key")
        if not isinstance(globs, list) or not globs:
            raise ReachConfigError(f"dispatch.gate.coverage_map.source_readers[{t!r}] must be a non-empty list of "
                                   f"source path globs, got {globs!r}")
        out["source_readers"][t] = [_rel(g, f"dispatch.gate.coverage_map.source_readers[{t!r}] entry") for g in globs]
    if "max_age_s" in value:
        out["max_age_s"] = _pos(value["max_age_s"], "dispatch.gate.coverage_map.max_age_s")
    if "record" in value:
        out["record"] = load_record_config(value["record"])
    return out


def _pos(value, where: str, *, integer: bool = False, zero: bool = False):
    ok = not isinstance(value, bool) and isinstance(value, int if integer else (int, float))
    if not ok or value < 0 or (value == 0 and not zero):
        kind = "integer" if integer else "number"
        raise ReachConfigError(f"{where} must be a {'non-negative' if zero else 'positive'} {kind}, got {value!r}")
    return value


def _names(value, where: str, *, allow_empty: bool = False) -> list:
    if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() and "/" not in v for v in value) \
            or (not value and not allow_empty):
        raise ReachConfigError(f"{where} must be a {'' if allow_empty else 'non-empty '}list of bare directory names, "
                               f"got {value!r}")
    return list(value)


def load_record_config(value) -> dict:
    """`dispatch.gate.coverage_map.record` (SEL-175), validated: every key of RECORD_KEYS, each checked."""
    where = "dispatch.gate.coverage_map.record"
    if not isinstance(value, dict):
        raise ReachConfigError(f"{where} must be a mapping with keys {list(RECORD_KEYS)}, got {value!r}")
    unknown = sorted(set(value) - set(RECORD_KEYS))
    missing = [k for k in RECORD_KEYS if k not in value]
    if unknown or missing:
        raise ReachConfigError(f"{where}: unknown key(s) {unknown}, missing key(s) {missing}; the keys are "
                               f"{list(RECORD_KEYS)} and each is required (AD-034 ADDENDUM 33)")
    out = {"code_roots": _names(value["code_roots"], f"{where}.code_roots"),
           "copy_roots": _names(value["copy_roots"], f"{where}.copy_roots", allow_empty=True),
           "test_roots": [_rel(t, f"{where}.test_roots entry") for t in (value["test_roots"] or [])]}
    if not out["test_roots"]:
        raise ReachConfigError(f"{where}.test_roots must be a non-empty list of repository-relative directories")
    glob = value["unit_glob"]
    if not isinstance(glob, str) or not glob.strip() or "/" in glob:
        raise ReachConfigError(f"{where}.unit_glob must be a file-name glob such as 'test_*.py', got {glob!r}")
    out["unit_glob"] = glob
    cmd = value["unit_command"]
    if not isinstance(cmd, str) or "{unit}" not in cmd or "{junit}" not in cmd:
        raise ReachConfigError(f"{where}.unit_command must be a shell command containing `{{unit}}` and `{{junit}}`, "
                               f"got {cmd!r}")
    out["unit_command"] = cmd
    out["workers"] = _pos(value["workers"], f"{where}.workers", integer=True)
    out["pilot"] = _pos(value["pilot"], f"{where}.pilot", integer=True, zero=True)
    out["retries"] = _pos(value["retries"], f"{where}.retries", integer=True, zero=True)
    for k in ("progress_s", "unit_timeout_s", "wall_ceiling_s"):
        out[k] = _pos(value[k], f"{where}.{k}")
    out["exclude"] = _names(value["exclude"], f"{where}.exclude", allow_empty=True)
    out["scratch"] = _rel(value["scratch"], f"{where}.scratch")
    return out


# ================================================================================================ the table

def _row_doc(r: dict) -> dict:
    out = {"reach": {f: sorted(q) for f, q in sorted((r.get("reach") or {}).items())},
           "reads": sorted(r.get("reads") or []), "lists": sorted(r.get("lists") or []),
           "seconds": float(r.get("seconds") or 0.0)}
    if r.get("carried"):
        # SEL-268 (AD-034 ADDENDUM 43): written only when non-empty, so a row nothing was carried into has the bytes
        # it had before the rule.
        out["carried"] = {f: sorted(q) for f, q in sorted(r["carried"].items())}
    return out


def write_table(path: Path, *, commit: str, recorder: str, copies: dict, code_roots: list, test_roots: list,
                units: dict, source: str, carry: dict | None = None, refused_rows: dict | None = None,
                held_reach: dict | None = None, row_format: str | None = None, later: dict | None = None,
                failing: list | None = None, drawn: dict | None = None) -> None:
    """Write a reach table. `units` is `{test file: {"reach": {file: [qualname]}, "reads": [path], "lists": [dir],
    "seconds": float}}`; `commit` is the commit the tests ran on; `code_roots` the top directories coverage measured;
    `test_roots` the directories whose test files the table recorded (a test file under them that the table does not
    hold is new, and is taken early in the gate's budget); `source` says where the rows came from.

    SEL-268 (AD-034 ADDENDUM 43): a row may also hold `carried`, `{file: [qualname]}`, the pairs of its `reach` kept
    from the previous table because this recording did not reach them while their file and the unit's test file were
    unchanged; `carry` (`{from, pairs, units, reason}`) is the re-record's count, present when a previous table was
    considered.

    SEL-289 (AD-034 ADDENDUM 50): `refused_rows` is `{test file: reason}`, the test files left out of `units` because
    their row was refused, and `held_reach` is `{test file: {file: [qualname]}}`, what `carry_forward` would have kept
    for them, held for the recording that brings them back; the planner selects such a file by it (SEL-303, AD-034
    ADDENDUM 55). Each is written only when it is not empty, so a table that lacks no row has the bytes it had before.

    SEL-297 (AD-034 ADDENDUM 54): `commit` and `recorder` are those of the last WHOLE drawing. `row_format` is what the
    rows measure (this recorder's when not given), the one thing that voids them. `later` is
    `{test file: {"commit", "recorder"}}` for the rows made since that drawing; `failing` the test files whose tests did
    not all pass, so their row may be short; `drawn` what the last recording did (`{commit, whole, why, kept, run}`,
    `run` being `{test file: reason}` when it was not whole)."""
    doc = {"format": TABLE_FORMAT, "row_format": row_format or ROW_FORMAT, "commit": commit, "recorder": recorder,
           "copies": dict(sorted(copies.items())),
           "code_roots": sorted(code_roots), "test_roots": sorted(test_roots), "source": source,
           "units": {u: _row_doc(r) for u, r in sorted(units.items())}}
    if carry is not None:
        doc["carry"] = dict(carry)
    if refused_rows:
        doc["refused_rows"] = dict(sorted(refused_rows.items()))
    if held_reach:
        doc["held_reach"] = {u: {f: sorted(q) for f, q in sorted(r.items())} for u, r in sorted(held_reach.items())}
    for key, value in (("later", later), ("failing", sorted(failing or [])), ("drawn", drawn)):
        if value:
            doc[key] = value
    path.parent.mkdir(parents=True, exist_ok=True)
    # mtime=0: the same rows give the same bytes, so a re-written unchanged table is no change to commit.
    with path.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as fh:
        fh.write(json.dumps(doc, sort_keys=True).encode("utf-8"))


class Table:
    """A reach table, indexed: which test files executed each function, read each path, listed each directory."""

    def __init__(self, doc: dict, path: str):
        self.path = path
        self.commit = doc["commit"]
        self.recorder = doc.get("recorder")
        self.copies = dict(doc.get("copies") or {})
        self.code_roots = list(doc.get("code_roots") or [])
        self.test_roots = list(doc.get("test_roots") or [])
        self.units = doc["units"]
        self.seconds = {u: float(r.get("seconds") or 0.0) for u, r in self.units.items()}
        # SEL-268: the pairs the last re-record carried (already in each row's `reach`), counted for the record.
        self.carry = doc.get("carry")
        self.carried_pairs = sum(len(q) for r in self.units.values() for q in (r.get("carried") or {}).values())
        # SEL-289: the test files whose row was refused (`{test file: reason}`; none of them is in `units`, so each is
        # a candidate of every plan, inside the budget), and the pairs held for their return.
        self.refused_rows = dict(doc.get("refused_rows") or {})
        self.held_reach = dict(doc.get("held_reach") or {})
        # SEL-303 (Amendment 55.2): the held pairs as a table of their own, which `select_code` reads as it reads this
        # one, or None. They stay out of `by_func`: they are no row, and a recording must not take them for one.
        self.held = Table({"commit": doc["commit"], "code_roots": self.code_roots, "test_roots": self.test_roots,
                           "units": {u: {"reach": r} for u, r in self.held_reach.items()}}, path) \
            if self.held_reach else None
        # SEL-297: a table written before the key is of the format its recorder made, when that is known.
        self.row_format = doc.get("row_format") or _FORMAT_OF_RECORDER.get(self.recorder)
        self.later = dict(doc.get("later") or {})
        self.failing = list(doc.get("failing") or [])
        self.drawn = dict(doc.get("drawn") or {})
        self.by_func: dict = {}
        self.reads: dict = {}
        self.lists: dict = {}
        for u, row in self.units.items():
            for f, quals in (row.get("reach") or {}).items():
                for q in quals:
                    self.by_func.setdefault((f, q), set()).add(u)
            for p in row.get("reads") or []:
                self.reads.setdefault(p, set()).add(u)
            for p in row.get("lists") or []:
                self.lists.setdefault(p, set()).add(u)
        self.files = {f for f, _ in self.by_func}

    def made_on(self, unit: str) -> tuple:
        """`(commit, recorder)` of `unit`'s row: its own when it was recorded after the last whole drawing."""
        own = self.later.get(unit) or {}
        return own.get("commit") or self.commit, own.get("recorder") or self.recorder

    @property
    def recorded_to(self) -> str:
        """The commit the last recording ran on, whole or not."""
        return self.drawn.get("commit") or self.commit

    def is_code(self, path: str) -> bool:
        """A Python file under a root the recorder measured: what the table can say executed."""
        return path.endswith(".py") and path.split("/", 1)[0] in self.code_roots

    def in_test_roots(self, path: str) -> bool:
        return any(path == r or path.startswith(r.rstrip("/") + "/") for r in self.test_roots)

    def readers(self, path: str) -> set:
        """Test files whose process trees opened `path` (or named it to a child), or listed a directory above it.

        The root's listing is never asked for here: a change to it (a new or removed top-level entry) is a cause in
        `owed` in `gate_plan.plan` instead (SEL-266 Part A, `gate_plan.new_top_level_entries`)."""
        out = set(self.reads.get(path, set()))
        parts = path.split("/")
        for i in range(1, len(parts)):
            out |= self.lists.get("/".join(parts[:i]), set())
        return out


def read_table(path: Path) -> Table:
    try:
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, EOFError, ValueError) as exc:
        raise ReachTableError(f"{path}: not a readable gzip JSON reach table ({type(exc).__name__}: {exc})") from exc
    if not isinstance(doc, dict) or doc.get("format") != TABLE_FORMAT:
        raise ReachTableError(f"{path}: format {doc.get('format') if isinstance(doc, dict) else None!r}, "
                              f"expected {TABLE_FORMAT!r}")
    for k in ("commit", "units"):
        if k not in doc:
            raise ReachTableError(f"{path}: no {k!r}")
    return Table(doc, str(path))


def _commit_time(tree: Path, rev: str) -> int | None:
    r = WT.git(tree, "show", "-s", "--format=%ct", rev)
    try:
        return int(r.stdout.strip()) if r.returncode == 0 else None
    except ValueError:
        return None


def row_format_mismatch(table: Table, rel: str) -> str | None:
    """Why `table`'s rows cannot be read as this recorder's, or None when they can. SEL-297 (AD-034 ADDENDUM 54,
    amending SEL-274's REVIEW-016 F-14): only another row format voids a row. A recorder changed in any other way keeps
    every row, each used until its test file is next recorded."""
    if table.row_format == ROW_FORMAT:
        return None
    return (f"coverage_map_stale: {rel} holds rows of format {table.row_format or 'unknown'} (recorder "
            f"{table.recorder}), this recorder makes format {ROW_FORMAT}")


def load(tree: Path, cmap: dict, fork: str) -> tuple:
    """`(table, stale)`: the table `cmap` names in `tree`, and the reasons it cannot be trusted for a branch forked at
    `fork` (empty when it can). Any reason is a cause in the plan's `owed` (AD-034-R32 as amended): a missing or unreadable table;
    a table recorded on a commit that is not in the branch's history (it describes code the branch does not hold); a
    table recorded with another `copies` list; a table of another row format. Its age is not one (SEL-297, AD-034
    ADDENDUM 54): up to a week it costs a gate 0.3% of the test files it would have chosen."""
    tree = Path(tree)
    rel = cmap["table"]
    path = tree / rel
    if not path.is_file():
        return None, [f"coverage_map_missing: {rel}"]
    try:
        table = read_table(path)
    except ReachTableError as exc:
        return None, [f"coverage_map_unreadable: {exc}"]
    stale = []
    other = row_format_mismatch(table, rel)
    if other:
        stale.append(other)
    anc = WT.git(tree, "merge-base", "--is-ancestor", table.commit, fork)
    if anc.returncode != 0:
        stale.append(f"coverage_map_stale: {rel} was recorded on {table.commit[:10]}, which is not in the branch's "
                     f"history at {fork[:10]}")
    if table.copies != cmap["copies"]:
        stale.append(f"coverage_map_stale: {rel} was recorded with copies {table.copies}, the project declares "
                     f"{cmap['copies']}")
    return table, stale


# ================================================================================================ a change's lines

def _start(node) -> int:
    return min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])


def spans(source: str | None) -> list:
    """`(first line, last line, qualname)` of every function, decorators included (a changed decorator or `def` line
    changes the function); the innermost span wins at lookup. Qualnames are the recorder's: `Class.method`,
    `outer.inner`."""
    out: list = []
    if not source:
        return out
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return out

    def walk(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                q = f"{prefix}{child.name}"
                out.append((_start(child), child.end_lineno, q))
                walk(child, q + ".")
            elif isinstance(child, ast.ClassDef):
                walk(child, f"{prefix}{child.name}.")
            else:
                walk(child, prefix)
    walk(tree, "")
    return out


def qual_at(sp: list, line: int) -> str:
    best, width = "<module>", None
    for a, b, q in sp:
        if a <= line <= b and (width is None or b - a < width):
            best, width = q, b - a
    return best


def _bound(node) -> set:
    """Names a statement binds (assignment targets, imports, definitions), anywhere inside it."""
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            out.add(n.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                out.add((a.asname or a.name).split(".")[0])
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(n.name)
    return out


def module_names(source: str | None, line: int) -> tuple:
    """For a changed line outside every function: the names its statement binds, and whether the statement has an
    import-time side effect whose reach cannot be named (NameRTS's global nodes, at statement grain)."""
    if not source:
        return set(), False
    try:
        tree = ast.parse(source)
    except SyntaxError:
        # A file that does not parse breaks its import: everything that imports it.
        return set(), True
    for i, stmt in enumerate(tree.body):
        if not (_start(stmt) <= line <= stmt.end_lineno):
            continue
        if isinstance(stmt, ast.ClassDef):
            names = {stmt.name}
            for sub in stmt.body:
                if _start(sub) <= line <= sub.end_lineno and not isinstance(sub, (ast.FunctionDef,
                                                                                    ast.AsyncFunctionDef)):
                    names |= _bound(sub)
            return names, False
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str):
            return ({"__doc__"} if i == 0 else set()), False
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "__future__":
            return set(), True
        if isinstance(stmt, (ast.Import, ast.ImportFrom, ast.Assign, ast.AnnAssign, ast.AugAssign, ast.If, ast.Try,
                             ast.With)):
            return _bound(stmt), False
        return _bound(stmt), True
    return set(), False


def _show(tree: Path, rev: str, path: str) -> str | None:
    b = WT.show(tree, rev, path)
    return b.decode("utf-8", "replace") if b is not None else None


#: Tokens that hold no code: a line carrying only these is a comment or a blank line. FSTRING_START and FSTRING_END
#: exist from Python 3.12 (PEP 701), where an f-string is several tokens instead of one STRING.
_NO_CODE = frozenset({tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT,
                      tokenize.ENCODING, tokenize.ENDMARKER})
_FSTRING_START, _FSTRING_END = getattr(tokenize, "FSTRING_START", None), getattr(tokenize, "FSTRING_END", None)


def code_lines(source: str | None) -> set | None:
    """SEL-274 (REVIEW-016 F-13): the line numbers of `source` a token other than a comment or a line end covers, every
    line of a multi-line string (or f-string) among them; None when it does not tokenize, so nothing in it can be
    called a comment."""
    out: set = set()
    opened: list = []
    try:
        for t in tokenize.generate_tokens(io.StringIO(source or "").readline):
            if t.type in _NO_CODE:
                continue
            out.update(range(t.start[0], t.end[0] + 1))
            if t.type == _FSTRING_START:
                opened.append(t.start[0])
            elif t.type == _FSTRING_END and opened:
                out.update(range(opened.pop(), t.end[0] + 1))
    except (tokenize.TokenError, SyntaxError):   # IndentationError is a SyntaxError
        return None
    return out


def changed_lines(tree: Path, fork: str, path: str) -> dict:
    """What a `.py` change touches, from `git diff -U0 <fork> -- <path>` (the working tree against the fork, so a
    session's uncommitted lines count): `quals` (the functions whose span holds a changed line; `<module>` for a line
    outside every function), `names` and `side_effect` for the module-level lines, `skipped` (the count of blank and
    comment lines, by `code_lines`: a line inside a string is code whatever it looks like), and `whole` (the path was
    added or deleted, so a directory's listing changed)."""
    tree = Path(tree)
    diff = WT.git(tree, "diff", "-U0", "--no-renames", "--no-ext-diff", fork, "--", path).stdout
    old_src = _show(tree, fork, path)
    f = tree / path
    new_src = f.read_text(encoding="utf-8", errors="replace") if f.is_file() else None
    sides = []
    for src in (old_src, new_src):
        # Split as git, `ast` and `tokenize` count lines: `splitlines` also breaks at a form feed.
        sides.append((src, spans(src), (src or "").split("\n"), code_lines(src)))
    quals, names, side, skipped = set(), set(), False, 0
    for line in diff.splitlines():
        m = _HUNK.match(line)
        if not m:
            continue
        o, ol, n, nl = int(m.group(1)), int(m.group(2) or 1), int(m.group(3)), int(m.group(4) or 1)
        for (src, sp, lines, code), rng in ((sides[0], range(o, o + ol)), (sides[1], range(n, n + nl))):
            for i in rng:
                if not (0 < i <= len(lines)):
                    continue
                text = lines[i - 1].strip()
                if code is not None and i not in code and (not text or text.startswith("#")):
                    skipped += 1
                    continue
                q = qual_at(sp, i)
                quals.add(q)
                if q == "<module>":
                    nm, se = module_names(src, i)
                    names |= nm
                    side = side or se
    return {"quals": quals, "names": names, "side_effect": side, "skipped": skipped,
            "whole": old_src is None or new_src is None}


# ================================================================================================ names (NameRTS)

def _loads(node) -> set:
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            out.add(n.id)
        elif isinstance(n, ast.Attribute):
            out.add(n.attr)
    return out


def name_index(table: Table, tree: Path) -> dict:
    """Over the table's files as they are in `tree`: name -> functions whose body loads it; name -> files whose
    module-level code loads it; a class's methods; each module-level statement's loads and binds; each file's
    imports."""
    funcs: dict = {}
    modlevel: dict = {}
    classes: dict = {}
    stmts: dict = {}
    imports: dict = {}
    # SEL-303: the held pairs' files too, so that one index serves both of a plan's lookups (it takes seconds to build).
    for f in sorted(table.files | (table.held.files if table.held else set())):
        try:
            mod = ast.parse((Path(tree) / f).read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue

        def walk(node, prefix, cls, f=f):
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    q = f"{prefix}{child.name}"
                    for nm in _loads(child):
                        funcs.setdefault(nm, set()).add((f, q))
                    if cls:
                        classes.setdefault((f, cls), set()).add((f, q))
                    walk(child, q + ".", None)
                elif isinstance(child, ast.ClassDef):
                    walk(child, f"{prefix}{child.name}.", child.name if not prefix else None)
                else:
                    walk(child, prefix, cls)
        walk(mod, "", None)
        imp = imports.setdefault(f, set())
        for n in ast.walk(mod):
            if isinstance(n, ast.Import):
                imp |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module:
                imp.add(n.module)
                imp |= {f"{n.module}.{a.name}" for a in n.names}
        for stmt in mod.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if isinstance(stmt, ast.ClassDef):
                nodes = [s for s in stmt.body if not isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef))]
                nodes += list(stmt.bases) + list(stmt.decorator_list)
            else:
                nodes = [stmt]
            used = set()
            for nd in nodes:
                used |= _loads(nd)
            for nm in used:
                modlevel.setdefault(nm, set()).add(f)
            stmts.setdefault(f, []).append((used, _bound(stmt)))
    return {"funcs": funcs, "modlevel": modlevel, "classes": classes, "stmts": stmts, "imports": imports}


def _dotted(path: str) -> str:
    mod = path[:-3].replace("/", ".")
    return mod[: -len(".__init__")] if mod.endswith(".__init__") else mod


def _sees(nidx: dict, user: str, path: str) -> bool:
    """Whether names bound in `path` can be used in `user`: the same file, or a file that imports it."""
    return user == path or _dotted(path) in nidx["imports"].get(user, ())


def select_for_names(table: Table, nidx: dict, path: str, names: set) -> set:
    """Test files that executed a function loading any of `names` (in `path` or a file importing it), or a method of a
    changed class; and the importers of a file whose module-level code loads one. A module-level statement of `path`
    that loads a changed name changes the names it binds too: followed to a fixpoint first."""
    sel: set = set()
    names = set(names)
    grew = True
    while grew:
        grew = False
        for used, bound in nidx["stmts"].get(path, ()):
            if used & names and not bound <= names:
                names |= bound
                grew = True
    for nm in names:
        for key in nidx["funcs"].get(nm, ()):
            if _sees(nidx, key[0], path):
                sel |= table.by_func.get(key, set())
        for key in nidx["classes"].get((path, nm), ()):
            sel |= table.by_func.get(key, set())
        for f in nidx["modlevel"].get(nm, ()):
            if f != path and _sees(nidx, f, path):
                sel |= table.by_func.get((f, "<module>"), set())
    return sel


# ================================================================================================ selection

def _defined_at(tree: Path, rev: str, path: str, cache: dict) -> set:
    """The qualnames `path` defined at `rev` (empty when the file did not exist)."""
    key = (rev, path)
    if key not in cache:
        cache[key] = {q for _, _, q in spans(_show(tree, rev, path))}
    return cache[key]


def _listed_dirs(tree: Path, table: Table, path: str, state: dict) -> list:
    """SEL-279 (REVIEW-017 F-07): the directory whose listing an added or deleted `path` changes, as the table can know
    it: the nearest one above it that existed at the table's commit. Empty when none below the root did (`gate_plan`
    puts a new top-level entry in `owed`, SEL-266 and SEL-293); every directory above it when git cannot say.

    The table holds no listing of a directory that did not exist when it was recorded. What an added file in one changes
    is the listing of the directory its new branch hangs from, so that is the one asked: a test that lists only a
    directory above that sees the entries it saw. (`Table.readers` asks every ancestor; on the last 20 merges that added
    a code file the two selected the same: `docs/evidence/new_directory_listing/count.md`.)"""
    known = state.setdefault("recorded_dirs", {})
    parts = path.split("/")
    above = ["/".join(parts[:i]) for i in range(len(parts) - 1, 0, -1)]
    for d in above:
        if d not in known:
            r = WT.git(tree, "ls-tree", "-d", "--name-only", table.commit, "--", d)
            if r.returncode != 0:
                return above
            known[d] = bool(r.stdout.strip())
        if known[d]:
            return [d]
    return []


def select_code(tree: Path, fork: str, path: str, table: Table, cmap: dict, state: dict) -> dict:
    """The test files a change to the code file `path` reaches, and how: `{"tests", "by", "widened", "skipped"}`.
    `state` carries the name index and the definitions cache across the paths of one plan."""
    det = changed_lines(tree, fork, path)
    tests, by, widened = set(), [], []
    importers = table.by_func.get((path, "<module>"), set())
    for q in sorted(det["quals"] - {"<module>"}):
        got = table.by_func.get((path, q))
        if got:
            tests |= got
            by.append("functions")
        # SEL-297: a row made since the last whole drawing can hold a function the other rows are too old to know, so
        # holding it no longer says who else reaches it.
        if (not got or got <= set(table.later)) and (q in _defined_at(tree, fork, path, state.setdefault("defined", {}))
                and q not in _defined_at(tree, table.commit, path, state["defined"])):
            # The function came to main after the table was recorded: callers changed on main since then were never
            # recorded, so the table cannot say what reaches it. Every test file that ran the module's import-time
            # block is the widest answer the table holds. (A function new on the branch itself needs nothing: its
            # callers are changed on the branch and select their own tests; note section 7 (e).)
            tests |= importers
            widened.append(q)
            by.append("new_function")
    if "<module>" in det["quals"]:
        if det["side_effect"]:
            tests |= importers
            by.append("side_effect")
        else:
            if "names" not in state:
                state["names"] = name_index(table, tree)
            tests |= select_for_names(table, state["names"], path, det["names"])
            by.append("names")
        if importers:
            # The import smoke (note section 7 (a)): the cheapest test file that runs the module's import block.
            tests.add(min(importers, key=lambda u: (table.seconds.get(u, float("inf")), u)))
    # SEL-274 (REVIEW-016 F-18): the test files that read this file's source themselves, whatever line changed (a
    # comment too: they read text), and, for a file added or deleted, those that list its directory (SEL-279: the
    # nearest one above it that the table could have recorded).
    read = table.reads.get(path)
    if read:
        tests |= read
        by.append("source_read")
    listed = set().union(*(table.lists.get(d, set()) for d in _listed_dirs(tree, table, path, state))) \
        if det["whole"] else None
    if det["whole"] and table.later:
        # SEL-297: the nearest directory is read at the last whole drawing's commit. A row made since may list a newer one.
        above = ["/".join(path.split("/")[:i]) for i in range(1, path.count("/") + 1)]
        listed |= set(table.later) & set().union(*(table.lists.get(d, set()) for d in above))
    if listed:
        tests |= listed
        by.append("source_listing")
    readers = source_readers_of(path, cmap)
    if readers:
        tests |= readers
        by.append("source_reader")
    return {"tests": tests, "by": sorted(set(by)), "widened": widened, "skipped": det["skipped"]}


def source_readers_of(path: str, cmap: dict) -> set:
    """The declared `source_readers` test files whose globs match `path`, whatever kind of file `path` is: a code path
    (`select_code`), a test file the branch added or changed (the planner, SEL-259), or a path that is neither, a
    settings file say (the planner, beside the table's own readers, SEL-284). A declared read set, as Bazel's
    `data` and Ekstazi's file dependencies are: its reader runs when any file it names changes."""
    return {t for t, globs in cmap["source_readers"].items() if any(_match(path, g) for g in globs)}


def import_names(path: str) -> set:
    """The dotted names a test file `path` can be imported by: every suffix of its dotted path (`tests/test_b.py` is
    `tests.test_b` from the root and `test_b` from its own directory, which pytest's rootdir insertion puts on
    `sys.path`). Over-inclusive by design: a name that might reach the file counts as reaching it."""
    if not path.endswith(".py"):
        return set()
    parts = path[:-3].split("/")
    return {".".join(parts[i:]) for i in range(len(parts))}


def imported_modules(text: str, path: str) -> set:
    """Every module name an `import` or `from ... import` statement in `text` (the source of `path`) names, read with
    `ast` so a name in a comment or a string is no import. `from M import a` yields `M` and `M.a` (`a` may be a
    module); a relative import is resolved against `path`'s directory. Statements anywhere count, in a function body
    too: the module is imported when it runs. Raises `SyntaxError` for a file Python cannot parse."""
    pkg = path.split("/")[:-1]
    out = set()
    for node in ast.walk(ast.parse(text, filename=path)):
        if isinstance(node, ast.Import):
            out |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                up = node.level - 1
                if up > len(pkg):
                    continue
                mod = ".".join(pkg[:len(pkg) - up] + ([node.module] if node.module else []))
            else:
                mod = node.module or ""
            if mod:
                out.add(mod)
            out |= {f"{mod}.{a.name}" if mod else a.name for a in node.names if a.name != "*"}
    return out


def importers_of(tree: Path, path: str, candidates, cache: dict) -> tuple:
    """SEL-264: `(importers, unparsed)` among `candidates` (test files on disk, repository-relative) for the test file
    `path`: the files whose import statements name one of `import_names(path)` or a name inside it, and the files that
    could not be read or parsed, which the caller selects as its fail-safe (decision:
    `docs/evidence/deleted_test_file_readers/decision.md`). The static class-level dependency of Legunsen et al.
    (FSE 2016): what the reach table cannot see, because the recorder omits test files from measurement. `cache` maps
    a candidate to its imported names, or to None where it could not be parsed, so each file is read once per plan."""
    names = import_names(path)
    importers, unparsed = [], []
    if not names:
        return importers, unparsed
    for f in sorted(candidates):
        if f == path:
            continue
        if f not in cache:
            try:
                cache[f] = imported_modules((Path(tree) / f).read_text(encoding="utf-8"), f)
            except (OSError, UnicodeDecodeError, SyntaxError, ValueError):
                # ValueError: source with a null byte. The file is selected, not skipped (the caller's fail-safe).
                cache[f] = None
        mods = cache[f]
        if mods is None:
            unparsed.append(f)
        elif any(m in names or any(m.startswith(n + ".") for n in names) for m in mods):
            importers.append(f)
    return importers, unparsed


def _match(path: str, glob: str) -> bool:
    from seldon.core.gate_plan import glob_match
    return glob_match(path, glob)


# ================================================================================================ the recorder (SEL-175)
#
# SEL-169's recorder (`docs/evidence/sel163/tools/reach_run.py` and `reads_rebuild.py`), moved into the package with
# its roots and settings from `coverage_map.record`, unchanged in what a row measures (AD-034 ADDENDUM 33):
#
# - one unit = one test file, run as its own pytest process (`record.unit_command`, no xdist inside a unit), so every
#   process it starts belongs to it;
# - coverage.py measures that process and every Python descendant (`COVERAGE_PROCESS_START`, coverage's own start-up
#   hook, and `gate_reach_hook/sitecustomize.py`, which gives the variable back to children started with an explicit
#   `env`); the rc file patches `subprocess`, `_exit` and `execv`;
# - an executed line maps to the innermost function whose BODY holds it in the recorded tree (`module:Class.method`);
#   a line outside every function body is `<module>` (it runs at import);
# - the hook notes the files the process tree opens (`r`), names to a child (`a`) and lists (`l`); `reads` are `r` and
#   `a`, `lists` are the listed directories that are not package directories, the root, a test root or `scripts`
#   (reads_rebuild.py's rule: stats are probes, not reads, and the import system lists every package it searches);
# - SEL-274: a `.py` file or a package directory is in them when the process's own code opened or listed it (`src`,
#   `ls`), which the hook tells from an import by the frames that made the call.
#
# Checkpointed per unit as CLAUDE.md section 15 requires: each finished unit is one JSON line in
# `<out>/checkpoint.jsonl`, flushed and fsynced; its key is the test file, the tree's HEAD and the recorder's version;
# re-running the same call skips finished keys; a unit that failed (timeout, crash) is a row with its error, run again
# up to `retries` more times; progress to stdout and `<out>/progress.log` every `progress_s`; the first `pilot` units are
# timed and a projection printed; crossing `wall_ceiling_s` starts no new unit and ends with `ceiling: True`.

import concurrent.futures as _cf  # noqa: E402 -- the recorder's imports, kept beside it
import hashlib  # noqa: E402
import os  # noqa: E402
import shlex  # noqa: E402
import shutil  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import xml.etree.ElementTree as _ET  # noqa: E402

#: The process hook's directory, first on each unit's PYTHONPATH.
HOOK_DIR = Path(__file__).resolve().parent / "gate_reach_hook"
#: Bumped when what a row measures changes (the rc file, the line-to-function mapping, the row's fields); with the
#: hook's bytes it is the recorder's version in every unit key, so a changed instrument never reuses old rows. Format 2
#: is SEL-169's after its seeds: code executed from a COPY of the package is measured too (S01, S25). Format 3 (SEL-274,
#: REVIEW-016 F-18): `reads` holds the `.py` files a process of the unit opened itself (Ekstazi's file dependency,
#: Gligoric 2015), and `lists` the package directories it listed itself; an import's opens and listings are neither.
ROW_FORMAT = "3"
#: SEL-297: the row format of the tables written before they named it, by the recorder that made them (`git log -S` over
#: this file and the hook). Any other recorder's made format 2 or 1.
_FORMAT_OF_RECORDER = {"82ac04201892": "3", "df64e9c52664": "3"}
#: SEL-267 (filing 38940c97): the reason a recording fails, or a row makes no table, when a unit's interpreter cannot
#: import coverage.py. Such a unit's row would hold no executed functions, and a table holding it under-selects. Not a
#: new row format: a unit run with coverage.py measures what it did, and its row's `no_coverage` is empty. SEL-280: nor
#: is a row short for a process without coverage.py that ran none of the project's code (its `helpers`).
NO_COVERAGE = "coverage_unavailable"
#: SEL-274 (REVIEW-016 F-22): the first coverage.py whose `patch` setting the rc file uses (`subprocess`, `_exit`, `execv`,
#: coverage.py 7.10's change notes): an older one does not measure the children those cover, and says nothing.
#: `pyproject.toml`'s `dev` extras declare the same floor.
COVERAGE_MIN = (7, 10)
#: The hook's environment names (it reads them; the driver sets them per unit).
ENV_LOG, ENV_ROOT, ENV_PRIMARY, ENV_EXCLUDE = ("SELDON_REACH_READS_LOG", "SELDON_REACH_ROOT", "SELDON_REACH_PRIMARY",
                                               "SELDON_REACH_EXCLUDE")
#: The checkpoint's file name under the recorder's output directory.
CHECKPOINT = "checkpoint.jsonl"
#: Directories a `lists` row never names besides the test roots: the root and `scripts`, the import system's own
#: listings (reads_rebuild.py's SKIP_LIST was `.`, `tests`, `scripts`; `tests` is seldon's test root).
_LIST_SKIP = {".", "scripts"}


class RecordError(RuntimeError):
    """The recorder cannot run, or its checkpoint cannot make a whole table: the message says which unit or what."""


def recorder_version() -> str:
    h = hashlib.sha256(ROW_FORMAT.encode())
    h.update((HOOK_DIR / "sitecustomize.py").read_bytes())
    return h.hexdigest()[:12]


def _head(tree: Path) -> str:
    r = WT.git(tree, "rev-parse", "HEAD")
    if r.returncode != 0 or not r.stdout.strip():
        raise RecordError(f"{tree}: no HEAD commit to record ({(r.stderr or '').strip()})")
    return r.stdout.strip()


class FunctionMap:
    """Line -> innermost enclosing function BODY, from the recorded tree's source, cached per file. The body, not the
    `def` line or decorators: those run at import (the module's block). The planner's `spans` widens to decorators
    because a changed decorator changes the function; the recorder's narrower span is SEL-169's and is kept."""

    def __init__(self, tree: Path):
        self.tree = tree
        self.cache: dict = {}

    def spans(self, rel: str) -> list:
        if rel not in self.cache:
            out: list = []
            try:
                mod = ast.parse((self.tree / rel).read_text(encoding="utf-8"))
            except (OSError, SyntaxError, UnicodeDecodeError):
                mod = None
            if mod is not None:
                def walk(node, prefix):
                    for child in ast.iter_child_nodes(node):
                        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            q = f"{prefix}{child.name}"
                            out.append((child.body[0].lineno, child.end_lineno, q))
                            walk(child, q + ".")
                        elif isinstance(child, ast.ClassDef):
                            walk(child, f"{prefix}{child.name}.")
                        else:
                            walk(child, prefix)
                walk(mod, "")
            self.cache[rel] = out
        return self.cache[rel]

    def qual(self, rel: str, line: int) -> str:
        return qual_at(self.spans(rel), line)


def _relname(path: str, roots: list, rcfg: dict, copies: dict, tree: Path):
    """A measured file as `(repository path, tag)`: under a root and a code root (tag `tree` or `primary`), a named
    copy, or a copy of a `copy_roots` package (tag `copy`); None for anything else."""
    p = os.path.normpath(path)
    for root, tag in roots:
        r = str(root)
        if p.startswith(r + os.sep):
            rel = p[len(r) + 1:]
            if rel.split(os.sep, 1)[0] in rcfg["code_roots"]:
                return rel, tag
    base = os.path.basename(p)
    if base in copies:
        return copies[base], "copy"
    parts = p.split(os.sep)
    for i in range(len(parts) - 2, -1, -1):
        if parts[i] in rcfg["copy_roots"]:
            rel = "/".join(parts[i:])
            if (tree / rel).is_file():
                return rel, "copy"
            break
    return None


def _collect(covdir: Path, roots: list, fmap: FunctionMap, tree: Path, rcfg: dict, copies: dict) -> dict:
    from coverage import CoverageData
    reach: dict = {}
    primary_files: set = set()
    drift: set = set()
    nproc = 0
    for f in sorted(covdir.glob(".coverage.*")):
        data = CoverageData(basename=str(f))
        try:
            data.read()
        except Exception as exc:  # noqa: BLE001 -- a torn data file (a killed child) is counted in the row, not fatal
            reach.setdefault("<unreadable>", set()).add(type(exc).__name__)
            continue
        nproc += 1
        for measured in data.measured_files():
            hit = _relname(measured, roots, rcfg, copies, tree)
            if hit is None:
                continue
            rel, tag = hit
            if tag == "primary":
                primary_files.add(rel)
                try:
                    if Path(measured).read_bytes() != (tree / rel).read_bytes():
                        drift.add(rel)
                except OSError:
                    drift.add(rel)
            quals = reach.setdefault(rel, set())
            for ln in data.lines(measured) or []:
                quals.add(fmap.qual(rel, ln))
    return {"reach": {k: sorted(v) for k, v in sorted(reach.items())}, "n_proc": nproc,
            "primary_files": sorted(primary_files), "drift_files": sorted(drift)}


def _reads(log: Path, tree: Path, rcfg: dict, roots: list, copies: dict) -> dict:
    """The unit's raw hook log by kind (reads_rebuild.py's rule): `reads` = opened for reading (`r`) or named to a
    child (`a`), `.py`/`.pyc` dropped, and the `.py` files a process read as text (`src`, SEL-274); `lists` = listed
    directories that are not package directories (`l`), and the package directories a process listed itself (`ls`,
    SEL-274), neither the root, a test root nor `scripts`; `.claude/` paths dropped; `primary:` taken off. Counts
    `hook_error` and `inject` lines.

    A process without coverage.py (SEL-267, SEL-280): `no_coverage` lists the interpreters one of the unit's processes
    ran the project's code under, or ran something that cannot be told, and `no_coverage_ran` that code and those
    reasons; the project's code is what `_relname` would put in the row had coverage.py measured it (the unit's own
    test files too, which coverage leaves out). `helpers` lists the interpreters whose processes ran none of it."""
    reads, lists, bare, helpers, ran = set(), set(), set(), set(), set()
    errors = injects = 0
    if not log.exists():
        return {"reads": [], "lists": [], "hook_errors": 0, "injects": 0, "no_coverage": [],
                "no_coverage_ran": [], "helpers": [], "reads_log": False}
    skip = _LIST_SKIP | set(rcfg["test_roots"])
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            errors += 1
            continue
        k, p = row.get("k"), (row.get("p") or "")
        if k == "hook_error":
            errors += 1
            continue
        if k == "inject":
            injects += 1
            continue
        if k == "bare":
            helpers.add(p)   # a process of this unit ran under `p`, which has no coverage.py
            continue
        if k == "bare_ran":
            hit = _relname(str(row.get("ran") or ""), roots, rcfg, copies, tree)
            if hit is not None:
                bare.add(p)
                ran.add(hit[0])
            continue
        if k == "no_coverage":
            bare.add(p)
            ran.add(row.get("why") or "it did not say what it ran")
            continue
        p = p.removeprefix("primary:")
        if p.startswith(".claude/"):
            continue
        if k == "src":
            reads.add(p)   # the hook decides who opened it (SEL-274)
            continue
        if k == "ls":
            if p not in skip:
                lists.add(p)
            continue
        if p.endswith((".py", ".pyc")):
            continue
        if k in ("r", "a"):
            reads.add(p)
        elif k == "l" and p not in skip and "__path_hook__" not in p and not (tree / p / "__init__.py").exists():
            lists.add(p)
    return {"reads": sorted(reads), "lists": sorted(lists), "hook_errors": errors, "injects": injects,
            "no_coverage": sorted(bare), "no_coverage_ran": sorted(ran), "helpers": sorted(helpers - bare),
            "reads_log": True}


def _junit_counts(path: Path) -> dict:
    try:
        root = _ET.parse(path).getroot()
    except (OSError, _ET.ParseError):
        return {}
    suite = root if root.tag == "testsuite" else root.find("testsuite")
    if suite is None:
        return {}
    return {k: float(suite.get(k, 0)) for k in ("tests", "failures", "errors", "skipped", "time")}


def _rc_text(roots: list, rcfg: dict, copies: dict) -> str:
    include = ([f"    {r}/{d}/*" for r, _ in roots for d in rcfg["code_roots"]]
               + [f"    */{c}" for c in copies] + [f"    */{c}/*" for c in rcfg["copy_roots"]])
    omit = [f"    */{t}/{rcfg['unit_glob']}" for t in rcfg["test_roots"]]
    return ("[run]\ndata_file = {data_file}\nparallel = True\nsigterm = True\n"
            "patch =\n    subprocess\n    _exit\n    execv\n"
            "include =\n" + "\n".join(include) + "\nomit =\n" + "\n".join(omit) + "\n")


def units_of(tree: Path, rcfg: dict) -> list:
    """The test files the recorder runs: `<test root>/<unit_glob>` for each test root, sorted, non-recursive."""
    out = []
    for t in rcfg["test_roots"]:
        out += [str(p.relative_to(tree)) for p in (tree / t).glob(rcfg["unit_glob"]) if p.is_file()]
    return sorted(out)


#: SEL-277: what one recorded unit's processes are measured by. A recorder that itself runs inside a recorded unit
#: (seldon's own tests run it) inherits the outer unit's, so a nested recorder drops them and its units get their own.
#: `COVERAGE_PROCESS_CONFIG` is exported by coverage.py's `patch = subprocess` and preferred by its `process_startup` to
#: `COVERAGE_PROCESS_START`, so left in place it would measure the nested units by the outer unit's settings.
MEASURE_ENV = (ENV_LOG, ENV_ROOT, ENV_PRIMARY, ENV_EXCLUDE, "COVERAGE_PROCESS_START", "COVERAGE_PROCESS_CONFIG")

#: The probe's command line runs through this: an outer unit's hook gives its variables back to a child started without
#: them, so the probe's process takes them off itself. `$0` is the interpreter.
_UNMEASURED_SH = f'unset {" ".join(MEASURE_ENV)}; exec "$0" "$@"'
#: What a shell exits with when the program it is to exec cannot be run (126) or found (127).
_SH_NOT_STARTED = (126, 127)


def _unit_env(tree: Path, python: str) -> dict:
    """The environment a unit (and the coverage probe) starts with: this process's, the hook's directory and the tree
    first on `PYTHONPATH`, and, when `python` is not this interpreter, what SEL-266's stations give a declared
    interpreter (its `bin` first on `PATH` and `VIRTUAL_ENV`), so the unit's children resolve the same python. None of an outer recording's MEASURE_ENV is
    in it (SEL-277)."""
    env = {k: v for k, v in os.environ.items() if k not in MEASURE_ENV}
    env["PYTHONPATH"] = os.pathsep.join([str(HOOK_DIR), str(tree)])
    if python != sys.executable:
        from seldon.core import stations as Q
        env.update(Q.interpreter_env(python, env))
    return env


def coverage_probe(tree: Path, python: str, timeout_s: float) -> None:
    """SEL-267 (filing 38940c97): raise RecordError naming NO_COVERAGE when `python`, started as a unit starts it,
    cannot import coverage.py, or (SEL-274) imports one older than COVERAGE_MIN or whose version cannot be read. Run
    once before any unit, so a recording that could only make short rows stops before it spends its wall time; the
    hook's `bare_ran` and `no_coverage` lines are the check for a process the probe does not start.

    SEL-277: the probe is not part of what an outer recording measures. An interpreter it finds without coverage.py is
    its own finding, so its process runs with no MEASURE_ENV and writes nothing to an outer unit's log."""
    try:
        r = subprocess.run(["/bin/sh", "-c", _UNMEASURED_SH, python, "-c",
                            "import coverage; print(coverage.__version__)"], cwd=tree,
                           env=_unit_env(tree, python),
                           capture_output=True, text=True, timeout=timeout_s)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RecordError(f"{NO_COVERAGE}: the unit interpreter {python} could not be started to import coverage.py "
                          f"({type(exc).__name__}: {exc})") from exc
    if r.returncode in _SH_NOT_STARTED:
        raise RecordError(f"{NO_COVERAGE}: the unit interpreter {python} could not be started to import coverage.py "
                          f"({(r.stderr or '').strip()[-200:] or f'exit {r.returncode}'})")
    if r.returncode != 0:
        tail = (r.stderr or r.stdout or "").strip().splitlines()[-1:]
        raise RecordError(f"{NO_COVERAGE}: the unit interpreter {python} cannot import coverage.py, so no unit would "
                          f"record what it executes; add coverage.py to that environment "
                          f"({tail[0][:200] if tail else f'exit {r.returncode}'})")
    said = (r.stdout.strip().splitlines() or [""])[-1]
    m = re.match(r"(\d+)\.(\d+)", said)
    if m is None or (int(m.group(1)), int(m.group(2))) < COVERAGE_MIN:
        raise RecordError(f"{NO_COVERAGE}: the unit interpreter {python} has coverage.py {said or '(no version)'}, and "
                          f"the recorder needs {'.'.join(map(str, COVERAGE_MIN))} or later to measure a unit's children")


def _run_unit(unit: str, tree: Path, out: Path, rcfg: dict, roots: list, fmap: FunctionMap, rc_text: str,
              env_primary: Path, copies: dict, python: str = sys.executable) -> dict:
    covdir = out / "cov" / unit.replace("/", "__")
    stale = covdir / "pgid"
    if stale.exists():
        # A driver killed mid-unit leaves that unit's pytest running in its own session (s15 resume): stop it before
        # its directory is reused, or its late data files would join this run's. A reused group id is the residual risk.
        try:
            os.killpg(int(stale.read_text()), signal.SIGKILL)
        except (ProcessLookupError, PermissionError, ValueError):
            pass   # already gone (the usual case), or not ours: nothing to stop
    if covdir.exists():
        shutil.rmtree(covdir)
    covdir.mkdir(parents=True)
    rc = covdir / "coveragerc"
    rc.write_text(rc_text.replace("{data_file}", str(covdir / ".coverage")), encoding="utf-8")
    env = _unit_env(tree, python)
    env.update({
        "COVERAGE_PROCESS_START": str(rc),
        ENV_LOG: str(covdir / "reads.jsonl"),
        ENV_ROOT: str(tree),
        ENV_PRIMARY: str(roots[1][0]) if len(roots) > 1 else "",
        ENV_EXCLUDE: os.pathsep.join(rcfg["exclude"]),
        WT.PRIMARY_CHECKOUT_ENV: str(env_primary),
    })
    junit = covdir / "junit.xml"
    cmd = rcfg["unit_command"].format(python=shlex.quote(python), unit=shlex.quote(unit),
                                      junit=shlex.quote(str(junit)))
    t0 = time.monotonic()
    log = covdir / "pytest.out"
    with log.open("w") as fh:
        proc = subprocess.Popen(["/bin/sh", "-c", cmd], cwd=tree, env=env, stdout=fh, stderr=subprocess.STDOUT,
                                start_new_session=True)
        stale.write_text(str(proc.pid))
        try:
            rc_exit, error = proc.wait(timeout=rcfg["unit_timeout_s"]), None
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            rc_exit, error = None, f"timeout after {rcfg['unit_timeout_s']} s"
    seconds = round(time.monotonic() - t0, 1)
    row = {"unit": unit, "exit": rc_exit, "error": error, "seconds": seconds,
           **_collect(covdir, roots, fmap, tree, rcfg, copies),
           **_reads(covdir / "reads.jsonl", tree, rcfg, roots, copies),
           "junit": _junit_counts(junit)}
    tail = log.read_text(errors="replace").strip().splitlines()[-1:] if log.exists() else []
    row["summary"] = tail[0][:300] if tail else ""
    stale.unlink(missing_ok=True)
    # The coverage data files are large and are now in the row; the pytest output, junit and hook log stay.
    for f in covdir.glob(".coverage.*"):
        f.unlink()
    return row


def read_checkpoint(path: Path) -> dict:
    """`{key: row}` from a checkpoint; a torn last line (a killed run) is skipped, so its unit simply runs again."""
    done: dict = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            done[row["key"]] = row
    return done


def unit_key(unit: str, commit: str, version: str) -> str:
    return hashlib.sha256(f"{unit}|{commit}|{version}".encode()).hexdigest()[:16]


#: pytest's exit codes that mean the file ran whole: 0 (passed) and 5 (no tests collected).
_EXIT_WHOLE = (0, 5)


def unmeasured(row: dict) -> str | None:
    """SEL-274 (REVIEW-016 F-15): why a row that ran without error still measured nothing it can be believed on, or None:
    no reads log (the process hook never loaded), no process whose coverage data was read, or a data file that could
    not be read (a killed child can leave a torn one, so the unit is run again first)."""
    if not row.get("reads_log"):
        return "no reads log: the recorder's hook never ran in it"
    if not row.get("n_proc"):
        return "no process of it left coverage data"
    if "<unreadable>" in (row.get("reach") or {}):
        return f"unreadable coverage data ({', '.join(row['reach']['<unreadable>'])})"
    return None


def needs_retry(row: dict) -> bool:
    """A row is run again (while attempts remain) when the unit errored (timeout, crash), its tests did not all pass (a
    failing test stops early, so its row records less than the file reaches) or it was not measured (SEL-274)."""
    return bool(row.get("error")) or row.get("exit") not in _EXIT_WHOLE or unmeasured(row) is not None


def record(tree: Path, out: Path, rcfg: dict, copies: dict, *, primary: Path | None, env_primary: Path,
           only: list | None = None, say=None, interpreter: str | None = None) -> dict:
    """Record every unit of `tree` (or `only`) into `<out>/checkpoint.jsonl`, resuming what is there. `primary` is a
    second root whose code and reads count (`primary:`), the checkout the tests' children may import; `env_primary` is
    the `SELDON_PRIMARY_CHECKOUT` each unit is given. Returns `{commit, recorder, units, done_before, ran, failures,
    failing_tests, ceiling, wall_s, pilot}`; never raises for a unit (a failed unit is a row).

    A unit that timed out or crashed (`error`) or whose pytest exited non-zero (a failing test ends that test early, so
    its row holds less than the file reaches; SEL-175's recording of 38a53fb0 lost 18 functions of test_dispatch_disk
    that way) is run again in the same call, and on a later call, until it has had `1 + retries` attempts. A unit whose
    tests still fail keeps its newest row and is named in `failing_tests`; one still in error is left out of the table
    (`table_from_checkpoint`, SEL-289).

    SEL-267 (filing 38940c97): `interpreter` is the project's declared `dispatch.stations.interpreter`, which `{python}`
    names and whose `bin` leads each unit's `PATH`; None is the interpreter running seldon, as before. Before any unit
    runs, that interpreter must import coverage.py, or RecordError names NO_COVERAGE. The result carries
    `interpreter`."""
    tree, out = Path(tree).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    version, commit = recorder_version(), _head(tree)
    units = list(only) if only else units_of(tree, rcfg)
    if not units:
        raise RecordError(f"{tree}: no unit matches {rcfg['test_roots']}/{rcfg['unit_glob']}")
    python = interpreter or sys.executable
    coverage_probe(tree, python, rcfg["unit_timeout_s"])
    ckpt = out / CHECKPOINT
    done = read_checkpoint(ckpt)
    attempts_max = 1 + rcfg["retries"]

    def key(u):
        return unit_key(u, commit, version)

    def again(u):
        row = done.get(key(u))
        return row is None or (needs_retry(row) and row.get("attempt", 1) < attempts_max)

    todo = [u for u in units if again(u)]
    roots = [(tree, "tree")]
    if primary is not None and Path(primary).resolve() != tree:
        roots.append((Path(primary).resolve(), "primary"))
    rc_text = _rc_text(roots, rcfg, copies)
    fmap = FunctionMap(tree)
    lock = threading.Lock()
    plog = (out / "progress.log").open("a")
    state = {"done": 0, "fail": 0, "t0": time.monotonic()}

    def note(msg: str) -> None:
        line = f"{time.strftime('%Y-%m-%dT%H:%M:%S')} reach record: {msg}"
        (say or print)(line)
        with lock:
            plog.write(line + "\n")
            plog.flush()

    note(f"start: {len(units)} units, {len(units) - len(todo)} already done, {len(todo)} to run; commit "
         f"{commit[:10]} recorder {version} workers {rcfg['workers']}")

    def finish(unit: str, row: dict) -> None:
        prev = done.get(key(unit))
        row.update({"key": key(unit), "commit": commit, "recorder": version,
                    "attempt": (prev.get("attempt", 1) + 1) if prev else 1})
        with lock:
            with ckpt.open("a") as fh:
                fh.write(json.dumps(row, sort_keys=True) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
            done[key(unit)] = row
            state["done"] += 1
            if row.get("error") or row.get("hook_errors") or row.get("no_coverage") or unmeasured(row):
                state["fail"] += 1

    stop = threading.Event()

    def progress() -> None:
        while not stop.wait(rcfg["progress_s"]):
            with lock:
                n, el, fails = state["done"], time.monotonic() - state["t0"], state["fail"]
            rate = n / el if el else 0
            eta = (len(todo) - n) / rate if rate else float("nan")
            note(f"progress {n}/{len(todo)} rate {rate * 60:.2f}/min eta {eta / 60:.1f} min failures {fails} tokens 0")

    threading.Thread(target=progress, daemon=True).start()
    over = threading.Event()   # set once the wall ceiling is crossed: no unit starts after it (s15.5)
    pilot_line = None
    wall = 0.0

    def start(u: str):
        # Checked as each unit STARTS, in its worker: a queued unit a worker picks up after the ceiling is skipped (no
        # row; the next run starts it), while units already running land.
        if over.is_set() or time.monotonic() - state["t0"] > rcfg["wall_ceiling_s"]:
            over.set()
            return None
        return _run_unit(u, tree, out, rcfg, roots, fmap, rc_text, Path(env_primary), copies, python)

    def run_batch(batch: list) -> None:
        with _cf.ThreadPoolExecutor(max_workers=rcfg["workers"]) as ex:
            futs = {ex.submit(start, u): u for u in batch}
            for fut in _cf.as_completed(futs):
                u = futs[fut]
                try:
                    row = fut.result()
                except Exception as exc:  # noqa: BLE001 -- a failed unit is a row (s15.7), never the run's end
                    row = {"unit": u, "exit": None, "error": f"{type(exc).__name__}: {exc}"[:300], "seconds": 0,
                           "reach": {}, "reads": [], "lists": []}
                if row is not None:
                    finish(u, row)
                if time.monotonic() - state["t0"] > rcfg["wall_ceiling_s"]:
                    over.set()

    try:
        for batch, label in ((todo[:rcfg["pilot"]], "pilot"), (todo[rcfg["pilot"]:], "rest")):
            if not batch or over.is_set():
                continue
            run_batch(batch)
            if label == "pilot":
                el = time.monotonic() - state["t0"]
                per = el / len(batch)
                rest = len(todo) - len(batch)
                pilot_line = (f"pilot: {len(batch)} units in {el:.0f} s wall ({per:.1f} s/unit at {rcfg['workers']} "
                              f"workers); projected for {rest} more: {per * rest / 60:.0f} min; tokens 0")
                note(pilot_line)
        # The bounded retry (s15.7), in the same call: each round re-runs the units whose newest row needs it and has
        # attempts left, so at most `retries` rounds.
        for _ in range(rcfg["retries"]):
            retry = [u for u in todo if key(u) in done and again(u)]
            if not retry or over.is_set():
                break
            note(f"retry: {len(retry)} unit(s) failed or errored, run again: {retry[:10]}")
            run_batch(retry)
    finally:
        stop.set()
        wall = round(time.monotonic() - state["t0"], 1)
        note(f"end: {state['done']} run this time in {wall:.0f} s, failures {state['fail']}, ceiling "
             + (f"HIT (wall_ceiling_s {rcfg['wall_ceiling_s']})" if over.is_set() else "no"))
        plog.close()
    failing = sorted(u for u in units if key(u) in done and not done[key(u)].get("error")
                     and done[key(u)].get("exit") not in _EXIT_WHOLE)
    return {"commit": commit, "recorder": version, "units": units, "done_before": len(units) - len(todo),
            "ran": state["done"], "failures": state["fail"], "failing_tests": failing, "ceiling": over.is_set(),
            "wall_s": wall, "pilot": pilot_line, "interpreter": python}


#: SEL-268: the reasons a re-record carried nothing from the previous table although one was given.
CARRY_RECORDER_CHANGED = "recorder_changed"
CARRY_COMMIT_UNREADABLE = "previous_commit_unreadable"


def _blobs(tree: Path, rev: str) -> dict | None:
    """`{path: blob id}` of every tracked file at `rev`, None when `rev` cannot be read in `tree`."""
    r = WT.git(tree, "ls-tree", "-r", "-z", rev)
    if r.returncode != 0:
        return None
    out = {}
    for entry in r.stdout.split("\0"):
        if "\t" in entry:
            meta, path = entry.split("\t", 1)
            out[path] = meta.split()[-1]
    return out


#: SEL-297: why one test file is recorded again between two whole drawings.
ROW_NEW, ROW_CHANGED, ROW_REFUSED, ROW_FAILING = "new", "test_file_changed", "refused_last_time", "failing_last_time"


def to_draw(tree: Path, table: Table | None, rel: str, cmap: dict, units: list, commit: str,
            redraw_s: float) -> tuple:
    """SEL-297 (AD-034 ADDENDUM 54): `(whole, run)`, what a recording of `commit` must run. `whole` says why the whole map
    is drawn again: there is no table, its rows cannot be read or compared, or main's head is `redraw_s` past the commit
    of its last whole drawing (committer dates; 0 draws it on every run). Otherwise it is None, and `run` is
    `{test file: reason}`: those the table does not hold, those whose own file is not the one their row was made from,
    and those refused or failing last time. Every other row is kept.

    Why not also the rows whose reached code changed: nearly all are, every day, in a suite where most test files run
    the same few modules. The replay saved 11% (`docs/evidence/map_redrawn_where_out_of_date/prediction.md`)."""
    tree = Path(tree)
    if table is None:
        return f"no readable table at {rel}", {}
    other = row_format_mismatch(table, rel)
    if other:
        return other, {}
    if table.copies != cmap["copies"]:
        return "the declared copies changed", {}
    rcfg = cmap["record"]
    if sorted(table.code_roots) != sorted(rcfg["code_roots"]) or sorted(table.test_roots) != sorted(rcfg["test_roots"]):
        return "the declared code or test roots changed", {}
    if WT.git(tree, "merge-base", "--is-ancestor", table.commit, commit).returncode != 0:
        return f"{table.commit[:12]}, its last whole drawing, is not in this history", {}
    drawn_at, now = _commit_time(tree, table.commit), _commit_time(tree, commit)
    if drawn_at is None or now is None:
        return f"the commit dates of {table.commit[:12]} and {commit[:12]} cannot be read", {}
    if now - drawn_at >= redraw_s:
        return f"its last whole drawing, {table.commit[:12]}, is {now - drawn_at} s old, past {redraw_s:g} s", {}
    trees = {rev: _blobs(tree, rev) for rev in {table.made_on(u)[0] for u in units} | {commit}}
    unread = sorted(rev[:12] for rev, blobs in trees.items() if blobs is None)
    if unread:
        return f"the files of {', '.join(unread)} cannot be read", {}
    run = {}
    for u in units:
        if u not in table.units:
            run[u] = ROW_REFUSED if u in table.refused_rows else ROW_NEW
        elif trees[table.made_on(u)[0]].get(u) != trees[commit].get(u):
            run[u] = ROW_CHANGED
        elif u in table.failing:
            run[u] = ROW_FAILING
    return None, run


def carry_forward(previous: Table, rows: dict, *, tree: Path, commit: str, version: str) -> tuple:
    """SEL-268 (AD-034 ADDENDUM 43, filing 499060fd): `(carried, carry)`. `carried` is `{unit: {file: [qualname]}}`,
    the (file, function) pairs of a unit's previous row that its new row in `rows` lacks and that are kept: the
    previous table was made by this recorder `version`, the unit's own test file has the same bytes at `commit` as at
    the previous table's commit, and so does the pair's file. A file git does not track at either commit is never
    taken as unchanged. `carry` is `{from, pairs, units, reason}` for the table, `reason` None unless nothing could be
    compared (`CARRY_RECORDER_CHANGED`, `CARRY_COMMIT_UNREADABLE`).

    Why: a unit whose reach depends on its timing (squiddy's units reach `kitpass.py`'s heartbeat functions only when
    their nested run outlives the first 60 s beat) loses those rows on a faster host though no code changed, and the
    table then under-selects. Every pair kept was executed by this unit on a recording of the same bytes of that file
    and of the test, so keeping it widens selection and never narrows it (AD-034 ADDENDUM 32 Amendment 32.3); a
    change to the file or the test drops it, and the next recording observes afresh (Ekstazi's rule, Gligoric 2015).

    SEL-289: a unit the previous table left out is read from its `held_reach`, or one refused row would lose the pairs
    this rule keeps.

    SEL-297: the previous rows were not all made on one commit by one recorder, so each is compared from its own."""
    carry = {"from": previous.commit, "pairs": 0, "units": 0, "reason": None}
    if version not in {previous.recorder} | {previous.made_on(u)[1] for u in rows}:
        carry["reason"] = (f"{CARRY_RECORDER_CHANGED}: the previous table was made by recorder {previous.recorder}, "
                           f"this one is {version}; a changed instrument reuses no old row")
        return {}, carry
    made = {rev: _blobs(tree, rev) for rev in {previous.commit} | {previous.made_on(u)[0] for u in rows}}
    new = _blobs(tree, commit)
    if new is None or None in made.values():
        carry["reason"] = (f"{CARRY_COMMIT_UNREADABLE}: the blobs of {previous.commit[:10]} or {commit[:10]} cannot "
                           f"be read in {tree}")
        return {}, carry

    def same(path: str) -> bool:
        return path in old and old[path] == new.get(path)

    carried: dict = {}
    for unit, row in rows.items():
        rev, recorder = previous.made_on(unit)
        old = made[rev]
        before = (previous.units.get(unit) or {}).get("reach") or previous.held_reach.get(unit)
        if not before or recorder != version or not same(unit):
            continue
        now = row.get("reach") or {}
        for f, quals in before.items():
            lost = sorted(set(quals) - set(now.get(f) or []))
            if lost and same(f):
                carried.setdefault(unit, {})[f] = lost
    carry["units"] = len(carried)
    carry["pairs"] = sum(len(q) for c in carried.values() for q in c.values())
    return carried, carry


def table_from_checkpoint(ckpt: Path, out_path: Path, *, units: list, commit: str, rcfg: dict, copies: dict,
                          source: str, previous: Table | None = None, tree: Path | None = None,
                          run: dict | None = None, why: str | None = None) -> Table:
    """Write the reach table from a recorder checkpoint (SEL-171's make_table.py, moved): for each unit, its newest
    attempt on `commit` by this recorder. Refuses a row with an error, hook errors, a process that ran the project's
    code without coverage.py (NO_COVERAGE, SEL-267, SEL-280) or nothing measured (`unmeasured`, SEL-274): kept, it would
    say its test reaches nothing.

    SEL-289 (AD-034 ADDENDUM 50): a refused row is left out and named with its reason in the table's `refused_rows`, and
    the table is written from the others. RecordError, and no table, when a unit has no row at all (the recording did not
    finish) or when no row is good.

    SEL-303 (AD-034 ADDENDUM 55): no limit is set on how many rows may be refused, though a left-out file no longer always
    runs: since ADDENDUM 51 it runs inside the budget. The planner chooses a refused file by its `held_reach` as it
    chooses the others by their rows, takes the refused files nothing connects to the change after those, and names in
    `owed` that some did not fit, so main's whole run is owed for them.

    SEL-268 (AD-034 ADDENDUM 43): with `previous` (the table this one replaces) and `tree` (a checkout holding both
    commits), each row also keeps the pairs `carry_forward` carries, named in the row's `carried` and counted in the
    table's `carry`.

    SEL-297 (AD-034 ADDENDUM 54): with `run` (`to_draw`'s `{test file: reason}`) only those test files were recorded.
    Every other of `units` keeps its row from `previous`, and the table keeps the commit and the recorder of its last
    whole drawing, with those of each newer row in `later`. `why` is why the whole map was drawn, when it was."""
    if previous is not None and tree is None:
        raise RecordError("table_from_checkpoint: a previous table was given without the tree to compare its files in")
    version = recorder_version()
    latest: dict = {}
    for row in read_checkpoint(Path(ckpt)).values():
        if row.get("commit") == commit and row.get("recorder") == version:
            latest[row["unit"]] = row   # one key per unit: the newest line for it
    ran = list(units) if run is None else [u for u in units if u in run]
    if run is not None and previous is None:
        raise RecordError("table_from_checkpoint: a part of the map was recorded without the table to keep the rest from")
    missing = sorted(set(ran) - set(latest))
    if missing:
        raise RecordError(f"{len(missing)} unit(s) have no row on {commit[:10]} with recorder {version}, not written: "
                          f"{missing[:10]}")
    bad = {u: said for u in ran if (said := refusal(latest[u]))}
    kept = {} if run is None else {u: previous.units[u] for u in units if u not in run}
    if not kept and len(bad) == len(ran):
        raise RecordError(f"no good row: {len(bad)} row(s) refused, not written: {dict(sorted(bad.items())[:10])}")
    rows = {u: {"reach": {f: q for f, q in (latest[u].get("reach") or {}).items() if f.endswith(".py")},
                "reads": latest[u].get("reads") or [], "lists": latest[u].get("lists") or [],
                "seconds": latest[u].get("seconds") or 0.0} for u in ran if u not in bad}
    carry, held = None, {}
    if previous is not None:
        carried, carry = carry_forward(previous, rows, tree=Path(tree), commit=commit, version=version)
        for u, pairs in carried.items():
            reach = rows[u]["reach"]
            for f, quals in pairs.items():
                reach[f] = sorted(set(reach.get(f) or []) | set(quals))
            rows[u]["carried"] = pairs
        if bad:
            # What an empty row would have been given: every pair last recorded for it whose code is unchanged.
            held, _ = carry_forward(previous, {u: {} for u in bad}, tree=Path(tree), commit=commit, version=version)
    failing = [u for u in rows if latest[u].get("exit") not in _EXIT_WHOLE]
    drawn = {"commit": commit, "whole": run is None, "why": why, "kept": len(kept), "run": run or {}}
    made = {"commit": commit, "recorder": version}
    if run is not None:
        later = {**{u: at for u, at in previous.later.items() if u in kept}, **{u: made for u in rows}}
        made = {"commit": previous.commit, "recorder": previous.recorder}
    write_table(Path(out_path), **made, copies=copies, code_roots=rcfg["code_roots"], test_roots=rcfg["test_roots"],
                units={**kept, **rows}, source=source, carry=carry, refused_rows=bad, held_reach=held,
                later=None if run is None else later, failing=failing, drawn=drawn)
    return read_table(Path(out_path))


def refusal(row: dict) -> str | None:
    """Why a unit's row makes no table row, or None: an error, a hook error, a process that ran the project's code without
    coverage.py, or nothing measured."""
    if row.get("error"):
        return row["error"]
    if row.get("hook_errors"):
        return f"{row['hook_errors']} hook error(s)"
    if row.get("no_coverage"):
        what = row.get("no_coverage_ran") or []
        more = f" and {len(what) - 3} more" if len(what) > 3 else ""
        return (f"{NO_COVERAGE}: ran under {row['no_coverage']} without coverage.py: "
                f"{', '.join(what[:3]) or 'not said what'}{more}")
    return unmeasured(row)


def try_changed(tree: Path, cmap: dict, base: str, *, primary: Path | None, env_primary: Path,
                interpreter: str | None = None, say=None) -> dict:
    """SEL-297 (AD-034 ADDENDUM 54): the test files the branch adds or changes (against its merge base with `base`, the
    working tree's own among them), recorded with this tree's recorder: `{tried, refused, failing_tests, ceiling}`.

    A change to the recorder is tried on its own tree before it merges. SEL-267's and SEL-280's own test files were each
    a row the recorder they changed then refused, night after night, and nobody saw it before the merge."""
    import tempfile

    from seldon.core import gate_plan as GP
    fork = WT.git(tree, "merge-base", "HEAD", base).stdout.strip()
    if not fork:
        raise RecordError(f"{tree}: no merge base between HEAD and {base!r}")
    changed = set(WT.changed_files(tree, fork, "HEAD")) | {p.rstrip("/") for p in WT.dirty_paths(tree)}
    units = [u for u in units_of(tree, cmap["record"]) if any(u == p or GP.glob_match(u, f"{p}/**") for p in changed)]
    if not units:
        return {"tried": [], "refused": {}, "failing_tests": [], "ceiling": False}
    with tempfile.TemporaryDirectory(prefix="seldon_reach_try_") as out:
        got = record(tree, Path(out), cmap["record"], cmap["copies"], primary=primary, env_primary=env_primary,
                     only=units, say=say, interpreter=interpreter)
        newest = {r["unit"]: r for r in read_checkpoint(Path(out) / CHECKPOINT).values()}
    return {"tried": units, "refused": {u: said for u, r in sorted(newest.items()) if (said := refusal(r))},
            "failing_tests": got["failing_tests"], "ceiling": got["ceiling"]}


def _main(argv: list | None = None) -> int:
    """`python -m seldon.core.gate_reach record <tree> <out> [--table <path>] [--primary <dir>] [--env-primary <dir>]
    [--config <seldon.yaml>] [--interpreter <python>] [--only <unit> ...]`, and
    `python -m seldon.core.gate_reach try <tree> [--base <branch>]` (`try_changed`).

    By hand, the scheduled run's recorder over a checkout, settings from that checkout's `seldon.yaml`
    (`dispatch.gate.coverage_map.record`) or `--config`. Re-running the same line resumes. Exit 0 recorded (and the
    table written when `--table` is given; a test file left out of it is named on stderr), 3 the wall ceiling was hit
    (the partial checkpoint is kept), 2 the recording could not start or the table could not be written (the reason is
    printed). `try` exits 0 when every test file the branch adds or changes was recorded whole, or there is none, 1 when
    a row was refused, 3 and 2 as above."""
    import argparse

    import yaml

    ap = argparse.ArgumentParser(prog="python -m seldon.core.gate_reach")
    sub = ap.add_subparsers(dest="cmd", required=True)
    rp = sub.add_parser("record")
    rp.add_argument("tree", type=Path)
    rp.add_argument("out", type=Path)
    rp.add_argument("--table", type=Path, default=None)
    rp.add_argument("--primary", type=Path, default=None)
    rp.add_argument("--env-primary", type=Path, default=None)
    rp.add_argument("--config", type=Path, default=None)
    rp.add_argument("--interpreter", default=None,
                    help="the units' interpreter; default the config's dispatch.stations.interpreter, else this one")
    rp.add_argument("--only", nargs="*")
    rp.add_argument("--previous", type=Path, default=None,
                    help="SEL-268: the table this one replaces, whose pairs a faster run dropped from unchanged code "
                         "are carried; default the checkout's committed table, as the scheduled run does")
    rp.add_argument("--no-carry", action="store_true", help="SEL-268: carry nothing from a previous table")
    tp = sub.add_parser("try")
    tp.add_argument("tree", type=Path)
    tp.add_argument("--base", default="main")
    tp.add_argument("--primary", type=Path, default=None, help="default $SELDON_PRIMARY_CHECKOUT")
    tp.set_defaults(config=None, interpreter=None)
    a = ap.parse_args(argv)
    tree = a.tree.resolve()
    conf = yaml.safe_load((a.config or tree / "seldon.yaml").read_text(encoding="utf-8")) or {}
    cmap = load_map_config(((conf.get("dispatch") or {}).get("gate") or {}).get("coverage_map"))
    if cmap is None or "record" not in cmap:
        raise SystemExit("dispatch.gate.coverage_map.record is not declared: nothing says how to record")
    from seldon.core import stations as Q
    interpreter = Q.resolve_interpreter(
        a.interpreter or ((conf.get("dispatch") or {}).get("stations") or {}).get("interpreter"), tree)
    if a.cmd == "try":
        primary = a.primary or (Path(p) if (p := os.environ.get(WT.PRIMARY_CHECKOUT_ENV)) else None)
        try:
            tried = try_changed(tree, cmap, a.base, primary=primary, env_primary=primary or tree, interpreter=interpreter)
        except RecordError as exc:
            print(f"reach try: NOT tried: {exc}", file=sys.stderr)
            return 2
        for u, said in tried["refused"].items():
            print(f"reach try: REFUSED {u}: {said}", file=sys.stderr)
        print(f"reach try: {len(tried['tried'])} added or changed test file(s) recorded, {len(tried['refused'])} refused"
              + (f"; their tests did not all pass alone: {tried['failing_tests']}" if tried["failing_tests"] else ""))
        return 1 if tried["refused"] else (3 if tried["ceiling"] else 0)
    try:
        got = record(tree, a.out, cmap["record"], cmap["copies"], primary=a.primary,
                     env_primary=(a.env_primary or tree), only=a.only, interpreter=interpreter)
    except RecordError as exc:
        print(f"reach record: NOT recorded: {exc}", file=sys.stderr)
        return 2
    if got["ceiling"]:
        return 3
    if a.table:
        previous = None
        prev_path = None if a.no_carry else (a.previous or tree / cmap["table"])
        if prev_path is not None and prev_path.is_file():
            try:
                previous = read_table(prev_path)
            except ReachTableError as exc:
                print(f"reach record: the previous table is not read, nothing is carried: {exc}", file=sys.stderr)
        try:
            t = table_from_checkpoint(a.out / CHECKPOINT, a.table, units=got["units"], commit=got["commit"],
                                      rcfg=cmap["record"], copies=cmap["copies"],
                                      source=f"seldon.core.gate_reach.record (row format {ROW_FORMAT}), by hand",
                                      previous=previous, tree=tree)
        except RecordError as exc:
            print(f"reach record: table NOT written: {exc}", file=sys.stderr)
            return 2
        print(f"reach record: {len(t.units)} units, {len(t.by_func)} (file, function) rows, commit {t.commit[:10]}; "
              f"{t.carried_pairs} pair(s) carried; written {a.table}")
        for u, why in t.refused_rows.items():
            print(f"reach record: left out of the table, its row was refused: {u}: {why}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(_main())
