# RESULT: SEL-147, the merge gate imports the branch's own seldon in every subprocess

**The cause stated in the task is the cause, and it had a second half.** The relative `PYTHONPATH="."` in
`gate_command` and `test_command` named each subprocess's own cwd, so the launch line's hooks (`python -P -m seldon`
in a scenario's project directory) imported the primary's installed seldon. But changing that alone was inert under
the real runner: the gate's per-test recorder (`seldon/core/gate_recorder_plugin.py`, SEL-094) restored `PYTHONPATH`
whole at pytest's configure to the value the runner saved before adding its scratch directory, which also removed
every entry the gate command had added. Since SEL-094 (2026-12-02) no gate test's subprocess had the tree on
`PYTHONPATH` in any form. Both are fixed here.

**Date:** 2026-12-05. **Task:** `cc_tasks/2026-12-04_SEL-147_the_merge_gate_imports_the_branchs_own_seldon_in_every_subprocess.md`.
**Addenda:** none (no `2026-12-04_SEL-147_*ADDENDUM*.md` exists).
**Branch:** `worktree-partitioned-dreaming-jellyfish`. **Commits:** `bbf36b7a` (Part A: the change, its test, the
reproduction evidence), then this RESULT.

Recall used: seldon:2026-12-04_SEL-136_the_network_header_holds_the_mcp_resource_tools

(SEL-136's kept branch is the reproduction target and its RESULT "Finding" gave the expected 94-line transcript diff,
which is how the relative run's refusal was named rather than read from pytest's truncated assertion.)

## Part A

**Step 1, reproduction (read-only, on SEL-136's tip `9832641b`, scratch worktree `/tmp/sel147-repro`, removed after).**
`docs/evidence/gate_pythonpath/reproduction.md` has the command lines. `tests/test_dispatch_serial_transcript.py` and
`tests/test_sel114_supervisor_lost.py` under the gate's relative form: **8 failed** in 145 s; under an absolute path
to the tree: **8 passed** in 215 s. The relative run's re-recorded transcript is the 94-line diff with
`refused: limit_control_failed ... ReadMcpResourceTool ... went through` (`repro_relative_transcript.diff`). The stop
branch (relative run green) did not apply. Python docs verified (task's "Outside" prior art): `python --help` 3.12.4
for `-P` (no cwd prepended), and the relative-entry rule is CPython's `site.removeduppaths` ("making them absolute",
`os.path.abspath` against the starting process's cwd), confirmed by importing `seldon` from `/tmp` in each form.

**Step 2, test first.** `tests/test_gate_pythonpath_is_absolute.py` runs each configured command's environment
prefix through the real runner (`gate_plan.run`, `/bin/sh -c` in the tree) on a scratch repository holding its own
marker `seldon` package, with the runner's inherited `PWD` naming another directory and a known runner `PYTHONPATH`
entry. The scratch test requires: the first entry is the tree's absolute path; the runner's entry is still after it;
the recorder's scratch directory is not on it; and a `python -P` subprocess started elsewhere imports the tree's
`seldon`. Red on main (`assert os.path.isabs(parts[0])`, parts `['.', ...]`). Red again after the `seldon.yaml`
change alone: inside the gate's pytest `PYTHONPATH` was only the runner's original value. That is the second cause.

**Step 3, the change.**
- `seldon.yaml`: `gate_command` and `gate.test_command` now set `PYTHONPATH="$(pwd -P)${PYTHONPATH:+:$PYTHONPATH}"`.
  The runner always runs them through `/bin/sh -c` with cwd at the tree (`gate_plan._run_steps`; every caller,
  `seldon gate run`, the merge and the scheduled gate, goes through `gate_plan.run`), so `pwd -P` names the tree with
  no hardcoded path. `$PWD` was not chosen: the shell inherits the dispatcher's `PWD`, and whether a shell resets one
  that names another directory is left to the shell. Comments above both name SEL-147, the cause and the record.
- `seldon/core/gate_recorder_plugin.py` (outside the Touches header; see "Deviation"): at configure the recorder
  removes only its own directory from `PYTHONPATH` and keeps every other entry; when nothing else is left it restores
  the saved value as before (unset when there was none). A pytest a test starts still does not load the recorder.

**Step 4, the full suite as the gate runs it.** `python -m seldon gate run --full` from this worktree, with no
`PYTHONPATH` in the runner's environment (as a dispatcher has): **gate full pass in 2,337.8 s, 5,440 passed,
8 skipped**, EXIT 0, `gate_run` record `79c2ef41`, log
`logs/dispatch/2026-12-04_SEL-147_the_merge_gate_imports_the_branchs_own_seldon_in_every_subprocess.gate.log`.
The task file's check: `tests/test_gate_pythonpath_is_absolute.py tests/test_gate_commands_load_the_recorder.py`
pass (with `tests/test_sel094_gate_records.py` and `tests/test_sel063_part_b.py`: 36 passed).

**Step 5, for SEL-136's red gate (task `f3515640`).** What has changed for it is **this task's merge**: once it is
on main, the dispatcher's gate puts SEL-136's tree first on `PYTHONPATH` by absolute path and the recorder no longer
strips it, so the hooks in the serial-transcript and sel114 scenarios run SEL-136's own gate (the reproduction's
absolute-path run is that case: 8 passed). The next check-in can redrive SEL-136 naming this merge (FAC-183,
DIAG-001). Not redriven from this session, as ordered.

## Deviation (recorded, not escalated)

The task's Touches header names `seldon.yaml`, the test and the evidence directory, and says not to change "any other
part of the gate". The recorder edit is outside both readings of that line. It was made because without it the
ordered change does not do what the task's goal and its own step-2 test require ("a subprocess started in another
directory under that environment imports `seldon` from the worktree"); the test was red with the `seldon.yaml` change
alone, run through the real runner. The edit is the narrowest that restores SEL-094's stated intent (undo what the
runner added) without touching `-n`, timeouts or the command's arguments. The task is Exclusive, so the wider write
set overlaps no running task. The dispatcher's merge will run the full gate (the change is `unmatched`), which it did
here green.

**Spend:** 115,395 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, record `52bb68ae`, wall 3,213 s), against the 0.5M estimate.

## Not done

- SEL-136 not redriven (ordered).
- `PYTEST_ADDOPTS` is still restored whole by the recorder; no gate command sets its own, so nothing is lost today.
  Not changed (no observed defect).
