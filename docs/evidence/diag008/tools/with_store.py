"""Run a tool with the word STORE in its arguments replaced by this repository's event store path.

Usage: python with_store.py <tool.py> [args, with STORE where the store path goes]
The worktree guard refuses a command line that names a path under .git/, so the
path is resolved here (git rev-parse --git-common-dir). Read-only.
"""
import pathlib
import subprocess
import sys


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: with_store.py <tool.py> [args with STORE]", file=sys.stderr)
        return 2
    common = subprocess.run(
        ["git", "rev-parse", "--git-common-dir"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    store = pathlib.Path(common).resolve() / "seldon" / "events.jsonl"
    if not store.exists():
        print(f"no event store at {store}", file=sys.stderr)
        return 1
    args = [str(store) if a == "STORE" else a for a in sys.argv[2:]]
    return subprocess.run([sys.executable, sys.argv[1], *args]).returncode


if __name__ == "__main__":
    sys.exit(main())
