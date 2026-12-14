# SEL-252 green: the new tests and the existing tests that name the usage limit or the resume

Recorded 2026-12-13 on branch `worktree-snappy-exploring-bubble`. Neo4j-backed, run with
`python -m dotenv -f .env run -- /opt/anaconda3/bin/python -m pytest -p no:cacheprovider -q <files>`.

## Red first

`tests/test_a_session_the_limit_cuts_off_after_work_resumes.py` (12 tests at the time) on the unchanged code: **11
failed, 1 passed**. The one that passed was `test_the_finish_rule_without_the_new_reader_decides_as_before`, which pins
the old cascade. The others failed on the rule: `classify_finish() got an unexpected keyword argument
'limit_after_work'`, plus `usage_limit.classify_after_work` and `redrive.waits_for_usage_limit` were absent. The
integration test failed on the finish's outcome (`session_failed`, which is `before.md`'s reproduction).

## The new file

```
tests/test_a_session_the_limit_cuts_off_after_work_resumes.py
.............                                                            [100%]
13 passed in 18.74s
```

## The files the task names, and the redrive's

`grep -l "usage_limit\|resume_plan" tests/*.py` gives the new file and five more. The change also edits
`redrive.auto_redrive` and the RESUMED clause, so `grep -l "auto_redrive\|RESUME_CLAUSE\|resume_clause" tests/*.py`
adds three. Nine files, before the evidence-name pin test was added to the new file:

```
tests/test_a_session_the_limit_cuts_off_after_work_resumes.py tests/test_a_usage_limit_hold_is_tried_and_retired.py
tests/test_finish_rule.py tests/test_one_stop_file_stops_every_dispatcher.py
tests/test_sel040_interrupted_session_resumed.py tests/test_usage_limit_stop_is_redriven_at_its_reset.py
tests/test_a_declared_hold_is_not_lifted_by_its_waits.py tests/test_sel008_cross_project_waits_and_block_reason.py
tests/test_sel145_own_code_merged_routes.py

167 passed in 259.20s (0:04:19)
EXIT=0
```

SEL-155's `test_a_rejected_limit_in_a_session_that_did_work_is_not_reclassed` passes unchanged: `classify` still
returns None for a session that worked. That session is now `classify_after_work`'s.

## The after reading

`python docs/evidence/usage_limit_after_work/read_finish.py` (PYTHONPATH=.), the same facts as `before.md`:

```
usage_limit.read_stream: {"rejected": {"status": "rejected", "rate_limit_type": "seven_day", "resets_at": "2026-12-19T02:00:00Z", "resets_at_epoch": 1797645600, "overage_status": "rejected", "written_at": "2026-12-12T08:18:26.460Z"}, "worked": true, "refused_last": true}
usage_limit.classify: null
usage_limit.classify_after_work: {"status": "rejected", "rate_limit_type": "seven_day", "resets_at": "2026-12-19T02:00:00Z", "resets_at_epoch": 1797645600, "overage_status": "rejected", "written_at": "2026-12-12T08:18:26.460Z"}
interruption.classify: interrupted=False evidence=[] excluded=None worth_recording=False
finish_rule.classify_finish: outcome=interrupted failure=interrupted record_keys=['failure', 'interruption', 'usage_limit']
interruption.resume_plan: {"worktree": ".claude/worktrees/robust-purring-pelican", "branch": "worktree-robust-purring-pelican", "evidence": ["usage_limit"], "prior_tokens": 1000, "resumes": 1}
```

(The script's `git HEAD` line reads the commit the run sat on, `0d990141`, since the change was not committed yet.)
