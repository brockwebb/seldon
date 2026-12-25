"""SEL-297 Part A: what a merge gate's selection loses when the reach table it reads is older. No test is run.

    PYTHONPATH=. python docs/evidence/map_redrawn_where_out_of_date/tools/drift.py <scratch dir> <repo> [<commits>]

For commits on main that changed measured code (at most <commits>, default 24, evenly spaced over each repository's
tables), the test files `gate_reach.select_code` chooses from the newest table recorded before the commit (`fresh`)
are compared with those it chooses from each older table of the same row format. `lost` are the test files the fresh
table chooses and the old one does not, though it holds them (one it does not hold always runs). `age_h` is the old
table's age at the commit, by the planner's clock (committer dates). One JSON line per commit and older table.
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import replay as R  # noqa: E402

from seldon.core import gate_reach as GR  # noqa: E402


def main(scratch, repo, most=24):
    scratch = scratch / f"{repo}_drift"
    scratch.mkdir(parents=True, exist_ok=True)
    clone = scratch / repo
    if not clone.exists():
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(R.GITHUB / repo), str(clone)], check=True)
    tabs = R.tables(repo, scratch)
    order = list(tabs)
    when = {c: GR._commit_time(clone, c) for c in order}
    head = R.git(R.GITHUB / repo, "rev-parse", "main").strip()
    commits = []
    for i, b in enumerate(order[1:], 1):
        until = order[i + 1] if i + 1 < len(order) else head
        older = [a for a in order[:i] if R.FORMAT[tabs[a].recorder] == R.FORMAT[tabs[b].recorder]]
        if not older:
            continue
        for c in R.git(clone, "rev-list", "--reverse", "--no-merges", f"{b}..{until}").split():
            names = R.git(clone, "diff", "--name-only", "--no-renames", f"{c}^", c).split("\n")
            code = [p for p in names if p and tabs[b].is_code(p) and p not in tabs[b].units
                    and not Path(p).name.startswith("test_") and Path(p).name != "conftest.py"]
            if code:
                commits.append((c, b, older, code))
    step = max(1, len(commits) / most)
    picked = [commits[int(i * step)] for i in range(min(most, len(commits)))]
    print(f"{repo}: {len(commits)} commits that changed measured code, {len(picked)} replayed", file=sys.stderr)
    plain = GR.changed_lines
    for c, b, older, code in picked:
        R.git(clone, "checkout", "-q", "-f", c)
        cmap = R.config(repo, clone)
        memo = {}
        GR.changed_lines = lambda t, f, p: memo.get(p) or memo.setdefault(p, plain(t, f, p))
        every = GR.Table({**tabs[b].__dict__, "units": {}}, "")
        every.files = set().union(*(tabs[x].files for x in [b, *older]))
        index, defined = GR.name_index(every, clone), {}

        def chosen(table):
            state = {"names": index, "defined": defined}
            return set().union(*(GR.select_code(clone, f"{c}^", p, table, cmap, state)["tests"] for p in code))
        fresh = {t for t in chosen(tabs[b]) if (clone / t).is_file()}
        now = GR._commit_time(clone, c)
        for a in older:
            got = chosen(tabs[a])
            held = fresh & set(tabs[a].units)
            lost = held - got
            print(json.dumps({"repo": repo, "commit": c[:10], "fresh_on": b[:10], "old_on": a[:10],
                              "age_h": round((now - when[a]) / 3600, 1), "fresh_age_h": round((now - when[b]) / 3600, 1),
                              "fresh": len(fresh), "held": len(held), "lost": len(lost), "names": sorted(lost)[:5]}),
                  flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:]))
