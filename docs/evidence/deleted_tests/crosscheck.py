"""A second reading of the same merges with no parser: names on `-def test...` lines of the diff that are on no `+` line.

It should name what count.py calls removed or renamed, and nothing else. Prints each difference, then the hand sample:
five rows count.py made and five merges that touch a test file and got no row (fixed seed).

Usage: PYTHONPATH=. python docs/evidence/deleted_tests/crosscheck.py <GitHub dir>
"""
import csv
import random
import re
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import count as C                                                   # noqa: E402

DEF = re.compile(r"^([+-])\s*(?:async\s+)?def (test\w*)")


def by_lines(job):
    """{commit: names removed}, and the commits that touch a test file, from one `git diff-tree -p --stdin`."""
    repo, items = job
    pairs = list(dict.fromkeys((old, new) for _, old, new, how, _ in items if how))
    said = subprocess.run(["git", "-C", str(repo), "diff-tree", "--stdin", "-r", "-p", "-U0", "--no-renames", "--always",
                           "--", "*.py"], input="".join(f"{n} {o}\n" for o, n in pairs), capture_output=True,
                          text=True, errors="replace", check=True).stdout
    names, touched, i, test_file = {}, set(), -1, False
    gone, new = set(), set()
    for ln in said.splitlines():
        if i + 1 < len(pairs) and ln.split(" ")[0] == pairs[i + 1][1]:
            if i >= 0:
                names[pairs[i][1][:10]] = gone - new
            i, gone, new, test_file = i + 1, set(), set(), False
        elif ln.startswith("diff --git "):
            test_file = bool(C.TEST_FILE.search(ln.split(" b/")[-1]))
            if test_file:
                touched.add(pairs[i][1][:10])
        elif test_file and (m := DEF.match(ln)):
            (gone if m[1] == "-" else new).add(m[2])
    if i >= 0:
        names[pairs[i][1][:10]] = gone - new
    return repo.name, names, touched


def main():
    rows = list(csv.DictReader((C.HERE / "rows.csv").open()))
    mine = defaultdict(set)
    for r in rows:
        if r["kind"] in ("removed", "renamed"):
            mine[r["repo"], r["commit"]].add(r["test"].split(".")[-1])
    repos = [Path(sys.argv[1]) / r for r in C.REPOS]
    both = a_only = b_only = 0
    quiet = []
    has_row = {(r["repo"], r["commit"]) for r in rows}
    with ProcessPoolExecutor(8) as pool:
        jobs = [(repo, items[i:i + C.CHUNK]) for repo, items in zip(repos, pool.map(C.landed, repos))
                for i in range(0, len(items), C.CHUNK)]
        for name, names, touched in pool.map(by_lines, jobs):
            for commit, lines in names.items():
                parsed = mine.get((name, commit), set())
                both += len(lines & parsed)
                a_only += len(parsed - lines)
                b_only += len(lines - parsed)
                if lines != parsed:
                    print(name, commit, "count.py alone:", sorted(parsed - lines), "| lines alone:", sorted(lines - parsed))
            quiet += [(name, c) for c in sorted(touched) if (name, c) not in has_row]
    print(f"names both ways: {both}; count.py alone: {a_only}; lines alone: {b_only}; "
          f"merges that touch a test file and got no row: {len(quiet)}")
    pick = random.Random(362)
    print("\nFive rows:")
    for r in pick.sample([r for r in rows if r["kind"] != "no range"], 5):
        print("  ", r["repo"], r["before"], r["commit"], r["kind"], r["file"], r["test"], r["note"])
    print("Five merges with no row:", *pick.sample(sorted(quiet), 5), sep="\n   ")


if __name__ == "__main__":
    main()
