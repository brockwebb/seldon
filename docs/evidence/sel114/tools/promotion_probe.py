"""SEL-114 Part B evidence: the promotion step's smoke, run for real on this branch's HEAD, promoting nothing.

Builds the release of `<checkout>` at HEAD into a releases home OUTSIDE every repository and outside the real one
(`~/.seldon/releases` is the dispatcher's to promote into, and this session may not), then runs
`seldon.commands.release.smoke` against the registered repositories read from `<list checkout>`'s `seldon.yaml`, and
prints the build's seconds and size, each repository's outcome, and the whole result as JSON.

Usage (with <checkout> first on sys.path, so its `seldon` is imported): python docs/evidence/sel114/tools/promotion_probe.py <checkout> <list checkout> <releases home>
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

from seldon import release as REL
from seldon.commands import release as RC


def main(checkout: str, list_checkout: str, home_dir: str) -> int:
    sha = REL.resolve_commit(checkout, "HEAD")
    started = time.monotonic()
    root = REL.build(checkout, sha, Path(home_dir))
    built_s = round(time.monotonic() - started, 1)
    size = subprocess.run(["du", "-sk", str(root)], capture_output=True, text=True).stdout.split()[0]
    print(f"built {root} in {built_s} s, {int(size) // 1024} MB")
    repos = RC.registered_repositories(Path(list_checkout))
    print(f"registered repositories ({len(repos)}): {', '.join(sorted(repos))}")
    started = time.monotonic()
    result = RC.smoke(root, sha, repos)
    print(f"smoke {'PASSED' if result['ok'] else 'FAILED'} in {round(time.monotonic() - started, 1)} s")
    print(json.dumps(result, indent=1))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
