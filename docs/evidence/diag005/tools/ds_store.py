"""DIAG-005, read-only. Where `.DS_Store` is ignored, and by which layer, in every registered repository's primary.

For each repository: whether its tracked `.gitignore` names `.DS_Store`; its `.git/info/exclude` (modification time,
UTC, and its `.DS_Store` line); the `.DS_Store` files on disk now (outside `.git`, `.claude/worktrees`, `.venv`,
`node_modules`) with their modification times; which rule `git check-ignore -v` says hides the first one; and whether
any is tracked. Then the machine's layer: `core.excludesFile` and the default global ignore file.

Writes stdout only.
"""
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
REPOS = ["seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory"]
SKIP = {".git", ".venv", "venv", "node_modules", "__pycache__"}


def utc(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat()[:19] + "Z"


def git(repo, *a):
    return subprocess.run(["git", "-C", str(ROOT / repo), *a], capture_output=True, text=True, timeout=60)


for repo in REPOS:
    root = ROOT / repo
    if not root.is_dir():
        print(f"{repo}: not on disk")
        continue
    gi = root / ".gitignore"
    gi_lines = gi.read_text(errors="replace").splitlines() if gi.exists() else []
    in_gi = [f"{n}:{ln}" for n, ln in enumerate(gi_lines, 1) if "DS_Store" in ln]
    gi_tracked = bool(git(repo, "ls-files", "--", ".gitignore").stdout.strip())
    ex = root / ".git" / "info" / "exclude"
    ex_lines = ex.read_text(errors="replace").splitlines() if ex.exists() else []
    in_ex = [f"{n}:{ln}" for n, ln in enumerate(ex_lines, 1) if "DS_Store" in ln]
    found = []
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP and not (Path(dp) / d).as_posix().endswith(".claude/worktrees")]
        if ".DS_Store" in fn:
            found.append(Path(dp) / ".DS_Store")
    tracked = git(repo, "ls-files", "--", "*.DS_Store", ".DS_Store").stdout.split()
    print(f"\n{repo}")
    print(f"  tracked .gitignore ({'tracked' if gi_tracked else 'NOT tracked or absent'}) names .DS_Store: "
          f"{in_gi or 'NO'}")
    print(f"  .git/info/exclude: {'modified ' + utc(ex.stat().st_mtime) if ex.exists() else 'absent'}; names "
          f".DS_Store: {in_ex or 'NO'}; non-comment lines: {[ln for ln in ex_lines if ln.strip() and not ln.startswith('#')]}")
    print(f"  .DS_Store files on disk now: {len(found)}; tracked: {tracked or 'none'}")
    for f in sorted(found, key=lambda p: p.stat().st_mtime)[-4:]:
        rel = f.relative_to(root).as_posix()
        rule = git(repo, "check-ignore", "-v", rel).stdout.strip()
        print(f"    {rel} modified {utc(f.stat().st_mtime)} | hidden by: {rule.split(chr(9))[0] if rule else 'NOTHING'}")
    porcelain = git(repo, "status", "--porcelain", "--untracked-files=all").stdout
    print(f"  `git status --porcelain` lines naming .DS_Store now: {sum('DS_Store' in ln for ln in porcelain.splitlines())}")

print("\nthe machine's layer (gitignore(5): patterns a user wants ignored in every repository go in core.excludesFile)")
r = subprocess.run(["git", "config", "--global", "--get", "core.excludesFile"], capture_output=True, text=True)
print(f"  git config --global core.excludesFile: {r.stdout.strip() or 'unset'} (exit {r.returncode})")
for cand in [Path.home() / ".config/git/ignore", Path.home() / ".gitignore_global", Path.home() / ".gitignore"]:
    if cand.exists():
        lines = [ln for ln in cand.read_text(errors="replace").splitlines() if "DS_Store" in ln]
        print(f"  {cand}: exists, modified {utc(cand.stat().st_mtime)}; names .DS_Store: {lines or 'NO'}")
    else:
        print(f"  {cand}: absent")
