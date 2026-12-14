# AD-038 ADDENDUM 29: a session the usage limit cuts off after it has worked is interrupted, redriven when the limit's hold ends, and resumed in its kept tree

**Date:** 2026-12-13. **Status:** Accepted. Implemented by SEL-252
(`cc_tasks/2026-12-14_SEL-252_filing_bfd97bf0_is_answered_a_session_the_usage_limit_cuts_off_after_work_resumes.md`),
filed by factory OODA-422. The operator may override it afterwards.
**Answers:** factory's filing `bfd97bf0`
(`cc_tasks/2026-12-12_filing_from_factory_a_session_the_usage_limit_cuts_off_after_it_has_worked_is_recorded_session_failed_and_not_resumed.md`),
both of its questions.
**Extends:** AD-034-R21 (the class of an interrupted session) and R22 (its count and its tokens), with a cut-off read
from the usage limit; AD-038-R53 and R56 (when a stop the limit caused is redriven). R53's own class, a launch the limit
refused before any model turn, is unchanged. **New:** AD-038-R58.
**Code:** `seldon/core/usage_limit.py` (`read_stream`'s `refused_last`, `classify_after_work`; the module docstring's
rule replaced); `seldon/core/finish_rule.py` (`classify_finish` step 5b, the `limit_after_work()` reader, one
`interruption()` reading per finish); `seldon/core/redrive.py` (`waits_for_usage_limit`, `auto_redrive`);
`seldon/core/interruption.py` (the RESUMED clause names its cause); `seldon/commands/dispatch_worktree.py`
(`finish_session` passes the reader and records the refusal for the machine on either outcome).
**Tests:** `tests/test_a_session_the_limit_cuts_off_after_work_resumes.py` (13), and the eight files that name
`usage_limit`, `resume_plan` or `auto_redrive` unchanged and passing (`docs/evidence/usage_limit_after_work/green.md`).

## 1. Evidence

From the filing's section 1 and this task's step 1 (`docs/evidence/usage_limit_after_work/before.md`):

- squiddy SQ-214's first session (task `b7888994`, launched 2026-12-12T07:30:35Z) did 249 turns. Its stream ends on a
  `rate_limit_event` with `status: rejected` and `resetsAt` 2026-12-19T02:00:00Z, the CLI's `<synthetic>` turn with
  `api_error_status: 429` and `api_error: usage_limit_reached`, and a `result` record with `terminal_reason:
  api_error`. That is the same signal as SEL-155's refused launches, after 249 turns instead of none.
- `usage_limit.classify` returned None for it, because the session had worked. The module docstring said so on
  purpose: "a session that did work and then met the limit stopped for its own reasons too". `interruption.classify`
  did not class it either (no transport error, no exhausted retries). The finish recorded `session_failed`, which
  nothing redrives. It sat blocked 15 hours. Its relaunch was a fresh session, because `resume_plan` resumes only
  `interrupted`, and it left 342 uncommitted lines in the kept tree for a check-in to notice. Factory OODA-381 (69
  turns) ended the same way.
- `before.md` reproduces the recorded finish exactly from the fixture and SQ-214's own finish facts.

## 2. Prior art

### Internal

- **SEL-155 (AD-038-R53, R54), followed** for the reading: the newest `rejected` `rate_limit_event` and its `resetsAt`,
  never `overageStatus`. It also shows that a launch the limit refused is the account's stop and not the session's.
  Its one exclusion, "did work", is what this addendum removes.
- **SEL-040 (AD-034-R21, R22), followed** for the outcome: an `interrupted` finish keeps its worktree, is redriven
  automatically, and its relaunch resumes the kept tree with the interruption stated, at most twice, with its tokens
  carried toward the cap. Its class rests on Kubernetes' pod failure policy, where a disruption is classed before it
  is counted. A session the account stopped mid-run is that kind of stop.
- **SEL-237 (AD-038-R56), followed** for when: a limit's stop is redriven at its stated reset, or once no record is in
  force, whichever is first.

### External

- HTTP 429 Too Many Requests with `Retry-After` (RFC 6585 section 4; RFC 9110 section 10.2.3). The refusal says when
  to come back. It is a refusal, not a failure, whatever the client sent before it.
- Preemption is requeued, not failed. Slurm's `--requeue` requeues a preempted job, and Kubernetes' `DisruptionTarget`
  condition takes the `Ignore` action. Both are named as SEL-040 named them, not fetched (`Network: none`).

**Followed:** SEL-040's outcome and SEL-155's reading. **Departed:** SEL-155's "did work" exclusion. It is replaced by
the rule below and its reason.

## 3. Rulings

- **AD-038-R58. A worktree session whose stream carries a `rejected` `rate_limit_event` with a reset time and no model turn after it, that exited non-zero, did not commit its RESULT, and had worked (a model turn in its stream, or a model served it), is finished `interrupted`, or `interrupted_thrice` as AD-034-R22 counts, unless the interruption reading excludes it (a station stopped it, or its Stop gate let it go); its interruption reading names the evidence `usage_limit` and its finish carries the refused limit as `usage_limit`; the refusal is recorded for every dispatcher on the machine as R54 records a refused launch; its automatic redrive waits for the limit as R56 times a `usage_limit` stop (its stated reset, or no record in force), not for SEL-040's probe; and its relaunch resumes the kept worktree, its tokens carried toward the cap, with the RESUMED clause naming the usage limit as the cause.**
  The account refused the session's next turn. The session did not stop for its own reasons, so its stop is
  classed with the network's, not counted as its own failure. The probe is not the signal here: the API's host
  answers a TCP connect while the account refuses every turn, so a probed redrive would relaunch into the limit. "No
  model turn after it" keeps out a session the limit refused once and then served again, which ended for some other
  reason. A session that met the limit and then committed its RESULT, or exited 0, keeps its own finish (the regate
  or the merge answers it). A launch that did no work stays R53's `usage_limit`: `classify` and
  `classify_after_work` never both answer.

## 4. What is not changed

- R53's class, its outcome name and its exclusion from AD-034-R22's resumes. SEL-155's fixture finishes `usage_limit`
  as before.
- AD-034-R22's count. A limit cut-off after work is one of the task's two resumes, as a transport cut-off is. A third
  interruption of either kind is `interrupted_thrice`, and the machine still learns of the refusal.
- A transport interruption is redriven on the probe, as before.
- SQ-214 and OODA-381 are not redriven here. Both were answered by hand on 2026-12-12 and 2026-12-13. This rule
  applies to finishes after it is released to each repository.
