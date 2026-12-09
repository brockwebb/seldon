"""SEL-208: what the base code does on the shapes (a) and (b), beside the predictions in the task file."""
import sys
sys.path.insert(0, sys.argv[1])
from pathlib import Path
import tempfile
from datetime import datetime, timezone
import tests.test_sel208_the_scheduled_run_comes_due_by_the_tables_age as T
from seldon.commands import dispatch as S
from seldon.commands import dispatch_gate as GATE
calls = []
GATE.run_scheduled = lambda p, c, why, **k: calls.append(why) or {"ok": True}
S._standing_cleared = lambda *a, **k: None
now = datetime.now(timezone.utc)
ev = T._shape_of_2026_12_09(now)
GATE.read_events = lambda p: list(ev)
with tempfile.TemporaryDirectory() as d:
    r = T.make_repo(Path(d) / "a", age_s=T.DAY + 3600)
    print("(a) table 25 h old, task gates 18 h apart, a task eligible: maybe_run ->",
          GATE.maybe_run(r, T._cfg(r), idle=False), "runs started:", calls)
    print("(a) same, nothing eligible: maybe_run ->", GATE.maybe_run(r, T._cfg(r), idle=True), "runs started:", calls)
    r2 = T.make_repo(Path(d) / "b", age_s=T.MAX_AGE_S + 3600)
    S._project_premise_gate = lambda *a, **k: True
    S._controls_gate = lambda *a, **k: True
    S._record_and_push = lambda *a, **k: None
    print("(b) table 49 h old, a session in flight: _launch_gates ->", S._launch_gates(r2, {}, "s", T._cfg(r2), False),
          "(True = the pass launches)")
    print("(b) first pass with none in flight, a task eligible: maybe_run ->",
          GATE.maybe_run(r2, T._cfg(r2), idle=False), "runs started:", calls)
