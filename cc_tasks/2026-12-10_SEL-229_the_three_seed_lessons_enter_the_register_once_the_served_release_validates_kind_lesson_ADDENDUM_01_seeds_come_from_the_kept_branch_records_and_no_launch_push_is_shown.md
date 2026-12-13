# ADDENDUM 01 to 2026-12-10_SEL-229_the_three_seed_lessons_enter_the_register_once_the_served_release_validates_kind_lesson: the seeds come from the kept branch's records, one source file comes with them, and no launch push is shown

**Author:** OODA knowledge source on b74b357b (AD-038-R16)
**Date:** 2026-12-12.
**Source:** `cc_tasks/2026-12-12_SEL-223R_sel_223s_register_half_lands_without_its_selection_which_moves_to_factorys_context_manager_RESULT.md`
(task `b74b357b`), and `docs/design/AD-036_ADDENDUM_31_a_lessons_record_stays_in_the_register_and_its_selection_moves_to_factorys_context_manager.md`.

## What changed under this task

SEL-223 (`285562a4`) was superseded by SEL-223R (`b74b357b`), which is now this task's predecessor. SEL-223R landed
`kind: lesson`, `applies_to` and `seldon decision lesson` without the selection or the launch push. AD-036 ADDENDUM 31
moves selection and push to factory's context manager (factory DN-029 tasks 3 and 4). Your premise holds: the served
release's `decision_register.yaml` carries `lesson:` and cites SEL-223R. Three things in Part A are now out of date:

1. **`docs/evidence/sel185_item1/seeds.md` does not exist.** SEL-223's ADDENDUM 01 was never carried out before
   SEL-223 was superseded. The three seed lessons survive only as records on the kept branch
   `worktree-vivid-finding-star` (commit `1b1e76a8`):
   `docs/decisions/register/pending/00001_8ecc7fbb721e51cf_seldon-lesson-001_accept.yaml`,
   `.../00002_54dec32a0ed2fac5_seldon-lesson-002_accept.yaml` and `.../00003_d6f7c07a709ede48_seldon-lesson-003_accept.yaml`.
2. **One source file is not on main.** Seed 3's `source.path`, and one of seed 2's receipts, is
   `docs/evidence/sel185_item1/sources.md`. SEL-223R left that directory on the kept branch. Seed 1's source
   (`docs/evidence/sel185/demand.md`) and seed 2's source (the SEL-110 RESULT) are on main, and their sha256 values
   match the records (`7522ecdd...`, `8ef29195...`, checked 2026-12-12). The kept branch's `sources.md` hashes to
   `7a957ce8...`, which is seed 3's recorded digest.
3. **Step 4 can no longer be done.** `task_prompt_block` in seldon pushes no lessons: the lesson tail stayed on the
   kept branch for DN-029 task 4. No release will show them until factory's context manager lands.

The consumer field also changes. The kept records say `seldon/core/recall.py`. `lesson_record` now writes
`factory:scripts/context_manager.py` (`LESSON_CONSUMER`) itself, and it numbers the ids. Do not try to reproduce the
old consumer or the old provisional ids.

## Part A, amended

- **Step 1 becomes:** read SEL-223R's RESULT and AD-036 ADDENDUM 31. Then read the three kept records with
  `git show worktree-vivid-finding-star:<path>`, using the paths above. Do not read SEL-223's RESULT (`052df2e5`, never merged) or a `seeds.md`.
- **New step 1a:** bring the one missing source in unchanged:
  `git checkout worktree-vivid-finding-star -- docs/evidence/sel185_item1/sources.md`. Check that
  `shasum -a 256 docs/evidence/sel185_item1/sources.md` prints `7a957ce844239815b8b5e6eb0c2471313b01677f8ecdc83a39254ff76ce33eaa`.
  If it does not, record that in `docs/evidence/sel229/runs.md` and stop. This adds `docs/evidence/sel185_item1/sources.md`
  to this task's Touches. Bring in no other file from that branch: its `recall.py` changes, tests and the rest of
  its evidence belong to factory DN-029 tasks 3 and 4 (SEL-223R RESULT, "What SEL-223's kept branch ... still holds").
- **Step 2 becomes:** for each kept record, run one `seldon decision lesson` using the served release (the same
  invocation as before). Take every argument from that record's fields:
  - `--statement` from `statement`;
  - one `--applies-to` for each `applies_to` entry;
  - `--source` from `source.path`;
  - `--lines` from `source.lines` as `A-B`;
  - `--reason` from `reason`;
  - one `--receipt` for each `receipts` entry;
  - `--decided-by` set to this session's own `cc:<task id>`, not `cc:285562a4`.

  Before you run them, write the three commands into `docs/evidence/sel229/runs.md`. A refusal is handled as the task
  already says: record it word for word and stop. Do not edit a register file by hand.
- **Step 3 is unchanged.**
- **Step 4 is replaced:** run `seldon decision show <id>` through the served release for each of the three written
  ids. Paste the output into `runs.md` to show each record's `kind: lesson`, its `applies_to` and its
  `consumer: factory:scripts/context_manager.py`. Do not print a launch prompt block, and do not add a lesson tail to
  seldon. The push is factory's (AD-036 ADDENDUM 31.1).
- **Step 5:** the RESULT still names the three ids, the check's exit code and the day the records are numbered on main.
  It adds this: the H2 14-day reading counts from the first day factory's context manager pushes these lessons. That
  is DN-029 task 3, not the day of numbering, because until then no session is told them.

## Unchanged

The premise, the acceptance checks and the "Do not" list. That list now also covers the kept branch's `recall.py`
and tests, which stay out of this task.
