# SEL-102: the gate-command repair lands alone, so seldon's merge gates start pytest again

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-02. **Authored by:** factory check-in OODA-183, from SEL-094's (`7fcf79f7`) second `regate_red`.
**Governing:** factory F-027 item 2 (SEL-094 is parked after two reds, not driven a third time); factory filings
`d53f7a66` (a change that repairs the gate command cannot pass a merge gate that runs main's command) and `a3998de4`
item 5 (SEL-094 now). No new decision.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: seldon's gate).
**Model:** primary
**Spend:** est. 0.3M tokens. Basis: one cherry-pick of a two-file commit, one RESULT, one full gate (about 22 minutes
of wall clock, few tokens); SEL-094 ADDENDUM 01's replay did the same steps plus a merge.
**Parts:** A 1.
**Network:** none
**Exclusive:** yes. A merge landing on main between this session's full gate and its own merge changes the tip's tree,
loses the evidence and sends the merge back to main's broken command.
**Touches:** seldon.yaml, tests/test_gate_commands_load_the_recorder.py, cc_tasks/

## Why

Main's `seldon.yaml` gate commands (`dispatch.gate_command` and `dispatch.gate.test_command`) set `env PYTHONPATH=.`,
which drops the directory the gate runner puts on `PYTHONPATH` for `-p seldon_gate_recorder` (since `9c8c7d79`). So
every gate that starts pytest on main's command fails in under a second with `ImportError: Error importing plugin
"seldon_gate_recorder"` and no test run. Every seldon merge that needs a gate is red until the repair lands.

The repair is commit `c0e7eb46` (two files: `seldon.yaml`, `tests/test_gate_commands_load_the_recorder.py`), held on
SEL-094's kept branches `worktree-magical-sauteeing-brooks` and `worktree-jiggly-pondering-nautilus`. SEL-094 went red
twice at the merge, both times in under a second on main's command, because commits landed after its passing full
gate: first its RESULT, then three `record: prior-art verify ... (AD-036-R11)` commits that its own prior-art checks
caused after `part_complete`. This task carries the repair without the prior-art work, so nothing its checks run
commits after the session's gate, and the merge finds a full-tier pass for the exact tip and does not run main's
command.

## Part A: land the repair

1. Confirm the premise: `git show main:seldon.yaml | grep -n 'PYTHONPATH=\.'` still shows the bare `env PYTHONPATH=.`
   in the gate commands. If main already carries `PYTHONPATH=".${PYTHONPATH:+:$PYTHONPATH}"`, the repair has landed
   another way: write that in the RESULT, run no gate, and stop.
2. `git cherry-pick c0e7eb46` onto this task's branch. Change nothing else: no other code, test, design note or
   `seldon.yaml` line. If the pick conflicts, resolve it so both gate commands read exactly as in `c0e7eb46` and keep
   main's other lines; say so in the RESULT.
3. Run `python -m pytest tests/test_gate_commands_load_the_recorder.py -q -p no:cacheprovider` and confirm it passes.
4. Write and commit the RESULT (`cc_tasks/<this file's stem>_RESULT.md`): what was picked, the test's outcome, and a
   line saying the full gate is run after this commit as the last step (nothing is committed after it).
5. As the last thing that follows the tree, run `seldon gate run --full --task <this task's id>` in the worktree. It
   must record a `gate_run` with outcome `pass` whose `tree` equals `git rev-parse HEAD^{tree}`. Commit nothing after
   it. If it fails, commit nothing more; run `seldon dispatch stop` with the failing test files named, and fix nothing
   on a guess.
6. Run `seldon dispatch part-complete`.

What this task does not do: land SEL-094's prior-art work (SEL-094 ADDENDUM 02 holds it behind this task), change the
merge gate's trust rule (filings `d53f7a66` and `a3998de4` ask for that), or touch any file outside `Touches`.

Acceptance:
- `check: test -f tests/test_gate_commands_load_the_recorder.py` passes.
- `check: python -m pytest tests/test_gate_commands_load_the_recorder.py -q -p no:cacheprovider` passes.
