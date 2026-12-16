"""SEL-261: dated_wait_until for FAC-468's task file in factory, at two moments of 2026-12-16."""
from datetime import datetime, timezone
from pathlib import Path
from seldon.core import returns as RT
F = Path("/Users/brock/GitHub/factory")
src = next(p for p in (F / "cc_tasks").glob("2026-12-16_FAC-468_*.md") if "_ADDENDUM" not in p.name and not p.name.endswith("_RESULT.md"))
rel = str(src.relative_to(F))
for h, m in ((12, 0), (18, 3), (18, 4)):
    now = datetime(2026, 12, 16, h, m, tzinfo=timezone.utc)
    print(f"dated_wait_until(FAC-468) at {now.isoformat().replace('+00:00', 'Z')}: {RT.dated_wait_until(F, rel, now)}")
