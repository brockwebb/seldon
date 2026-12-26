# AD-038 ADDENDUM 34: a task registered by a session whose branch is kept reaches main with its file

**Date:** 2026-12-25. **Status:** Accepted. Decided in the task that builds it, SEL-307
(`cc_tasks/2026-12-25_SEL-307_filing_cb542863_is_answered_a_task_registered_by_a_session_whose_branc.md`). The operator may override it afterwards.
**Answers:** factory filing `cb542863`
(`cc_tasks/2026-12-05_filing_from_factory_a_kept_run_s_registered_follow_ups_reach_main_s_re.md`), its three asks.
**Amends:** AD-038-R25 (Amendment 34.1). No new ruling. **Reads, does not amend:** AD-038-R20, AD-040-R4.
**Code:** `seldon/core/kept_events.py` (`kept_registrations`), `seldon/commands/dispatch_worktree.py` (`land_kept_registrations`),
`seldon/commands/dispatch.py` (`reconcile-kept`, `_stuck_refusals`), `seldon/core/dispatch.py` (`SOURCE_FILE_MISSING`).
**Tests:** `tests/test_a_kept_sessions_registered_task_reaches_main_with_its_file.py`. **Evidence:** `docs/evidence/kept_registrations/`.

## 1. Why

On 2026-12-25 arnold's ARN-012 found Postgres shutting down and filed the repair, `5930a079`, from its own branch. The branch was kept, because its
gate needs Postgres. R25 carried the registration to main and left the file behind. For 19 passes the dispatcher said `source_file_missing`: the
repair waited for the branch and the branch waited for the repair. A person ended it.

Kept sessions had registered 48 tasks by then. 17 of them waited for their file, up to 5.6 hours, and 2 never got it (`open_without_a_file.md`).

## 2. Prior art

### External

- **The transactional outbox pattern:** a record and the message that announces it are committed together, or neither is. *Followed* in its aim: main never
  announces a task it cannot show. Not in its form: the registration and the file were one commit on the branch, and what separates them is the
  reconcile, so the repair is made there. Named from memory and not held in either graph; requires verification.
- saved receipt: ad5b3a22b58c8f40

  By the lines the search printed, the rows match words such as "state" and "transactional". None is about committing a message with its record.

### Internal

- AD-038 ADDENDUM 11 (R25) and AD-040-R4: what a kept finish does with a session's lines in each store placement. *Amended* here.
- AD-038-R20: a registration commits its file. *Followed:* the file is brought as that commit left it.
- SEL-046 and SEL-256: a kept branch still merges, and reads as on main, after main holds its lines. *Followed:* the same is tested for its files.
- SEL-140: an alarm for a refusal that no later pass can clear. *Followed* for the missing file.
- saved receipt: cdbb5578883d042c
- saved receipt: ad4092144d90a9cc

## 3. The ruling, as amended

<a id="AD-038-R25-SEL-307"></a>Amendment 34.1, of AD-038-R25: At every kept finish, in both store placements, each open task registered from the kept branch whose task file main lacks shall reach main with that file and the addenda of its stem that the branch added, byte for byte as the branch holds them, committed through main's hooks, one commit per task; no other file of the branch is brought. When the kept task is withdrawn, superseded or rejected, a task its own session registered and whose file main lacks is withdrawn instead, with a reason that names the kept task and the branch. A path main already holds with other bytes is never overwritten. What was brought, withdrawn or could not be brought is written in one `kept_registrations` event, each with its reason, and no failure of this step undoes the finish. `seldon dispatch reconcile-kept` runs the same step. A task whose file main lacks on two passes in a row, and which no live session's tree holds, is raised once in the dispatcher's own record as `dispatch_stuck` with the criterion `source_file_missing`.

## 4. What was decided, and why

- **The file is brought, not the task held.** The filing offered both. Holding a task as part of its kept branch keeps main's record true and
  leaves arnold's deadlock where it was, because the branch may be waiting for that very task. The task's own spec was accepted when it was
  registered, and it does not depend on whether the session's other work merged.
- **A task that needs its parent's work says so with `After:`, and nothing is inferred.** The order it declares is an edge in the graph already, so
  it waits as `predecessor_unfinished` until the parent is done. 15 of the 19 tasks above did declare it, all the review follow-ups among them. The four
  that did not could run alone, and one was arnold's repair. Guessing a dependency from the text would hold tasks like that one again.
- **An unwanted parent's tasks are withdrawn, as R25 closes its Issues.** They would otherwise stay open with no file. The reason says how to file
  one again. A task whose file is already on main is left alone: somebody took it up.
- **This step does not depend on the first.** It reads main's store and asks main by content. So a commit the hooks refused is tried again by
  `reconcile-kept`, though no event line is left to carry, and a second run brings nothing twice.
- **What a refused commit wrote is removed.** An uncommitted task file on main stops the whole queue.
- **A fresh redrive abandons no registration now.** The second session starts from a main that holds the first one's tasks, so it can see them. It
  may still file one of its own on the same subject; nothing here compares them.
- **The alarm is added.** `dispatch_stuck` counted candidates only, and a task without its file is not one. Factory's age watch lists such a task, but in
  factory's record, and by age. In arnold's 19 passes it raised the queue that stood still, not this task.
- **A live session's task is not an alarm.** Its file comes with the merge. Without this, every follow-up a session files would ring.

## 5. What it should do, and what would refute it

- **Predicted:** no open task on main lacks its file because of a kept finish. `survey.py` counts them, and after this it should name none that a
  `kept_registrations` event does not explain.
- **Refuted if** a task a kept session committed with its file is still `source_file_missing` on the next pass, if a kept branch later fails to merge over
  the file, or if any other file of the branch reaches main.
- **Tried first** in a temporary repository: arnold's case is a candidate and launches on the next pass, in both placements, and the kept branch then merges by
  `regate` with one copy.

## 6. What this does not cover

- **A session that dies before it commits the file.** The task is named `not_on_the_branch`, and a person decides.
- **A parent withdrawn after its branch was kept.** Its registered tasks already have their files, and stand as main's own.
- **An addendum filed on the kept branch to a task registered elsewhere.** It stays there, as before.

## 7. How it is undone

Revert the SEL-307 commits. Files already brought to main are ordinary task files and stay.
