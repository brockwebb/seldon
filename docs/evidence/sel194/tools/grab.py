"""SEL-194: print files in a sibling repo matching glob patterns (head N lines each)."""
import sys
from pathlib import Path

repo, n = sys.argv[1], int(sys.argv[2])
root = Path(f"/Users/brock/GitHub/{repo}")
for pat in sys.argv[3:]:
    for p in sorted(root.glob(pat)):
        lines = p.read_text().splitlines()
        print(f"######## {p.relative_to(root)} ({len(lines)} lines)")
        print("\n".join(lines[:n]))
