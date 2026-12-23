# RESULT: SEL-278, filing b28030e8 is answered: a `sh -c` check that does not pass is a failure unless a file its script names is absent

**A false `sh -c` check now fails and holds the Stop gate.** The filing's rows 1 and 4 read `fail`. A check whose
script names a file that is truly absent is still `unrunnable`, and now names that file instead of the script. The new
test file failed 37 of 40 on the old code and passes 40 of 40 on the change.

**Not run:** the full suite (the merge gate selects its own tests). Nothing has been measured live: the fix reaches a
repository when its dispatcher runs a release that carries it.

Recall used: seldon:2026-12-02_SEL-108_a_check_limit_category_keeps_a_commands_path_scope_RESULT, seldon:2026-12-02_SEL-110_registration_refuses_a_check_that_holds_shell_syntax_it_runs_without_a_shell_RESULT, seldon:AD-038-R4, seldon:LESSON-004

**Failure class:** kind:check_unrunnable:other | seen before: 4 (seldon:SEL-006, factory:FAC-55R, squiddy:sq, critical-thinking-ai:CTAI-137) | cause: the missing-file reading takes the script word of a `sh -c` check as one file path, which exists nowhere, so every check of that form that does not pass and whose script holds a `/` or ends in a file suffix is recorded `unrunnable` and never `fail`, and an unrunnable check does not fail the Stop gate (record: seldon/core/stations.py:1648) | change: removes the cause | sfv: none (a deterministic reader applied a wrong rule to a command)

**Addenda read:** none exist. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## What changed

- **The script is read as a script.** seldon splits it into its commands and looks for the files each one names, with
  the rule it already used for a check without a shell. `bash -c`, `sh -ec` and `env X=1 sh -c` read the same way.
- **Where the script cannot be split with confidence, its exit decides.** That covers a glob, a `$` expansion, a
  here-document, `if` or `for`, and a `cd`. I took the task's recommended direction: a wrong `fail` is seen at once, and
  a wrong `unrunnable` merges. About half the distinct scripts in the record (163 of 329) are of this kind, mostly globs.
- **A script that tests for an absent file** (`test -f x`, `[ -f x ]`) is a `fail`, as the plain form is.
- **A check its limit stopped stays a failure,** with the limit's reason, whatever files it names.
- **The Stop gate, a first article and a regate** now share one function, `read_missing_files`.
- **AD-038-R4 is amended** by ADDENDUM 30, with one pending register record that is numbered at merge.

**One change reaches plain checks too.** `grep`'s pattern, a word with a space in it and a `NAME=value` word are no
longer taken for files. Otherwise `sh -c "grep -q 'cc/return' notes.md"` would still have merged when false, and so would
the same check without a shell. No recorded plain check changes its outcome.

## The replay

`docs/evidence/false_shell_check/replay.md`, over every Stop-gate and regate row in the repositories' event stores:

| Task | Before | Now |
|---|---|---|
| critical-thinking-ai CTAI-137 | unrunnable, merged | **fail** |
| squiddy SQ-170 (stopped by its limit) | unrunnable, merged | **fail** |
| factory FAC-55R (round already blocked by another check) | unrunnable | **fail** |
| critical-thinking-ai CTAI-102 | unrunnable | unrunnable, naming the file |
| seldon `8315cc7a`, two rows | unrunnable | unrunnable, naming the files |

No passing row changes. A row does not record which files were present, so these were settled from the checks' output
and git history.

## The filing's three questions

1. **Can a `sh -c` check be read from its exit and the files its script names?** Yes, that is the change.
2. **Can a limit's stop stay the failure the limit recorded?** Yes, for every form of check.
3. **Does the same reading apply to a first article and a regate?** Yes, both had the fault and both now use the changed
   function. A false first-article check of this form stops the line; that is tested. A regate already merged nothing
   that did not pass, so only its recorded reading changes. No first-article row exists in any store.

## What an author should expect

- **A queued task whose `sh -c` check is false will now be stopped.** Before, it merged. The session sees the check's
  output and has to make it true, or say in its RESULT why it cannot be.
- **A `sh -c` check with a glob that matches nothing now fails,** for example `sh -c "ls cc_tasks/*X-1*_RESULT.md"`.
- **`sh -c "! grep -q x FILE"` still passes when FILE is absent,** because the `!` also turns grep's error into a pass.
  Add a second check, `test -f FILE`, where that matters.

## Tests

- `tests/test_a_false_shell_check_is_a_failure.py`: 40 cases that run the real commands. `red.txt` and `green.txt` are
  in `docs/evidence/false_shell_check/`; `green.txt` also holds `tests/test_friction001_stations_tree.py` (45 passed).
- **Related files:** the 58 test files that touch the changed functions gave 1,077 passed, 0 failed, on the final code.
- **Receipts:** `seldon prior-art verify` checks the whole AD-038 family and **exits 2**, on 8 receipts in
  older notes (ADDENDUM_16, ADDENDUM_17, ADDENDUM_26, ADDENDUM_27) that this task did not write. None is in ADDENDUM 30.

## Still open

A file that an earlier command in the script should have written, other than by `>`, still reads as absent if that
command fails (`python gen.py --out a.txt && grep x a.txt`). The plain form has the same limit. No recorded row that did
not pass is of this kind.

## For factory

Filing b28030e8 is answered. You were right on all points: seldon took the whole script of a `sh -c` check for one file
name, so a false check of that form was recorded as "could not run", and its task merged.

A `sh -c` check that does not pass now fails the Stop gate. It is "could not run" only when a file its script names is
really absent, and the record then names that file. If seldon cannot tell which files a script names (a glob, a `$`, an
`if`), the check's own exit decides. A check stopped by its time limit stays a failure. First articles and regates use
the same reading.

Replayed over the record, three of your six rows become failures: CTAI-137, FAC-55R and SQ-170. The other three named
files that really were absent.

What to expect once factory's dispatcher runs a seldon release with this fix:

- Both acceptance checks of your read-only diagnosis template can now stop a session, including the one that checks the
  session changed nothing outside its lane.
- A queued task with a false `sh -c` check will be held where it used to merge. That is the fix working.
- `sh -c "! grep -q x FILE"` still passes if FILE does not exist. Add `test -f FILE` as a second check where that matters.

There is nothing factory must change. The number to watch is Stop-gate rows whose `missing` holds the script itself: six
before, and none expected from that release on. To check that a seldon checkout has the fix:
`grep -q 'def read_missing_files' seldon/core/stations.py`.
