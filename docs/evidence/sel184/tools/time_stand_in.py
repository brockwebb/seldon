"""SEL-184: time the sessions port's stand-in, alone, on the scaffold's two launch lines (no guard; a guarded secrets
directory). Usage: PYTHONPATH=<worktree> python time_stand_in.py <worktree>"""
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, sys.argv[1])
from tests.dispatch_scaffold import make_project  # noqa: E402
from seldon.core import dispatch as D, sessions_port as SP  # noqa: E402
from seldon.commands import dispatch as S  # noqa: E402

for guarded in (False, True):
    with tempfile.TemporaryDirectory() as tmp:
        extra = {"hive": {"secrets_dir": str(Path(tmp) / "secrets")}} if guarded else None
        p = make_project(Path(tmp), dispatch_extra=extra)
        spec, scfg = S._limits_spec(p, D.load_dispatch_config(p))
        t = time.monotonic()
        out = SP.STAND_IN.try_limits(spec, scfg, p)
        print("guarded" if guarded else "scaffold", "stand-in s", round(time.monotonic() - t, 3),
              "rows", len(out["rows"]), "ok", out["ok"])
