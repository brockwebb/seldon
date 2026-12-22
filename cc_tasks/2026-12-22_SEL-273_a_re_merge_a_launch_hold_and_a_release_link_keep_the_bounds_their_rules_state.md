# SEL-273: a re-merge, a launch hold and a release link keep the bounds their rules state

**Status:** proposed
**Author:** REVIEW-016 (a dispatched session that did not write the reviewed code), 2026-12-22, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c
**Found in:** seldon:docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/review.md#F-05
**Failure class:** none (the lookups of seldon/commands/dispatch.py and seldon/commands/dispatch_worktree.py returned only candidate groups) | seen before: first | cause: each path builds or reads its own copy of a fact another path checks (record: docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml F-05 to F-12) | change: removes the cause | sfv: unclassed
**Governing:** AD-038-R41 (the lane's writes); AD-034-R42 as amended by ADDENDUM 38; AD-034-R18 (no gate under the filing lock); AD-038-R56 (the usage-limit trial); AD-034-R38 and R39 (the scheduled run); AD-037-R6, R11, R34 and R35.
**Prior art:** take a claim at the point of use (check-then-act done in one locked step, MITRE CWE-367); parse input once at its boundary into a typed value (King 2019, Parse, don't validate); level-triggered reconciliation for a standing hold. It departs from none.
**Spend:** est. 1.2M tokens. Basis: REVIEW-016 fixed four findings of the same size and files; eight here, each one small change with a red test first, at about 150k each.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch.py, seldon/commands/dispatch_worktree.py, seldon/commands/dispatch_lane.py, seldon/commands/dispatch_gate.py, seldon/core/usage_limit.py, seldon/core/completion_gate.py, seldon/core/fix_first.py, seldon/core/stations.py, seldon/release.py, seldon/commands/release.py, README.md, docs/design/AD-037_ADDENDUM_18_spend_is_recorded_and_stops_no_session_until_the_kill_multiple_is_set.md, tests/test_sel273_re_merges_holds_and_release_links_keep_their_bounds.py, docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/
**Parts:** A 0.6, B 0.4.

Read first: `docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml` (the findings named below) and the reviewers' reports beside it, whose probes and
line numbers are at seldon `1d26a435`; read each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: the dispatcher's re-merges, holds and readers

Write each red test in `tests/test_sel273_re_merges_holds_and_release_links_keep_their_bounds.py`, run it red, then fix.

1. F-05: build the `extra` that `_merge` reads in one helper that takes `lane` from the task's `dispatch_launched` record,
   and use it at the four sites. Test: a lane branch that wrote outside `coordination_lane.writes`, blocked
   `regate_red`, is refused for the outside write once main is green; one that wrote inside its paths merges.
2. F-06: run the R42 re-merge after the filing lock is released, in the serial and the parallel pass. Test: no gate
   command runs while the pass holds the filing lock.
3. F-07: read the limit without claiming at the gate, and claim the trial in one locked step just before the launch; a
   lost claim holds the pass. Test: a project whose launch gates refuse leaves the trial for the next project.
4. F-08: send `maybe_run`'s ordinary-exception branch through `_refused_streak`. Test: over several passes with a stale
   table, one record per episode and a ring at the threshold.
5. F-09: read the three patches with `errors="surrogateescape"`, on input as well as output. Test: a kept branch holding a
   Latin-1 file gives an answer, not a traceback.
6. F-10: `read_register` returns any wrong shape as its `error`. Test: `classes` null, a word for a count, a number for a
   list.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel273_re_merges_holds_and_release_links_keep_their_bounds.py -q -p no:cacheprovider` passes.

## Part B: release links, and the spend rulings

1. F-11: a consumer link that names a deleted release falls through to `current` with a note naming the link;
   `pin_consumer` and `rollback_consumer` can replace it; `pin_newcomers` records it and goes on. `pinned_releases` keeps
   raising, because it protects a deletion. Test each in `tests/test_sel273_re_merges_holds_and_release_links_keep_their_bounds.py`.
2. F-12: write `docs/design/AD-037_ADDENDUM_18_spend_is_recorded_and_stops_no_session_until_the_kill_multiple_is_set.md` (the next free number if 18 is taken), which amends R6 (d) and R11 to the behaviour SEL-170 left (spend is recorded; the one stop
   is `dispatch.stations.spend_kill_multiple`, off until set), record it in the register, and correct `README.md:127` and
   `stop_gate`'s docstring. Do not turn the stop on or choose its value: that is the operator's. The finding's test is
   one that reads the default as off and the README as saying so.
3. Run the tests the changes touch.

After the last change, set each finding's row in `docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml` to `disposition: fixed` with its `test:`
(or `rejected` or `wont_fix` with `evidence:`), keep its `task:`, and re-run `/opt/anaconda3/bin/python
/Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel273_re_merges_holds_and_release_links_keep_their_bounds.py -q -p no:cacheprovider` passes.

**This task may not:** set `spend_kill_multiple`, change what a lane may write, or edit a file in another repository.
