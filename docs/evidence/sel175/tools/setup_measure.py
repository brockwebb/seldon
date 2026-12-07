"""SEL-175 measurement set-up: a shared clone of main's commit (the table's commit) with seldon's siblings linked beside
it and the primary's .env copied in (SEL-169's make_clone.py), and a snapshot clone of this branch's recorder, so edits
to the worktree during the run never reach it."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

worktree = Path(sys.argv[1]).resolve()
main_sha = sys.argv[2]
primary = Path(os.environ["SELDON_PRIMARY_CHECKOUT"]).resolve()
base = Path("/tmp/sel175/rec")
dst = base / "seldon"
if dst.exists():
    sys.exit(f"{dst} exists")
base.mkdir(parents=True)
subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(worktree), str(dst)], check=True)
subprocess.run(["git", "checkout", "-q", "--detach", main_sha], cwd=dst, check=True)
for sib in primary.parent.iterdir():
    if sib.is_dir() and sib.name != "seldon" and not (base / sib.name).exists():
        (base / sib.name).symlink_to(sib)
shutil.copy2(primary / ".env", dst / ".env")
src = Path("/tmp/sel175/src/seldon")
subprocess.run(["git", "clone", "-q", "--shared", str(worktree), str(src)], check=True)
print(dst, subprocess.run(["git", "rev-parse", "HEAD"], cwd=dst, capture_output=True, text=True).stdout.strip())
print(src, subprocess.run(["git", "rev-parse", "HEAD"], cwd=src, capture_output=True, text=True).stdout.strip())
