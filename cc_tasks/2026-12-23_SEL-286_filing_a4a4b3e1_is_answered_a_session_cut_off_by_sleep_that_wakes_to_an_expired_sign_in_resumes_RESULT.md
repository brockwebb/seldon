# RESULT: SEL-286, a session that slept and woke to an expired sign-in now resumes in its kept tree

**A session like CTAI-134's is now picked up again without a person.** Its finish is `interrupted`, the dispatcher
redrives it once the API's host answers, and the new session continues in the same worktree with the uncommitted work
still there. Before, it was `session_failed`, which nothing redrives.

**A sign-in that is really gone still stops for a person,** after one relaunch that spends no tokens. That relaunch gets
the 401 before any model turn, and a 401 with no work before it is never an interruption.

**Part B changed nothing:** SEL-283, whose test fixture it would repair, is not on main.

Recall used: seldon:2026-12-14_SEL-252_filing_bfd97bf0_is_answered_a_session_the_usage_limit_cuts_off_after_work_resumes_RESULT, seldon:2026-11-16_SEL-040_a_session_lost_to_the_network_is_resumed_not_blocked_an_addendum_files_in_one_call_and_a_premise_can_wait_for_launch_RESULT, seldon:AD-034-R21, seldon:LESSON-003

**Failure class:** kind:session_failed:no_result | seen before: 49 (seldon:RECALL-001, seldon:MCP-001, seldon:DISP-001, squiddy:SQ-036, factory:FAC-01, factory:FAC-02, hazbrief-mcp:HB-165, hazbrief-mcp:HB-253, ...) | cause: `read_tail` takes as transport evidence only a text that starts "API Error" and names a connection failure, or retries that reached their maximum, so a 401 after a sleep is read as neither and the sleep is never looked up (record: seldon/core/interruption.py `read_tail`, `classify`; the filing, section 1) | change: removes the cause | sfv: unclassed

**Addenda read:** none exist. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

Returned to factory as FAC-577 (`a7035f1b`), completed at filing because there is nothing to build. The filing closes
when this task merges.

## The rule (AD-034-R69, AD-034 ADDENDUM 49)

It is the task's recommended rule, kept. A finish is `interrupted` when all three hold:

1. the session made at least one real model turn;
2. its stream ends on the CLI's own authentication failure with status 401;
3. the host's power log shows a sleep between that last turn and the 401.

The evidence is named `sign_in_refused`, beside `host_slept`. If there was no sleep, or the power log cannot be read,
the finish stays as it was and `interruption.undecided` says what was seen. The exclusions and the limit of two resumes
are unchanged.

I made two choices the task left open. The sleep must come before the 401, not merely before the finish. The rule reads
the CLI's status and error fields, never its words.

**What the resumed session is told:** "the host slept, and when it woke the API refused the sign-in the session held
(401)". It would otherwise have been told that its transport failed.

**Keeping two sessions in one log apart** needed no change. The finish reads from the offset its own launch recorded. A
test runs the whole path: the first session's turns are not taken for the relaunch's, and there is no third launch.

## What the replay counted

**One finish of 2,569 kept sessions changes class: CTAI-134.** The count is the same with the real power log and when
every host is assumed to have slept (`docs/evidence/expired_sign_in/replay.md`).

Six other sessions hold the CLI's `authentication_failed` mark, and all keep their class. Four of them matter here:

- In factory OODA-378, seldon SEL-161 and squiddy SQ-213 the CLI met a 401 during its retries, tried again, and was
  served within a minute. That is why a resume is expected to work.
- hazbrief HB-165 had worked and then lost its login for good. The CLI said it "cannot be renewed" and gave no status, so
  the rule does not match it.

## Tests

15 new tests cover each case the task lists. Before the change, 10 failed, 2 could not start and 3 passed; the 3 are
streams that do not end on the 401. All 15 pass now, as do the six existing files that exercise this code: 126 tests in
all (`green.md`). I did not run the whole suite. `seldon gate plan` asks for a full gate at the merge, because
seldon's recorded reach table is out of date; that is not from this change.

## Part B

Main's `tests/conftest.py` has no `_isolated_scratch_home`, so nothing was changed and no test was written. SEL-283's
own ADDENDUM 01, already on main, asks its next session for that fix.

## What is not known

- Why the CLI did not renew its token on waking. If a relaunch comes too soon after the wake, it could get the 401 too and
  block for a person. The number to watch is whether the next relaunch of this kind is served a model turn.
- RFC 6750 is in neither graph. The addendum cites it from memory and marks it "requires verification".

## Files outside Touches

- `tests/fixtures/expired_sign_in/`: the fixture, cut from the real log with every identifier dropped.
- `state/prior_art_queries.jsonl` and `state/prior_art_receipts.jsonl`: written by the prior-art searches.

`seldon/core/finish_rule.py` changed only in its description. `tests/conftest.py` is unchanged.

## For factory

**Nothing to build:** the change is all in seldon's finish, and it reaches factory with the next seldon release.

1. **Is such a session cut off by its host, and can its relaunch resume the kept tree?** Yes to both. Its finish is
   `interrupted`, with `sign_in_refused` and `host_slept` in `interruption.evidence`. The dispatcher redrives it, at
   most twice, and the relaunch opens the same worktree with its uncommitted files. No addendum is needed to carry them.
2. **What tells it apart from a sign-in that is really gone?** The relaunch. If the sign-in is gone, the relaunch ends on
   the 401 before any model turn, is `session_failed`, and waits for a person. `interruption.undecided` on that finish
   says so. A 401 after work with no sleep on record also waits for a person.
3. **A correction to the filing's count:** no other kept log ends on an expired-token 401, but three sessions met a 401
   in the middle and recovered without help: OODA-378, SEL-161 and SQ-213.
