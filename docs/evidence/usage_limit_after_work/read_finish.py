"""What seldon's finish makes of SQ-214's first session (SEL-252): run on main for `before.md`, on the branch for
`green.md`.

Reads the fixture `tests/fixtures/usage_limit_after_work/sq214_cut_off_after_work.jsonl` with SQ-214's own finish
facts (squiddy `dispatch_finished` 96a63986: exit 1, no RESULT committed, served `claude-opus-5-5`, Stop gate
`{passed: true, runs: 0}`)
and prints what `usage_limit.classify`, `interruption.classify`, `finish_rule.classify_finish` and
`interruption.resume_plan` return for it. The interruption reader is the real one over the fixture (no host log), and
`resume_plan` is given the finish the rule decided, a `dispatch_redrive` answering it and a kept worktree on its branch.

Usage: python docs/evidence/usage_limit_after_work/read_finish.py
"""
import json
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace

from seldon.core import finish_rule as FR
from seldon.core import interruption as INT
from seldon.core import usage_limit as UL

ROOT = Path(__file__).resolve().parents[3]
LINES = (ROOT / "tests/fixtures/usage_limit_after_work/sq214_cut_off_after_work.jsonl").read_text().splitlines()
GATE = {"passed": True, "verdict": None, "runs": 0, "why": None}  # SQ-214 finish 96a63986, verbatim
SETTINGS = INT.load_settings({"host_sleep_command": []})


def reading():
    r = INT.classify(lines=LINES, exit_code=1, result_committed=False, gate=GATE, stopped=[], settings=SETTINGS)
    r.update({"ended_at": "2026-12-12T08:18:34Z", "tokens": 1000, "prior_tokens": 0, "carried_tokens": 1000,
              "resumes_before": 0})
    return r, INT.worth_recording(r)


facts = {"exit_code": 1, "committed": False, "gate": GATE, "green": False, "breaker": False,
         "database_failed": False, "graph_state": "in_progress", "terminal_states": ("completed", "superseded"),
         "receipt_ok": True, "max_resumes": INT.MAX_RESUMES}
limit = lambda: UL.classify(LINES, exit_code=1, result_committed=False, served="claude-opus-5-5")  # noqa: E731
kwargs = {"hard_stops": lambda: [], "andon": lambda: [], "interruption": reading, "usage_limit": limit}
if hasattr(UL, "classify_after_work"):                                     # SEL-252's reader, absent on main
    kwargs["limit_after_work"] = lambda: UL.classify_after_work(LINES, exit_code=1, result_committed=False,
                                                               served="claude-opus-5-5")
decision = FR.classify_finish(facts, **kwargs)

print("usage_limit.read_stream:", json.dumps(UL.read_stream(LINES)))
print("usage_limit.classify:", json.dumps(limit()))
if "limit_after_work" in kwargs:
    print("usage_limit.classify_after_work:", json.dumps(kwargs["limit_after_work"]()))
r, worth = reading()
print("interruption.classify: interrupted=%s evidence=%s excluded=%s worth_recording=%s"
      % (r["interrupted"], r["evidence"], r["excluded"], worth))
print("finish_rule.classify_finish: outcome=%s failure=%s record_keys=%s"
      % (decision["outcome"], decision["record"].get("failure"), sorted(decision["record"])))

with tempfile.TemporaryDirectory() as tmp:
    wt = Path(tmp) / ".claude/worktrees/robust-purring-pelican"
    wt.mkdir(parents=True)
    git = lambda path, *a: SimpleNamespace(  # noqa: E731
        returncode=0, stdout="worktree-robust-purring-pelican\n" if a[0] == "rev-parse" else "abc123\x00SQ-214 wip\n")
    finish = {"event_type": "dispatch_finished", "event_id": "fin-1", "timestamp": "2026-12-12T08:18:34Z",
              "payload": {"task_id": "b7888994", "outcome": decision["outcome"],
                          "worktree": ".claude/worktrees/robust-purring-pelican",
                          "branch": "worktree-robust-purring-pelican", "base": "main", **decision["record"]}}
    redrive = {"event_type": "dispatch_redrive", "timestamp": "2026-12-19T02:00:05Z",
               "payload": {"task_id": "b7888994", "answers": "fin-1"}}
    plan = INT.resume_plan(Path(tmp), [finish, redrive], "b7888994", git=git)
print("interruption.resume_plan:", json.dumps(plan and {k: plan[k] for k in ("worktree", "branch", "evidence",
                                                                             "prior_tokens", "resumes")}))
print("git HEAD:", subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                                  cwd=ROOT).stdout.strip())
