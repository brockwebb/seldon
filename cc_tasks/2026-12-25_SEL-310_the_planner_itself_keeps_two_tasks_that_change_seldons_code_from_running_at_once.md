# SEL-310: the planner itself keeps two tasks that change seldon's code from running at once

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-25. **Authored by:** SEL-309, whose step 4 states the rule and found no code that holds it.
**Governing:** AD-034-R1 and AD-034-R48 (how two tasks are held apart); seldon:SEL-309-OPT-IN (the rule for seldon's second lane).
**Prior art:** internal: `seldon/core/dispatch.py` `plan_launches` and `touches_overlap` (SEL-004), the `writes` edge (SEL-097), SEL-263's rulings ("a second slot the dispatcher itself keeps"), AD-034-R49 (a resource binds only a task that names it). External: GitHub Actions `concurrency` groups and Bazel's exclusive tags, both already cited at `CONCURRENCY_GRAMMAR`; read them for the form before choosing one.
**Failure class:** two tasks that both change seldon's code run at once | seen before: 1 (26 of 52 overlapping pairs in the week of 2026-12-09, SEL-263) | cause: the rule was a sentence in SEL-181's record and `plan_launches` compares only paths (record: seldon/core/dispatch.py `touches_overlap`) | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 300,000 tokens. A reading, not a stop. Basis: an assumption, one planner rule with its test and record.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/dispatch.py, seldon/commands/dispatch.py, seldon/commands/dispatch_worktree.py, seldon.yaml, tests/test_two_code_tasks_never_run_at_once.py, tests/test_a_second_lane_is_open.py, docs/design/, docs/decisions/register/pending/, docs/evidence/second_lane/
**Premises:**
- premise: seldon runs two lanes | check: grep -q "max_parallel: 2" seldon.yaml | at: launch

Glob and read every sibling ADDENDUM of this file's own stem first. A file outside Touches that the work needs is named in the RESULT.

## Why, in plain words

Seldon's second lane is for work that changes no code. Today the dispatcher keeps two tasks apart only when they name the same file. Two fixes in different files under `seldon/` would run side by side. SEL-309 put a `writes` edge between every pair of code tasks open that day. A task filed after that has none.

## Part A

1. Reproduce it: `plan_launches` with two lanes and two rows, `seldon/core/moving.py` and `seldon/core/governed.py`, launches both. Write that test first; it fails until the rule exists.
2. Let a project name, in its `dispatch:` block, paths of which only one running task may hold any part. Two tasks whose Touches both reach into such a path wait for each other as an overlap does, and the wait says which path. A project that names none plans exactly as today.
3. Keep the order fair and the lane useful: a waiting code task must not stop a diagnosis, a review or a release move from taking the free slot.
4. Set it for seldon to `seldon/`. The dispatcher runs from a release: check that a release from before this change still loads `seldon.yaml` with the new key, and if it does not, say in the RESULT which step sets the key later and file it.
5. Record the rule as an addendum of AD-034, and correct the comment above `max_parallel` in `seldon.yaml`, which says a `writes` edge is needed.
6. List in the RESULT the `writes` edges of `docs/evidence/second_lane/writes_edges.txt` that are no longer needed. Leave them in place; they do no harm.

Acceptance:
- `check: python -m pytest tests/test_two_code_tasks_never_run_at_once.py tests/test_a_second_lane_is_open.py -q -p no:cacheprovider` passes.

## What not to do

- Do not change how many tasks run at once, and do not change another project's setting.
- Do not infer what a task will write from its kind or its text (AD-034-R49 measured that and declined it).
- Do not run the whole suite.
