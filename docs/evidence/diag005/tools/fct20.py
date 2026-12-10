"""DIAG-005 ADDENDUM 01 item 1, read-only. What Desktop thread FCT-20 left on record for 2026-12-08: every handoff in
factory and critical-thinking-ai that names FCT-20 or is dated 2026-12-08/09, with any line about a dirty tree,
CTAI-087, an untracked file or an ignore rule; and the header of the two files the thread wrote in
critical-thinking-ai in the minute of the sweep. Writes stdout only.
"""
import re
from pathlib import Path

ROOT = Path("/Users/brock/GitHub")
WORDS = re.compile(r"dirty|CTAI-087|untracked|ignore|exclude|DS_Store|Finder", re.I)
for repo in ("factory", "critical-thinking-ai", "seldon", "squiddy", "hazbrief-mcp"):
    hd = ROOT / repo / "handoffs"
    if not hd.is_dir():
        print(f"{repo}: no handoffs/ directory")
        continue
    files = sorted(p for p in hd.iterdir() if p.is_file() and p.suffix == ".md")
    named = []
    for p in files:
        text = p.read_text(encoding="utf-8", errors="replace")
        if "FCT-20" in text or p.name.startswith(("2026-12-08", "2026-12-09")):
            named.append((p, text))
    print(f"{repo}: {len(files)} handoff(s); naming FCT-20 or dated 2026-12-08/09: {len(named)}")
    for p, text in named:
        hits = [ln.strip()[:240] for ln in text.splitlines() if WORDS.search(ln)]
        print(f"  {p.name} ({'names FCT-20' if 'FCT-20' in text else 'does not name FCT-20'}; {len(hits)} line(s) "
              f"about a dirty tree or an ignore rule)")
        for h in hits[:6]:
            print(f"      {h}")

cta = ROOT / "critical-thinking-ai" / "cc_tasks"
for pat in ("2026-12-08_CTAI-093_*kept_branch.md", "2026-12-08_CTAI-092_*ADDENDUM_06*.md"):
    for p in sorted(cta.glob(pat)):
        head = [ln[:300] for ln in p.read_text(errors="replace").splitlines()[:8] if "uthor" in ln or "Date" in ln]
        print(f"critical-thinking-ai/cc_tasks/{p.name[:70]}...: {head}")
