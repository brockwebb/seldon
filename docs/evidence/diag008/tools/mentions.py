"""DIAG-008 ADDENDUM 01: every mention of a word in the repositories' own records (read-only).

Usage: python mentions.py <word> [<repo dir name> ...]
Reads cc_tasks/, docs/, handoffs/ and for_operator/ of each repository under ~/GitHub
(all of them when none is named), text files only, primary checkouts only
(.claude/worktrees is skipped). Prints <repo>/<path>:<line>: <text, cut>.
"""
import pathlib
import sys

ROOT = pathlib.Path.home() / "GitHub"
DIRS = ("cc_tasks", "docs", "handoffs", "for_operator")
SUFFIXES = {".md", ".txt", ".yaml", ".yml"}
CUT = 300  # characters of the matching line printed
MAX_BYTES = 5_000_000  # a larger file is a data blob, not a record


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: mentions.py <word> [<repo> ...]", file=sys.stderr)
        return 2
    word = sys.argv[1].lower()
    repos = sys.argv[2:] or sorted(p.name for p in ROOT.iterdir() if (p / ".git").exists())
    hits = 0
    for repo in repos:
        for d in DIRS:
            base = ROOT / repo / d
            if not base.is_dir():
                continue
            for path in sorted(base.rglob("*")):
                if path.suffix not in SUFFIXES or not path.is_file():
                    continue
                try:
                    if path.stat().st_size > MAX_BYTES:
                        continue
                    text = path.read_text(encoding="utf-8", errors="replace")
                except OSError as exc:
                    print(f"UNREADABLE {path}: {exc}", file=sys.stderr)
                    continue
                if word not in text.lower():
                    continue
                for n, line in enumerate(text.splitlines(), 1):
                    if word in line.lower():
                        hits += 1
                        print(f"{repo}/{path.relative_to(ROOT / repo)}:{n}: {line.strip()[:CUT]}")
    print("hits:", hits)
    return 0


if __name__ == "__main__":
    sys.exit(main())
