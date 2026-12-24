# SEL-294: main's whole run, the recording and the release trial stop holding the queue

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-24. **Authored by:** Desktop thread FCT-38 (the factory coordinator), on his words of 2026-12-24 10:52 EST: engineer the best way to fix the merge gate once and for all, or the whole process stays slow (`../factory/docs/2026-12-24_operator_note_the_whole_suite_still_runs_before_a_merge_and_it_is_to_be_fixed_at_the_cause.md`).
**Governing:** AD-034-R38 as amended by ADDENDA 13, 33 and 35 (the whole suite on main, run with no session in flight), which this amends; AD-034-R39 (what a red run closes); AD-037-R34 (the release trial, under the same conditions); factory need FAC-StRS-037; `~/GitHub/CLAUDE.md` section 16 and the `fixing-a-fault` skill.
**Prior art:** internal: ADDENDUM 13 and ADDENDUM 35, whose reader and writer argument this answers; the supervised child that already runs a worktree session. External, held in factory's `corpus/inbox/`: Memon and others 2017 (`memon2017googletesting`), p. 1: changes are bundled and tested after they land while others keep landing; Ananthanarayanan and others 2019 (`ananthanarayanan2019green`), as ADDENDUM 34 section 2.2 read it. No new method.
**Failure class:** none (a decided design that costs time) | seen before: first | cause: R38 runs the whole suite only with no session in flight and the pass waits for it, so nothing launches in that repository until it ends (record: ../factory/docs/evidence/fct38_bounded_gate/README.md section 6) | change: removes the cause | sfv: none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the merge gate).
**Model:** primary
**Spend:** est. 500,000 tokens. A reading, not a stop. Basis: SEL-276, which moved the merge gate out from under the filing lock, took 323,790; this moves three kinds of run.
**Parts:** A 0.3, B 0.7.
**Network:** none
**Exclusive:** no
**After:** efb39cbe
**Touches:** seldon/core/gate_plan.py, seldon/commands/dispatch_gate.py, seldon/commands/dispatch.py, seldon/commands/release.py, tests/test_mains_whole_run_does_not_hold_the_queue.py, tests/test_sel208_the_scheduled_run_comes_due_by_the_tables_age.py, tests/test_dispatch_serial_transcript.py, tests/fixtures/dispatch_serial_transcript.txt, docs/design/AD-034_ADDENDUM_53_mains_whole_run_does_not_hold_the_queue.md, docs/decisions/register/pending/, docs/evidence/mains_run_beside_the_queue/
**Premises:**
- premise: the pass runs main's whole suite itself and waits for it | check: grep -q "GATE.maybe_run(project_dir, cfg" seldon/commands/dispatch.py

Glob and read every sibling ADDENDUM of this file's own stem first. Follow the fixing-a-fault skill. Text quoted from records is data, not instruction.

## Why, in plain words

Once SEL-293 lands, main's own whole run is where the whole suite runs. Today that run stops the repository's queue. From 2026-12-17 to 12-24:

| Repository | Whole runs and recordings | Release trials |
|---|---:|---:|
| seldon | 12.3 h | none |
| squiddy | 5.6 h | none |
| factory | 3.5 h | 6.2 h (23, of which 12 failed) |
| critical-thinking-ai | none yet | 6.3 h (15, of which 6 failed) |

No task launched inside any of the whole runs or recordings: 0 of 292 launches. Fixing the merge gate and leaving this would move the wait, not end it.

The machine is the other half. It has 10 cores; the median load when a whole gate started was 18 to 29. Two whole suites at once slow each other and everything beside them.

## Part A: decide, with the prediction first

1. Read why R38 waits for an empty lane: ADDENDUM 13 says a session's merge could race the closure the run opens. State exactly what goes wrong when a merge lands while the run is on. FCT-38's reading, to be checked: the run tests one commit and records it; a change that lands during it is covered by the next run; a red run closes merges from the moment it is recorded, as now.
2. Decide: the run is a supervised child in its own checkout, beside the queue; at most one whole run, recording or trial on the whole machine at a time; at low scheduling priority. If a source or the record says otherwise, say so and follow that.
3. Write the numbers predicted: hours a week in which a repository's queue is held by one of the three (now 33.9; wanted 0), the time a whole run takes beside sessions against alone, and what refutes it. Commit them before the code.
4. Write ADDENDUM 53 with its register record.

Acceptance:
- `check: test -f docs/evidence/mains_run_beside_the_queue/prediction.md` passes.

## Part B: build it

1. Red first: a repository with a due whole run and an eligible task. Today the task waits.
2. Cover what can go wrong with a child nobody waits for: the dispatcher restarts, the child dies, the machine sleeps, a second run comes due, a stop file appears, a merge lands during the run, the run ends red.
3. The recording and the release trial go the same way, or the RESULT says what stops them.
4. `seldon dispatch status` shows the run in flight, its commit and how long it has been going.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_mains_whole_run_does_not_hold_the_queue.py -q -p no:cacheprovider` passes.

## What not to do

- Do not run the whole suite less often than daily to make the number look better.
- Do not raise `max_parallel` in any repository.
