# RESULT: SEL-252, a session the usage limit cuts off after it has worked is interrupted, redriven when the limit's hold ends, and resumed in its kept tree

Answers filing `bfd97bf0`
(`cc_tasks/2026-12-12_filing_from_factory_a_session_the_usage_limit_cuts_off_after_it_has_worked_is_recorded_session_failed_and_not_resumed.md`).
Ruled in AD-038 ADDENDUM 29 (AD-038-R58, registered pending by `seldon decision accept`).
Returned to factory as FAC-447 (`e6771139`,
`factory/cc_tasks/2026-12-14_FAC-447_filing_bfd97bf0_is_answered_a_session_the_usage_limit_cuts_off_after_i.md`), filed
by `seldon cc return`. The filing closes at this task's merge.

Recall used: seldon:2026-12-06_SEL-155_a_launch_the_weekly_usage_limit_refused_is_redriven_by_the_dispatcher_RESULT, seldon:2026-11-16_SEL-040_a_session_lost_to_the_network_is_resumed_not_blocked_an_addendum_files_in_one_call_and_a_premise_can_wait_for_launch_RESULT, seldon:2026-12-13_SEL-237_a_usage_limit_hold_is_tried_at_an_interval_and_retired_when_a_launch_i_RESULT, seldon:AD-038-R53, seldon:AD-034-R21, seldon:AD-034-R22, seldon:LESSON-004

- SEL-155 RESULT and AD-038-R53: the new reader sits in `finish_rule.classify_finish` beside SEL-155's (step 5b, right
  after 5a). It is a lazy reader asked only for a non-zero exit, and a no-work launch stays `usage_limit`. I followed
  this for the **reading**.
- SEL-040 RESULT, AD-034-R21 and R22: the outcome is `interrupted`, the kept tree is resumed, the count is two, and
  the tokens are carried. I followed this for the **outcome**. SEL-155's "did work" exclusion is the departure, and
  ADDENDUM 29 records it.
- SEL-237 RESULT: `redrive._time_has_come` already ends the wait at the stated reset or when no record is in force.
  The new timed redrive reuses it as it is.
- LESSON-004: I wrote every compound edit as a /tmp script run as one plain command.

Failure class: kind:session_failed:no_result | seen before: 48 (seldon:RECALL-001, seldon:MCP-001, seldon:DISP-001, squiddy:SQ-036, factory:FAC-01, factory:FAC-02, hazbrief-mcp:HB-165, hazbrief-mcp:HB-253, ...) | cause: confirmed: `seldon/core/usage_limit.py` `classify` returned None for a session that did a model turn (`reading["worked"]`), and `interruption.classify` does not class a 429 `usage_limit_reached`, so SQ-214's tail fell through `finish_rule` to rule 8 `session_failed` (reproduced exactly from the fixture and SQ-214's own finish facts, `docs/evidence/usage_limit_after_work/before.md`) | change: removes the cause | sfv: unclassed

## What changed

- **`seldon/core/usage_limit.py`.** `read_stream` now also returns `refused_last`: the newest refusal comes after
  the stream's last model turn. The new `classify_after_work` returns the refused limit when all of these hold:
  - the limit has a reset time and nothing was served after it;
  - the exit was non-zero and no RESULT is committed;
  - the session worked (a model turn, or the receipt names a model).

  `classify` itself is unchanged. The two never both answer. In the module docstring, the sentence "a session that
  did work and then met the limit stopped for its own reasons too" is replaced by the rule and its reason (SQ-214,
  429 with `Retry-After`, preemption is requeued).
- **`seldon/core/finish_rule.py`.** Step 5b of the cascade: for a non-zero exit where `limit_after_work()` returns a
  limit and the interruption reading does not exclude the session, the outcome is `interrupted`, or
  `interrupted_thrice` by AD-034-R22's count. The interruption reading gets `interrupted: true` and the evidence
  `usage_limit`, and the record carries `usage_limit` (the refused limit). `interruption()` is now read at most once
  per finish, shared by 5b and 6. The module still imports only the standard library.
- **`seldon/core/redrive.py`.** The new `waits_for_usage_limit` checks whether a stop's finish carries `usage_limit`.
  If it does, `auto_redrive` times it by `_time_has_come` (the stated reset, or no record in force) and does not use
  SEL-040's TCP probe. The probe answers while the account still refuses every turn, so probing would relaunch into
  the limit.
- **`seldon/core/interruption.py`.** The RESUMED clause states its cause: "the account's usage limit refused its next
  turn" when the evidence is `usage_limit`, and "its transport failed" otherwise. The clause still opens with
  "RESUMED (AD-034-R21)". The module docstring names the fourth cut-off.
- **`seldon/commands/dispatch_worktree.py`.** `finish_session` passes `limit_after_work`. It records the refusal for
  the machine (`_remember_usage_limit`) whenever the decision carries `usage_limit`, on either outcome, so every
  dispatcher holds. When it does, it skips the trial observe/void, because `remember` answers a bound trial.
- **The decision.** `docs/design/AD-038_ADDENDUM_29_a_session_the_usage_limit_cuts_off_after_work_is_interrupted.md`
  holds AD-038-R58. Its pending register record is
  `docs/decisions/register/pending/00001_6fa9684e89c0ba25_seldon-ad-038-r58_accept.yaml`, and `seldon decision
  check` reports the register clean.
- **Evidence** in `docs/evidence/usage_limit_after_work/`:
  - `cut_fixture.py` cuts `tests/fixtures/usage_limit_after_work/sq214_cut_off_after_work.jsonl` from squiddy's
    SQ-214 log: line 1195, the last model turn, with content cut; and lines 1202 to 1204, the rejected event, the 429
    turn and the result.
  - `read_finish.py` prints what each function returns.
  - `before.md` and `green.md` hold its output before and after the change.

## Tests

`tests/test_a_session_the_limit_cuts_off_after_work_resumes.py` has 13 tests. Before the change, 11 of its first 12
failed. Now all 13 pass. They cover:

- the fixture finishes `interrupted` with `resets_at` 2026-12-19T02:00:00Z, both with no Parts (SQ-214's case) and
  with Parts and an unrun gate;
- the third such cut finishes `interrupted_thrice`;
- a session whose RESULT is committed, or which exited 0, keeps its finish;
- a model turn after the refusal is not the limit's stop;
- SEL-155's no-work fixture still finishes `usage_limit`;
- the redrive waits for the hold, ends when the hold is retired or at the reset, and a transport interruption is still
  probed;
- `resume_plan` returns the kept tree, and the clause names the usage limit;
- the evidence name is pinned across the modules;
- an end-to-end dispatcher test: a cut-off session commits its work and ends `interrupted`, and the machine record
  is written. Before the reset, a probe that answers does not redrive it. At the reset it is redriven
  automatically, relaunched with `--worktree a`, the usage limit named, and `prior_tokens` carried, and it merges,
  with the first session's work on main.

I also ran the eight existing files that name `usage_limit`, `resume_plan`, `auto_redrive` or the resume clause,
together with the new file: 167 passed (`green.md`). I did not run the whole suite.

## Stop gate round 1: two reds inherited from main, fixed here

The first stop gate's scoped run (`seldon gate run`) failed 3 of 536 tests. None of them came from this change. I
extracted main's tree at this branch's base, `0d990141`, with `git archive` into /tmp and ran the same three tests
there: all three fail on main too. Main's merge gate would refuse every branch for them, and no open task owns them, so
I fixed both here:

- `test_sel171_...::test_every_test_file_that_reads_source_as_text_is_a_declared_source_reader`. SEL-236's
  `tests/test_a_task_runs_on_a_release_that_holds_its_change.py` reads `dispatch.evaluate_queue` with
  `inspect.getsource` (its line 205), and it is not declared. It is now in `seldon.yaml`
  `coverage_map.source_readers` against `seldon/commands/dispatch.py`.
- `test_dispatch_serial_transcript.py` (both parameters). SEL-246 added `context: {context_command: unset}` to every
  `dispatch_launched` payload, and the recorded transcript predates it. I re-recorded it with
  `SELDON_RECORD_SERIAL_TRANSCRIPT=1`, as SEL-116 did. After the field is removed with `sed`, the new fixture is
  byte-identical to the old one (`cmp`), so nothing else in the transcript moved.

After both fixes, the two files pass: 31 passed.

## Departures

- **Touches.** The task's Touches lists `usage_limit.py`, `interruption.py` and `finish_rule.py`. The change also
  edits `seldon/core/redrive.py` and `seldon/commands/dispatch_worktree.py`, plus the register's `pending/` record.
  Both code files are necessary:
  - the redrive must be timed, not probed;
  - the finish shell must pass the reader and record the refusal for the machine.

  Touches is a scheduling declaration only (`dispatch.parse_concurrency`), so the merge gate re-runs on any overlap.
- **The count.** I kept the limit cut-off within AD-034-R22's two resumes, the same as a transport cut-off. It is the
  same kind of stop, and a task cut off three times waits for a person. ADDENDUM 29 section 4 records this, and the
  operator may override it.
- **SQ-214 and OODA-381** are not redriven here. Both were answered by hand on 2026-12-12 and 2026-12-13.

## For factory

0. Before acting on this, check that the code is merged: `grep -q "def classify_after_work"
   ../seldon/seldon/core/usage_limit.py`. That checks a function name, never a commit sha, because the dispatcher
   rebases.
1. Question 1 of the filing: a session whose stream ends on the usage-limit refusal after model turns is the limit's
   stop, not the session's. Its finish is `interrupted` with `failure: interrupted`. `interruption.evidence` includes
   `usage_limit`, and `usage_limit` carries the refused limit and its `resets_at`. It is no longer a
   `session_failed`, so it no longer adds to `kind:session_failed:no_result`.
2. Question 2: yes. The dispatcher redrives it automatically (`dispatch_redrive`, `stop_reason: interrupted`,
   `automatic: true`) at the stated reset, or as soon as the machine's usage-limit record is retired (a served trial
   or `seldon dispatch usage-limit --lift`). The TCP probe does not trigger it. The relaunch resumes the kept worktree
   (`dispatch_launched.resume`), states "the account's usage limit refused its next turn" in its RESUMED clause, and
   counts the earlier tokens toward the cap. Uncommitted work in the kept tree is still there for it. A check-in no
   longer needs to write a carry-over addendum.
3. The refusal also writes the machine's usage-limit record, so every dispatcher holds its launches as SEL-155's
   refused launch does. Factory's lane is included.
4. Such a cut counts as one of the task's two resumes (AD-034-R22). A third interruption of any kind is
   `interrupted_thrice` and waits for a person.
