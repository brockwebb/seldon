"""SEL-169: rebuild each unit's `reads` from its raw recorder log, by kind. A first table merged four kinds and was
wrong for selection: every test file "read" README.md, LICENSE and seldon.yaml, because something at start-up stats
every entry of the repository root (kind `s`, a probe, not a read), and the import system lists every package directory
it searches (kind `l` on `seldon/...`, `tests`).

Kept: `reads` = paths opened for reading (`r`) or named as a child process's argument (`a`); `lists` = directories
listed (`l`) that are not Python package directories (no `__init__.py`) and not the root, `tests` or `scripts` (the
import system's own listings). Stats are dropped. Writes a new checkpoint beside the old one; the old is not changed.

Usage: python reads_rebuild.py <checkpoint.jsonl> <cov dir> <clone> <out checkpoint.jsonl>
"""
import json
import sys
from pathlib import Path

ckpt, covdir, clone, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
SKIP_LIST = {".", "tests", "scripts"}


def is_pkg(rel: str) -> bool:
    return (clone / rel / "__init__.py").exists()


rows = [json.loads(x) for x in ckpt.read_text().splitlines()]
missing = 0
with out.open("w") as fh:
    for row in rows:
        log = covdir / Path(row["unit"]).stem / "reads.jsonl"
        reads, lists = set(), set()
        if not log.exists():
            missing += 1
        else:
            for line in log.read_text(errors="replace").splitlines():
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                k, p = r.get("k"), (r.get("p") or "").removeprefix("primary:")
                if p.startswith(".claude/") or p.endswith((".py", ".pyc")):
                    continue
                if k in ("r", "a"):
                    reads.add(p)
                elif k == "l" and p not in SKIP_LIST and "__path_hook__" not in p and not is_pkg(p):
                    lists.add(p)
        row["reads"], row["lists"] = sorted(reads), sorted(lists)
        fh.write(json.dumps(row, sort_keys=True) + "\n")
print(f"{len(rows)} rows rewritten; {missing} without a raw log")
