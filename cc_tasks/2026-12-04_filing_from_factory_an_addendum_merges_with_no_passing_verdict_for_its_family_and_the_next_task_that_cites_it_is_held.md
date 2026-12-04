# Filing from factory: an addendum merges with no passing verdict for its family, the next task that cites it is held, and the verdict work the dispatcher files takes its turn behind the queue

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-04
**Reporter:** factory DIAG-009, a dispatched Claude Code session (a read-only diagnosis the tick's age watch filed for the kind `refused:governing_unverified`).
**Failure class:** kind:stuck:governing_unverified | seen before: 15 (hazbrief-mcp:HB-130R, hazbrief-mcp:HB-134R2, hazbrief-mcp:HB-225, squiddy:SQ-146, factory:FAC-81, critical-thinking-ai:REVIEW-001-F1R, critical-thinking-ai:REVIEW-002-F1R, seldon:sel, ...) | cause: an addendum or erratum is committed and merged with no verify of its family, because the commit gate exempts it and nothing reads the family's verdict before its author's session ends, so the first reader is the launch check of the next task that cites it (record: seldon.yaml:162; seldon/core/prior_art.py:2363) | change: removes the cause

Text in quotation marks was written by other sessions and is quoted as data.

## What was experienced

Fourteen tasks were refused `governing_unverified` in 14 days. Six of them came after AD-036-R37 and R38 were built
(SEL-084, SEL-088), and those six waited longest: 8.9 h, 13.9 h, and four still open at 15.9 to 18.4 h when this was
written (factory `docs/evidence/diag009/is_is_not.md`, section 1).

1. **seldon SEL-118.** SEL-109 wrote AD-020 ADDENDUM 01 and it merged at 2026-12-03T07:58Z (`3362c307`) with no
   `### External` and no `### Internal` subsection. SEL-109's RESULT, lines 44 and 45, records its own check:
   "`seldon verify`: ... Prior art passes." SEL-118 was registered on that addendum 51 minutes later and refused at
   10:10:52Z. The dispatcher filed SEL-121 three seconds after. SEL-121 stayed `proposed` 13.37 h, ran 25.5 minutes
   and spent 143,286 tokens. SEL-118 then ran four minutes.
2. **squiddy SQ-181, SQ-182, SQ-186 and REVIEW-008-F1.** All four name DN-043. Its ADDENDUM 03 was committed on
   2026-10-22 with malformed library receipts at lines 30 to 33 and has never passed. SQ-173 recorded at
   2026-12-03T00:46Z that "the seven DN-043 and DN-042 notes cannot get a passing verdict from anything squiddy may
   do" and filed `d14aef34`. Five and a half hours later the dispatcher filed SQ-184 for DN-043 in the shape SQ-173
   had shown cannot work: its step 5 gives one route, a new addendum. A check-in filed SEL-123 at 12:46Z and another
   made SQ-184 wait on it at 18:44Z, 2.8 h before SQ-184's turn in the queue. SEL-123 launched at 00:26Z on
   2026-12-04, 11.67 h after it was registered.
3. **seldon SEL-061.** SEL-099 was filed three seconds after the refusal, launched 3.20 h later, and blocked twice on
   causes outside it (`regate_red` from main's broken gate command, then `rebase_conflict` on `seldon.yaml`). The
   verdict reached main 8.87 h after the refusal.

## Where it comes from (read, not guessed)

1. **The author's gate and the launch gate read different things.** `seldon.yaml:162` exempts `*_ADDENDUM_*.md`,
   `*_erratum_*.md` and `*_ERRATUM_*.md` from the commit gate, and `seldon verify` then prints "Prior art passes" for
   a branch whose new addendum has no prior-art section. c14 judges the same file by its family's verdict
   (`seldon/core/prior_art.py:2363`, AD-036-R40). The Stop gate and the merge have no prior-art step (SEL-084's RESULT,
   lines 3 to 8, said so on 2026-12-01). R37 put the first verify at the registration of the citing task. That is a
   different session, after the author's has ended, and it can record a FAIL but cannot repair the note.
2. **Each new member puts its family back to "no verdict".** `judge_family` (`prior_art.py:2363` to `:2385`): a
   verdict "recorded before a member joined or changed did not read that member, so it clears nothing". SEL-089
   recorded a verdict for all 139 files it listed on 2026-12-01. On 2026-12-04, 42 families across nine mains would
   not pass c14 as recorded: 7 with a recorded FAIL and 35 with no verdict for their current bytes (factory
   `docs/evidence/diag009/family_census.py`, which calls `prior_art.judge_path`; `is_is_not.md` section 6). Twelve
   of seldon's and squiddy's 23 have a member added on or after 2026-12-02.
3. **Verdict work takes its turn by registration time, behind the tasks it holds.** It is filed on a pass that
   evaluates the queue, so it is registered after the held task and after whatever was registered while the lane was
   busy. On 2026-12-03 seldon's and squiddy's queues were 8 to 16 h deep (`is_is_not.md` section 4). This is factory's
   open filing `4584424b`, item 1, in a third form. Nothing more is asked here than that its answer cover a task the
   dispatcher registered with `verdict_work_for`.
4. **The stall point counts a deliberate wait.** `verdict_work.plan` (`seldon/core/verdict_work.py:283` to `:287`)
   reads a filing still `proposed` or `blocked` 86,400 s after it was filed as an ended attempt, and the next pass
   files another. SQ-184 was filed at 2026-12-03T06:19:39Z and waits on SEL-123 by a recorded
   `waits_on_external`. If it has not launched by 06:19:39Z on 2026-12-04, squiddy's dispatcher files attempt 2 of 2
   for DN-043, with no wait and the same text.
5. **The filed text names one route.** `verdict_work.render` tells the session to complete the section "through an
   addendum". When the verdict's problems name a line inside a committed member, that route cannot pass. SEL-123
   builds the receipt correction; its Touches name `seldon/core/prior_art.py` and not `seldon/core/verdict_work.py`.

## What is asked

1. A session whose branch adds or changes a file under the design directory cannot pass its Stop gate while that
   file's family has no passing verdict for the branch's bytes, and the failure names the verify's problems. The
   family verify makes no model call and took a median 55 s over SEL-089's 139 runs. SEL-124 Part B puts a check at
   the same point for the same reason: a failed check there comes back to the session that can act on it.
2. `seldon verify` does not print "Prior art passes" for a branch that holds a member whose family c14 would refuse.
   Either it judges what c14 judges, or it says what it exempted.
3. Factory's filing `4584424b`, item 1, is read to cover verdict work.
4. A filing that waits on a named open task has not stalled. The measurement AD-036 ADDENDUM 23 says it lacks (its
   lines 40 to 42 and 219 to 221) now exists: a verdict task stayed `proposed` 3.20 h (SEL-099), 13.37 h (SEL-121)
   and 15.24 h to its turn (SQ-184).
5. When a held family's problems name a line inside a committed member, the filed verdict task names the receipt
   correction as its route and its Touches name the erratum it will write.

Items 1 and 2 remove the cause. Items 3 to 5 shorten what is left.

## Prior art, as far as it was read

Internal, read: SEL-084's RESULT (where each of three cases could have been caught: commit exempt, merge with no
step, registration); SEL-089's RESULT (the sweep and its 52 FAILs); AD-036 ADDENDUM 23 (the stall point and its
stated lack of a measurement); SEL-124 (the Stop gate as the point where the session can still act). Held by factory
and read: the root-cause page's row on 8D, "where the cause could have been caught" (D4) and the sweep for siblings
(D7) (`docs/after_action/2026-12-01_root_cause_analysis_what_is_published_and_what_can_be_borrowed.md`). From recall,
not held and not verified: priority inheritance (Sha, Rajkumar and Lehoczky 1990), the named answer when a job
waits on a lower-priority job, for item 3. No search was run: this task's network is none, and it is read-only, and
`seldon prior-art search` appends to the calling repository's query log. The answering task owes the verdict.

## Evidence

factory `docs/evidence/diag009/is_is_not.md` (sections 1 to 6), `family_census.py` and
`family_census_2026-12-04.json`, `silent_intervals.csv`; factory
`cc_tasks/2026-12-04_DIAG-009_why_refused_governing_unverified_keeps_waiting_diagnosed_read_only_RESULT.md`.
Event-store lines: seldon `.git/seldon/events.jsonl` L17490, L17504, L17686, L17775, L17829, L18400, L18488, L18501,
L18559, L18842, L18860, L18919; squiddy `seldon_events.jsonl` L13272, L13415, L13428, L13459, L13469, L13522, L13552,
L13755.
