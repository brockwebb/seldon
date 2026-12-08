# SEL-195 Part A: the merge decision's tests, counted, and the prediction

**Date:** 2026-12-08. **Written before the first change** (base `4691e752`). **Task:**
`cc_tasks/2026-12-08_SEL-195_seam_5_the_merge_decision_is_extracted_as_a_rule_and_tested_in_process.md` (no
addenda). **Governing:** AD-041-R1, R5, R7, R8; plan item 5
(`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`); SEL-188R
`docs/evidence/sel188/plan_extension.md` (R5).

## Scope: plan item 5 as written

Plan item 5 extracts three decisions from `commands/dispatch_worktree.py:_merge`:

1. **The re-gate on overlap.** Given the files main changed since the fork, the branch's writes and its `merge=union`
   files, and whether a gate command is declared, the decision is one of: no re-gate, re-gate on these files, or
   `regate_unavailable`. Base lines :2209-2219.
2. **Main moved only by housekeeping.** Given the files that arrived on main while the round was gated, their
   `merge=union` subset and `shared_paths`, the decision is either to rebase inside the lease or to start a new round
   (`main_kept_moving`). Base lines :2307-2312. The same rule is copied in `_regate_unchanged` (:3790-3798).
3. **The union verdict.** Given `worktree.check_union_text`'s result for each union file, the decision is which
   files block the merge as `union_invalid`. The check is pure already. Its aggregation is the `union_bad` closure
   (:2122-2131), which reads blobs with `git show`.

The plan names one function, `merge_decision(facts) -> decision`. The three decisions are taken at three points in a
round, with effects between them: the rebase between 1 and 3, the gate run after 1, and the journal commit before 2.
One function of all the facts would have to run the effects first. **So the rule module holds three pure functions,
one per decision.** `_merge` and `_regate_unchanged` call them. This departs from the plan's name, not from its
substance, and the RESULT records it.

SEL-188R's R5 stage is wider: 205 scaffold tests and 813 s, including the evidence gate (SEL-042), the gate record and
the kept hold. This task does item 5 as written, as SEL-193 did item 4. The rest of R5 is left to its own filings.

## The tests whose claim is the merge decision

The classification (SEL-183's `classification_next4.md`, adopted by SEL-188R's `classification_all.md`) cites the
three decisions' lines for four scaffold tests. Their seconds come from three gate JUnits (`tools/item5_seconds.py`).
SEL-193's gate ran after seam 2 landed.

| test | claim | SEL-172 s | SEL-186 s | SEL-193 gate s |
|---|---|---:|---:|---:|
| `test_main_moving_under_the_write_set_reruns_the_gate[green]` | rule 1 (R2) + wiring: the gate runs in the worktree, `regated: true`, merged text | 80.5 | 24.51 | 26.72 |
| `test_main_moving_under_the_write_set_reruns_the_gate[red]` | rule 1 (R2) + wiring: a red re-gate blocks `regate_red` with the files, main untouched | 49.1 | 22.61 | 26.81 |
| `test_a_busy_shared_ledger_does_not_cost_a_merge_attempt` | rule 2 (R2); SEL-188R classed it one-claim, "moves" | 41.8 | 16.27 | 16.30 |
| `test_a_duplicate_event_id_in_a_union_file_is_merge_blocked` | rule 3 (R1); SEL-188R classed it one-claim, "moves" | 74.6 | 11.56 | 12.16 |
| **total** | | **246.0** | **74.95** | **81.99** |

**SEL-188R classed two of the four as one-claim.** But each is still the only test known to show that `_merge` acts on
its decision. If a test was removed while it was the only carrier of that wiring, a break of the call would go
uncaught. So all four are decided as two-claim tests: each one stays unless a hand-made break of its wiring is caught
by another test (SEL-193's method). The breaks are in `tools/breaks.py`:

| break | what it breaks | run over |
|---|---|---|
| WB1 | the round skips the re-gate on overlap | the 22 files that reach `_merge` and name `regate` or `gate_command` |
| WB2 | a red re-gate does not block | the same 22 files |
| WB3 | a union file that fails the check does not block | the files that reach `_merge` and name `union_invalid`, `check_union` or `duplicate` (2) |
| WB4 | a move made only of housekeeping always starts a new round | the files that reach `_merge` and name `merge_attempts`, `shared_paths` or `main_kept_moving` (4) |

Narrowing the file set to files that name the claim can only miss a test that catches the break. That error makes a
test look like the sole carrier, so it is kept rather than retired. It errs toward keeping coverage.

## Hypotheses

- **H1. The rule claims move cheaply.** The four tests' rule claims become in-process tests in
  `tests/test_merge_decision.py`. The new tests take **under 0.5 s in total**. *Refuted if* they take 0.5 s or more
  together in the branch run.
- **H2. Most of the four stay.** My reading before the breaks:
  - WB1 is caught by the green and red cases only.
  - WB2 is caught by the red case only.
  - WB3 is caught by the duplicate-id test only.
  - WB4 is also caught by `test_sel078_store_lock.py::test_an_append_inside_the_merge_window_does_not_refuse_the_fast_forward`.
    That test has one merge attempt, and its journal commit moves main by the union store inside the lease.

  So the prediction is **1 retired (the busy-ledger test) and 3 kept**. The green case might also go: it would be
  retired if no break is caught by it alone, because the red case also catches WB1. *Refuted if* the breaks retire
  a different set.
- **H3. The saving is small.** The seam saves **16 test-s in SEL-186's terms** (16.3 s in SEL-193's gate, one test
  retired), in a band of **0 to 75 s** (0 to 82 s in SEL-193's terms) from none to all four retired, less the new
  tests' seconds. **This is under 60 test-s.** The task says to extract the rule anyway, because AD-041 is about where
  a rule is tested. The saving is read from the retired tests' own seconds, not from file totals. SEL-193 measured two
  runs of the same base files 199 test-s apart. *Refuted if* the retired tests' seconds in this session's base run
  fall outside the band.
- **H4. Every rule break is caught in process.** The rule breaks RB1 to RB3 (`tools/breaks.py`) are:
  - RB1: union files are counted in the overlap.
  - RB2: `shared_paths` are not housekeeping.
  - RB3: duplicate ids pass the union verdict.

  On the branch, each is caught by a test in `tests/test_merge_decision.py`. *Refuted if* a rule break is caught only
  by a whole-pass test, or by none (AD-041-R5; SEL-188R R5's refutation clause).
- **H5. Nothing changes behaviour (AD-041-R8).** Every test of `tests/test_dispatch_parallel.py` and
  `tests/test_disp003_regate.py` that passes on the base also passes on the branch, without being edited, except for
  the retired tests. The seeds the plan names for R5 still fail the kept tests they reach. Those seeds are S04, S13,
  S14, S15 and S21 (the common five), and S01, S02, S03 and S08.
- **H6. The gate minutes for a merge-decision change barely move.** The reach table's units are files, and every
  whole-pass merge test reaches the rule through `_merge`. So a change to the rule module selects about what a change
  to `_merge` selects today: **50 files, 4,463 s, 43.8 % of SEL-186's suite, about 12.9 min at its parallelism of
  5.75**, less the retired seconds. This seam cannot shrink that. It would shrink only if the whole-pass tests stopped
  reaching `_merge`, which they cannot, or if selection had units finer than a file. *Refuted if* `reach_share.py` with
  the retired list gives a share under 40 %.
