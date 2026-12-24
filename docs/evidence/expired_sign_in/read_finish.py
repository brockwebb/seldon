"""What seldon's finish makes of CTAI-134's first session (SEL-286): run before the change for `before.md`, and after
it for `green.md`.

Reads the fixture cut from its log, its own finish facts (critical-thinking-ai `dispatch_finished` 0a469fc2: exit 1, no
RESULT, Stop gate `{passed: true, runs: 0}`, served `claude-opus-5-6`) and the host's own power log for that hour
(`power_log.txt` beside this file, the Sleep and Wake lines of `pmset -g log`).

Usage: PYTHONPATH=. python docs/evidence/expired_sign_in/read_finish.py
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from seldon.core import finish_rule as FR
from seldon.core import interruption as INT
from seldon.core import usage_limit as UL

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LINES = (ROOT / "tests/fixtures/expired_sign_in/ctai134_expired_sign_in_after_sleep.jsonl").read_text().splitlines()
GATE = {"passed": True, "verdict": None, "runs": 0, "why": None}
SETTINGS = INT.load_settings({"host_sleep_command": ["cat", str(HERE / "power_log.txt")]})
ENDED = datetime(2026, 12, 22, 20, 46, 43, 686979, tzinfo=timezone.utc)
SERVED = "claude-opus-5-6"


def reading():
    r = INT.classify(lines=LINES, exit_code=1, result_committed=False, gate=GATE, stopped=[], settings=SETTINGS,
                     ended_at=ENDED)
    r["resumes_before"] = 0
    return r, INT.worth_recording(r)


facts = {"exit_code": 1, "committed": False, "gate": GATE, "green": False, "breaker": False,
         "database_failed": False, "graph_state": "in_progress", "terminal_states": ("completed", "superseded"),
         "receipt_ok": True, "max_resumes": INT.MAX_RESUMES}
limits = {"exit_code": 1, "result_committed": False, "served": SERVED}
decision = FR.classify_finish(facts, hard_stops=lambda: [], andon=lambda: [], interruption=reading,
                              usage_limit=lambda: UL.classify(LINES, **limits),
                              limit_after_work=lambda: UL.classify_after_work(LINES, **limits))
r, worth = reading()
print("seldon read from:", Path(INT.__file__).resolve().relative_to(ROOT))
print("sleeps in the power log over the session's end:",
      len(INT.host_sleeps(SETTINGS, INT._parse_ts(r["tail"]["last_model_at"]), ENDED)["sleeps"]))
print("interruption.classify:", json.dumps({k: r[k] for k in ("interrupted", "evidence", "undecided", "excluded",
                                                              "host")}))
print("worth recording:", worth)
print("finish: outcome=%s record_keys=%s" % (decision["outcome"], sorted(decision["record"])))
