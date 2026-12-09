"""DIAG-004 relaunch, read-only. When each repository's `.git/info/exclude` was last written and whether it names
`.DS_Store` (the observation seldon DIAG-005 ADDENDUM 01 records for episode E8), read again here. Stdout only."""
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
for repo in ("critical-thinking-ai", "seldon", "factory", "squiddy"):
    p = ROOT / repo / ".git" / "info" / "exclude"
    if not p.exists():
        print(f"{repo}: no .git/info/exclude")
        continue
    at = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    names = any(line.strip().endswith(".DS_Store") for line in p.read_text(errors="replace").splitlines())
    print(f"{repo}: .git/info/exclude last written {at}; has a .DS_Store line: {names}")
