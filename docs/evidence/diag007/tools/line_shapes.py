"""DIAG-007 evidence tool: the shapes of the lines in a repository's pass log (first word or two), with counts.

Read-only. Usage: python docs/evidence/diag007/tools/line_shapes.py <checkout> [<since ISO Z>]
Reads logs/*_dispatch.log and logs/dispatch/*_dispatch.*.log.
"""
import glob
import re
import sys
from collections import Counter
from pathlib import Path

HEADER_RE = re.compile(r"^=== (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ) \| ")


def main() -> int:
    repo = Path(sys.argv[1])
    since = sys.argv[2] if len(sys.argv) > 2 else ""
    files = sorted(glob.glob(str(repo / "logs/dispatch/*_dispatch.*.log"))) + sorted(glob.glob(str(repo / "logs/*_dispatch.log")))
    c = Counter()
    at = ""
    for f in files:
        for ln in Path(f).read_text(errors="replace").splitlines():
            m = HEADER_RE.match(ln)
            if m:
                at = m.group(1)
                continue
            if at < since:
                continue
            w = ln.split(":")[0] if ":" in ln[:40] else " ".join(ln.split()[:2])
            w = re.sub(r"[0-9a-f]{8}", "<id>", w)
            w = re.sub(r"\d+", "N", w)
            c[w[:60]] += 1
    print(f"files: {[Path(f).name for f in files]}")
    for w, n in c.most_common(80):
        print(f"{n:6d}  {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
