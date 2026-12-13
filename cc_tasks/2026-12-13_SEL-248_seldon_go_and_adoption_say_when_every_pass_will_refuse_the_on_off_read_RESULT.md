# RESULT: SEL-248, `seldon go` and adoption say when every pass will refuse: the on/off reader reads the dispatcher's standing refusal and an API-key name in the project's `.env`

**Task:** 656ef337. **Branch:** `worktree-quizzical-stargazing-valiant`. **Part A:** done.
**From:** DIAG-011, conditions 1 and 2.

Recall used: seldon:AD-034-R67, seldon:2026-12-12_SEL-232_filing_c9b931e4_is_answered_a_project_that_dispatches_with_no_merge_ga_RESULT, seldon:2026-11-01_SEL-022_the_dd007_refusal_rings_the_stuck_alarm_once_and_stops_dirtying_the_log_RESULT, seldon:LESSON-004

**Built.** `dispatch_state` (`seldon/core/dispatch.py`) keeps its four reads. When all four pass, it now makes one more
read, `standing_refusal`, and answers `off` in either of two cases:

- a `dispatcher:` entry in the streak record whose alarm has rung (`notified`). The line names the key, the refused
  passes, the time first seen and the remedy. The remedy is the record's own when the entry holds one; for
  `api_key_present` it is the words the pass prints.
- an `API_KEY_VARS` name that the project's `.env` sets to a non-empty value. The file is read with python-dotenv's
  `dotenv_values`, the parser `load_project_config` uses. It is never loaded into the process and never read from the
  caller's environment, and only names leave the function.

A streak record or `.env` that is there but cannot be read is said in the `why` and decides nothing. So is a
`dispatcher:` streak whose alarm has not rung.

The line is built in one place, `every_pass_refuses_line`, and starts with `EVERY_PASS_REFUSES_PREFIX`
(`every pass refuses:`). `seldon go` shows it as `**dispatch: off** (every pass refuses: ...)`. `seldon dispatch adopt`
prints it before its numbered steps, including on `--dry-run`. `seldon project new --dispatch` prints it beside its
no-merge-gate line. Neither command refuses. The remedy wording now lives in one function, `api_key_remedy`, which the
pass's `_api_key_present` also calls. The refusal itself, its alarm and DD-007 are unchanged.

## Evidence

- `docs/evidence/dispatch_line_standing_refusal/before.md`: `reproduce.py` on base `a31b71e3` exits 0 (REPRODUCED),
  and with `--fixed` exits 1. It also holds `dispatch_state` for the nine repositories with a dispatcher job, read
  20:23Z.
- `hypothesis.md`: written before the change.
- Red first: the new test file, 22 tests, ran before the change with 16 failed and 6 passed. The six that passed are
  the cases whose answer must not change.
- `replay.md`, predicted beside found:
  - `reproduce.py` after the change exits 1, and exits 0 with `--fixed`, both on seldon's and on icsp_notebook's
    `seldon.yaml`. Steps 1 to 3 are unchanged: the pass still refuses.
  - The copy of icsp_notebook at 19:38:15Z reads `off`, with `dispatcher:api_key_present`, 5 passes, 19:14:29Z and
    the remedy. It also reads `off` with the streak alone and with the line alone, and `on` with the key only in the
    process's environment. The base code read `on` in all four cases.
  - The nine repositories, base and changed reader in the same minute (20:29Z): all nine answers and `why`s are
    identical. None held a stuck streak or a key name at that minute. A key exported in the caller's shell changed no
    answer.
  - `grep -c planted` over every output: 0.
- Tests: `tests/test_the_dispatch_line_says_when_every_pass_will_refuse.py` 22 passed, including the Neo4j
  `project new` test. `test_go.py`, `test_a_project_with_no_merge_gate_is_told.py`,
  `test_adopt_writes_the_creating_event_for_a_live_node.py`, `test_sel010r2_ooda_gate_and_adopt.py`,
  `test_sel022_standing_pre_lease_refusals.py` and `test_sel019_project_new.py` together: 124 passed. The two API-key
  tests in `test_dispatch.py` and `test_dispatch_launch.py`: 2 passed. The whole suite was not run.
- Acceptance checks: the pytest check passes (22 passed). The `reproduce.py ... --fixed` check exits 0 (`FIXED`).
  `replay.md` exists.

## Decided here, with grounds

- **A `dispatcher:` streak gives `off` only once its alarm has rung.** The task's step 3 says any `dispatcher:` key.
  The reading before the change found factory holding `dispatcher:environment_in_flight`: passes 1, not notified, a
  wait on another project's lease. That kind of wait clears by itself in 44 of 59 episodes (DIAG-011 section 5), and
  it had cleared by 20:29Z. For it, the reader's question ("will a registered task here launch without a pasted
  line?", SEL-005) has the answer yes, so `off` would be a wrong answer in the other direction. The alarm (SEL-022,
  `advance_stuck`, with the project's own `stuck_threshold`) is the dispatcher's own judgment that a condition is
  stuck, so the reader adopts it rather than keeping a second table of criteria. `api_key_present`'s threshold is 1,
  so its streak reads `off` from the first pass. A streak whose alarm has not rung is still named in the `why`. Held
  by `test_a_streak_whose_alarm_has_not_rung_stays_on_and_is_named`. Recorded in `hypothesis.md` before the change.
- **Both conditions go in the one line when both hold, rather than the streak alone (step 3's "else").** It is still
  one line with one prefix, and each remedy is said once. The streak shows the dispatcher has been refusing; the
  `.env` line shows what keeps it refusing.
- **`seldon/commands/go.py` is not edited.** Its line already prints `dispatch_state`'s `off` and `why`, so the
  change in the reader is enough. The test `test_seldon_go_says_off_with_the_line` holds this.

## Failure class

**Failure class:** kind:refused:api_key_present | seen before: 2 (hazbrief-mcp:, icsp_notebook:) | cause: a key line in the project's own `.env` is loaded by seldon's own read of that file after the wrapper has unset the inherited one, so every pass refuses, and the reader behind `seldon go` and adoption does not read that refusal, so the dispatcher is enabled and reported on while it can launch nothing (record: seldon docs/evidence/diag011/evidence.md sections 1 to 3; seldon/config.py line 56, seldon/core/dispatch.py lines 1604 to 1632 and seldon/commands/dispatch.py lines 1262 to 1272 at 8b71f2dc) | change: catches its effects | sfv: none

The replay found what was predicted. The reader answered `on` over a planted key line on base `a31b71e3`, and now
answers `off` naming the variable, the file and the remedy. The pass still refuses, so the cause (the key line) is
still a hand's to remove, and this change catches its effects at `seldon go`, adoption and `project new`. The measure:
`dispatch: on` answers given while a stuck `dispatcher:` streak stands or `.env` names a key. Before: every one, as
`reproduce.py` and the icsp copy show. After: 0, held by the test file.

## Return

Nothing is filed for another repository. Factory's reading of the refusal is FAC-435's, filed by DIAG-011.
