"""SEL-194: concatenate the source files (and addenda) of open tasks for reading."""
import re
import subprocess
import sys
from pathlib import Path

repo, statusfile, out = sys.argv[1:4]
root = Path(f"/Users/brock/GitHub/{repo}")
files = []
for line in open(statusfile):
    m = re.match(r"^  ([0-9a-f]{8})\s+\S+\s+.*?(cc_tasks/\S+\.md)\s*$", line)
    if m:
        files.append((m.group(1), m.group(2)))
with open(out, "w") as f:
    for tid, rel in files:
        p = root / rel
        stem = p.stem
        group = [p] + sorted(p.parent.glob(stem + "_ADDENDUM*.md"))
        for q in group:
            txt = q.read_text() if q.exists() else "(MISSING)"
            f.write(f"\n\n######## {tid} {q.name} ({len(txt.splitlines())} lines)\n{txt}")
        res = sorted(p.parent.glob(stem + "*RESULT*.md"))
        for q in res:
            f.write(f"\n\n######## {tid} RESULT PRESENT: {q.name}\n")
print(repo, len(files))
