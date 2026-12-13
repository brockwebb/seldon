# RESULT: SEL-223R, SEL-223's register half is landed (a lesson is a record, `applies_to`, `seldon decision lesson`) without its selection, and AD-036 ADDENDUM 31 moves selection to factory's context manager

**Date:** 2026-12-12. **Task:** `cc_tasks/2026-12-12_SEL-223R_sel_223s_register_half_lands_without_its_selection_which_moves_to_factorys_context_manager.md`
(task `b74b357b`). Addenda globbed and read: ADDENDUM 01 (step 5's supersede and edge move were done at filing).
**Recall used:** none
The hits (SEL-222, SEL-223 and its kept branch, DN-003, RECALL-001, SEL-185, DESK-002, issue `14b31152`, AD-021)
are the task's own citations or unrelated. The task file already named everything the work needed.
**Spend:** 136,152 tokens at `part_complete` Part A (est. 0.5M), wall 504.3 s.
**Commit:** `90c62baf` (code, tests, evidence, addendum, two amendment records).

## What landed (Part A)

1. **Read:** DN-029 sections 0 and 4 to 6, SEL-223's commit `1b1e76a8` and its test file, and AD-036 ADDENDUM 27.
2. **Cherry-pick:** I ran `git cherry-pick -n 1b1e76a8` and kept its changes to `seldon/core/decisions.py`,
   `seldon/commands/decision.py` and `seldon/domain/decision_register.yaml`. I took out:
   - `seldon/core/recall.py`, which is back to main's bytes (`git diff HEAD -- seldon/core/recall.py` is empty);
   - the three seed lessons under `docs/decisions/register/pending/`;
   - `docs/evidence/sel185_item1/`;
   - `tests/test_sel185_item1_lesson_in_the_register.py`;
   - all of `052df2e5`.

   **Two changes were needed beyond the cherry-pick:**
   - **`lesson_record` moved.** The kept commit put it in `recall.py`, and `run_lesson` called it there. Restoring
     `recall.py` would have left `seldon decision lesson` importing a name that no longer exists. So it is now
     `seldon/core/decisions.py:lesson_record`, the register's schema. It raises `RegisterError` (not `RecallError`),
     and `LESSON_PREFIX` moved with it.
     - Its `consumer` changes from `seldon/core/recall.py` to `LESSON_CONSUMER = "factory:scripts/context_manager.py"`.
       That is the unit's first build, DN-029 task 3. The `<repo>:<path>` form follows an existing register
       consumer, `seldon:seldon/domain/decision_register.yaml`.
     - The docstrings and the YAML description now say the context manager selects and pushes, not the recall module.
   - **A regression in `1b1e76a8` is not carried.** Its `render_record` had changed `"  source: {path}"` to
     `"  source:{path}"`, dropping the space. Main's spacing is kept, and a test asserts it.
3. **Tests first, red on main `cff48f2e`:** `tests/test_sel223r_lesson_is_a_register_record.py`, 5 tests.
   - What they cover:
     - a lesson record validates;
     - one without `applies_to` is refused by name, a malformed key is refused naming it, and `applies_to` on a
       non-lesson is refused;
     - `seldon decision lesson` writes through `run_write`, the register's one write path. The test checks the hash
       chain with `verify() == []`, the source sha256, numbering, `dr.check == []` and `show`;
     - the command refuses a bad span or a missing source and writes nothing;
     - `bind` skips a lesson.
   - No test of selection or of the launch prompt.
   - Red run: `docs/evidence/sel223r/red.txt`, 5 failed. Green run: `docs/evidence/sel223r/green.txt`, 60 passed:
     the new file, `tests/test_decision_register.py` and the three `tests/test_recall001_*.py` files.
   - Also run, all green: `tests/test_governed.py`, both `tests/test_desk002_*` register files,
     `tests/test_sel033_register_warning.py` and `tests/test_ontology_sync_all.py`, 276 passed. The whole suite was
     not run (task instruction).
4. **The addendum:** `docs/design/AD-036_ADDENDUM_31_a_lessons_record_stays_in_the_register_and_its_selection_moves_to_factorys_context_manager.md`.
   - 31 was free; 30 is SEL-231's.
   - It amends ADDENDUM 27's R53 (31.1: every choice of what is pushed is a rule in factory's context manager) and R54
     (31.2: the record, `applies_to` and the command stay in seldon; the unit selects, pushes and is the consumer).
   - It records the plan's home rule as superseded, cites DN-029 and its passed prior-art verify, and carries one
     internal receipt from `seldon prior-art search --internal "context manager unit operation"`.
   - **Departure, stated:** the task says "amends ADDENDUM 27", and R53 and R54 are register records (`00556`,
     `00557`). So the amendments are also recorded by `seldon decision amend` as
     `pending/00001_..._seldon-ad-036-r53_amend.yaml` and `pending/00002_..._seldon-ad-036-r54_amend.yaml`, in the
     same commit as the addendum. Without them the register would keep saying "every choice ... is a rule in the
     recall module".
   - R52, R55, R56 and R57 are left for the tasks that build what DN-029 re-homes.
   - `seldon decision check`: `register: clean`, run both with the installed seldon and with `PYTHONPATH=.`.
5. **Step 5 (per ADDENDUM 01):** both changes were already made at filing, and I confirmed them live.
   - `seldon task show 285562a4`: state `superseded`.
   - `seldon task show a77e1280` (SEL-229): preceded by `b74b357b`. SEL-223 no longer precedes it.

## Acceptance

- `pytest tests/test_sel223r_lesson_is_a_register_record.py -q`: 5 passed.
- `test -s docs/evidence/sel223r/red.txt`: the file is not empty (5 failed on main).

## What SEL-223's kept branch `worktree-vivid-finding-star` still holds that no task has taken

All of it is for factory's context manager's first build (DN-029 task 3) unless marked otherwise.

- **From `1b1e76a8`, in `seldon/core/recall.py`:**
  - `select_lessons`, `touched_paths`, `_path_keys`, `_path_match`, `lesson_row`, `lesson_line`, `lessons_block`,
    `retired_lessons` and `LESSONS_HEAD`;
  - `Candidate.applies_to` and `.scope`, and `Recall.lessons`;
  - the lesson branch of `_decisions` and the lesson exclusion in `recall()`.
- **Also in `recall.py`, for seldon's thin caller (DN-029 task 4):** the lesson tail of `prompt_block`,
  `listed_ids` and `task_prompt_block`.
- **Tests in SEL-223's test file:** its selection and launch-push tests (`test_the_selection_rule`,
  `test_touched_paths_reads_the_touches_header`, and the four launch-block tests).
- **Evidence:** `docs/evidence/sel185_item1/` (`prediction.md`, `runs.md`, `sources.md`, `red.txt`).
- **For SEL-229, after the release:** the three seed lesson records.
- **`052df2e5`:** SEL-223's RESULT.

## What to know next

- **A lesson can be recorded now, but nothing in seldon selects or pushes it.** An accepted lesson is read by
  RECALL-001's recall at filing as an ordinary decision candidate (`_decisions`, unchanged), so it may appear as a
  lexical hit. That holds until DN-029 tasks 3 and 4 land.
- **No seed lesson exists.** SEL-229 waits on this task.
- **The consumer path will not resolve until DN-029 task 3 lands.** `factory:scripts/context_manager.py` does not
  exist yet. The register does not check a consumer's existence, and `seldon decision check` is clean.
