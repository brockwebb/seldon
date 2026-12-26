# RESULT: SEL-310, two tasks that change seldon's code never run at once

**Done: Part A.** The planner itself now keeps two tasks that both change code under `seldon/` from running side by side, whatever files they name. The second
slot still goes to a diagnosis, a review or a release move.

**It is not running yet.** It starts with the first seldon release that holds this change. Until then a new pair of code tasks that share no file still needs a
`writes` edge. The open ones, SEL-313, SEL-314 and SEL-315, all name `seldon/commands/dispatch_worktree.py`, so they are held apart already.

**Date:** 2026-12-25. **Task:** `cc_tasks/2026-12-25_SEL-310_the_planner_itself_keeps_two_tasks_that_change_seldons_code_from_running_at_once.md`. No addendum.
**Failure class:** two tasks that both change seldon's code run at once | seen before: 1 (26 of 52 overlapping pairs in the week of 2026-12-09, SEL-263) | cause: the rule was a sentence in SEL-181's record and `plan_launches` compares only paths (record: seldon/core/dispatch.py `touches_overlap`) | change: removes the cause | sfv: unclassed
Recall used: seldon:AD-034-R1, seldon:AD-034-R48, seldon:AD-034-R49, seldon:2026-12-18_SEL-263_seldon_rules_on_factory_filings_6dc2072b_and_b612fe82_RESULT
**Decision:** AD-034-R75, in `docs/design/AD-034_ADDENDUM_56_two_tasks_that_change_one_named_path_never_run_at_once.md`. Its register record is pending.

## What was decided

- **A project names the paths** in `dispatch.one_at_a_time`. Seldon names `seldon/`. A project that names none plans as before.
- **What a task reaches is read from its own `Touches`,** and from nothing else.
- **The wait says which path:** reason `one_at_a_time`, with `seldon/`. If the two also share a file, the reason stays `overlap` and lists both.
- **A waiting code task holds back other code tasks only.** Every other waiting task holds everything it named, and many code tasks name the register's pending
  folder, so a waiting one would have stopped a record task such as SEL-311. The first code task filed still goes first.
- **The cost:** when its turn comes, a code task may wait for one task that shares a record folder with it. Nothing passes it after that.
- `seldon dispatch status` shows the named paths.

## What the replay showed

Seldon's task headers since 2026-12-11 (`docs/evidence/second_lane/one_at_a_time.txt`):

| | Before | With the rule |
|---|---|---|
| Pairs of code tasks the planner would run together | 1,639 of 2,346 | 0 of 200 sampled from those 1,639 |
| Cases where a waiting code task would stop a task that changes no code, and nothing running is in its way | 1,859 of 80,933, if it held all it named | 0 of 200 sampled from those 1,859 |

What would refute it live: one overlapping pair of launches that both reach `seldon/`, on a release that holds this change. SEL-311 reads the week on 2027-01-01.

## Step 4: older releases

The current release (`fb17f643`) and the one before it (`7e888c79`) both load the new `seldon.yaml`. They ignore the key (`older_releases_load_the_key.txt`). So the key is
set in this change, and no later step was filed.

## Step 6: `writes` edges no longer needed

All 12 in `docs/evidence/second_lane/writes_edges.txt`. The planner was asked about each pair with no edge, and holds each one:

- SEL-299 with SEL-301, SEL-303, SEL-304, SEL-307 and SEL-310
- SEL-301 with SEL-303, SEL-304, SEL-307 and SEL-310
- SEL-303 with SEL-304
- SEL-304 with SEL-307 and SEL-310

They were left in place. The file's other three pairs never had an edge.

## Tests

- **Red first:** the planner launched `seldon/core/moving.py` and `seldon/core/governed.py` together (`red.txt`).
- **Acceptance:** 25 passed.
- **The acceptance files and 14 neighbouring ones** (the planner, the passes, the lanes, the `writes` edge): 275 passed.
- **The whole suite was not run.** The merge gate selects its own.
- `seldon prior-art verify` passes on ADDENDUM 56 (event `6199ba78`).

**Files outside Touches:** `state/prior_art_queries.jsonl` and `state/prior_art_receipts.jsonl` (the search receipts).

## Still open

- **GitHub's and Bazel's pages were not read again.** This task has no network, so the form rests on how AD-034 already cites them. Two searches of the held
  graphs found nothing on the subject.
- **An exclusive task still stops everything behind it while it waits.** 51 of seldon's 155 tasks since 2026-12-11 are exclusive or have no readable header.
- **Factory's filing on named resources across repositories** (`what_may_run_at_once_is_counted_in_named_resources`) is a different question and was not touched.
