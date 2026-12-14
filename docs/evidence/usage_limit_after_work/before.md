# SEL-252 before: what seldon makes of a session the usage limit cut off after it worked

Recorded 2026-12-13 on this branch before any change (HEAD `0d990141`, main's tip when the task was registered).

## The fixture

`tests/fixtures/usage_limit_after_work/sq214_cut_off_after_work.jsonl`, cut by `cut_fixture.py` beside this file from
squiddy's `logs/dispatch/2026-12-12_SQ-214_..._disposition.log`, the first session of task `b7888994` (launched
2026-12-12T07:30:35Z, segment lines 1 to 1206, `EXIT=1`):

| Line | Record |
|---|---|
| 1195 | the last model turn: `assistant`, model `claude-opus-5-5`, 08:15:25Z (a Bash call; content cut) |
| 1202 | `rate_limit_event`, `status: rejected`, `seven_day`, `resetsAt` 1797645600 (2026-12-19T02:00:00Z), verbatim |
| 1203 | the CLI's `<synthetic>` turn, `api_error_status` 429, `api_error: usage_limit_reached`, "You've hit your weekly limit" |
| 1204 | `result`: `is_error` true, `num_turns` 249, `terminal_reason: api_error`, `api_error: usage_limit_reached`, `modelUsage` names `claude-opus-5-5` |

SQ-214's own finish (squiddy `seldon_events.jsonl`, `dispatch_finished` 96a63986, 2026-12-12T08:18:34Z): outcome
`session_failed`, exit 1, no RESULT, `model_receipt.served` `claude-opus-5-5`, `stop_gate` `{passed: true, verdict:
null, runs: 0}`, worktree `.claude/worktrees/robust-purring-pelican` kept. No `failure`, no `interruption`, no
`usage_limit` field. The task's next `dispatch_finished` with an outcome is 2026-12-13T01:29Z (`merged`, a fresh
worktree `toasty-finding-panda`), after OODA-385's check-in redrove it by hand with an addendum.

## What the code returns today

`python docs/evidence/usage_limit_after_work/read_finish.py` (PYTHONPATH=. so the worktree's seldon is read), with
SQ-214's own finish facts:

```
usage_limit.read_stream: {"rejected": {"status": "rejected", "rate_limit_type": "seven_day", "resets_at": "2026-12-19T02:00:00Z", "resets_at_epoch": 1797645600, "overage_status": "rejected", "written_at": "2026-12-12T08:18:26.460Z"}, "worked": true}
usage_limit.classify: null
interruption.classify: interrupted=False evidence=[] excluded=None worth_recording=False
finish_rule.classify_finish: outcome=session_failed failure=None record_keys=[]
interruption.resume_plan: null
git HEAD: 0d990141
```

So, in order:

1. `usage_limit.read_stream` reads the refusal and its reset correctly, and `worked: true`.
2. `usage_limit.classify` (line 146) returns None: `served` is the model, and `reading["worked"]` is true. This is the
   module docstring's rule, "a session that did work and then met the limit stopped for its own reasons too, and
   keeps the finish it had".
3. `interruption.classify` does not class it either: no transport error, no `api_retry` records (the 429 is
   `usage_limit_reached`, which the CLI does not retry), not killed.
4. `finish_rule.classify_finish` therefore falls through to rule 8: `session_failed`, with no `failure`. The finding
   reproduces SQ-214's recorded finish exactly.
5. `redrive.auto_redrive` never answers it (`session_failed` is not in `AUTO_REDRIVE_REASONS`), and the machine's
   usage-limit record is not written by it (`_remember_usage_limit` runs only for the `usage_limit` outcome).
6. `interruption.resume_plan`, given that finish and a hand redrive, returns None (it resumes only `interrupted`), so
   the relaunch is a fresh session in a new worktree, and the 342 uncommitted lines in `robust-purring-pelican` are
   left to a person.

The cause the task names is confirmed: `usage_limit.classify` returns None for a session that did a model turn.
