# RESULT: SEL-229, the three seed lessons of SEL-185's plan item 1 are in the register, written through the served release

**Date:** 2026-12-12. **Task:** `cc_tasks/2026-12-10_SEL-229_the_three_seed_lessons_enter_the_register_once_the_served_release_validates_kind_lesson.md`
(task `a77e1280`). Addenda globbed and read: ADDENDUM 01 (the seeds come from the kept branch's records, one source
file comes with them, no launch push is shown). Part A was done as ADDENDUM 01 amends it.
**Recall used:** none
The hits (SEL-225, SEL-185, SEL-223's kept branch, SEL-114, AD-037-R27, MODEL-002, squiddy R-83, AD-032-FC-31)
are the task's own citations or unrelated. The task and its addendum already named every input.
**Spend:** 63,116 tokens at `part_complete` Part A (est. 0.2M), wall 145.8 s.
**Commit:** `67c36e21` (records, `sources.md`, evidence); on the landing branch, cherry-picked as `c88ce71b`.

## Landing (ADDENDUM 02)

The first merge of this work (kept branch `worktree-radiant-booping-hammock`) was refused `register_invalid`
(event `9458fdce`): the pass that judged it was pinned to release `43d08994`, whose `decision_register.yaml` has no
`lesson:` kind, so each record drew three findings (hand-edited bytes, unknown kind, unknown field `applies_to`). The
work was not wrong; the session's premise read `current`, the merge read the pinned release. This landing ran under
`$SELDON_RELEASE` = `cbb1a0f722f3247544b066b80c9da8395a7611c2`, which validates the kind: the three commits were
cherry-picked unchanged (`c88ce71b`, `3c0c8eee`, `7cab5f02`), `seldon decision lesson` was not re-run, and
`seldon decision check` under that release printed `register: clean` (exit 0), recorded in
`docs/evidence/sel229/runs.md`. Addenda read for the landing: ADDENDUM 01 and ADDENDUM 02. The Part A line below that
names `43d08994` as the served release is the first session's reading and is wrong per ADDENDUM 02's diagnosis: the
session read `current`, which already held SEL-223R.

## Part A

- **Premise:** `grep -q "lesson:"` on the served `decision_register.yaml` exits 0. The served release is `43d08994`.
- **Step 1:** I read SEL-223R's RESULT and the three kept records with `git show worktree-vivid-finding-star:<path>`.
  I did not read SEL-223's RESULT or a `seeds.md`.
- **Step 1a:** `docs/evidence/sel185_item1/sources.md` was brought in unchanged. Its sha256 is
  `7a957ce844239815b8b5e6eb0c2471313b01677f8ecdc83a39254ff76ce33eaa`, as expected. Seeds 1 and 2's sources on main
  also match their recorded digests. No other file was taken from the kept branch.
- **Step 2:** a script built one `seldon decision lesson` per kept record, taking every argument from the record's
  fields, with `--decided-by cc:a77e1280`. The three commands are in `docs/evidence/sel229/runs.md`, written there
  before they ran. All three exited 0, with no refusal:

  | Lesson | Provisional id | Pending file |
  |---|---|---|
  | `seldon:LESSON-001` | `84e67b013b8f360c…` | `docs/decisions/register/pending/00001_84e67b013b8f360c_seldon-lesson-001_accept.yaml` |
  | `seldon:LESSON-002` | `2fdb74359dfe569a…` | `docs/decisions/register/pending/00002_2fdb74359dfe569a_seldon-lesson-002_accept.yaml` |
  | `seldon:LESSON-003` | `0f2b77b8d02d335d…` | `docs/decisions/register/pending/00003_0f2b77b8d02d335d_seldon-lesson-003_accept.yaml` |

  - The ids are numbered by `lesson_record`.
  - The provisional ids differ from the kept records', which is expected: `decided_by`, `date` and `consumer` changed.
- **Step 3:** `seldon decision check` on the served release printed `register: clean` and exited **0**.
- **Step 4 (replaced by ADDENDUM 01):** `seldon decision show` ran on all three ids through the served release.
  - The output is pasted in `runs.md`.
  - Each record shows kind `lesson`, its `applies_to` and `consumer: factory:scripts/context_manager.py`.
  - No launch prompt block was printed, and no lesson tail was added to seldon.

## H2's 14-day reading

The records are numbered on main on the day the dispatcher merges this branch (on or after 2026-12-12).

H2's 14-day reading does **not** start that day. It starts on the first day factory's context manager pushes these
lessons to a session (factory DN-029 task 3). Until then, no session is told them.

## Acceptance

- `test -s docs/evidence/sel229/runs.md`: passes.
- `env PYTHONPATH=/Users/brock/.seldon/releases/current /opt/anaconda3/bin/python -P -m seldon decision check`:
  `register: clean`, exit 0.

## Not done, by design

- No code was changed.
- No register file was edited by hand.
- The kept branch's `recall.py` and tests were not brought in. They belong to DN-029 tasks 3 and 4.
