"""Every registered repository's path patterns, old matcher beside new (SEL-304 Part A, step 5). Read only.

    python docs/evidence/wildmatch_brackets/consumers.py <old wildmatch.py> <kit directory>

A repository is any directory of the kit with a `seldon.yaml`. Its real loaders run, then each pattern is matched
against `git ls-files` by both readers.
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from seldon.core import desktop_commit as DC  # noqa: E402
from seldon.core import lane as L  # noqa: E402
from seldon.core import wildmatch as WM  # noqa: E402

spec = importlib.util.spec_from_file_location("old_wildmatch", sys.argv[1])
OLD = importlib.util.module_from_spec(spec)
spec.loader.exec_module(OLD)

print("| Repository | Key | Pattern | Loads | Tracked files matched, old | new | Same files |\n|---|---|---|---|---|---|---|")
for cfg in sorted(Path(sys.argv[2]).glob("*/seldon.yaml")):
    repo, data = cfg.parent, yaml.safe_load(cfg.read_text()) or {}
    block = data.get("desktop_commit") or {}
    protected = (data.get("dispatch") or {}).get("protected_paths")
    rows = [("protected_paths", p) for p in L.load_protected(protected)]
    rows += [("deletable", p) for p in DC._deletable(block.get("deletable"))]
    if block.get("paths"):
        rows += [("paths", p) for p in DC._declared_paths(repo, block["paths"])[2]]
    if not rows:
        print(f"| {repo.name} | none declared | | yes | | | |")
        continue
    tracked = subprocess.run(["git", "-C", str(repo), "ls-files", "-z"], capture_output=True, check=True)
    tracked = [t for t in tracked.stdout.decode("utf-8", "surrogateescape").split("\0") if t]
    for key, p in rows:
        old, new = OLD.matching(tracked, [p]), WM.matching(tracked, [p])
        print(f"| {repo.name} | {key} | `{p}` | yes | {len(old)} | {len(new)} | {'yes' if old == new else 'NO'} |")
