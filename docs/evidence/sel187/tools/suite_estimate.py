"""SEL-187: how many scaffold projects the suite builds and how many a template can serve, from source (no run).

The task forbids a whole-suite run, so the count is static and is an estimate:
1. The files that import `make_project` from `tests.dispatch_scaffold` (by `ast`; not the other modules' own
   `make_project`).
2. Every `make_project` call site gets the options it passes (`dispatch_extra`, `track_store`, `union_store`,
   `placement`; `real_probe` never changes the template) as source text, classed:
   - `built`: the options name `tmp_path`, a secrets directory, or call a function (`_recorder(tmp_path, ...)`), which
     `template_covers` sends to the build;
   - `one-off`: the options name an argument of the enclosing function (a parametrized value), so each test has its
     own options and its first call per process pays the template's build;
   - `repeat:<text>`: constant options, shared by every call with the same text.
3. To a fixed point, every function that calls one of those functions or takes one as a fixture argument inherits its
   call sites. Each test's call sites are multiplied by its collected count (`pytest --collect-only -q`).
4. Per process, the first call with a given `repeat` key pays the template's build; a call inside a loop counts once
   (a floor).

Usage: python suite_estimate.py <tree>   (prints per file, then TOTAL lines)
"""
import ast
import collections
import re
import subprocess
import sys
from pathlib import Path

tree = Path(sys.argv[1])
files = []
for f in sorted((tree / "tests").glob("test_*.py")):
    for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
        if (isinstance(node, ast.ImportFrom) and node.module == "tests.dispatch_scaffold"
                and any(a.name in ("make_project", "*") for a in node.names)) or (
                isinstance(node, ast.ImportFrom) and node.module == "tests"
                and any(a.name == "dispatch_scaffold" for a in node.names)) or (
                isinstance(node, ast.Import) and any(a.name == "tests.dispatch_scaffold" for a in node.names)):
            files.append(f)
            break


def _is_make_project(call: ast.Call) -> bool:
    fn = call.func
    return (isinstance(fn, ast.Name) and fn.id == "make_project") or (
        isinstance(fn, ast.Attribute) and fn.attr == "make_project")


def _class(call: ast.Call, fn) -> str:
    args = {a.arg for a in fn.args.args + fn.args.kwonlyargs} - {"tmp_path"}
    parts = []
    for kw in call.keywords:
        if kw.arg in (None, "real_probe"):
            if kw.arg is None:
                return "one-off"          # **kw: options come from the caller
            continue
        text = ast.unparse(kw.value)
        names = {n.id for n in ast.walk(kw.value) if isinstance(n, ast.Name)}
        if "tmp_path" in names or "secrets" in text or any(isinstance(n, ast.Call) for n in ast.walk(kw.value)):
            return "built"
        if names & args:
            return "one-off"
        parts.append(f"{kw.arg}={text}")
    return "repeat:" + ",".join(sorted(parts))


collected = collections.Counter()
out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:randomly",
                      *[str(f.relative_to(tree)) for f in files]], cwd=tree, capture_output=True, text=True)
for line in out.stdout.splitlines():
    m = re.match(r"(tests/[^:]+)::(?:\w+::)?(\w+)", line)
    if m:
        collected[(m.group(1), m.group(2))] += 1

totals = collections.Counter()
keys_by_file = {}
rows = []
for f in files:
    mod = ast.parse(f.read_text(encoding="utf-8"))
    funcs = {n.name: n for n in ast.walk(mod) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    direct = {name: [_class(c, fn) for c in ast.walk(fn) if isinstance(c, ast.Call) and _is_make_project(c)]
              for name, fn in funcs.items() if name != "make_project"}
    sites = {k: v for k, v in direct.items() if v}
    changed = True
    while changed:
        changed = False
        for name, fn in funcs.items():
            used = [c.func.id for c in ast.walk(fn) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)
                    and c.func.id in sites and c.func.id != name]
            used += [a.arg for a in fn.args.args if a.arg in sites and a.arg != name]
            val = direct.get(name, []) + [s for u in used for s in sites[u]]
            if val and sorted(val) != sorted(sites.get(name, [])):
                sites[name] = val
                changed = True
    rel = str(f.relative_to(tree))
    c = collections.Counter()
    keys = set()
    for name, ss in sites.items():
        k = collected.get((rel, name), 0)
        if not k:
            continue
        c["tests"] += k
        for s in ss:
            c["projects"] += k
            c[s.split(":")[0]] += k
            if s.startswith("repeat:"):
                keys.add(s)
    keys_by_file[rel] = keys
    rows.append((rel, c))
    totals.update(c)

for rel, c in sorted(rows, key=lambda r: -r[1]["projects"]):
    print(f"{rel}: {c['tests']} tests, {c['projects']} projects: {c['repeat']} repeat, {c['one-off']} one-off, "
          f"{c['built']} built; {len(keys_by_file[rel])} repeat keys")
all_keys = set().union(*keys_by_file.values())
print(f"TOTAL: {len(files)} files, {totals['tests']} tests build {totals['projects']} scaffold projects "
      f"(static estimate)")
print(f"TOTAL: {totals['repeat']} with repeated options ({len(all_keys)} distinct option sets), "
      f"{totals['one-off']} one-off options, {totals['built']} built as today")
print(f"TOTAL: template builds if every file ran in one process: {len(all_keys)}; "
      f"if each file ran in its own process: {sum(len(k) for k in keys_by_file.values())}")
