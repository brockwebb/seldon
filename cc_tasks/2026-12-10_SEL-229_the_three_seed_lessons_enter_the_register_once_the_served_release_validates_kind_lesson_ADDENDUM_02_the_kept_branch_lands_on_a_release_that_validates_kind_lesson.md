# ADDENDUM 02 to 2026-12-10_SEL-229_the_three_seed_lessons_enter_the_register_once_the_served_release_validates_kind_lesson: the kept branch lands as it is, on a pass whose release validates kind lesson

**Author:** factory OODA-389 (the coordinator's check-in), 2026-12-13.
**Source:** the merge block of 2026-12-13T02:59:35Z (seldon store, `dispatch_finished` event `9458fdce`, `merge.reason:
register_invalid`), and a read-only `seldon decision check` of the kept worktree under three releases.

## Why the merge was refused, and what has changed since

- The kept branch `worktree-radiant-booping-hammock` (commits `67c36e21`, `0a7835ff`, `e0adf275`) holds the finished
  work: three pending lesson records, `docs/evidence/sel185_item1/sources.md`, `docs/evidence/sel229/` and the
  RESULT.
- The merge's register check ran under the release seldon's pass was pinned to, `43d08994`. That release's
  `decision_register.yaml` has no `lesson:` kind. So each record was refused three times: as hand-edited bytes, as
  an unknown kind and for the unknown field `applies_to`. The session's premise and its acceptance check read
  `~/.seldon/releases/current`, which already held SEL-223R. That mismatch is the whole cause. The work is not
  wrong.
- Re-checked read-only in the kept worktree on 2026-12-13 by OODA-389:
  - under `43d08994`, the same nine findings;
  - under `b32403b7`, `register: clean`;
  - under `cbb1a0f7` (`current`), `register: clean`.
- Seldon's own dispatcher now runs `b32403b7` or later.
- Since SEL-236 (AD-037-R37), a task that needs a seldon change says so with `**Needs seldon:**`. This task's
  header is filed and is not edited. Step 0 stands in for that header.

## Steps, before anything else in Part A

0. Run `echo "$SELDON_RELEASE"`. Then check whether the release it names validates `kind: lesson`: run
   `grep -q "lesson:" ~/.seldon/releases/$SELDON_RELEASE/seldon/domain/decision_register.yaml`. If the grep fails,
   or if `$SELDON_RELEASE` is empty, write that to `docs/evidence/sel229/runs.md`, commit it, and run
   `seldon dispatch stop` with that reason. Do not write records under a release that cannot merge them.
1. Run `git log --oneline --all -- cc_tasks/2026-12-10_SEL-229_the_three_seed_lessons_enter_the_register_once_the_served_release_validates_kind_lesson_RESULT.md`.
   If the RESULT is already on main, the work has landed: say so in a short addendum note and stop.
2. Otherwise run `git cherry-pick 67c36e21 0a7835ff e0adf275` onto this branch. Do not re-run
   `seldon decision lesson`. The records are already written, numbered by `lesson_record`, decided by
   `cc:a77e1280`, and their provisional ids are in the RESULT.
3. Run `env PYTHONPATH=$HOME/.seldon/releases/$SELDON_RELEASE /opt/anaconda3/bin/python -P -m seldon decision check`.
   It must print `register: clean`. Paste that line and the release id into `docs/evidence/sel229/runs.md`.
4. Edit the existing RESULT; do not write a second one. Add one paragraph: the first merge was refused
   `register_invalid` under `43d08994`, which lacks the kind, and this landing ran under `$SELDON_RELEASE`. Then
   commit, and re-record Part A with `seldon dispatch part-complete --part A` (the cherry-picked commits are not
   ancestors of an earlier part record).

Acceptance is unchanged.
