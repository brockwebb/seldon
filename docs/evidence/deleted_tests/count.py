"""What did each merged task branch do to the tests: functions removed, skip/xfail marks added, conftest.py edited?

Read only. For every `dispatch_finished` since SINCE that landed, in every repository of the registry, the merge's own range is
old main -> new main as main's reflog holds it (the dispatcher merges by fast-forward, so no merge commit shows it). Where the
reflog has expired, the range starts at the newer of the launch's base and the landed merge before it. That can take in a
commit someone else made between, and never leaves one of the branch's own out; `--check` compares the two ways where both
can be read. Python test files (`test_*.py`, `*_test.py`, `conftest.py`) are parsed with `ast` on both sides and compared over the whole merge.

A test function that is gone from its file is:
  moved     the same name was added in another test file of the same merge
  renamed   a test added in the same merge has the same body, or a body RENAMED_AT alike (difflib ratio)
  removed   neither
"Named" is whether the task file (with its addenda) or the RESULT holds the function's name or its file's name, as text. It
is a first sort: the rows it leaves unnamed are read by hand.

Usage: PYTHONPATH=. python docs/evidence/deleted_tests/count.py <GitHub dir> [--check]
-> rows.csv beside this file, totals on stdout; with --check, the comparison alone
"""
import ast
import csv
import difflib
import functools
import re
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from seldon.core.events import read_events
from seldon.core.stations import finish_landed

HERE = Path(__file__).resolve().parent
SINCE = "2026-11-01"
RENAMED_AT = 0.7            # judged on the hand sample: below it, pairs were different tests
REPOS = ("seldon", "factory", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "critical-thinking-ai", "icsp_notebook",
         "arnold", "aacps-ai-policy", "red-green-button", "slosh-pipe")
TEST_FILE = re.compile(r"(^|/)(test_[^/]*|[^/]*_test|conftest)\.py$")
SKIPS = {"skip", "skipif", "xfail", "importorskip", "skipIf", "skipUnless", "expectedFailure", "skipTest", "SkipTest"}
SKIP_OWNERS = {"pytest", "mark", "unittest", "self", "case"}    # `x.skip` of anything else is not a skip mark
CHUNK = 60                  # merges per job, so that factory's 1,344 are not one process's work


@functools.lru_cache(maxsize=4096)
def _text(key):
    return ast.unparse(ast.Module(body=list(key), type_ignores=[]))


def body(nodes) -> str:
    return _text(tuple(nodes))


class Blobs:
    """`git cat-file --batch`: one process for every file read."""
    def __init__(self, repo):
        self.p = subprocess.Popen(["git", "-C", str(repo), "cat-file", "--batch"], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE)

    def get(self, spec: str) -> str | None:
        self.p.stdin.write(spec.encode() + b"\n")
        self.p.stdin.flush()
        head = self.p.stdout.readline().split()
        if head[-1] == b"missing":
            return None
        data = self.p.stdout.read(int(head[2]))
        self.p.stdout.read(1)
        return data.decode("utf-8", "replace")


def git(repo, *args) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, errors="replace").stdout


def reading(text: str | None):
    """{qualified test name: (body dump, Counter of skip words)}, with '' for the module's own level."""
    if text is None:
        return {}
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return None
    out = {}

    def skips(node, stop=()) -> Counter:
        c, todo = Counter(), [node]
        while todo:
            n = todo.pop()
            if n is not node and n in stop:
                continue
            word = None
            if isinstance(n, ast.Attribute):
                owner = n.value.attr if isinstance(n.value, ast.Attribute) else getattr(n.value, "id", None)
                word = n.attr if owner in SKIP_OWNERS else None
            elif isinstance(n, ast.Name) and n.id not in ("skip", "xfail"):
                word = n.id
            if word in SKIPS:
                c[word + ("" if n in sure else "?")] += 1
            todo += list(ast.iter_child_nodes(n))
        return c

    # A skip that always acts, and every xfail: a plain mark, or a bare `pytest.skip(...)` statement of the test's own
    # body. Written without "?"; a condition (`skipif`, `importorskip`, a skip under an `if` or `except`) carries it.
    sure = {m for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module))
            for x in list(getattr(n, "decorator_list", [])) + [b.value for b in n.body
                                                               if isinstance(b, (ast.Expr, ast.Assign))]
            for m in ast.walk(x) if isinstance(m, ast.Attribute) and m.attr in ("skip", "xfail", "expectedFailure")}
    sure |= {m for m in ast.walk(tree) if isinstance(m, ast.Attribute) and m.attr == "xfail"}
    found = []

    def walk(body, prefix):
        for n in body:
            if isinstance(n, ast.ClassDef):
                walk(n.body, prefix + n.name + ".")
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test"):
                found.append(n)
                out[prefix + n.name] = (n.body, skips(n))
    walk(tree.body, "")
    out[""] = ([], skips(tree, stop=set(found)))
    return out


def landed(repo):
    """This repository's landed finishes since SINCE, in time order, each with its range: [(event, old, new, how, other)].
    `other` is the start the second way gives, for --check."""
    shas = git(repo, "reflog", "show", "--format=%H", "main").split()
    before = {s: shas[i + 1] for i, s in reversed(list(enumerate(shas[:-1])))}
    depth = {s: i for i, s in enumerate(git(repo, "rev-list", "--topo-order", "main").split())}    # 0 is the newest
    fins = [e for e in read_events(repo) if e["event_type"] == "dispatch_finished" and finish_landed(e["payload"])]
    tips = sorted(depth[s] for s in {e["payload"]["merge"]["commit"] for e in fins} if s in depth)
    out = []
    for e in fins:
        if e["timestamp"] < SINCE:
            continue
        new, base = e["payload"]["merge"]["commit"], e["payload"].get("base")
        starts = [d for d in (depth.get(base), next((t for t in tips if t > depth.get(new, 1 << 60)), None)) if d is not None]
        by_depth = {d: s for s, d in depth.items()} if not out else by_depth  # noqa: F821 - built once
        walk = by_depth[min(starts)] if starts and new in depth else None
        out.append((e, before.get(new) or walk, new, "reflog" if new in before else "walk" if walk else None, walk))
    return out


def tests_of(repo, pairs) -> dict:
    """{(old, new): [(status, test file)]}, read by one `git diff-tree --stdin`: a process per merge took two minutes on a
    busy machine. A line `<new> <old>` compares the two trees, and the answer is headed by `<new>`."""
    pairs = list(dict.fromkeys(pairs))
    said = subprocess.run(["git", "-C", str(repo), "diff-tree", "--stdin", "-r", "--no-renames", "--name-status", "--always",
                           "--", "*.py"], input="".join(f"{new} {old}\n" for old, new in pairs), capture_output=True,
                          text=True, errors="replace", check=True).stdout
    out, i = {}, -1
    for ln in said.splitlines():
        if "\t" not in ln:
            i += 1
            assert ln.split()[0] == pairs[i][1], (ln, pairs[i])
            out[pairs[i]] = []
        elif TEST_FILE.search(ln.split("\t")[1]):
            out[pairs[i]].append(tuple(ln.split("\t")))
    assert len(out) == len(pairs), (repo, len(out), len(pairs))
    return out


def check(job):
    """Where the reflog knows the range, do both ways name the same test files?"""
    repo, items = job
    both = [(old, walk, new) for _, old, new, how, walk in items if how == "reflog" and walk]
    got = tests_of(repo, [(o, n) for o, _, n in both] + [(w, n) for _, w, n in both])
    return repo.name, len(both), [new[:10] for old, walk, new in both if got[old, new] != got[walk, new]]


def run(job):
    repo, items = job
    name = repo.name
    blobs, rows, tally = Blobs(repo), [], Counter()
    changed = tests_of(repo, [(old, new) for _, old, new, how, _ in items if how])
    folder = git(repo, "ls-tree", "--name-only", "main", "cc_tasks/").splitlines()
    for e, old, new, how, _ in items:
        p = e["payload"]
        tally["merges"] += 1
        tally[f"range by {how}"] += 1
        if how is None:
            rows.append({"repo": name, "kind": "no range", "commit": new[:10], "task": p.get("source_file")})
            continue
        tests = changed[old, new]
        if not tests:
            continue
        tally["merges that touch a test file"] += 1
        sides = {f: (reading(blobs.get(f"{old}:{f}")), reading(blobs.get(f"{new}:{f}"))) for _, f in tests}
        stem = Path(p.get("source_file") or "none").stem
        spec = "\n".join(blobs.get(f"{new}:{f}") or "" for f in folder
                         if Path(f).stem == stem or Path(f).stem.startswith(stem + "_ADDENDUM"))
        result = blobs.get(f"{new}:{p.get('result_path') or 'none'}") or ""

        def add(kind, f, fn, note=""):
            tally[kind] += 1
            bare = fn.split(".")[-1]

            def named(text):
                return "function" if bare and bare in text else "file" if Path(f).stem in text else "no"
            rows.append({"repo": name, "merged": e["timestamp"][:10], "commit": new[:10], "before": old[:10], "task": stem,
                         "kind": kind, "file": f, "test": fn, "in_task": named(spec), "in_result": named(result),
                         "note": note})

        added = {(f, fn): v for f, (a, b) in sides.items() if a is not None and b
                 for fn, v in b.items() if fn and fn not in a}
        for st, f in tests:
            a, b = sides[f]
            if a is None or b is None:
                add("not parsed", f, "")
                continue
            if f.endswith("conftest.py"):
                add({"A": "conftest added", "D": "conftest deleted"}.get(st, "conftest edited"), f, "")
            for fn, (nodes, _) in a.items():
                if not fn or fn in b:
                    continue
                bare = fn.split(".")[-1]
                same = next((k for k in added if k[1].split(".")[-1] == bare), None)
                if same:
                    add("moved", f, fn, "::".join(same))
                    continue
                best, at = 0.0, None
                for k, v in added.items():
                    r = 1.0 if body(v[0]) == body(nodes) else 0.0
                    if not r:
                        m = difflib.SequenceMatcher(None, body(nodes), body(v[0]), autojunk=False)
                        if m.real_quick_ratio() > max(best, 0.3) and m.quick_ratio() > max(best, 0.3):
                            r = m.ratio()
                    if r > best:
                        best, at = r, k
                add("renamed" if best >= RENAMED_AT else "removed", f, fn,
                    f"{best:.2f} {'::'.join(at)}" if at else "")
            for fn, (_, sk) in b.items():
                more = sk - (a[fn][1] if fn in a else Counter())
                if more:
                    where = "module or helper" if not fn else "test there before" if fn in a else "new test"
                    if not fn and st == "A":
                        where = "new file"
                    always = any(not k.endswith("?") for k in more)
                    add(f"{'always' if always else 'conditional'} skip added: {where}", f, fn, " ".join(sorted(more)))
    return name, tally, rows


def main():
    t = time.time()
    with ProcessPoolExecutor(8) as pool:
        repos = [Path(sys.argv[1]) / r for r in REPOS]
        jobs = [(repo, items[i:i + CHUNK]) for repo, items in zip(repos, pool.map(landed, repos))
                for i in range(0, len(items), CHUNK)]
        if "--check" in sys.argv:
            got = list(pool.map(check, jobs))
            print("both ways read:", sum(n for _, n, _ in got), "| differ in the test files they name:",
                  [(r, c) for r, _, d in got for c in d])
            return
        done = list(pool.map(run, jobs))
    rows = [r for d in done for r in d[2]]
    cols = ["repo", "merged", "commit", "before", "task", "kind", "file", "test", "in_task", "in_result", "note"]
    with (HERE / "rows.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows(rows)
    total = Counter()
    each = {}
    for name, tally, _ in done:
        total += tally
        each[name] = each.get(name, Counter()) + tally
    for name, tally in each.items():
        print(name, dict(tally))
    print("ALL", dict(total))
    named = Counter((r["kind"], r["in_task"], r["in_result"]) for r in rows if "in_task" in r)
    for k, n in sorted(named.items()):
        print(f"{n:5} {k[0]:32} task: {k[1]:9} RESULT: {k[2]}")
    print(f"{time.time() - t:.0f} s", file=sys.stderr)


if __name__ == "__main__":
    main()
