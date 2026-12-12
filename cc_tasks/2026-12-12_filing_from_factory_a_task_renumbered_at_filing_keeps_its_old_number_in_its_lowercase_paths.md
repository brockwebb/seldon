# Filing from factory: a task renumbered at filing keeps its old number in its lowercase paths, so its check cannot run

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-12. **Author:** factory FAC-399, from OODA-384's change 2 (the lessons signal `huddle:check_unrunnable`, 4 events in 30 days with no disposition).
Governing: seldon AD-038-R18 as amended by ADDENDUM 19 (SEL-066: a `number_taken` retry carries the file's references to its own old name); factory F-047 item 8 (a recurring kind's first disposition is a fix of its cause, a rule in code or a filing to the tool that causes it).

**Failure class:** kind:huddle:check_unrunnable | seen before: 8 (seldon:QC-002, seldon:SEL-006, seldon:DESK-003, critical-thinking-ai:CTAI-033R2, seldon:SEL-216, seldon:SEL-224, seldon:SEL-214, critical-thinking-ai:CTAI-102) | cause: CTAI-102 was drafted as CTAI-100 and renumbered at filing (`number_taken`); the retry carries the old stem and a glob word's number but not the lowercase code in a path, so its Touches and check kept `docs/evidence/ctai100/` (record: seldon `seldon/core/ooda.py:531` and `:539`; critical-thinking-ai `seldon_events.jsonl` lines 5244 and 5247) | change: removes the cause | sfv: none

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What the factory saw

- critical-thinking-ai CTAI-099's session drafted a task as CTAI-100 and filed it with `seldon cc file`. The number was
  taken (`2026-12-10_CTAI-100_the_release_node_resumes_its_own_open_sweep_...`), and the AD-038-R18 retry renumbered
  it to CTAI-102: `cc_tasks/2026-12-10_CTAI-102_bastani_2025_reopened_and_admitted_by_ctai099_is_extracted_and_its_release_sealed.md`.
- Its body kept the draft's lowercase code in paths. Line 13:
  `**Touches:** graphs/critical-thinking-evidence/, docs/evidence/ctai100/, scripts/ctai100/`. Line 35, its one
  Acceptance check: `` - `check: sh -c "grep -q cand_bastani2025 docs/evidence/ctai100/spot_check.md"` passes. ``
- The filing session saw it and wrote `ADDENDUM_01_its_directories_are_ctai102.md`: "`seldon cc file` found that
  number taken and renumbered the task to CTAI-102 (AD-038-R18), changing its file name and title but not its body.
  CTAI-100 is another task ..., so the body's `ctai100` paths would write into that task's directories. Read every
  `ctai100` in the base task as `ctai102`", the check included.
- The session did so and wrote `docs/evidence/ctai102/`. An addendum cannot change a registered check, so the Stop
  gate ran the `ctai100` one: two `huddle` events, `opened_by: check_unrunnable`, task `5a5145c8`, reason
  `check_unrunnable_missing_file`, exit 2 (critical-thinking-ai `seldon_events.jsonl` line 5244, 2026-12-10T10:53:17Z,
  and line 5247, 11:38:45Z, launch `d834323d`).
- The code: `seldon/core/ooda.py` (last changed by `74dae23e`). `rereferenced` (line 520) builds
  `token_re` from the upper-case code with its hyphen (`CTAI-100`, line 531, case-sensitive), applies it only inside a
  glob word (line 539), and carries the old stem where it names this file (line 538). `ctai100` inside a path matches
  neither. Run on CTAI-102's lines 13 and 35 plus a glob line, it changes only the glob line (factory
  `docs/evidence/huddle_check_unrunnable_disposition/observed.md`).

## 2. What it cost

- Two `check_unrunnable` huddles on a task whose work was done, and the counts they add to the kind across the
  factory's lessons (the kind is a signal with these two in it).
- Writing a task's evidence and script directories under its own lowercase code is the factory's common form
  (`docs/evidence/fac358/`, `scripts/ctai100/`), and a drafting session cannot know its number is taken until it files.
  So any task drafted under a number someone else takes first is filed with paths that name the other task's
  directories, and the Touches line then claims that task's files. Factory's own workaround is to name draft files and
  evidence directories without the task number (its memory "name draft files without the task number").

## 3. What factory did

- Nothing in critical-thinking-ai: CTAI-102 completed; its ADDENDUM 01 stands as the record.
- Factory's lessons give `huddle:check_unrunnable` the disposition `filing`, naming this file, reopening at 3 (FAC-399).

## 4. What factory asks back

1. Should a `number_taken` retry also carry a lowercase, hyphenless form of the task's own old code (`ctai100`) where
   it stands as a path segment (between `/` characters, or before one), as it carries the old stem?
2. If so, how is a lowercase code that names another task told apart from one that names this task's own directories?
   After `number_taken` the old number belongs to another task, as with the bare `SEL-059` SEL-066 leaves alone; a
   body may name that task's evidence directory on purpose (a predecessor's `docs/evidence/ctai100/` read as input).
3. If not, should registration refuse or warn when a renumbered body still names a path under its old lowercase code,
   so the filing session can fix the draft before the check is fixed in place?
