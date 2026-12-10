"""SEL-210: seldon's side of FAC-330's one dependency.

factory's tick (FAC-330) holds seldon's pass lease and then its filing lock, and inside them runs `seldon
commit-governed`. That works only while `commit_governed` takes neither lock itself: a commit that waited on a lock
its own caller holds would time out and be refused. factory's probe
(`factory/docs/evidence/tick_writes_under_locks/commit_governed_under_the_locks.py`) checks this through factory's
installed seldon. This script checks it against the seldon code it is run with, so a seldon change that makes
`commit_governed` take either lock is seen here, in seldon, before it reaches factory.

What it does, in a throwaway repository under a temporary directory:
  1. Control: while holding the pass lease and the filing lock, a second take of each, with a 1 s wait, must be
     refused. This shows a lock-taking commit WOULD be caught in this process (both are per-open-file locks).
  2. The check: while holding both, it writes `bank/grants/2026-12-12.yaml` and commits it with
     `desktop_commit.commit_governed`, the call `seldon commit-governed` makes. It must commit and leave the tree
     clean. A commit that took either lock would wait it out (`filings.lock_wait_s`) and be refused, so it fails here.
Exit 0 when both hold; 1 otherwise. Touches nothing outside its temporary directory.

Run from the seldon checkout under test:
    PYTHONPATH=. python docs/evidence/sel210/commit_governed_takes_no_lock.py
The secret scanner is squiddy's, as factory's seldon.yaml declares it (`desktop_commit.scan`); its interpreter is
read from SELDON_SEL210_SCAN_PYTHON, defaulting to the sibling squiddy checkout's venv.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import yaml

from seldon.core import desktop_commit as DC
from seldon.core import dispatch as D
from seldon.core import filing as F

GITHUB = Path(__file__).resolve().parents[3]
while GITHUB.name != "GitHub" and GITHUB != GITHUB.parent:  # a worktree sits under seldon/.claude/worktrees/
    GITHUB = GITHUB.parent
SCAN_PYTHON = os.environ.get("SELDON_SEL210_SCAN_PYTHON", str(GITHUB / "squiddy" / ".venv" / "bin" / "python"))
#: The control's wait for a second take of a held lock. Short: it only has to show the take is refused.
CONTROL_WAIT_S = 1.0
REL = "bank/grants/2026-12-12.yaml"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def make_repo(tmp: Path) -> tuple[Path, dict]:
    repo = tmp / "probe"
    (repo / "bank" / "grants").mkdir(parents=True)
    config = {
        "dispatch": {"enabled": False, "lease_file": ".seldon/dispatch.lock"},
        "filings": {"lock_file": ".seldon/filing.lock"},
        "desktop_commit": {"paths": ["bank/"], "scan": {"roots": ["bank/"],
                                                        "command": [SCAN_PYTHON, "-m", "squiddy.secret_scan"]}},
    }
    (repo / "seldon.yaml").write_text(yaml.safe_dump(config))
    (repo / ".gitignore").write_text(".seldon/\n")
    git(repo, "init", "-q")
    git(repo, "config", "user.email", "probe@example.invalid")
    git(repo, "config", "user.name", "probe")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "init")
    return repo, config


def control(repo: Path, config: dict) -> list:
    """Under both locks, a second take of each must be refused. Returns the failures."""
    bad = []
    try:
        with D.acquire_waiting(D.config_path(repo, config["dispatch"]["lease_file"]), CONTROL_WAIT_S):
            bad.append("a second take of the held pass lease was granted")
    except D.LeaseHeld:
        pass
    try:
        with F.filing_lock(repo, config, timeout_s=CONTROL_WAIT_S, holder="SEL-210 control"):
            bad.append("a second take of the held filing lock was granted")
    except F.FilingError:
        pass
    return bad


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        repo, config = make_repo(Path(tmp))
        lease_path = D.config_path(repo, config["dispatch"]["lease_file"])
        # The order the pass takes them, and the order factory's tick takes them: pass lease, then filing lock.
        with D.acquire_waiting(lease_path, 0, extra={"purpose": "SEL-210 probe"}):
            with F.filing_lock(repo, config, timeout_s=0, holder="SEL-210 probe"):
                bad = control(repo, config)
                (repo / REL).write_text("lines: []\n")
                t0 = time.monotonic()
                outcome = DC.commit_governed(repo, [REL], config=config)
                took = time.monotonic() - t0
        status = git(repo, "status", "--porcelain").strip()
        last = git(repo, "log", "-1", "--format=%s", "--name-only").strip()
    print(f"control: {'refused both second takes' if not bad else '; '.join(bad)}")
    print(f"commit_governed under the pass lease and filing lock: committed={outcome.committed} "
          f"in {took:.2f}s; tree clean: {status == ''}; last commit: {last!r}")
    if not outcome.committed:
        print(f"refusal: {DC.render(outcome)}")
    ok = not bad and outcome.committed and status == "" and REL in last
    print("EXIT", 0 if ok else 1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
