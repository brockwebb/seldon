"""SEL-215 Part A step 2, zero tokens: every ceiling in seconds in tests/ that bounds a wait on a real process.

Read-only, by `ast`. A ceiling is one of:
  - `timeout=<v>` passed to any call (subprocess.run/check_output/communicate, Popen.wait, Thread.join, a queue get,
    a helper such as `_wait(..., timeout=90)`);
  - a positional seconds argument to `.join(<v>)` / `.wait(<v>)` (a thread joined or a process waited with a bound);
  - a deadline `time.monotonic() + <v>` / `time.time() + <v>` (a poll with a ceiling);
  - a module-level constant whose name says it is a bound (`CEILING`, `TIMEOUT`, `DEADLINE`, `_WAIT_S`), and a
    function parameter of such a name with a numeric default (the helper's default ceiling);
  - a keyword argument or dict entry whose name says it is a bound (`ceiling_s`, `timeout_s`, `wall_ceiling_s`,
    `unit_timeout_s`, `wait_s`: the scaffold's stub sessions and the subjects' own configured bounds).
Names that say a bound match `ceiling|timeout|deadline|settle_s|wait_s|gone_s`, case-insensitive.
`time.sleep` is a delay, not a ceiling, and is not listed.

Each site is attributed to its enclosing function. A test "carries" a ceiling when the ceiling sits in its own body
or in a function of the same file it calls (transitively), or in a `dispatch_scaffold` function it calls by name.
The class of each test is SEL-188R's (`docs/evidence/sel188/data/all.json`, `cls`: R1/R2 rule, W/W-adapter wiring);
a test outside SEL-188R's 103 scaffold files has no class ("-").

    python docs/evidence/test_ceilings/tools/ceilings.py <tests dir> <sel188 all.json> > out.md
"""
import ast
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

BOUND_NAME = re.compile(r"(ceiling|timeout|deadline|settle_s$|wait_s$|gone_s$)", re.I)
PROCESS_HINT = ("subprocess", "Popen", "dispatch_scaffold", "threading", "multiprocessing", "os.kill", "signal")


def num(node, consts):
    """A node's value in seconds when it is a literal, a negated literal, a known constant or simple arithmetic."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    if isinstance(node, ast.Name) and node.id in consts:
        return consts[node.id]
    if isinstance(node, ast.Attribute) and node.attr in consts:
        return consts[node.attr]
    if isinstance(node, ast.BinOp):
        a, b = num(node.left, consts), num(node.right, consts)
        if a is not None and b is not None:
            if isinstance(node.op, ast.Mult):
                return a * b
            if isinstance(node.op, ast.Add):
                return a + b
            if isinstance(node.op, ast.Sub):
                return a - b
            if isinstance(node.op, ast.Div) and b:
                return a / b
    return None


def callee(node):
    f = node.func
    if isinstance(f, ast.Attribute):
        base = f.value
        prefix = base.id + "." if isinstance(base, ast.Name) else ""
        return prefix + f.attr
    if isinstance(f, ast.Name):
        return f.id
    return "?"


def scan_file(path: Path, scaffold_consts: dict):
    src = path.read_text(encoding="utf-8")
    tree = ast.parse(src)
    consts = dict(scaffold_consts)
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            v = num(node.value, consts)
            if v is not None:
                consts[node.targets[0].id] = v
    sites = []  # (func, line, value, text, kind)
    calls = defaultdict(set)  # func -> names called
    funcs = {}

    def text(node):
        return ast.get_source_segment(src, node) or ""

    def visit(node, func):
        for child in ast.iter_child_nodes(node):
            f = func
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                f = child.name if func is None else func  # nested defs belong to the outer test
                if func is None:
                    funcs[child.name] = child
                for a, d in zip(child.args.args[len(child.args.args) - len(child.args.defaults):], child.args.defaults):
                    if BOUND_NAME.search(a.arg):
                        v = num(d, consts)
                        if v is not None:
                            sites.append((f, child.lineno, v, f"def {child.name}(... {a.arg}={text(d)})", "default"))
                for a, d in zip(child.args.kwonlyargs, child.args.kw_defaults):
                    if d is not None and BOUND_NAME.search(a.arg):
                        v = num(d, consts)
                        if v is not None:
                            sites.append((f, child.lineno, v, f"def {child.name}(... {a.arg}={text(d)})", "default"))
            if isinstance(child, ast.Call):
                name = callee(child)
                if f is not None:
                    calls[f].add(name.split(".")[-1])
                for kw in child.keywords:
                    if kw.arg and BOUND_NAME.search(kw.arg):
                        v = num(kw.value, consts)
                        sites.append((f, child.lineno, v, f"{name}(... {kw.arg}={text(kw.value)})", "call"))
                if name.split(".")[-1] in ("join", "wait") and child.args and not child.keywords:
                    v = num(child.args[0], consts)
                    if v is not None:
                        sites.append((f, child.lineno, v, f"{name}({text(child.args[0])})", "call"))
            if isinstance(child, ast.BinOp) and isinstance(child.op, ast.Add) and isinstance(child.left, ast.Call):
                if callee(child.left) in ("time.monotonic", "time.time", "monotonic"):
                    v = num(child.right, consts)
                    sites.append((f, child.lineno, v, text(child)[:80], "deadline"))
            if isinstance(child, ast.Dict):
                for k, v in zip(child.keys, child.values):
                    if isinstance(k, ast.Constant) and isinstance(k.value, str) and BOUND_NAME.search(k.value):
                        sites.append((f, child.lineno, num(v, consts), f"{{'{k.value}': {text(v)}}}", "dict"))
            if f is None and isinstance(child, ast.Assign) and len(child.targets) == 1 \
                    and isinstance(child.targets[0], ast.Name) and BOUND_NAME.search(child.targets[0].id):
                v = num(child.value, consts)
                if v is not None:
                    sites.append((None, child.lineno, v, f"{child.targets[0].id} = {text(child.value)}", "constant"))
            visit(child, f)

    visit(tree, None)
    return src, consts, sites, calls, funcs


def main() -> int:
    tests_dir, sel188 = Path(sys.argv[1]), Path(sys.argv[2])
    classes = {}
    for row in json.loads(sel188.read_text()):
        classes[(row["file"], row["function"].split("[")[0])] = row["cls"]
    _, scaffold_consts, scaffold_sites, scaffold_calls, _ = scan_file(tests_dir / "dispatch_scaffold.py", {})
    scaffold_bound = {f for f, *_ in scaffold_sites if f}
    # scaffold functions that reach a bound one, transitively
    changed = True
    while changed:
        changed = False
        for f, cs in scaffold_calls.items():
            if f not in scaffold_bound and cs & scaffold_bound:
                scaffold_bound.add(f)
                changed = True

    rows = []
    carriers = {}  # (file, test) -> sorted ceiling values
    files_with = 0
    for path in sorted(tests_dir.glob("*.py")):
        src, consts, sites, calls, funcs = scan_file(path, scaffold_consts if path.name != "dispatch_scaffold.py" else {})
        real = any(h in src for h in PROCESS_HINT)
        if not sites and not (calls and any(c & scaffold_bound for c in calls.values())):
            continue
        if sites:
            files_with += 1
        bound_funcs = defaultdict(list)
        module_values = []
        for f, line, v, t, kind in sites:
            rows.append((path.name, f or "(module)", line, v, t, kind, real))
            if f:
                bound_funcs[f].append(v)
            else:
                module_values.append(v)
        reach = {f: set(vs) for f, vs in bound_funcs.items()}
        changed = True
        while changed:
            changed = False
            for f, cs in calls.items():
                for c in cs:
                    if c in reach and c != f:
                        before = len(reach.get(f, set()))
                        reach.setdefault(f, set()).update(reach[c])
                        if len(reach[f]) != before:
                            changed = True
        for f in funcs:
            if not f.startswith("test"):
                continue
            vals = set(reach.get(f, set()))
            via_scaffold = calls.get(f, set()) & scaffold_bound
            if via_scaffold:
                vals.add("scaffold:" + ",".join(sorted(via_scaffold)))
            if vals:
                carriers[(path.name, f)] = vals

    print("# Ceilings in seconds in tests/ that bound a wait on a real process\n")
    print(f"Generated by `docs/evidence/test_ceilings/tools/ceilings.py` (zero tokens, `ast`). Sites: {len(rows)} in "
          f"{files_with} files (including `dispatch_scaffold.py`). A value `None` is an expression the scanner could "
          "not reduce to a number; its text is shown.\n")
    by_cls = defaultdict(int)
    for k in carriers:
        by_cls[classes.get(k, "-")] += 1
    print(f"**Test functions that carry one:** {len(carriers)} (by their own body, a same-file helper they call, or a "
          f"`dispatch_scaffold` helper with a ceiling they call by name). By SEL-188R class: "
          + ", ".join(f"{c} {n}" for c, n in sorted(by_cls.items())) + ". (`-` = not in SEL-188R's scaffold files; "
          "R1/R2 = a rule claim, W/W-adapter = wiring.)\n")
    print("## Every site\n")
    print("| file | function | line | seconds | text | kind | file starts processes/threads |")
    print("|---|---|---|---|---|---|---|")
    for f, fn, line, v, t, kind, real in rows:
        vs = "None" if v is None else (f"{v:g}")
        t = t.replace("|", "\\|").replace("\n", " ")
        print(f"| `{f}` | `{fn}` | {line} | {vs} | `{t[:90]}` | {kind} | {'yes' if real else 'no'} |")
    print("\n## Every test that carries one\n")
    print("| file | test | SEL-188R class | ceilings it reaches (s) |")
    print("|---|---|---|---|")
    for (f, t), vs in sorted(carriers.items()):
        nums = sorted(x for x in vs if isinstance(x, float))
        other = sorted("expr" if x is None else x for x in vs if not isinstance(x, float))
        shown = ", ".join(f"{x:g}" for x in nums) + ((" ; " if nums else "") + "; ".join(other) if other else "")
        print(f"| `{f}` | `{t}` | {classes.get((f, t), '-')} | {shown} |")
    json.dump({f"{f}::{t}": sorted(str(x) for x in vs) for (f, t), vs in carriers.items()},
              open(Path(__file__).resolve().parent.parent / "ceilings_by_test.json", "w"), indent=0, sort_keys=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
