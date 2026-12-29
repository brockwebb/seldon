"""SEL-363: the rule as built (`seldon.core.removed_tests`), replayed over the merges the count read.

Read only. The 78 merges of `rows.csv` that removed a test or newly skipped one that was there before, and beside them every
other landed merge that touches a test file, up to the count's last, to see what the rule reads that the count did not.
Expected (SEL-363 ADDENDUM 01): 59 of the 78 named, with 409 tests, all 7 silent merges among them with their 13 tests.

Usage: PYTHONPATH=. python docs/evidence/deleted_tests/replay.py <GitHub dir>   (8 processes; one to four minutes, by the machine's load)
-> replay.csv beside this file (one row per merge of the 78, and per other merge the rule names), totals on stdout
"""
import csv
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import count as K  # noqa: E402

from seldon.core import removed_tests as RT  # noqa: E402

HERE = Path(__file__).resolve().parent
SILENT = {"aa1e85b36b", "10bcca164c", "750cc17519", "eef09617f0", "9cc76cee72", "ead3cc8bd3", "ed502699ce"}
CHUNK = 20


def judge(job):
    repo, items = job
    out = []
    for old, new, stem in items:
        t = time.monotonic()
        try:
            rows, why = RT.unsaid(repo, old, new, f"cc_tasks/{stem}.md", f"cc_tasks/{stem}_RESULT.md"), ""
        except Exception as exc:  # noqa: BLE001 - counted below
            rows, why = [], f"{type(exc).__name__}: {exc}"[:160]
        out.append((repo.name, new[:10], stem, rows, why, time.monotonic() - t))
    return out


def main():
    root, t = Path(sys.argv[1]), time.time()
    counted = list(csv.DictReader((HERE / "rows.csv").open()))
    want = {(r["repo"], r["commit"]): (r["before"], r["task"]) for r in counted
            if r["kind"] == "removed" or r["kind"].endswith("skip added: test there before")}
    last = max(r["merged"] for r in counted if r["merged"])
    repos = [root / r for r in K.REPOS]
    with ProcessPoolExecutor(8) as pool:
        jobs, seen = [], set()
        for repo, items in zip(repos, pool.map(K.landed, repos)):
            todo = []
            for e, old, new, how, _ in items:
                key = (repo.name, new[:10])
                if not how or key in seen or key in want or e["timestamp"][:10] > last:
                    continue
                seen.add(key)
                todo.append((old, new, Path(e["payload"].get("source_file") or "none").stem))
            touched = K.tests_of(repo, [(old, new) for old, new, _ in todo]) if todo else {}
            todo = [x for x in todo if touched[x[0], x[1]]]         # the others cannot be named, and are half of all
            todo += [(b, c, s) for (r, c), (b, s) in want.items() if r == repo.name]
            jobs += [(repo, todo[i:i + CHUNK]) for i in range(0, len(todo), CHUNK)]
        done = [x for part in pool.map(judge, jobs) for x in part]
    with (HERE / "replay.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["repo", "commit", "task", "of_the_78", "unsaid_removed", "unsaid_skipped", "not_compared"])
        for repo, c, stem, rows, why, _ in sorted(done, key=lambda d: d[:3]):
            if (repo, c) in want or rows or why:
                hows = [r["how"] for r in rows]
                w.writerow([repo, c, stem, (repo, c) in want, hows.count("removed"), hows.count("skipped"), why])
    for title, part in (("the 78", [d for d in done if (d[0], d[1]) in want]),
                        ("every other merge that touches a test file", [d for d in done if (d[0], d[1]) not in want])):
        named = [d for d in part if d[3]]
        print(f"{title}: {len(part)} merges, named {len(named)} with {sum(len(d[3]) for d in named)} tests, "
              f"not compared {sum(bool(d[4]) for d in part)}")
    seven = [d for d in done if d[1] in SILENT]
    print(f"the 7 silent: named {sum(bool(d[3]) for d in seven)} with {sum(len(d[3]) for d in seven)} tests")
    secs = sorted(d[5] for d in done)
    print(f"seconds per merge: median {secs[len(secs) // 2]:.2f}, 99th percentile {secs[int(len(secs) * .99)]:.2f}, "
          f"longest {secs[-1]:.1f}")
    print(f"{time.time() - t:.0f} s", file=sys.stderr)


if __name__ == "__main__":
    main()
