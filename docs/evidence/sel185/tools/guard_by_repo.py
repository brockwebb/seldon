"""SEL-185 Part A step 4: guard refusals per repository, from demand.json, and whether the repository's Claude Code
auto-memory index (loaded at every session start) carries a note on the guard's command shapes.

    python docs/evidence/sel185/tools/guard_by_repo.py docs/evidence/sel185/demand.json
"""
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

GUARD = re.compile(r"^(this session is isolated in the worktree|pretooluse:bash hook error: guard:)")
d = json.load(open(sys.argv[1]))
by = defaultdict(list)
for s in d["sessions"]:
    by[s["repo"]].append(sum(1 for _t, sig in s["fails"] if GUARD.match(sig)))
print("repo | sessions | with >=1 guard refusal | share | refusals | median per session | memory index names the guard")
for repo, xs in sorted(by.items(), key=lambda kv: -len(kv[1])):
    idx = Path.home() / ".claude" / "projects" / f"-Users-brock-GitHub-{repo}" / "memory" / "MEMORY.md"
    names = idx.is_file() and bool(re.search(r"(?i)guard", idx.read_text(errors="replace")))
    hit = sum(1 for x in xs if x)
    print(f"{repo} | {len(xs)} | {hit} | {hit / len(xs):.2f} | {sum(xs)} | {statistics.median(xs)} | {names}")
