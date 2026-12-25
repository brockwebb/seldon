# AD-037 ADDENDUM 19: a session is told once of a Part it did not record

**Date:** 2026-12-25. **Status:** Accepted. Written by SEL-298
(`cc_tasks/2026-12-25_SEL-298_filing_ad943b1d_is_answered_a_session_that_ends_with_a_result_and_an_u.md`), which answers
factory's filing `ad943b1d`.
**Adds:** AD-037-R38.
**Reads, does not amend:** AD-034-R41 as amended by SEL-111 (the finish's Parts rule), AD-034 ADDENDUM 04 (the no-progress
rule), AD-037-R25 (the andon).
**Code:** `seldon/core/stations.py` (`stop_gate`, `unrecorded_parts_message`), `seldon/commands/dispatch_stations.py`
(`_unrecorded_parts`), `seldon/commands/dispatch_worktree.py` (`parts_reading`, `WORKTREE_CLAUSE`).
**Tests:** `tests/test_a_session_is_told_of_a_part_it_did_not_record.py`.

## 1. What was wrong

A task is completed only when every Part its header declares has a `part_complete` record (SEL-111). The Stop gate read only the
Parts a session had recorded. A session that recorded none had nothing to check and ended. The finish found the gap after the
merge, when the session that could have closed it was gone. squiddy's SQ-257 finished both its Parts and was relaunched only to
record them.

The launch line said "Run `seldon dispatch part-complete` from here". It named no option and no rule. After a compaction that
session read it as "only for multi-part partial finish".

From 2026-11-24 to 2026-12-25 this happened to 19 of 2,083 sessions. Ten had finished the Part; nine had left it unrecorded on
purpose (`docs/evidence/unrecorded_parts/replay.md`).

## 2. Prior art

### Internal

- SEL-052, SEL-124 and SEL-143 (AD-037-R31) each moved something the finish would refuse on into the Stop gate, so the session
  that can still fix it is told. *Followed.* Departed from in one way: those are failures and hold the session until they are
  fixed or make no progress. An unrecorded Part may be right, so it is asked about once.
- SEL-111 and SEL-233: which Parts a merge carries. *Followed:* the gate calls the finish's own reading.
- saved receipt: d7f93988a9fb1baa

### External

The task's Network line is `none`; nothing was fetched.

- Claude Code's Stop hook as a completion gate, as `stop_gate`'s docstring cites it. *Followed.*
- saved receipt: 50b9c8ff264639d3

  The graph rows share words with the query (process control, traceability, specifications); none is about a completion gate.

## 3. The ruling

- <a id="AD-037-R38"></a>**AD-037-R38. A session that ends with a RESULT and a declared Part unrecorded is told so once.** When a dispatched session tries to end, its RESULT is at the path the finish reads, and the finish would find a Part of its `**Parts:**` header missing, the Stop gate refuses that end once per launch and names each missing Part with its `seldon dispatch part-complete --part <name>` command. The message says that a Part not finished is not to be recorded, and that the RESULT says why. The next Stop does not ask again. Which Parts are missing is the finish's own reading, taken as if the session's HEAD were on main. The ask is a reminder, not a failed check: it does not change the gate's verdict, it is not a round of the no-progress rule, and it keeps no branch off main. It is not made without a RESULT, after a stop written since the launch, for a task with no `**Parts:**` header, or on the round that ends a session for no progress. The `stop_gate` record carries `parts_unrecorded`, with the Parts missing and whether they were asked for. Neither the gate nor the finish writes a `part_complete` for a session.

## 4. What follows from it

- **The finish is unchanged.** A session that ends with a Part unrecorded merges and is blocked `parts_not_in_merge`, as before.
- **Why the verdict does not change.** With a failing verdict, a session that stopped early on purpose would be kept off main
  (`stop_gate_unpassed`), though its finished work merges today.
- **Why the session's HEAD is read.** A resumed session often carries an earlier launch's commits and does not record that Part
  again. Main holds them only after the merge, so a reading of main alone would ask for a Part nobody owes.
- **The launch line** now reads "For each Part you finish, run `seldon dispatch part-complete --part <name>` from here, also when
  the task has only one".

## 5. What to watch

`docs/evidence/unrecorded_parts/prediction.md` holds the prediction and what would refute it. The number that shows it works is
`parts_not_in_merge` finishes whose session had finished the Part.
