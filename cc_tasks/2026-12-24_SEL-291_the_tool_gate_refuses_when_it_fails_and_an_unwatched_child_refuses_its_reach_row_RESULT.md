Both findings are fixed, each with tests that failed first. A tool gate that fails now refuses the call, and a Python child
that nothing measures now refuses its reach row. Seldon's next table should lose no row to this.

# RESULT: SEL-291, the tool gate refuses when it fails, and an unwatched child refuses its reach row

**Task:** `cc_tasks/2026-12-24_SEL-291_the_tool_gate_refuses_when_it_fails_and_an_unwatched_child_refuses_its_reach_row.md`
(no addendum). **Date:** 2026-12-25.

Recall used: seldon:2026-12-23_SEL-279_the_machine_stop_the_reach_table_and_the_network_gate_each_read_the_fact_itself_RESULT, seldon:LESSON-004

## What changed

| Finding | Before | Now |
|---|---|---|
| F-05 | An exception in the session guard or the network gate, or input that is not JSON, made `tool-gate` exit 1, and the CLI let the call through | The call is refused, and the reason names the error |
| F-06 | A Python child started with `-E`, `-I` or `-S` ignored the recorder, and the row was accepted without the code it ran | The recorder reads the arguments of each start, and the row is refused when nothing measures that child |

**F-05** (`seldon/commands/dispatch_stations.py`, `seldon/core/controls.py`)
- The `Workflow` call with `~nosuchuser/x.js` gets its own reason ("runs a script this gate cannot read (RuntimeError)").
  That form is a new planted control, `none_workflow_unknown_home`.
- Empty input, and JSON that is not a tool call (`[]`, `null`, `{}`), are refused too.
- A refusal caused by a gate failure is written to stderr and to the reason the session reads. It writes no
  `network_refused` event, because no header was judged.

**F-06** (`seldon/core/gate_reach_hook/sitecustomize.py`)
- All four kinds of start the hook sees are read: `subprocess`, `exec`, `posix_spawn` and `os.system`. Commands inside
  `sh -c` and behind `env` or `nohup` are read too.
- Flags are read as Python reads them: joined (`-IS`), and not the ones that follow `-c`, `-m` or the script name.

## Children of a process that has coverage.py

I ran one with each flag:

| Flag | Code it ran | Files it read |
|---|---|---|
| none | seen | seen |
| `-E` or `-I`, same interpreter | seen (coverage.py's own start-up file still runs) | not seen |
| `-S`, `-IS` | not seen | not seen |

So a measured process's child refuses the row when it has `-S`, or when it has `-E` or `-I` and is a different interpreter,
which may have no coverage.py. The same interpreter with `-E` or `-I` is still accepted. Refusing it would refuse every row
seldon has, because the suite's own set-up (`tests/sel172_sensor.py`) makes that call in every test session. The files such a
child reads stay a stated limit of the recorder.

## Does seldon's next table lose rows?

No loss is expected. A scan of the string constants in `tests/`, `seldon/` and `scripts/` found **one** call with these flags,
the set-up call above, and it is of the accepted kind. I also
recorded four of seldon's own test files for real with the new recorder, SEL-172's among them, and all four rows were
accepted. I did not record the other 425.

Two notes on other repositories, from the same scan (nothing there was changed or recorded):
- **factory:** its three calls with `-I` use the same interpreter, so they stay accepted.
- **squiddy:** `squiddy/kitpass.py:894` runs `python -I` on an interpreter it is given. A test that gives it another
  environment's Python would now have its row refused. A refused row means that test file always runs, not that it is skipped.

## What a failure after both checks does today (unchanged)

It still lets the call through. With the event store unreadable, an ordinary call made `tool-gate` exit 1 with no refusal. The
same holds, by reading the code and not by a run, for the later steps: the check on the task's own spec, and recording a halt. In those cases a
hard stop is not delivered at the tool, and the dispatcher ending the session is the backstop. For the spec check the backstop
is the merge's `spec_modified` refusal.

## Limits that remain

- The recorder does not see these flags in a script's `#!` line, inside a shell script file, or in a shell variable.
- Text that only mentions such a command inside `sh -c` refuses the row by mistake. The cost is one test file that always runs.
- AD-034 ADDENDUM 47 section 4 still says such a child cannot be seen. Its ruling (Amendment 47.1) already covers this change,
  so I wrote no new one and left the dated text.

## Tests

- **Red first:** 55 of 67 cases failed on the base code. Twenty of those test a function that did not exist yet; the 12 that
  passed are controls (`red_before_fix_sel291.txt`, beside the findings record).
- **Acceptance check:** 67 passed.
- **Test files the changes touch:** 36 files, run in three groups. 801 passed, 0 failed.
- **`gate_reach try .`**, which the merge gate runs for a recorder change: 1 file recorded, 0 refused.
- **One failure, caused by load:** while SEL-172's file was being recorded, its first test failed twice because a 90 s wait
  inside it ran out. The machine's load was above 150 on 10 cores, mostly other work. The same file passed in the test run.
- The serial transcript fixture was re-recorded, because it lists the planted controls.
- **The whole suite was not run.** The merge gate selects its own.

## Review record

F-05 and F-06 are `fixed` with their tests in `findings.yaml`. `review_findings.py issues` updated 2 Issues with 0 failures,
`check` is OK, and it re-rendered the table in `review.md`.
