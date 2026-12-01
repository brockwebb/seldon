"""For named task files, the governing notes seldon resolves (paths and AD-/DN- ids), their first commit and every
verdict the repository's ledger holds for them. Read only."""
import json
import subprocess
import sys
from pathlib import Path

import yaml

from seldon.core import prior_art as pa

for arg in sys.argv[1:]:
    repo_s, task = arg.split("::")
    repo = Path(repo_s).resolve()
    config = yaml.safe_load((repo / "seldon.yaml").read_text(encoding="utf-8"))
    s = pa.settings(repo, config)
    text = (repo / task).read_text(encoding="utf-8", errors="replace")
    notes = pa.governing_notes(text, repo, s)
    base = pa.baseline(s)
    path = pa.verdict_ledger(repo, config)
    rows = []
    for ln in path.open(encoding="utf-8", errors="replace"):
        if pa.VERDICT_EVENT in ln:
            e = json.loads(ln)
            p = e.get("payload") or {}
            rows.append((e.get("ts") or e.get("timestamp"), p.get("note"), p.get("sha256", "")[:12], p.get("verdict")))
    print(f"== {repo.name} {task}")
    for n in notes:
        added = subprocess.run(["git", "-C", str(repo), "log", "--diff-filter=A", "--format=%H %aI %s", "--", n],
                               capture_output=True, text=True).stdout.strip().splitlines()
        print("  NOTE", n, "baseline" if n in base else "", "| added", (added[-1] if added else "")[:150])
        for r in rows:
            if r[1] == n:
                print("     verdict", r)
