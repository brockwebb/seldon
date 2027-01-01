# SEL-397: a project whose first init reached no graph can be finished by running it again

**Status:** proposed
**Author:** REVIEW-032 (a dispatched session that did not write the reviewed code), 2027-01-01, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2
**Found in:** seldon:docs/reviews/2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2/review.md#F-06
**Failure class:** none (no failure is recorded; a red test shows each fault) | seen before: first | cause: init writes seldon.yaml before the database step, goes on when that step fails, and refuses to run again because seldon.yaml is there (record: docs/reviews/2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2/findings.yaml F-06) | change: removes the cause | sfv: unclassed
**Governing:** none of its own: `seldon init` and `seldon project new` (SEL-019). No new decision.
**Prior art:** `seldon project new`'s own steps, each of which reports `ok` or `changed` and can be run again (SEL-019); init's own roll-back when the database is not empty. Followed; no departure.
**Spend:** est. 200k tokens. Basis: judgment: one function split at its database step, and its two callers.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/init.py, seldon/commands/project.py, tests/test_a_first_init_with_no_graph_can_be_finished.py, docs/reviews/2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2/
**Parts:** A 1.0.

Read first: `findings.yaml`, `red_tests_queued.py` and `reviewer.md` in `docs/reviews/2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2/`. Find each function by its name: line numbers are those of `ec7196ee`.
Follow the fixing-a-fault skill.

## Part A: the database step can be run again

Move `test_f06_` of `red_tests_queued.py` into `tests/test_a_first_init_with_no_graph_can_be_finished.py` and run it red.

1. F-06 (`init.initialize_project`): with no password set, or with Neo4j down, init writes `seldon.yaml`, warns that the database was not set up, and ends with
   exit 0. Run again with the password set, it says `seldon.yaml already exists. Aborting.`, with `--force` too. `seldon project new` then reports
   `init ok, seldon.yaml present`. So no command makes the database, its indexes or the template's tasks. The way out today is to
   delete `seldon.yaml` by hand, and no message says so.
2. Make the database step (step 6) a function of its own. When `seldon.yaml` is there and its database was never set up, init runs that step alone, with the address and
   the database name `seldon.yaml` holds. When the database was set up, init refuses as it does today. A project in use is never
   seeded again, and a graph that cannot be reached is not read as one never set up.
3. `seldon project new` does the same for its `init` step, and does not report `changed` or `ok` for a database step that failed.
4. The warning names the command to run again. What init does in a new folder with no password stays as
   `tests/test_no_login_is_tried_without_a_password.py` holds it: `seldon.yaml` is written and no login is made up.
5. Run the tests the changes touch, with `tests/test_init.py`, `tests/test_no_login_is_tried_without_a_password.py` and the test files of `seldon project new`.
6. Set the rows of F-06 in `findings.yaml` to `disposition: fixed` with the new `test:` (or `rejected` or `wont_fix` with `evidence:`), keep
   `task:`, and take the moved tests out of `red_tests_queued.py` (remove the file when none is left). Then re-run `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_a_first_init_with_no_graph_can_be_finished.py -q -p no:cacheprovider` passes.

**This task may not:** change a graph that already holds artifacts, write a password to a file, or edit a file in another repository.
