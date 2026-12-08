"""SEL-194: count manifest entries exposed to dbc8e80b (archive: local_path, no lesson_path, recorded sha256)."""
import sys
from collections import Counter
from pathlib import Path

import yaml

root = Path("/Users/brock/GitHub/critical-thinking-ai/graphs/critical-thinking-evidence")
cands = [p for p in root.rglob("manifest*.yaml") if "evidence" not in p.parts][:5]
print("manifests:", [str(p.relative_to(root)) for p in cands])
for p in cands:
    data = yaml.safe_load(p.read_text())
    entries = data.get("documents", data) if isinstance(data, dict) else data
    if isinstance(entries, dict):
        entries = list(entries.values())
    if not isinstance(entries, list):
        continue
    c = Counter()
    for e in entries:
        if not isinstance(e, dict):
            continue
        lp = str(e.get("local_path") or "")
        if lp.startswith("archive:"):
            c["archive_path"] += 1
            if not e.get("lesson_path") and e.get("sha256"):
                c["exposed(no lesson, sha recorded)"] += 1
                c[f"exposed stage={e.get('stage')}"] += 1
    print(p.relative_to(root), len(entries), dict(c))
