"""SEL-110 Part A step 4: read-only count of seldon's task files the new reader would have refused."""
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from seldon.core import stations as S

root = Path(sys.argv[1])
cfg_baseline = S.parts_baseline(root, {"qc": {"parts_baseline": "docs/evidence/qc002/parts_baseline.txt"}})
files = subprocess.run(["git", "-C", str(root), "ls-files", "cc_tasks/*.md"], capture_output=True, text=True,
                       check=True).stdout.split()
skip = ("_RESULT", "_SUBRESULT", "_ADDENDUM")
bases = [f for f in files if not any(s in Path(f).stem for s in skip)]
rows, kinds = [], Counter()
for rel in bases:
    text = (root / rel).read_text(encoding="utf-8", errors="replace")
    parsed = S.parse_parts(text)
    parts_ok = parsed["declared"] and not parsed["error"]
    checks = [c for c in S.file_checks(text) if S.shell_syntax(c)] if parts_ok else []
    prem = [p["command"] for p in S.parse_premises(text)["premises"]
            if p["kind"] == "check" and S.shell_syntax(p["command"])]
    if not checks and not prem:
        continue
    for c in checks + prem:
        for h in S.shell_syntax(c):
            kinds[h["kind"]] += 1
    rows.append({"file": rel, "baseline": rel in cfg_baseline, "checks": checks, "premises": prem})
out = {"base_task_files": len(bases), "would_refuse": len(rows),
       "would_refuse_outside_baseline": sum(1 for r in rows if not r["baseline"]),
       "by_checks": sum(1 for r in rows if r["checks"]),
       "by_checks_outside_baseline": sum(1 for r in rows if r["checks"] and not r["baseline"]),
       "by_premises": sum(1 for r in rows if r["premises"]), "word_kinds": dict(kinds), "rows": rows}
print(json.dumps(out, indent=1))
