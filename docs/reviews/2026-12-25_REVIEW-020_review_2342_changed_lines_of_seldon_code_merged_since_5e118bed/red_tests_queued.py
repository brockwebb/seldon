"""REVIEW-020: the test that shows F-05 (queued), red on the reviewed code. The follow-up moves it into tests/."""
from __future__ import annotations

import json
import subprocess
import sys

from seldon.commands import dispatch_gate as GATE
from tests.test_mains_whole_run_does_not_hold_the_queue import main_module, small


def test_f05_a_dead_childs_cleanup_leaves_a_run_by_hand_alone(tmp_path):
    repo, cfg = small(tmp_path)
    path = GATE.main_run_path(repo, cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    # A child that died while it only waited for the slot: it started no gate.
    path.write_text(json.dumps({"holder": "x:1", "pid": 2 ** 22, "acquired_at": "2026-12-25T00:00:00Z",
                                "run": {"phase": "waiting", "since": "2026-12-25T00:00:00Z"}}), encoding="utf-8")
    with GATE._main_lock(repo, cfg["gate"]) as wt:              # what `seldon gate main` holds while its gate runs
        wt.mkdir(parents=True)
        gate = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"], cwd=wt, start_new_session=True)
        try:
            main_module().take_in(repo, cfg, None)
            try:
                code = gate.wait(timeout=5)
            except subprocess.TimeoutExpired:
                code = None
            assert code is None, f"the live run's gate was ended with {code}"
        finally:
            gate.kill()
            gate.wait()
