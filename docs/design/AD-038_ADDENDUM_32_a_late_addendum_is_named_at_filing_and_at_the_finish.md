# AD-038 ADDENDUM 32: a late addendum is named at filing and at the finish

**Date:** 2026-12-24. **Status:** Accepted. Decided in the task that builds it, SEL-287
(`cc_tasks/2026-12-23_SEL-287_filing_0a2d2765_is_answered_a_late_addendum_is_said_to_be_late_and_a_finish_names_what_its_session_was_not_given.md`,
filed by factory OODA-553). The operator may override it afterwards.
**Answers:** factory filing `0a2d2765`
(`cc_tasks/2026-12-22_filing_from_factory_an_addendum_filed_after_its_task_launched_is_accepted_and_never_read.md`), both
of its questions.
**Adds:** AD-038-R59, R60, R61. **Extends:** AD-038-R26 (an addendum files in one call and is read beside its task at
launch). **Reads, does not amend:** AD-038-R24, AD-034-R21 and AD-038-R58 (an interrupted session resumes).
**Code:** `seldon/core/filing.py` (`addendum_delivery`, `file_addendum`), `seldon/core/dispatch.py` (`addenda_on`,
`addenda_not_given`), `seldon/commands/dispatch.py` (`_addenda_reading`, `_emit`), `seldon/commands/dispatch_worktree.py`
(`resume_for`, `resume_prompt`, `merge.addenda_written`), `seldon/commands/cc.py` and `seldon/mcp_server.py` (the replies).
**Tests:** `tests/test_a_late_addendum_is_said_to_be_late.py`,
`tests/test_a_finish_names_the_addenda_its_session_was_not_given.py`.
**Evidence:** `docs/evidence/late_addenda/` (`red_filing.txt`, `red_finish.txt`, `replay.md`).

## 1. Why

A session reads its task's addenda once, before it starts. R26 files a later one just the same, and the reply said it
would be read at launch. Factory's FAC-546 found 20 filed after the last launch with a session log to check. One reached
its session and two were the session's own. The other 17 were instructions nobody received. No filer was told, and no
finish said so. SEL-158 built the version its two late addenda had replaced, and SEL-170 was a second task for the rest.

Some late addenda are right: they are written for the next launch of a stopped task. So nothing here refuses one.

## 2. Prior art

### External

- **Delivery status notifications** (RFC 5321 section 6.1, RFC 3464): a mail system that accepts a message and cannot
  deliver it must tell its sender. *Followed:* accepting an addendum is not delivering it, and the filer is told which.
  Named from memory and not held in either graph; requires verification.
- factory's FAC-546 (`docs/evidence/fac546/diagnosis.md` section 7) read the published work on instructions that arrive
  in pieces. It measures what they cost the reader, and says nothing about telling the sender. The task made no outside
  search, because the change reports a fact the event store already holds.
- saved receipt: f0f82b6aebf12b63
- saved receipt: 9d0f1e52b50534de

  By the lines the two searches printed, the rows match words such as "message" and "instructions". None is about
  telling a sender that a message was not delivered.

### Internal

- AD-038 ADDENDUM 12 (R26): the one call, its lock and its reply. *Followed;* the reply gains one line.
- SEL-167: every finish carries what its Stop gate could not run, written in the one function all finishes pass through.
  *Followed:* the new field is written in the same place.
- AD-034 ADDENDUM 10 (R21): an interrupted session resumes in its kept tree. *Followed,* and section 4 closes a gap in it.
- saved receipt: ccdbe1b005e00c7b
- saved receipt: e419835fa88b94cf

## 3. Rulings

- <a id="AD-038-R59"></a>**AD-038-R59. When an addendum is filed, the reply of `seldon cc file` and of `seldon_cc_file` shall say whether a session is due to read it, from the task's state in the graph and its launch record, and the addendum shall be filed in every case.**
  A task still to be launched keeps the reply it had. A running one: its session is not due to read this, and a relaunch
  or a new task would carry it. An ended or merged one: no session is due, and a new task is the way. A blocked one: the
  next launch reads it, if there is one. If the record cannot be read, the reply says so and promises nothing.
- <a id="AD-038-R60"></a>**AD-038-R60. Every `dispatch_finished` shall carry `addenda_not_given`, the paths of the task's addenda on main that its launch did not give its session, and the field shall change no outcome.**
  `[]` means none. `null`, with the reason in `addenda_not_given_error`, means that it could not be read. Given means
  listed by `dispatch_launched` (`criteria.c3.addenda`) or held by the commit the session's worktree was cut from. The
  session's own addenda are left out.
- <a id="AD-038-R61"></a>**AD-038-R61. A launch that resumes a kept worktree shall name in its prompt each of the task's addenda that is on main and not on the kept branch.**

## 4. What was decided, and why

- **A session that files on its own running task gets a different notice.** It wrote the text, so "this session is not due to
  read it" would be false. It is told that no other session is due to read it and to say in the RESULT what it changes. The
  commit names the session (`Filed-by-session:`), so the finish knows its own from another's. An addendum its branch
  committed is known from what the merge wrote, and is recorded as `merge.addenda_written`.
- **The launch's list is not the whole of what a session was given.** An addendum filed between the pass's look and the cut
  is in the session's tree. FAC-482's was, and its session read it. So the commit the tree was cut from counts too.
- **The list also says more than a resumed session was given, which is why R61 exists.** The list is read from the
  primary. A resumed session reopens a tree cut earlier, which does not hold what was filed since, and its prompt did not say
  so. Without R61, "the next launch reads it" would be false for an interrupted task. No past resume met this.
- **An addendum filed after the finish gets nothing more than R59.** The replay found six. One was filed on a merged
  task: its filer would now be told that no session is due. Five were filed on blocked tasks that were never launched again: their
  filers would be told that the next launch reads it, if there is one. Four of those tasks were superseded by hand, and the
  fifth is still blocked, where the held list shows it. A second mechanism would report what the filer was just told.
- **Read the newest finish.** An addendum named at one finish may be read by the next launch, as SEL-283's and DIAG-008's
  were. The next finish then carries `[]`.
- **Rejected: refusing a late addendum, or holding a merge for one.** Either would stop the ones written for a relaunch.

## 5. What this does not cover

- A task that ends with no `dispatch_finished`: one launched by hand, or completed by `seldon cc complete`.
- An addendum written to disk by another tool, or committed with git. Its filer sees no reply. The finish still names it.
- Whether an addendum that was given was acted on.

## 6. What it should do, and what would refute it

- Over the record, the rule names all 11 of the 17 undelivered addenda that were on main at the task's last finish, and
  none that was delivered (`replay.md`).
- After release, `addenda_not_given` on a task's newest finish should agree with a reading of its session log. A named
  addendum whose text is in that log refutes R60, and so does an unnamed late one whose text is not.
- The number to watch is the count of tasks whose newest finish names an addendum: 9 in the record to 2026-12-24.

## 7. How it is undone

Revert the SEL-287 commits and supersede R59 to R61. No stored record needs changing. Readers must treat a finish with no
`addenda_not_given` key as unread, as every finish before this one is.
