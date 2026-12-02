# SEL-094 ADDENDUM 01: the finished branch lands once a full gate pass covers its tip, so the merge does not run main's broken gate command

**From:** factory coordinator, check-in OODA-180, 2026-12-02.

## What was found

SEL-094 (`7fcf79f7`) finished its work on `worktree-magical-sauteeing-brooks` (RESULT committed at `251aa4ae`; the
Stop gate passed). The merge was blocked `regate_red` at 08:58:41Z (issue `af026d7e`). Read from `seldon_events.jsonl`
and the gate log:

1. The session fixed main's gate. An earlier commit (`9c8c7d79`, from the other task numbered SEL-094, `e460f42c`)
   made the gate load `seldon_gate_recorder` from a directory it puts on `PYTHONPATH`. Main's two gate commands in
   `seldon.yaml` set `env PYTHONPATH=.`, which drops that directory, so every pytest the gate starts dies at once with
   `ImportError: Error importing plugin "seldon_gate_recorder"`. This task's commit `c0e7eb46` changes both commands to
   `env PYTHONPATH=".${PYTHONPATH:+:$PYTHONPATH}"` and adds `tests/test_gate_commands_load_the_recorder.py`.
2. The session's full gate passed under the branch's commands: gate_run `b894aa64`, commit `c0e7eb46`, tree
   `688f6b1e`, 4,593 tests, outcome pass.
3. The RESULT was committed after that (`251aa4ae`), so the tip's tree was no longer the tree the pass covered. The
   merge found no gate evidence for the tip and ran its own evidence gate (`seldon/commands/dispatch_worktree.py`, the
   `evidence is None` branch). That gate takes its command from the primary's `seldon.yaml`, which is main's broken one:
   gate_run `58feae52`, 0.55 s, the same ImportError, no test run.

A plain redrive would run main's command again and fail the same way: the second red, which parks the task
(F-027 item 2). The work itself is not in question.

## What this addendum asks

Work in the kept worktree as the session left it. Change no code, no test, no design note and no `seldon.yaml` line.

1. Append a section `## ADDENDUM 01` to this task's RESULT saying this replay ran only to give the merge evidence
   that covers the tip, and commit it.
2. After that commit, as the last thing that changes the tree, run `seldon gate run --full --task 7fcf79f7` in the
   worktree. It must record a `gate_run` with outcome `pass` whose `tree` equals `git rev-parse HEAD^{tree}`. If you
   want that confirmation in the RESULT, write and commit it first and run the gate after: the gate is always the last
   step, and nothing is committed after it.
3. Run `seldon dispatch part-complete`.

If the full gate fails on the tip, stop and record the failing tests in the RESULT; fix nothing on a guess.

## What does not change

Spend, Parts, Exclusive, Network, the premises and every acceptance check of the base task.

## If the merge is red again

Do not drive it a third time (F-027 item 2). What is left is to land `c0e7eb46`'s two-line `seldon.yaml` change on main
from the primary (issue `af026d7e` gives the steps). The filing
`cc_tasks/2026-12-02_filing_from_factory_a_change_to_the_gate_command_cannot_pass_a_merge_gate_that_runs_mains_command.md`,
filed with this addendum, asks seldon for the general fix.
