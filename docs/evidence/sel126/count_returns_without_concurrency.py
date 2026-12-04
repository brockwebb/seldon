"""SEL-126 question 3: return task files with neither an `Exclusive` nor a `Touches` header, across the registered
repositories, and how many pass lines each one waited or held others for.

Read-only. The repositories are factory's `portfolio.repositories` (the list `seldon go --portfolio` reads; seldon's
own `seldon.yaml` takes its internal roots from there). Each repository's task files are read at its `main` ref
(`git ls-tree` / `git show`), not from its working tree, so an uncommitted edit does not change the count. A return is
a file carrying the writer's `**Returns:**` header (`seldon.core.returns.HEADER_RETURNS`, AD-036-R16): the header
`seldon cc return` writes and `find_return` keys on. Headers are read with the dispatcher's own reader
(`seldon.core.dispatch._header_value`), so a header counts here exactly when the dispatcher would read it.

The waits are counted from each repository's `logs/*dispatch.log*`, rotations included (gitignored; the primary\ncheckout's copies).
`dispatch_worktree.py` prints one line per deferred task per pass: `<id8> waits (<reason>) on <id8>, ...  <source>`.

Usage: python count_returns_without_concurrency.py <factory seldon.yaml> [--md]
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import yaml

from seldon.core.dispatch import _header_value
from seldon.core.returns import HEADER_RETURNS

WAIT_RE = re.compile(r"^\s*(?P<id>[0-9a-f]{8}) waits \((?P<reason>[a-z_]+)\) on (?P<with>[0-9a-f, ]+?)(?::.*?)?\s{2}"
                     r"(?P<src>cc_tasks/\S+\.md)\s*$")


STAMP_RE = re.compile(r"^=== (?P<at>\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ) \|")


def git(root: Path, *args: str) -> str:
    out = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if out.returncode != 0:
        raise SystemExit(f"git -C {root} {' '.join(args)} failed: {out.stderr.strip()}")
    return out.stdout


def returns_in(root: Path) -> list:
    rows = []
    names = [n for n in git(root, "ls-tree", "-r", "--name-only", "main", "--", "cc_tasks/").splitlines()
             if n.endswith(".md") and "_RESULT" not in n and "_ADDENDUM" not in n]
    for name in names:
        text = git(root, "show", f"main:{name}")
        if _header_value(text, HEADER_RETURNS) is None:
            continue
        rows.append({"file": name, "exclusive": _header_value(text, "Exclusive"),
                     "touches": _header_value(text, "Touches")})
    return rows


def waits_in(root: Path) -> tuple:
    """`({source: own exclusive_waits lines}, {source: lines naming it in another's 'exclusive' wait}, logs)`."""
    # The wrapper's log and its rotations (`seldon_dispatch.log.<UTC stamp>`); squiddy's wrapper names its own
    # `squiddy_dispatch.log`. Compressed rotations are not read (none existed when this ran).
    logs = sorted(p for p in (root / "logs").glob("*dispatch.log*") if p.is_file() and not p.name.endswith(".gz"))
    own, id_of, held = {}, {}, {}
    if not logs:
        return own, held, None
    with_lines, stamps = [], []
    for log in logs:
        with log.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                s = STAMP_RE.match(line)
                if s:
                    stamps.append(s["at"])
                m = WAIT_RE.match(line)
                if not m:
                    continue
                id_of[m["id"]] = m["src"]
                if m["reason"] == "exclusive_waits":
                    own[m["src"]] = own.get(m["src"], 0) + 1
                elif m["reason"] == "exclusive":
                    with_lines.append([w.strip() for w in m["with"].split(",") if w.strip()])
    for ws in with_lines:
        for w in ws:
            if w in id_of:
                held[id_of[w]] = held.get(id_of[w], 0) + 1
    return own, held, (f"{min(stamps)} to {max(stamps)}" if stamps else "no pass stamps")


def main(argv: list) -> int:
    factory_cfg = Path(argv[1]).resolve()
    repos = yaml.safe_load(factory_cfg.read_text(encoding="utf-8"))["portfolio"]["repositories"]
    total = bare = waited = 0
    lines = []
    for name, rel in repos.items():
        root = (factory_cfg.parent / rel).resolve()
        rows = returns_in(root)
        own, held, log = waits_in(root)
        n_bare = [r for r in rows if r["exclusive"] is None and r["touches"] is None]
        total += len(rows)
        bare += len(n_bare)
        lines.append(f"| {name} | {len(rows)} | {len(n_bare)} | "
                     f"{sum(1 for r in n_bare if own.get(r['file']) or held.get(r['file']))} | "
                     f"{log or 'no log'} |")
        for r in n_bare:
            w, h = own.get(r["file"], 0), held.get(r["file"], 0)
            if w or h:
                waited += 1
                lines.append(f"|   `{r['file']}` | | | waited {w} pass line(s); held {h} other task line(s) | |")
    print("| repository | returns | neither header | of those, seen waiting or holding in the log | log window (UTC) |")
    print("|---|---|---|---|---|")
    print("\n".join(lines))
    print(f"\nTotal: {total} return file(s); {bare} with neither `Exclusive` nor `Touches`; "
          f"{waited} of those appear in a dispatch log as `waits (exclusive_waits)` or as the task others "
          f"`waits (exclusive)` on, within each log's retained window.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
