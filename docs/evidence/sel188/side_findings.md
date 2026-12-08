# Side findings: defects seen on the way that are not the migration's (SEL-188R Part B step 4)

**Date:** 2026-12-08. Each finding names its file and line on this branch (`b3ff87ac`), and says how it was checked.
**Nothing is filed** (the task's stop condition 1). The coordinator decides which, if any, become Issues. Under the
repository's convention these would be `review_finding` Issues with `found_in` this task.

### F-01. A test whose result depends on the operator's real sibling repositories

`tests/test_dispatch_parallel_held.py:67`, `test_every_dispatch_block_in_the_portfolio_is_held_at_one`.

- **What the test does.** It reads seldon's own `seldon.yaml` and register (`decisions.universe(SELDON, config)`,
  :68-70). It then globs the portfolio's files (`_portfolio_files()`, :71), and asserts that no `dispatch` block
  anywhere in the portfolio has `max_parallel` above 1 without an opt-in record (:74-75).
- **Why that is a defect.** The answer is a fact about whatever sibling checkouts sit beside the primary on the machine
  running the test. A sibling project that opts in, or a stray checkout, turns this red, or green, with no change to
  seldon. A merge gate run elsewhere would give a different answer.
- **What a fix would keep.** The planted half (:77-78) is a proper rule test of `qc.parallel_findings` and could stay.
  The portfolio half is a reading of the operator's machine; it belongs in `seldon qc` or `seldon go`, not in the suite.
- **Checked by:** reading the test body.

### F-02. A four-case test that cannot tell its cases apart

`tests/test_sel070_part_b.py:262`, `test_part_b_a_branch_andon_outside_the_shape_or_the_launchs_time_is_not_read`,
parametrized four ways.

- **Why the cases cannot differ.** Since SEL-072, `launch_andon_stops` (`seldon/commands/dispatch_worktree.py:1369`)
  reads only the primary's store (`read_events(project_dir)`). The branch's committed store is never read. The four
  cases each plant a different malformed or out-of-time andon line on the branch (`_branch_with`, :222-242), so each
  returns `[]` whatever the line's shape or time.
- **What that means.** The test repeats `test_part_b_a_branch_andon_in_the_stop_commands_shape_is_no_longer_read`
  (:249) four times. It would stay green if the shape filter or the launch-time filter (`since`, :1390-1392) were
  deleted.
- **What a test of those filters would do.** Plant the four lines in the *primary's* store.
- **Checked by:** reading both functions. The first pass flagged it, and the blind reading agreed.

### F-03. A whole-pass test that passed with its rule broken

`tests/test_dispatch_launch.py:576`, `test_status_renders_a_non_candidate_without_a_criteria_vector`.

- **What happened.** In SEL-183's trial, a hand-made break of `evaluate` was caught by the rule test in 0.30 s.
  The break gave a non-candidate a criteria vector. The scaffold test passed with the break in place
  (`docs/evidence/sel183/trial/runs.txt`: `scaffold: rc=0 … 1 passed`).
- **Why it matters.** The whole-pass test does not test the claim its name makes. It is one of the tests seam R2
  (eligibility) moves, and the move fixes it. It is listed here because any seam that retires a two-claim test must
  first show the rule test catches what the old test was meant to catch.
- **Checked by:** reading `runs.txt`.

### F-04. A test of the test's own constant

`tests/test_disp001_launch.py:53`, `test_the_long_stem_is_ninety_characters`.

- **What it asserts.** Only `len(LONG_STEM) == 90`, a constant defined in the test file itself (:28). No seldon code
  runs.
- **Why it is not quite nothing.** It guards the premise of the file's other tests (a 90-character stem), so it is a
  fixture check rather than a test.
- **Why it is listed.** It is counted in the scaffold's 1,579 because its file imports the scaffold. Both readings
  classed it R1 and it moves.
- **Checked by:** reading the test.

### F-05. A test of the test's own helper

`tests/test_dispatch_parallel.py:551`,
`test_the_wait_reads_a_holder_that_died_holding_its_lease_as_dead_and_a_release_as_not`.

- **What it tests.** The file's helper `_dead_holders`, over `D.worktree_leases` and `flock_held`. SEL-183's reading
  says so (`classification_next4.md`: "Tests the test's own helper … Not a scaffold test.").
- **Checked by:** SEL-183's reading. It was not re-read here.

### F-06. Source-text pins that a seam will break without any change of behaviour

The migration moves code between functions. These tests assert the text of a function, so they fail when a call moves,
even though no event, criterion or exit changes (AD-041-R8):

| file and line | what it pins |
|---|---|
| `tests/test_sel040_addendum_files_and_launch_premises.py:230` | `"review_launches(" in inspect.getsource(S._pass)` |
| `tests/test_sel040_addendum_files_and_launch_premises.py:231` | `"_premise_review(" in inspect.getsource(S.review_launches)` |
| `tests/test_sel040_addendum_files_and_launch_premises.py:232-233` | `review_premises(` called, and `stage=` absent, in `premise_review` |
| `tests/test_sel072_part_b.py:184` | the source of `launch_andon_stops` |

- **Which seams will meet them.** The first two will break the first time a seam (R2 eligibility, or R11 check-in)
  takes premise review out of `_pass`.
- **What the seam does then.** It should replace each pin with a test of the behaviour the pin stands for (every
  premise is re-checked at launch). The seam should not edit the pinned string to match.
- **Checked by:** `grep -n getsource` over the scaffold files.
- **Outside the dispatcher.** Two pins are not the dispatcher's, and no seam here touches them:
  `tests/test_sel065_seven_filings.py:334` (`write_return`) and `tests/test_sel101_part_a.py:367` (`create_link`).

### F-07. The first pass's lists are from a JUnit older than the files they list

The coordinator's chunk lists (`~/kg-archive/inbox/sel188_preclass_2026-12-07/chunk_*.txt`) took their test counts and
seconds from SEL-175's whole-suite gate.

- **The gap.** That gate ran at 2026-12-07 00:33 EST, before SEL-176 (`ab64177f`, 03:00 EST) added
  `test_sel176_an_unreadable_config_value_does_not_stop_promotion.py`. So its 9 tests showed as 0. The lists also
  counted 1,456 tests where the same files now hold 1,466.
- **Why it is not a code defect.** It is a defect of the record it came from: a classification read from a JUnit
  inherits the JUnit's date.
- **What this task did instead.** It collected the tests from disk (`data/collect.txt`) and took seconds from the
  newest whole-suite JUnit.
- **Checked by:** `git log --diff-filter=A` on the file, and the JUnit's `timestamp`.
