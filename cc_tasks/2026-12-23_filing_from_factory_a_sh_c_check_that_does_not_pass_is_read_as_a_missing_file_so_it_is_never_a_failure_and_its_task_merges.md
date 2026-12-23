# Filing from factory: a `sh -c` check that does not pass is read as a missing file, so it is never a failure and its task merges

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-23. **Author:** factory DIAG-036 (a dispatched read-only diagnosis of the failure class `kind:check_unrunnable:other`).
Governing: seldon AD-038-R4 (a check that names a file absent from its tree is `unrunnable`, a huddle, never a stop) as built in `seldon/core/stations.py` (`named_paths`, `missing_file_reading`, `run_station_check`), read at seldon `303b1cc4` and run at releases `cbd9b0bd` and `4677ac60`; SEL-110 and SEL-167 (registration refuses a check that needs a shell and names `sh -c "..."` as the way out).

**Failure class:** kind:check_unrunnable:other | seen before: 4 (seldon:SEL-006, factory:FAC-55R, squiddy:sq, critical-thinking-ai:CTAI-137) | cause: the missing-file reading takes the script word of a `sh -c` check as one file path, which exists nowhere, so every check of that form that does not pass and whose script holds a `/` or ends in a file suffix is recorded `unrunnable` with reason `check_unrunnable_missing_file` and never `fail`, and an unrunnable check does not fail the Stop gate (record: seldon/core/stations.py:1648; critical-thinking-ai/seldon_events.jsonl:6305; factory docs/evidence/diag036/reproduction.txt) | change: removes the cause | sfv: none (a deterministic reader applied a wrong rule to a command, which the paper's boundary at SFV-INC-006 calls an ordinary software defect)

This reports what factory saw. It names no fix and does not design seldon's change.

## 1. What factory saw

- `named_paths` splits a check with `shlex.split` and keeps every word after the first that holds a `/` or ends in a
  listed suffix. For `sh -c "<script>"` the whole script is one word. A script that names any path holds a `/`, so the
  script itself is returned as a path. `missing_file_reading` then finds that "file" absent from the tree and from the
  branch, and `run_station_check` rewrites the row to `unrunnable`, reason `check_unrunnable_missing_file`, `missing`
  equal to the script.
- The Stop gate counts only `outcome == "fail"` in `failed`. So the round passes, and the finish opens a huddle whose
  reading says the check "could not run ... which does not fail the gate".
- Run on seldon's own `run_station_check` in a scratch tree, on `cbd9b0bd`, `4677ac60` and main `303b1cc4`, each with
  the same answer (factory `docs/evidence/diag036/reproduction.txt`; the tool is `tools_reproduce.py` beside it):

| The check | Its file | Exit | Recorded |
|---|---|---|---|
| `sh -c "! grep -q 'waits for the network' docs/a.csv"` | present, holds the words | 1 | `unrunnable`, `check_unrunnable_missing_file` |
| `sh -c "! grep -q 'waits for the network' a"` (no `/`, no suffix) | present, holds the words | 1 | `fail` |
| `grep -q 'not in the file' docs/a.csv` (no shell) | present | 1 | `fail` |
| `sh -c "! cat docs/a.csv 2>&1 \| grep -q 'waits for the network'"` | present, holds the words | 1 | `unrunnable`, `check_unrunnable_missing_file` |

- In the record (nine event stores, every Stop-gate check row; factory `docs/evidence/diag036/checks_not_passing.md`):

| Form of the check | Rows | Passed | Failed | Unrunnable |
|---|---|---|---|---|
| no shell | 4,063 | 3,878 | 134 | 51 |
| `sh -c`, script read as one path | 442 | 436 | 0 | 6 |
| `sh -c`, script not read as a path | 26 | 26 | 0 | 0 |

  No `sh -c` check has ever been recorded as failing at a Stop gate. All six that did not pass carry `missing` equal to
  their own script.
- The form is growing, because it is the one the refusals of SEL-110 and SEL-167 name: 155 Stop-gate rows in
  November, 313 so far in December.

## 2. What it cost

| Task | Store line | The check | What was true | What happened |
|---|---|---|---|---|
| critical-thinking-ai CTAI-137 | `seldon_events.jsonl:6305`, 2026-12-23T02:06:51Z | `sh -c "! grep -q 'waits for the network' docs/evidence/ctai134/entries.csv"` | false: five rows held the words at its merge commit `9e89acc8`, and its RESULT says the check fails | Stop gate `pass`, merged and completed 31 minutes later |
| squiddy SQ-170 (registered as "sq 170") | `seldon_events.jsonl:13075`, 2026-12-02T15:22:31Z | `sh -c "seldon prior-art verify --no-record docs/design/*DN-056_ADDENDUM_03*.md"` | not read: the check limit stopped it at 1.1 s (`limit_hang`; the category then was `sh -c <path>`, which SEL-108 changed the next day) | the stop's `fail` was rewritten to `unrunnable`; Stop gate `pass`, merged a minute later. The session's own run had read exit 0 |
| factory FAC-55R | `.git/seldon/events.jsonl:3617`, 2026-11-28T04:45:13Z | `sh -c "! /opt/anaconda3/bin/python scripts/needs_check.py 2>&1 \| grep -q 'planned need(s) whose task'"` | false in round 1 | another check failed the round; this one passed in rounds 2 and 3 |
| critical-thinking-ai CTAI-102 | `seldon_events.jsonl:5242`, 2026-12-10 | `sh -c "grep -q cand_bastani2025 docs/evidence/ctai100/spot_check.md"` | the file was absent (SEL-251's renumbering case) | read `unrunnable` for the right reason by the wrong road |
| seldon task `8315cc7a` | `.git/seldon/events.jsonl:14034` and `14035`, 2026-11-24 | `sh -c "python -m dotenv ... pytest tests/test_sel041_gate_plan.py ..."` | pytest exit 4, its file absent | the same |

- One task merged with an acceptance check that was false and that its own session reported as failing. CTAI-138, which
  that session filed, made it true 75 minutes after that merge (zero rows at `fe5ac50b`).
- In factory, both acceptance checks of every read-only diagnosis are of this form (`templates/diagnosis_task.md`
  lines 125 and 126), one of them the check that the session changed nothing outside its lane. Neither can fail a
  Stop gate today.
- Factory's lessons count the empty-tailed rows as `check_unrunnable:other`: three tasks in 30 days, which filed
  DIAG-036 (est. 450k tokens).

## 3. What factory asks back

1. Can a `sh -c` check that does not pass be read from its exit and from the files its script names, so that a false
   one is `fail` and stops the round as the same check without a shell does? As factory reads it, `check_limits`
   already re-splits a shell's `-c` word (SEL-108).
2. When the check limit stops a check, can that stay the failure the limit recorded, whatever the missing-file reading
   says afterwards?
3. Does seldon want the same reading looked at for a first-article check (`stations.py` near line 2426) and for a
   regate (`dispatch_worktree.run_task_checks`), which call the same function? Factory found no row of either in the
   record and did not test them.

The number that would show it: the scratch run's first and fourth rows above read `fail`; and from the day the change
is in a consumer's release, no Stop-gate row of a `sh -c` check carries `missing` equal to its own script (six before).
