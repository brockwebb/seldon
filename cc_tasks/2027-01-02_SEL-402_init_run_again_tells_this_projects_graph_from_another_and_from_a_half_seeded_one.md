# SEL-402: init run again tells this project's graph from another's, and from a half-seeded one

**Status:** proposed
**Author:** REVIEW-033 (a dispatched session that did not write the reviewed code), 2027-01-02, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2027-01-02_REVIEW-033_review_391_changed_lines_of_seldon_code_merged_since_ec7196ee
**Found in:** seldon:docs/reviews/2027-01-02_REVIEW-033_review_391_changed_lines_of_seldon_code_merged_since_ec7196ee/review.md#F-01
**Failure class:** none (no failure is recorded; a red test shows each fault) | seen before: first | cause: the database step run again takes any artifact or sync point in the graph as proof that this project's database was set up, and never compares the graph with the project's log (record: docs/reviews/2027-01-02_REVIEW-033_review_391_changed_lines_of_seldon_code_merged_since_ec7196ee/findings.yaml F-01, F-02, F-04) | change: removes the cause | sfv: unclassed
**Governing:** AD-026 (init refuses a graph that already holds artifacts, and `--force` overrides it); AD-001 (the log is the source, the graph its projection).
**Prior art:** this repository's own: init's first-run refusal of a graph in use (AD-026), and `seldon rebuild`, which makes the graph again from the log. Followed; no departure.
**Spend:** est. 250k tokens. Basis: judgment: one comparison in `finish_database`, its two callers and the red tests, which are written.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/init.py, seldon/commands/project.py, tests/test_a_second_init_knows_whose_graph_it_found.py, tests/test_a_first_init_with_no_graph_can_be_finished.py, docs/design/AD-026_init_templates.md, docs/reviews/2027-01-02_REVIEW-033_review_391_changed_lines_of_seldon_code_merged_since_ec7196ee/
**Parts:** A 1.0.

Read first: `findings.yaml`, `red_tests_queued.py` and `reviewer.md` (L1-1, L2-1, L2-2, L2-4) in `docs/reviews/2027-01-02_REVIEW-033_review_391_changed_lines_of_seldon_code_merged_since_ec7196ee/`. Find each function by its name: line numbers are those of `324aa6a4`.
Follow the fixing-a-fault skill.

## Part A: the graph is compared with the log

Move the `test_f01_`, `test_f02_` and `test_f04_` tests of `red_tests_queued.py` into `tests/test_a_second_init_knows_whose_graph_it_found.py` and run them red: six cases fail.

1. F-01 (`init.finish_database`): a graph that holds artifacts, none of them in this project's log, is another project's. Init and `seldon project new` refuse it
   with the words a first init uses, and write nothing to it. **Leave `OntologyTerm` nodes out of the comparison.** They are `Artifact` nodes too, and no log holds
   them: 22 of the 24 projects under `~/GitHub` have at least 109, so a plain comparison would refuse every one of those.
2. F-02 (`init.finish_database`, `init._set_up_database`): a graph that lacks artifacts the log holds is short of it. Each run says so and names `seldon rebuild`, or puts
   them in the graph. It is never only "set up before". Rebuild empties the graph first, so it is not named, and nothing is replayed, where the graph
   also holds another project's artifacts. Projects in use can be a few artifacts short (`log not in graph` was 1 to 16 in six of the 24), so
   this stays a message and an exit code they have today.
3. F-04: the command in the warning keeps `--force`, and a second run with `--force` reaches the database step when the graph is another project's. A project whose own
   database was set up is still refused, with `--force` too.
4. `test_a_graph_that_holds_artifacts_is_not_changed` in `tests/test_a_first_init_with_no_graph_can_be_finished.py` names another project's graph and accepts the words for
   this project's own: change it with F-01 and F-04. AD-026 says the template name in `seldon.yaml` is informational; a second init seeds from it, so say so there.
5. Before and after, run the comparison, reads only, on every project under `~/GitHub`: none may be newly refused. Put the counts in the RESULT.
6. Run the tests the changes touch, with `tests/test_init.py`, `tests/test_no_login_is_tried_without_a_password.py` and `tests/test_sel019_project_new.py`.
7. Set the rows of F-01, F-02 and F-04 in `findings.yaml` to `disposition: fixed` with the new `test:` (or `rejected` or `wont_fix` with `evidence:`), keep
   `task:`, and take the moved tests out of `red_tests_queued.py` (remove the file when none is left). Then re-run `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2027-01-02_REVIEW-033_review_391_changed_lines_of_seldon_code_merged_since_ec7196ee/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_a_second_init_knows_whose_graph_it_found.py tests/test_a_first_init_with_no_graph_can_be_finished.py -q -p no:cacheprovider` passes.

**This task may not:** change a graph that holds another project's artifacts unless `--force` is given, seed a project twice, write a password to a file, or edit a file in another repository.
