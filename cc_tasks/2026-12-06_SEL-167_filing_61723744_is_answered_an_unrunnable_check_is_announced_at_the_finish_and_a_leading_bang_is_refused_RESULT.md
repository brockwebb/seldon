# RESULT: SEL-167, filing 61723744 is answered: a Stop gate's unrunnable checks are announced at the finish, and a check with a leading `!` is refused at registration

**Done.** Every `dispatch_finished` now carries two fields read from the launch's last `stop_gate`:
`checks_unrunnable` (`[{part, command, exit, reason}]`) and `parts_with_no_check_run`. When either is non-empty, one
`check_unrunnable` huddle opens per launch after the session has exited. The notify message and the `notify: sent`
line name the count. The verdict and the merge are unchanged, as the ruling requires.

`stations.shell_syntax` now names a `!` that is a command's first word as kind `bang`, so registration refuses
`check: ! grep ...` in every project. The refusal names both ways out. 0 open task files in 22 projects would now be
refused.

**Date:** 2026-12-09. **Task:**
`cc_tasks/2026-12-06_SEL-167_filing_61723744_is_answered_an_unrunnable_check_is_announced_at_the_finish_and_a_leading_bang_is_refused.md`.
There were no addenda (globbed: none). It answers filing `61723744`. The base was `98fdfcb2`.

**Recall used:** seldon:2026-12-04_SEL-146_a_check_that_needs_a_shell_is_refused_in_every_project_and_the_reader_names_tilde_comment_and_assignment_RESULT.
Its scan script (`docs/evidence/sel146/scan_open_checks.py`) is the method the open-task scan here follows. Its
registration test shape (no `qc:` block, `qc:` without a baseline, a baseline) is the one reused for `bang`.

## Part A

1. **Test first** (`tests/test_sel167_unrunnable_announced_and_bang_refused.py`, 25 tests). Before the change,
   **18 failed**. The 7 that passed are the cases where a `!` is an argument and must stay unnamed. After the change,
   all 25 pass. The tests cover:
   - one unrunnable check gives the finish fields and one huddle whose reading names the count and the command;
   - when no Part's check ran, both Parts are named, a missing-file `reason` is kept, and one huddle opens;
   - a second finish of the same launch (blocked, then merged) carries the fields and opens no second huddle;
   - a launch whose checks all ran carries empty fields and opens no huddle;
   - only the launch's last gate is read, and a gate of another session is ignored;
   - a finish with no gate carries empty fields;
   - the notify message is `merged (2 check(s) could not run)`, with `SELDON_NOTIFY_CHECKS_UNRUNNABLE=2`; a clean
     finish is `merged` with `0`;
   - `bang` is named for `! grep -q x f`, `  ! test -f a`, and after `;`, `&&`, `||`, `|` and `(`;
   - `bang` is not named for `grep -q '!' f`, `test ! -f a`, `"!"`, `\!`, `FOO=1 ! x`, `sh -c "! grep -q x f"` or
     `[ ! -f a ]`;
   - registration refuses a `check: ! grep ...` file in a project with no `qc:` block, with a `qc:` block that names
     no baseline, and with a baseline. The refusal names the line, `sh -c "! ..."`, and an inverted test.
2. **The finish** (`seldon/commands/dispatch.py`).
   - **Where it is read.** `_unrunnable_reading` sits beside `_gate_reading`. It is called from `_emit` for every
     `dispatch_finished`, whichever of the eight writers in `dispatch_worktree.py` emits it. Doing it at each writer
     would have meant eight call sites in a file outside the Touches line. A caller's own values for the two fields
     are kept, as `_with_load` already does for its fields.
   - **What a row says.** `reason` is the check row's own reason (for example `check_unrunnable_missing_file`), or
     else the last line of its output.
   - **Which Parts count as not run.** A Part is in `parts_with_no_check_run` when none of its checks recorded
     `pass` or `fail`. That includes a declared Part that has no checks at all.
   - **The huddle.** `_announce_unrunnable` builds it with `stations.huddle_payload` and `EVENT_HUDDLE`, the same
     payload and event the milestone station uses. It carries `child_session_id`, `stop_gate_event_id` and both
     lists, and it is keyed by `stop_gate_event_id`, so it opens once per launch.
   - **The notify line.** `_notify` names the count in `SELDON_NOTIFY_MESSAGE`, in the label (and so in
     `notify: sent (...)`), and in a new variable, `SELDON_NOTIFY_CHECKS_UNRUNNABLE`.
   - **Not changed.** The verdict, `_gate_reading`, and merge evidence (SEL-072) are untouched, and no merge stop
     was added.
3. **The reader** (`seldon/core/stations.py`).
   - `shell_syntax` names an unquoted `!` as `bang` when it is a command's first word and follows the start, `;`,
     `&&`, `||`, `|` or `(` (`_BANG_FOLLOWS`). This uses the existing token scan: one `after` variable is set at each
     operator.
   - A `!` after a redirection operator is a file name and is not named. The operator itself is already named.
   - `check_shell_refusal` appends `BANG_WAYS_OUT` when a `bang` word is present.
   - Premises go through the same reader, so a `! ...` premise is refused too.
4. **The scan** (`docs/evidence/sel167/scan_open_bang.py` → `open_scan.json`, read only).
   - **How it was run.** It uses SEL-146's method and registration's own functions (`file_checks`,
     `parse_premises`, `shell_syntax`, `check_shell_refusal`). It ran over every project under `~/GitHub` that
     carries a `seldon.yaml`: 22 projects, all of whose graphs were read without error.
   - **Result: 0 open task files would now be refused**, by checks or by premises. In total, 227 open tasks were
     listed, 127 open base files were read, 76 tasks had no source file, and 24 source files were missing on disk
     (23 in federal-survey-concept-mapper, 1 in TickBiteRisk). The rest are open RESULT, SUBRESULT or ADDENDUM
     files, which are not base files and so were skipped. The per-project counts are in the JSON.
   - **Nothing was edited or refused.**
   - **Sanity check** (`docs/evidence/sel167/all_files_bang.json`). The same reader was run over every base task
     file, open and closed, in seldon (440 files), factory (794), critical-thinking-ai (164) and squiddy (435).
     - It names every instance the filing lists: STD-001R, LOOP-001, PRUNE-002, CTAI-033R3 and FAC-228, plus seven
       earlier seldon files (DESK-003, MCP-001, SEC-001, SEC-001R, DISP-001, DISP-001R, DISP-002).
     - It also names **factory FAC-350**, registered on 2026-12-09 with two `! grep -q ...` checks. It is already
       `completed`, so it is not open. It shows the gap was still letting these checks in today.

## Files outside the Touches line

- `docs/evidence/sel167/`: the scan script and its two outputs (new evidence).
- This RESULT.

## Checks

- `pytest tests/test_sel167_unrunnable_announced_and_bang_refused.py -q`: 25 passed.
- `grep -q parts_with_no_check_run seldon/commands/dispatch.py`: passes.
- Neighbouring files, run through python-dotenv against Neo4j: 185 tests in 12 files, all passing.
  - The files: the SEL-110, SEL-146, SEL-204, SEL-094 gate-record and above-band tests, and the dispatch milestone,
    notify, breaker, andon, first-article, stuck-and-journal and PRUNE-001 tests.
  - `test_a_project_with_no_dispatch_block_is_left_alone` failed once before the commit, because the tree had
    uncommitted changes, which is the known dirty-tree trap. It passed after the commit.
- pyflakes on the changed files: no new warnings. The two unused imports at the end of `dispatch.py` were there
  before this task.

## Not done, and why

- **Two huddles can open for the same check.** Since SEL-204, the after-exit inspection (`inspect_after_exit`, when
  stations inspect the launch) also opens one `check_unrunnable` huddle per unrunnable check of each declared Part
  it answers. Such a launch now gets those per-check huddles and this one launch-level huddle. The launch-level one
  is the only one that counts the whole launch, names Parts none of whose checks ran, and opens when stations are
  off. Merging the two was left alone: it would change the milestone station, which is outside this task.
- **Past records were not changed.** No past `dispatch_finished` was rewritten, and no huddle was opened for past
  launches.

## For factory

Filing `61723744` is fixed once the dispatcher merges this branch. After the merge:

1. **Read the signal from the finish.** Every `dispatch_finished` carries `checks_unrunnable`
   (`[{part, command, exit, reason}]`) and `parts_with_no_check_run`. When either is non-empty, a `huddle` with
   `opened_by: check_unrunnable` and the launch's `stop_gate_event_id` is in seldon's store. factory's tick can read
   either one instead of counting `stop_gate` rows days later. The notifier also receives
   `SELDON_NOTIFY_CHECKS_UNRUNNABLE`.
2. **A leading `!` is refused at registration** in every project, as `check_needs_shell` naming `` `!` (bang) ``.
   The two ways out are `sh -c "! ..."`, or an inverted test whose exit itself says absence. factory's lessons kind
   `check_unrunnable:shell_form` can read SEL-167 as that form's fix, as FAC-237 reads SEL-110.
3. **Your question about a merge stop.** No new stop was added. A project with a gate has the gate as its evidence,
   and a project without one already blocks such a finish as `ungated` under AD-034-R26.
4. **FAC-350**, registered today with two `! grep -q` checks, is completed. Under exec, each of those checks runs a
   program named `!`. Its Stop gate records were not read here, but such a check can only be `unrunnable`, so it
   verified nothing. factory may want to re-verify those two claims by hand.
