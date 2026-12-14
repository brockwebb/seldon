# RESULT: SEL-251, filing adddcdba is answered: a renumbered task carries its own lowercase code in its new paths

**Task:** bf91b948. **Branch:** `worktree-deep-drifting-crane`. **Part A:** done.
**Answers:** seldon:adddcdba (factory FAC-399's filing).

Recall used: none. The hits (SEL-066's and SEL-071's RESULTs, AD-038-R18) were read as the task's governing record
and the form follows them, as said below; they did not change the approach the task set.

**Built:** `ooda.rereferenced` (`seldon/core/ooda.py`) takes `project_dir=` and, given it, carries the old code in
lowercase without its hyphen (`CTAI-100` → `ctai100`) where it stands as a path segment in a path word and the path up
to and including that segment does not exist in the project. `repair`, its only caller, now passes its project dir.
Each carried line is one more `next_number` change in the returned changes list, so the retry's
`registration_retried` record shows it to the filing session. No ADDENDUM was found for this task.

## Evidence

- `docs/evidence/renumbered_lowercase_paths/before.md`: at base `0d990141`, CTAI-102's lines 13 and 35 (the filing's
  section 1) plus a glob line, old `CTAI-100`, new `CTAI-102`. Only the glob line changed; both `ctai100` segments were
  kept. Produced by `sel251_before.py`, kept beside it.
- Red first: `tests/test_a_renumbered_task_carries_its_own_lowercase_paths.py` (8 tests) ran before the change with
  **7 failed, 1 passed**. The one that passed pins the old behaviour without a project dir.
- `docs/evidence/renumbered_lowercase_paths/green.md`: the new file plus the seven existing files `grep -l` finds naming
  `rereferenced` or `number_taken` (`test_default_name_keeps_the_task_token`, `test_num001r_task_numbers_allocated`,
  `test_one_piece_of_work_filed_once`, `test_plan_item_filed_once`, `test_sel014r_registration_retry`,
  `test_sel066_part_a_filing_governed_commits_and_protected_paths`, `test_sel071_part_a`): **161 passed in 84.58 s**,
  through dotenv with the primary's `.env`. Its after-state reading carries all three lines to `ctai102`/`CTAI-102`.
- The whole suite was not run, as the task says.

## Decided here, with grounds

- **The filing's three questions.** (1) Yes, a `number_taken` retry carries the own lowercase code in a path segment.
  (2) Own is told from other by whether the path exists in the project at filing. (3) No separate refusal or warning:
  each carried line is in the retry's changes list, which the filing session already reads.
- **The form follows SEL-066 and SEL-071; it departs from neither.** SEL-066 (AD-038-R18 ADDENDUM 19) carries only
  references that resolve to this file and leaves a bare `SEL-059`; the bare `CTAI-100` and a bare lowercase `ctai100`
  with no `/` are still left. SEL-071 F-12 left a sibling whose stem starts with this one; the same whole-segment rule
  is applied here, so `ctai1000/`, `xctai100/` and `ctai100.md` are not carried. Prior art: Fowler, *Refactoring*,
  "Rename", as the docstring already cites.
- **A segment** is the whole text between `/`s, or from the word's start to a `/`, or from a `/` to the word's end, in
  a word holding a `/` (delimited by space, backtick or quote, as `_GLOB_WORD_RE` delimits a glob word). A trailing
  `,` after the segment ends it (`ctai100,`); a trailing `.` does not, so prose like `.../ctai100.` is left. That is
  the conservative side: a missed carry shows as today's failure, a wrong carry would rewrite another task's path.
- **Without `project_dir`, nothing lowercase is carried**, because own cannot be told from other. The keyword defaults
  to None so other callers (none today) keep the old behaviour.
- **The existence test on the record.** It holds for CTAI-102: `docs/evidence/ctai100/` was CTAI-100's own future
  directory and did not exist when CTAI-102 was filed. One limit, recorded and not built: a body that names a
  predecessor's directory that the predecessor has not yet written (it is still on its branch) reads as absent and is
  carried. That needs a body citing the taken number's directory as input before that task has run, which no filing
  on the record shows; the carried line is visible in the changes list if it happens.

## Failure class

**Failure class:** kind:huddle:check_unrunnable | seen before: 9 (seldon:QC-002, seldon:SEL-006, seldon:DESK-003, critical-thinking-ai:CTAI-033R2, seldon:SEL-216, seldon:SEL-224, seldon:SEL-214, critical-thinking-ai:CTAI-102, ...) | cause: `seldon/core/ooda.py` `rereferenced` builds its token from the upper-case code with its hyphen and applies it only inside a glob word, so CTAI-102, drafted as CTAI-100 and renumbered, kept `docs/evidence/ctai100/` in its Touches and its one check (record: seldon `cc_tasks/2026-12-12_filing_from_factory_a_task_renumbered_at_filing_keeps_its_old_number_in_its_lowercase_paths.md` section 1; critical-thinking-ai event store lines 5244 and 5247) | change: removes the cause | sfv: none

Cause confirmed: `before.md` shows both `ctai100` segments kept at base `0d990141`, and `green.md`'s after-state
reading shows them carried to `ctai102`.

## For factory

Filing `adddcdba` is answered. A `number_taken` retry now carries the task's own old code, written lowercase without
its hyphen (`ctai100`), where it stands as a whole path segment and that path does not exist in the filing project:
CTAI-102's Touches and check would now read `docs/evidence/ctai102/` and `scripts/ctai102/`. A path under the old code
that does exist is taken to be the holder's material and is left. Each carried line appears in the retry's
`registration_retried` changes, as the old stem and glob already did, so a filing session sees it. Factory may keep its
workaround (draft names without the task number) or drop it; either now files correctly. Factory's lessons entry for
`huddle:check_unrunnable` can name this task as the disposition's fix once the merge lands.

## Return

The filing is answered through the dispatcher: its `file_return_at_merge` files the return from `## For factory` when
this branch merges (SEL-232's and SEL-247's way). `seldon cc return --dry-run` was run here; nothing was written.
