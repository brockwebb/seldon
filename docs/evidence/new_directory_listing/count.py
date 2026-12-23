"""SEL-279 item 2: on the last 20 first-parent commits of main that added a code file, what each listing rule selects."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, ".")
from seldon.core import gate_reach as GR  # noqa: E402


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout


def anc(path):
    parts = path.split("/")
    return ["/".join(parts[:i]) for i in range(len(parts) - 1, 0, -1)]


def at(rev, d):
    return bool(git("ls-tree", "-d", "--name-only", rev, d).strip())


t = GR.read_table(Path("state/reach_table.json.gz"))
print("table commit", t.commit, "units", len(t.units), "listed dirs", len(t.lists))
print("code dirs listed:", {d: len(u) for d, u in sorted(t.lists.items()) if d.split("/")[0] in t.code_roots})
n = 0
tot = [0, 0, 0]
for sha in git("log", "--first-parent", "--format=%H", "main").split():
    added = [p for p in git("diff", "--name-only", "--no-renames", "--diff-filter=AD", f"{sha}^1", sha).split("\n")
             if p and t.is_code(p) and not t.in_test_roots(p)]
    if not added:
        continue
    n += 1
    par, near, every = set(), set(), set()
    for p in added:
        a = anc(p)
        par |= t.lists.get(a[0], set()) if a else set()
        d = next((x for x in a if at(t.commit, x)), None)
        near |= t.lists.get(d, set()) if d else set()
        for x in a:
            every |= t.lists.get(x, set())
    print(n, sha[:10], "files", len(added), "parent", len(par), "nearest", len(near), "every", len(every), added[:2])
    for i, s in enumerate((par, near, every)):
        tot[i] += len(s)
    if n == 20:
        break
print("totals parent/nearest/every", tot, "over", n)
