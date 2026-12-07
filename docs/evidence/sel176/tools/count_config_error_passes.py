"""SEL-176: count the passes that ended on DispatchConfigError in seldon's dispatch log, by the pass start line."""
import os
import re
import sys
from pathlib import Path

primary = Path(os.environ["SELDON_PRIMARY_CHECKOUT"])
logs = sorted((primary / "logs").glob("seldon_dispatch*.log")) + sorted((primary / "logs" / "dispatch").glob("seldon_dispatch*.log"))
print("logs read:", [str(p.relative_to(primary)) for p in logs])
for path in logs:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    for i, line in enumerate(lines):
        if "DispatchConfigError:" in line and line.lstrip().startswith("seldon.core.dispatch.DispatchConfigError"):
            # the nearest earlier line carrying an ISO timestamp is the pass's start banner
            stamp = None
            for j in range(i, max(0, i - 80), -1):
                m = re.search(r"20\d\d-\d\d-\d\dT\d\d:\d\d:\d\dZ?", lines[j])
                if m:
                    stamp = m.group(0)
                    break
            print(f"{path.name}:{i + 1}  pass ~{stamp}  {line.strip()[:150]}")
