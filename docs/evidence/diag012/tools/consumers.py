"""DIAG-012: what the readers downstream of `premise_until` answer, today and when handed a moment with a time.
Read-only.

    /opt/anaconda3/bin/python docs/evidence/diag012/tools/consumers.py
"""
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import yaml

from seldon.core import returns as R
from seldon.core import stations as S

F = Path("/Users/brock/GitHub/factory")
sys.path.insert(0, str(F / "scripts"))
import silent_intervals as si  # noqa: E402

f468 = next(p for p in (F / "cc_tasks").glob("2026-12-16_FAC-468_*.md") if not p.name.endswith("_RESULT.md"))
print("seldon from", S.__file__)
for day in (date(2026, 12, 15), date(2026, 12, 16)):
    print(f"dated_wait_until(FAC-468) on {day}:", R.dated_wait_until(F, f"cc_tasks/{f468.name}", day))
q = yaml.safe_load((F / "scripts/silent_intervals.yaml").read_text())["queue"]
for v in ("2026-12-16T18:03:00Z", "2026-12-16T18:03:00+00:00", "2026-12-20", "2026-12-20T00:00:00-05:00"):
    print("factory premise_until_time", v, "->", si.premise_until_time(v, q))
now = datetime(2026, 12, 20, tzinfo=timezone.utc)
for u in (None, "2026-12-20", "2026-12-20T18:00:00Z"):
    print("premise_wait_expired since 12-16, 24 h, now 12-20T00Z, until", u, "->",
          S.premise_wait_expired("2026-12-16T00:00:00Z", u, 86400, now))
