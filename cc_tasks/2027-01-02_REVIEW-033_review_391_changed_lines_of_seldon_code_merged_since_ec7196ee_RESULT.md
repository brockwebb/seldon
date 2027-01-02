9 findings (5 minor, 4 note; no blocker, no major); 0 fixed, 4 queued (SEL-401, SEL-402), 5 declined (4 wont_fix, 1 duplicate).

# RESULT: REVIEW-033, 391 changed lines of seldon's code merged since ec7196ee

**Task:** `cc_tasks/2027-01-02_REVIEW-033_review_391_changed_lines_of_seldon_code_merged_since_ec7196ee.md` (no addenda). **Date:** 2027-01-01.
**Record:** `docs/reviews/2027-01-02_REVIEW-033_review_391_changed_lines_of_seldon_code_merged_since_ec7196ee/`: `review.md` (the findings
table), `findings.yaml`, `reviewer.md` (the report, verbatim), `red_tests_queued.py`, `red.txt` and `issues.jsonl`.

Recall used: seldon:2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2_RESULT, seldon:2027-01-01_SEL-396_a_dirty_pass_an_unreadable_record_or_a_red_that_cannot_be_placed_settles_RESULT, seldon:2027-01-01_SEL-397_a_project_whose_first_init_reached_no_graph_can_be_finished_by_running_i_RESULT

**The gate and register fixes of SEL-396 do what they say in the cases that were run. The weak part is SEL-397's second `seldon init`: it takes any graph that
holds something for this project's own, finished graph.** The case it was built for works: Neo4j down, then up.

## Fixed here

Nothing. No finding can lose data, spend without bound or take the operator's authority.

## Follow-up tasks

Both come after this one and are test-first. `red_tests_queued.py` holds their tests: 9 cases, all failing on this code.

**SEL-401** (`f2187b8d`):

- **F-03 (minor):** a whole gate that passed on a tree with uncommitted files still counts as proof that main is green. It can use up a blocked branch's one automatic
  re-gate and put off the scheduled run. SEL-396 closed this in one reading; two others have it. It is older than this change. Three such passes are on
  record, all in hazbrief-mcp; what they answered was not worked out.

**SEL-402** (`1c502cf8`):

- **F-01 (minor):** if another project already has a graph of the same name, a second init calls it this project's own, and `seldon project new` says `ok`. No two projects
  share a name today.
- **F-02 (minor):** if the connection drops while the first tasks are written to the graph, later runs say the database was set up and do not keep naming `seldon rebuild`.
  SEL-397's RESULT had named the half-written case and left it.
- **F-04 (minor):** `seldon init --force` interrupted by Neo4j cannot be finished with `--force`.

The reviewer's remedy for F-01 would have refused 22 of the 24 project directories here, because every synced graph holds about 110 ontology terms that no log has. SEL-402
says to leave those out.

Both passed `part_criteria` (`section_found: True`) and `touches_lint.py`. No failure is on record for any of them, so their failure class is `none`.

## Declined

- **F-05 (wont_fix):** a damaged register file of two rare kinds is not refused in words. None of 3,258 register files is of either kind.
- **F-06, F-07 (wont_fix):** two design notes, AD-036 ADDENDUM 38 and AD-026, each hold a sentence the code has passed.
- **F-08 (wont_fix):** `seldon project new --dispatch --enable` switches the dispatcher on although its init step was refused. SEL-397 decided that the other steps still run; the
  command names the refused step and exits 1.
- **F-09 (duplicate):** REVIEW-016 F-58.

## Coverage

- **Range:** `ec7196ee..324aa6a4`, an ancestor of `main` (exit 0). 8 files and 391 lines, counted again.
- **How it ran:** one diff, read by one fresh general-purpose subagent with the three-part prompt. It imported the 6 changed modules alone and ran most of
  their changed functions, with stand-ins for the graph.
- **Only read:** the step order of `project_new` and `_print_plan`. My tests for F-01 then ran `project_new` on a real test database.
- **Severity:** the reviewer called F-01 major. I made it minor; `review.md` says why.

## Orphans (`review_findings.py orphans`)

4 of 9: F-01 to F-04, until SEL-401 and SEL-402 complete. `review_findings.py check`: OK.

## Tests run

The 9 cases of `red_tests_queued.py`, all red as intended, and `tests/test_no_tracked_file_holds_a_database_password.py`, which reads review files: 31 pass.
Nothing was fixed, so no other test was run.

## Departures

- **The follow-ups were filed before Part A's `issues` run,** so that each Issue carries its final disposition.
- **They were registered on this branch and not on `main`,** because `seldon cc file` writes where it is run. Their files reach `main` with this merge.

## Left outside the worktree

Nothing. `/tmp/seldon_span_m33`, which held the diff, the reviewer's work directory and this task's scripts and logs, was removed by exact path. No tree was copied.

## Spend

348,645 tokens at `part_complete` for Part A, against the estimate of 450k for the whole task. The reviewer accounts for 187,295 of it. The final figure is on Part
B's own record.

**AI use:** a Claude session did this review and wrote this RESULT. No person has reviewed it.
