"""SEL-169: a shared clone of this branch under /tmp with seldon's sibling repositories symlinked beside it, so
`../squiddy` resolves as in the primary, and the primary's `.env` copied in (SEL-041's tm_build.py pattern).
Measurement runs there, never in the worktree, so seeded edits and runtime files never touch it.

Usage: python make_clone.py <source tree> <base dir>   -> creates <base dir>/seldon
"""
import shutil
import subprocess
import sys
from pathlib import Path

src, base = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
primary = Path("/Users/brock/GitHub/seldon")
dst = base / "seldon"
if dst.exists():
    sys.exit(f"{dst} exists; remove it or pick another base")
base.mkdir(parents=True, exist_ok=True)
subprocess.run(["git", "clone", "-q", "--shared", str(src), str(dst)], check=True)
for sib in primary.parent.iterdir():
    if sib.is_dir() and sib.name != "seldon" and not (base / sib.name).exists():
        (base / sib.name).symlink_to(sib)
shutil.copy2(primary / ".env", dst / ".env")
print(dst)
