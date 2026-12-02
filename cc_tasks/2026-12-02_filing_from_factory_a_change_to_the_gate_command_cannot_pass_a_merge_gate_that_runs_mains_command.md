# Filing from factory: a change that repairs the gate command cannot pass a merge gate that runs main's command, and while main's command is broken every seldon merge and Stop gate fails

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-02. **Author:** factory OODA-180 (the coordinator's check-in), found while reading SEL-094's
(`7fcf79f7`) `regate_red` merge block.

## What factory saw

- Main's `seldon.yaml` gate commands (`dispatch.gate_command` and the scoped command) set `env PYTHONPATH=.`. Since
  `9c8c7d79` (task `e460f42c`) the gate loads the plugin `seldon_gate_recorder` from a directory it adds to
  `PYTHONPATH`, and `PYTHONPATH=.` drops that directory. Every gate pytest on main's commands now fails before any test
  runs: `ImportError: Error importing plugin "seldon_gate_recorder"` (gate_run `58feae52`, 0.55 s; the SEL-094 gate
  log). So, until the fix lands, every seldon task's Stop gate and every merge gate that falls back to main's command
  is red, whatever the branch holds.
- SEL-094 (`7fcf79f7`) carries the fix (`c0e7eb46`: `env PYTHONPATH=".${PYTHONPATH:+:$PYTHONPATH}"` and
  `tests/test_gate_commands_load_the_recorder.py`), and its full gate passed under the branch's commands (gate_run
  `b894aa64`, 4,593 tests). Its RESULT commit came after that pass, so the merge had no evidence for the tip and ran
  main's command: `regate_red`.
- The merge gate reading the command from the primary, not from the branch, is the right trust rule (a branch must not
  loosen its own gate). Its consequence is that a change which repairs a broken gate command can land only on a pass
  record made under the branch's command for the exact tip, and nothing says so. A session that commits its RESULT
  after the gate, as SEL-094's did and as most do, loses that record.

Factory has filed SEL-094 ADDENDUM 01, which asks the replay to run the full gate as its last step so the record covers
the tip. If that merge is red again, the change has to be landed on main from the primary.

## What factory asks

1. Decide and record how a change to `dispatch.gate_command` (or to what it depends on, such as the recorder's
   `PYTHONPATH`) lands when main's command is the broken thing: for example, a merge gate that, when the branch changes
   the gate command and main's command fails before running any test, runs the branch's command and records that it
   did; or a named, logged hand path.
2. A test that the gate commands in `seldon.yaml` load the recorder (SEL-094 adds one; it should land with item 1).
3. A Stop or merge gate that fails with no test run (an import error at pytest start) is reported as the gate itself
   broken, not as the branch red, so the coordinator sees "main's gate is broken" rather than one task's block.
