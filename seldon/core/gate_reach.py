"""SEL-171 (AD-034 ADDENDUM 32, amending AD-034-R30 to R32): the reach table, and the tests a code change reaches.

The table is a record of what each test file executed and read, built by running the tests: one pytest process per
test file, coverage.py measuring that process and every Python descendant, each executed line mapped to the innermost
function whose body holds it (`<module>` for a line outside every function body). It is SEL-169's recorder
(`docs/evidence/sel163/tools/reach_run.py`), and its method is Ekstazi's (Gligoric 2015) at NameRTS's grain (Wang,
Pradel and Liu 2026), as `docs/design/2026-12-06_SEL-169_how_the_field_selects_tests_for_a_code_change_and_what_
seldons_suite_measured.md` sections 5 and 7 set out. This module reads the table and answers, for one change, which
test files it reaches. `seldon.core.gate_plan.plan` calls it when a project names a table in
`dispatch.gate.coverage_map`; with `none` (the default) nothing here runs.

Selection (note section 7 (a); the addendum's R30 as amended):

- a changed line inside a function selects the test files that executed that function. A function the file did not
  define when the table was recorded has no row yet: it selects every test file that ran the module's import-time
  block (the table cannot describe code it never saw);
- a changed line outside every function selects by the names its statement binds: the test files that executed a
  function loading one of them, in the same file or a file importing it, and the importers of a file whose
  module-level code loads one (NameRTS's global nodes). A statement with an import-time side effect (a bare call, a
  `__future__` import) selects every test file that ran the module's import-time block. Any module-level change also
  runs the cheapest test file that ran that block, so a broken import is seen;
- blank and comment lines select nothing;
- a declared `source_readers` test file is selected when a module it reads as text changes (note section 7 (d));
- a non-code path no slice names selects the test files whose process trees read it, or listed a directory above it.

What makes a plan full instead (`forced`, `stale`) and what the planner still adds (R31) are `gate_plan`'s.
This module imports no dispatcher module.
"""
from __future__ import annotations

import ast
import gzip
import json
import re
from pathlib import Path

from seldon.core import worktree as WT

#: The table file's format word. A table of another format is stale (the planner cannot read what it records).
TABLE_FORMAT = "seldon-reach-table/1"
#: The keys of `dispatch.gate.coverage_map` when it names a table. Every one is required: each is a statement the
#: project makes on the record (R30), and an absent one would be a silent default.
MAP_KEYS = ("table", "copies", "forced", "source_readers", "max_age_s")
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
    - `forced`: path globs whose change makes the gate full, beyond R32's own (code the recorder cannot see);
    - `source_readers`: `{test file: [source path globs]}`, test files that read code as text (`inspect.getsource`)
      and so must run when that code changes;
    - `max_age_s`: how much older than the branch's fork the table's recorded commit may be (committer dates)."""
    if value is None or value == "none":
        return None
    if not isinstance(value, dict):
        raise ReachConfigError(f"dispatch.gate.coverage_map must be `none` or a mapping with keys {list(MAP_KEYS)}, "
                               f"got {value!r}")
    unknown = sorted(set(value) - set(MAP_KEYS))
    missing = [k for k in MAP_KEYS if k not in value]
    if unknown or missing:
        raise ReachConfigError(f"dispatch.gate.coverage_map: unknown key(s) {unknown}, missing key(s) {missing}; "
                               f"the keys are {list(MAP_KEYS)} and each is required (AD-034-R30 as amended)")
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
    age = value["max_age_s"]
    if isinstance(age, bool) or not isinstance(age, (int, float)) or age <= 0:
        raise ReachConfigError(f"dispatch.gate.coverage_map.max_age_s must be a positive number of seconds, got {age!r}")
    out["max_age_s"] = age
    return out


# ================================================================================================ the table

def write_table(path: Path, *, commit: str, recorder: str, copies: dict, code_roots: list, test_roots: list,
                units: dict, source: str) -> None:
    """Write a reach table. `units` is `{test file: {"reach": {file: [qualname]}, "reads": [path], "lists": [dir],
    "seconds": float}}`; `commit` is the commit the tests ran on; `code_roots` the top directories coverage measured;
    `test_roots` the directories whose test files the table recorded (a test file under them that the table does not
    hold is new, and always runs); `source` says where the rows came from."""
    doc = {"format": TABLE_FORMAT, "commit": commit, "recorder": recorder, "copies": dict(sorted(copies.items())),
           "code_roots": sorted(code_roots), "test_roots": sorted(test_roots), "source": source,
           "units": {u: {"reach": {f: sorted(q) for f, q in sorted((r.get("reach") or {}).items())},
                         "reads": sorted(r.get("reads") or []), "lists": sorted(r.get("lists") or []),
                         "seconds": float(r.get("seconds") or 0.0)}
                     for u, r in sorted(units.items())}}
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

    def is_code(self, path: str) -> bool:
        """A Python file under a root the recorder measured: what the table can say executed."""
        return path.endswith(".py") and path.split("/", 1)[0] in self.code_roots

    def in_test_roots(self, path: str) -> bool:
        return any(path == r or path.startswith(r.rstrip("/") + "/") for r in self.test_roots)

    def readers(self, path: str) -> set:
        """Test files whose process trees opened `path` (or named it to a child), or listed a directory above it."""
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


def load(tree: Path, cmap: dict, fork: str) -> tuple:
    """`(table, stale)`: the table `cmap` names in `tree`, and the reasons it cannot be trusted for a branch forked at
    `fork` (empty when it can). Any reason makes the plan full (AD-034-R32 as amended): a missing or unreadable table;
    a table recorded on a commit that is not in the branch's history (it describes code the branch does not hold); a
    table older than the fork by more than `max_age_s`; a table recorded with another `copies` list."""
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
    anc = WT.git(tree, "merge-base", "--is-ancestor", table.commit, fork)
    if anc.returncode != 0:
        stale.append(f"coverage_map_stale: {rel} was recorded on {table.commit[:10]}, which is not in the branch's "
                     f"history at {fork[:10]}")
    else:
        t_table, t_fork = _commit_time(tree, table.commit), _commit_time(tree, fork)
        if t_table is None or t_fork is None:
            stale.append(f"coverage_map_stale: the commit dates of {table.commit[:10]} and {fork[:10]} cannot be read")
        elif t_fork - t_table > cmap["max_age_s"]:
            stale.append(f"coverage_map_stale: {rel} was recorded on {table.commit[:10]}, {t_fork - t_table} s before "
                         f"the fork {fork[:10]}; max_age_s is {cmap['max_age_s']}")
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


def changed_lines(tree: Path, fork: str, path: str) -> dict:
    """What a `.py` change touches, from `git diff -U0 <fork> -- <path>` (the working tree against the fork, so a
    session's uncommitted lines count): `quals` (the functions whose span holds a changed line; `<module>` for a line
    outside every function), `names` and `side_effect` for the module-level lines, `skipped` (blank and comment lines),
    and the old and new source."""
    tree = Path(tree)
    diff = WT.git(tree, "diff", "-U0", "--no-renames", "--no-ext-diff", fork, "--", path).stdout
    old_src = _show(tree, fork, path)
    f = tree / path
    new_src = f.read_text(encoding="utf-8", errors="replace") if f.is_file() else None
    sides = []
    for src in (old_src, new_src):
        sides.append((src, spans(src), (src or "").splitlines()))
    quals, names, side, skipped = set(), set(), False, 0
    for line in diff.splitlines():
        m = _HUNK.match(line)
        if not m:
            continue
        o, ol, n, nl = int(m.group(1)), int(m.group(2) or 1), int(m.group(3)), int(m.group(4) or 1)
        for (src, sp, lines), rng in ((sides[0], range(o, o + ol)), (sides[1], range(n, n + nl))):
            for i in rng:
                if not (0 < i <= len(lines)):
                    continue
                text = lines[i - 1].strip()
                if not text or text.startswith("#"):
                    skipped += 1
                    continue
                q = qual_at(sp, i)
                quals.add(q)
                if q == "<module>":
                    nm, se = module_names(src, i)
                    names |= nm
                    side = side or se
    return {"quals": quals, "names": names, "side_effect": side, "skipped": skipped}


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
    for f in sorted(table.files):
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
        elif (q in _defined_at(tree, fork, path, state.setdefault("defined", {}))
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
    for t, globs in cmap["source_readers"].items():
        if any(_match(path, g) for g in globs):
            tests.add(t)
            by.append("source_reader")
    return {"tests": tests, "by": sorted(set(by)), "widened": widened, "skipped": det["skipped"]}


def _match(path: str, glob: str) -> bool:
    from seldon.core.gate_plan import glob_match
    return glob_match(path, glob)
