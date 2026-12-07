"""SEL-180 item 3: print every coordinator handoff's "WHAT FCT-N GOT WRONG, DO NOT REPEAT" list, one item per line.
Read-only. Usage: python3 sel180_wrong.py <handoffs dir>"""
import re
import sys
from pathlib import Path

for p in sorted(Path(sys.argv[1]).glob("2026-1*.md")):
    if p.name < "2026-11-25_FCT-4":
        continue
    t = p.read_text()
    m = re.search(r"WHAT FCT-\d+ GOT WRONG, DO NOT REPEAT[.:]?(.*?)(?:\n\n|`\s*$)", t, re.S)
    if not m:
        continue
    print("==", p.name[:32])
    body = " ".join(m.group(1).split())
    for it in re.split(r"\s(?=\(\d+\)\s)", body):
        print("  " + it.strip()[:700])
