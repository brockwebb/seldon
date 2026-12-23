# SEL-283 ADDENDUM 01: the merge gate's red is the branch's own, by test order; each test gets its own scratch home

**Date:** 2026-12-23. **Author:** factory OODA-552 (the coordinator's check-in). Amends the base task by one step. Everything else stands.

Read this if a session is launched on this task again. The work on the kept branch `worktree-twinkling-leaping-adleman` is finished
and is to be carried, not redone.

## What was observed

The merge gate of 2026-12-23 (1 failed, 6,864 passed) failed on
`tests/test_sel086_part_a.py::test_sel086_the_unfiled_block_reason_stored_starts_with_the_prefix_and_return_unfiled`, with
`FileNotFoundError: .../seldon.yaml` raised from `sweep_after_merge` -> `sweep_scratch` -> `load_dispatch_config`. The file passed alone on the
merged tip and on main, so the red was classed `flake` (`gate_red_flake`).

It is not random. OODA-552 ran the branch's code in a temporary copy, since removed, with random order off:

| Run | Result |
|---|---|
| the failing test alone | 1 passed |
| the failing test after a test that calls `D.make_scratch` once | 1 failed, on the same missing `seldon.yaml` |

**Cause.** `sweep_scratch` returns early when the scratch home does not exist. The branch's `_isolated_scratch_home` fixture in
`tests/conftest.py` names `<the run's base temporary folder>/scratch_home`, one folder for every test of a worker. Once any test there
has made a launch folder, the home exists for every later test, `sweep_scratch` goes on, and a test whose project folder has no `seldon.yaml` fails.
The order is random in each run, so a later gate may pass or fail on the same code.

## The step added

1. Reproduce it as above. Make the home unique to each test in `tests/conftest.py`, with a test that fails first: one test's folder is not seen
   by the next. Keep the path short, for the reason the base task gives.
2. Look for other tests that passed only because the home was absent or present. Run `tests/test_sel086_part_a.py`,
   `tests/test_dispatch_serial_transcript.py` and the task's own test file together, in both orders.
3. Do not make the test write a `seldon.yaml` only to get past the read, and do not catch the missing file in `sweep_scratch`: a real
   project always has one, and the fault is in the fixture.
4. Say in the RESULT that the gate's `flake` was an order dependence, so the class is read correctly later.

## What this does not do

It does not redrive the task. The red is classed `flake`, so seldon re-gates the kept branch once by its own rule (AD-034-R42). If that gate
is red on the same test, this addendum is the change to the branch that a redrive needs. If it merges, SEL-286 Part B makes the same change on main.
