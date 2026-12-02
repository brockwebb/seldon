# RESULT: SEL-102: the gate-command repair lands alone, so seldon's merge gates start pytest again

**Task:** `a0d58ca3`. **Date:** 2026-12-02. **Branch:** `worktree-typed-bouncing-shore`.

Recall used: none. The SEL-094 `worktree_kept [blocked] regate_red` hit restates the task file's own Why (two reds from
commits landing after a passing gate), which the task already builds on; the AD-036-R11 hit explains where those
post-gate `record: prior-art verify` commits came from. Neither changed the steps.

## Part A: land the repair

1. **Premise confirmed.** `git show main:seldon.yaml | grep -n 'PYTHONPATH=\.'` at main `03907335` still showed the
   bare `env PYTHONPATH=.` on lines 233 (`dispatch.gate_command`) and 341 (`dispatch.gate.test_command`). The repair
   had not landed another way.
2. **Picked.** `git cherry-pick c0e7eb46` applied cleanly as `5bc88caa` (no conflict): `seldon.yaml` (both gate
   commands now `env PYTHONPATH=".${PYTHONPATH:+:$PYTHONPATH}"`, with the comment explaining why) and the new
   `tests/test_gate_commands_load_the_recorder.py`. Nothing else was changed: no other code, test, design note or
   `seldon.yaml` line.
3. **Test.** `python -m pytest tests/test_gate_commands_load_the_recorder.py -q -p no:cacheprovider`: 2 passed
   (3.1 s), both with and without `PYTHONPATH=<worktree>`.
4. This RESULT is committed next.
5. **The full gate is run after this commit as the last step** (`seldon gate run --full --task a0d58ca3`); nothing is
   committed after it, so the `gate_run` it records names this branch's final tree. Its outcome is in the
   `gate_run` record and the `part_complete` event, not here (writing it here would change the tree it measured).

## Acceptance

- `check: test -f tests/test_gate_commands_load_the_recorder.py`: passes (file added by the pick).
- `check: python -m pytest tests/test_gate_commands_load_the_recorder.py -q -p no:cacheprovider`: passes (2 passed).

## Not done (by the task's own boundary)

SEL-094's prior-art work (held behind this task by SEL-094 ADDENDUM 02), and the merge gate's trust rule (filings
`d53f7a66`, `a3998de4`).

Spend: well under the 0.3M-token estimate in-session; the full gate is wall clock, not tokens.
