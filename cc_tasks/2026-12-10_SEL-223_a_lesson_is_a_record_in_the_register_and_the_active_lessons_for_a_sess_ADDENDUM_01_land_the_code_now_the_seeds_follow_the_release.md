# ADDENDUM 01 to 2026-12-10_SEL-223_a_lesson_is_a_record_in_the_register_and_the_active_lessons_for_a_sess: land the code now; the three seed lessons follow the release that validates them

**Author:** factory OODA-378 (the coordinator's check-in), 2026-12-10.
**Source:** factory `cc_tasks/2026-12-10_OODA-378_the_coordinators_check_in_found_4_changes_that_need_judgment_RESULT.md`, change 1.

## What happened

Your finished branch `worktree-vivid-finding-star` (commits `1b1e76a8`, `052df2e5`) was refused at merge as
`register_invalid` (seldon store event `af6c75b9`, 2026-12-10T10:33:15Z). The merge verifies the rebased branch's
register with the **served release** (`~/.seldon/releases/current`, SEL-114), not with the branch's code. That
release does not know `kind: lesson` or the `applies_to` slot, so each of the three pending seed records got two
findings: "`kind: 'lesson'` is not one of ['catch', 'decision', 'mirror', 'requirement']" and "the bytes are not the
canonical serialization of the data". Under the branch's own code the same register verifies clean (`[]`; checked by
OODA-378 with `dispatch_worktree._register_findings` imported from the kept worktree).

So the code is right, and the records arrived one release too early. A gate's validator must not come from the
branch it judges, so the fix is to change the order: the schema and code land first, the release that carries them is
promoted, and then the records of the new kind land. The register's records are not code, and nothing in your
checks needs them. `SEL-229` is filed to write the three seeds once the served release validates `kind: lesson`.

## What to do (in the kept worktree, on its branch)

1. Write `docs/evidence/sel185_item1/seeds.md`: for each of the three seed lessons, the exact `seldon decision lesson`
   command you ran (statement, source path and lines, `applies_to`, scope, consumer, receipts), copied from the
   pending files' fields, so SEL-229 can run them unchanged.
2. Remove the three pending records from the branch with `git rm`:
   `docs/decisions/register/pending/00001_8ecc7fbb721e51cf_seldon-lesson-001_accept.yaml`,
   `docs/decisions/register/pending/00002_54dec32a0ed2fac5_seldon-lesson-002_accept.yaml`,
   `docs/decisions/register/pending/00003_d6f7c07a709ede48_seldon-lesson-003_accept.yaml`.
   Commit step 1 and step 2 together.
3. Check the branch the way the merge will: from the worktree, run
   `env PYTHONPATH=/Users/brock/.seldon/releases/current /opt/anaconda3/bin/python -P -m seldon decision check`
   and record its exit code. It must report no finding for the register. Also run your two `check:` commands.
4. Add a section `## ADDENDUM 01` to your RESULT: what was removed and why, where the seed commands are, the exit codes
   of step 3, and that H2's 14-day reading starts when SEL-229's records are numbered on main, not at this merge.
   Commit it.

Nothing else in the task changes. Do not redo the build.
