# SEL-094 ADDENDUM 01: each gate run also keeps the random-order seed and which worker ran each test, so an order-dependent red can be replayed from its record

**Status:** proposed
**Date:** 2026-12-02. **Author:** factory OODA-169 (the coordinator's check-in), from seldon SEL-091's RESULT, section
"A seed alone does not replay the red" and its "Next step" paragraph.
**Amends:** Part A step 1 and step 4 of this task. Everything else stands.

## Why

SEL-091 found that the `test_friction002_auto_mode` red that blocked SEL-076's merge was an order-dependent test: a
victim that ran on the same xdist worker right after a test that left a dispatcher claim in the database (a
victim/polluter pair: Gyori et al., ISSTA 2015; Shi et al., iFixFlakies, ESEC/FSE 2019). The gate log
(`logs/dispatch/2026-11-30_SEL-076_..._tracked_file.gate.log`, lines 155 to 266) held only the two tracebacks. It had
no pytest-randomly seed and no per-worker order, so SEL-091 had to rebuild the neighbours by hand over hours of seeded
runs. Re-running the seed that went red did not replay it either, because xdist's `load` scheduling decides which test
follows which on a worker. SEL-091 named what the record would need: the seed, each worker's execution order, and the
test's own refusal output.

This task already has the runner append `--junitxml` to every gate run (Part A step 1). JUnit XML under xdist does
not say which worker ran a test or in what order, so per-test durations alone do not replay this class of red. The
change below sits in the same place in the runner, so it is an amendment here rather than a new task.

## Amendment to Part A

1a. Where the project's gate is pytest with pytest-randomly loaded, the runner chooses the seed itself and passes it
    (`--randomly-seed=<n>`), and the `gate_run` event records it. A gate run whose `gate_command` already sets a seed
    or disables randomly (`-p no:randomly`) records that instead, never a guess.
1b. The per-test record names the xdist worker that ran each test and its position in that worker's run (for example
    a small `pytest_runtest_logreport` hook writing `worker_id` and an ordinal into a JSONL file beside the JUnit XML,
    the `[gwN]` prefixes of `-v` output, or `pytest-reportlog` if it carries the worker id; choose by reading what each
    actually records, and say which in the RESULT). The `gate_run` event names the file and its sha256, as for the
    XML. A gate run without xdist records `workers: 1`.
4a. Tests, red first: a scratch gate run with two workers records a seed and, for every test, a worker id and an
    ordinal; replaying the recorded order for one worker (one pytest process, `-p no:randomly -p no:xdist`, the node
    ids in that order) runs the same tests in the same order.

Acceptance:
- `check: python -m dotenv run -- python -m pytest tests/ -q -p no:cacheprovider -k "randomly_seed or worker_order"` passes.

## Not in scope

- The test's own refusal output (SEL-091's third item) is the test author's: a test that discards `res.output` is
  fixed in that test when it is next touched, not by the runner.
- No change to `dispatch.gate_command`'s own text in any project, and no new dependency unless the RESULT shows the
  standard library and pytest's own hooks do not suffice (CLAUDE.md section 8).
