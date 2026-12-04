# RESULT: SEL-113, a pass whose parallel opt-in does not count runs at one lane and says so, and every repository's opt-in is read

**Task:** SEL-113 (`a0f91444`). **Answers:** seldon:2026-12-01_filing_from_factory_a_seldon_merge_changed_how_the_opt_in_record_is_read_and_the_factory_dispatcher_refused_every_pass_for_57_minutes (filing `a16f4a24`).
**Branch:** `worktree-drifting-hopping-reef`, based on main at `26774eb4`. **Commits:** `b3947336` (Parts A and B), and
this RESULT.
**Addenda:** ADDENDUM 01. All three amendments are done:
1. The held pass is **`pass_parallel` with a launch cap of 1**, the first of the two options the addendum offers. It
   classifies the worktree claims (`_classify`) and reaps them (`_reap_stale`, which includes R30 landing). A live
   worktree claim is not treated as an in-place claim, and the pass launches at most one task. The serial transcript
   test passes unmodified.
2. The planted case is `test_a_held_pass_reaps_a_worktree_task_whose_supervisor_died`. It runs a held project
   (`max_parallel: 2`, no R9 record) with real Neo4j and real detached supervisors. The first held pass launches one
   of two tasks in a worktree. The test SIGKILLs that task's supervisor. The next held pass writes
   `parallel_held_to_one` and blocks the task `holder_gone`.
3. Part B reads each repository's `seldon.yaml` directly and does not shell out to `seldon dispatch status`.
   icsp_notebook is the row "no `dispatch:` block: no dispatcher".

Recall used: none

- The hits (AD-037-R9, SEL-086, FRICTION-002, SEL-098, QC-001, AD-036-R17, squiddy R-236 and R-254) all concern
  rules or code that the task file already names in its **Governing:** line. I read R9's current statement from the
  register to amend it. No hit changed the approach.

Spend: 174,620 tokens at the Part B boundary (`seldon dispatch part-complete --part B`, wall 3,071 s), against the
0.5M estimate. It was 168,984 at Part A.

## What changed

### Part A: held to one lane, not refused

`seldon/commands/dispatch.py`:
- **`_pass`.** The `dispatch_refused` / `parallel_not_opted_in` return is gone. When `max_parallel > 1` and
  `qc.parallel_opted_in` is false, the pass:
  - calls `_held_to_one_lane`;
  - then runs `W.pass_parallel` with `max_parallel` set to `HELD_LANES` (1) for this pass only.
- **`_held_to_one_lane`.** Writes one `parallel_held_to_one` event carrying:
  - `max_parallel` (the configured value) and `lanes: 1`;
  - `held_by` and `stations_not_live`, from `parallel_hold`;
  - `parallel_findings`: `qc.parallel_findings` over the project's `seldon.yaml`, which names any record that does
    not count, or the missing opt-in.

  It prints the hold line on stderr, followed by each finding. The line begins "held to one lane" and the word
  "refused" no longer appears.
- **`parallel_hold`.** Every held return goes through `_held_line`. When the configured `max_parallel` is above 1, it
  adds `held_to_one: true` and prefixes the line `seldon dispatch status` prints with "held to one lane (the pass runs
  at max_parallel 1; ...)". The `first_max` line said "the pass launches nothing until ...", which is no longer true;
  it now says "the pass runs at one lane until ...". At `max_parallel: 1` the line is unchanged.
- **`_survey`.** Status plans a held project at one lane, so its plan is the plan the held pass will make.

Other files:
- **`seldon/core/qc.py`.**
  - New constant `EVENT_PARALLEL_HELD_TO_ONE`.
  - `parallel_findings` takes an optional `config` (the file's contents, already loaded) so the pass does not read
    the file a second time. Its behaviour is otherwise unchanged.
  - `_BASELINE_RE`, and what counts as an opt-in, are untouched.
- **`seldon/core/sync.py`.** `parallel_held_to_one` is added to `_AUDIT_ONLY_EVENT_TYPES`, so replay does not warn on
  it. This file is outside the declared Touches; it is a one-line registry entry.

**Held state for every case R9 does not count.** The held pass covers all of these:
- no record;
- a record that does not count (no baseline, a window other than 7 days, or an undated record);
- a station not live;
- `first_max`: above 2 with only a first opt-in.

All of them run at one lane. For `first_max` the records would allow 2, but the task says "a record that does not
count still allows one lane only", and holding at 1 does not loosen anything. The event's `held_by` says which case
applied.

**Decision register.** AD-037-R9 is amended by pending record
`docs/decisions/register/pending/00001_5fa8e628580ee8a2_seldon-ad-037-r9_amend.yaml`, with `decided_by:
cc:a0f91444`. The statement gains one sentence: a held pass "is not refused: it runs at one lane, classifying and
reaping the worktree tasks already in flight and launching at most one, and records one `parallel_held_to_one` ...".
The consumer list gains:
- this task file;
- `seldon/core/sync.py`;
- the new test.

The record is numbered at the merge.

**Tests.**
- `tests/test_sel113_held_to_one_lane.py` (new, 10 tests):
  - three records that do not count, parametrized (no_baseline, window, undated); each test checks the event names
    that record;
  - a check that the held pass writes no refusal;
  - a station not live;
  - `first_max`;
  - a counting record still goes to `pass_parallel` at 2 with no event;
  - status prints the held state;
  - the planted reap case from ADDENDUM 01;
  - `own_records`.
- The two tests that asserted the withdrawn refusal now assert the held pass:
  - `tests/test_dispatch_parallel_held.py`: `test_the_dispatcher_refuses_...` is now
    `test_the_dispatcher_holds_a_parallel_pass_with_no_opt_in_record_to_one_lane`;
  - `tests/test_sel086_part_a.py`: the F-03 test.

**Red before the fix.** On the base code with the new test file: 8 failed, 2 passed. The two that passed are the
counting-record case and `own_records`, which pass before and after. The failures were the refusal: `passes == []`
and `"refused: dispatch.max_parallel is 2"` on stderr. The planted reap case got no "launching".

### Part B: every registered repository's opt-in, read now

- **The script.** `scripts/sel113_opt_ins.py` makes zero model calls and is read-only. Its registry is the one list
  seldon already reads for this, factory's `portfolio.repositories`, through
  `recall_audit.registered_repositories` (`recall.audit.repositories_from`). For each repository it:
  - reads `seldon.yaml` directly;
  - reads the R9 readings its opt-in comes from (`qc.parallel_records`: its own register and seldon's);
  - writes one row per R9 record to `docs/evidence/sel113/opt_ins.md`.

  Run it with `PYTHONPATH=.` from a worktree, so it uses this branch's `qc`.
- **Readings on 2026-12-03T14:38Z.** Nine repositories, and no repository has a finding:

  | Repository | `max_parallel` | R9 record |
  |---|---|---|
  | seldon | 1 | none |
  | squiddy | 1 | none |
  | hazbrief-mcp | 1 | none |
  | ai-readiness-kg | 1 | none |
  | icsp_notebook | no `dispatch:` block: no dispatcher | — |
  | arnold | 1 | none |
  | aacps-ai-policy | 1 | none |
  | critical-thinking-ai | 1 | none |
  | factory | 2 | `factory:F-061` (2026-12-01), which counts |

- **`own_records`.** `test_own_records_seldon_yaml_has_no_r9_finding` runs `parallel_findings` over a copy of
  seldon's own `seldon.yaml`, against seldon's register, and fails on any finding. The copy sits in a directory named
  `seldon` because `parallel_findings` names the repository after its directory, and a dispatched worktree's
  directory is not `seldon`.

No repository's record fails to count, so there is no `For <repository>` line. No other repository's register or
`seldon.yaml` was edited.

## Checks

- `pytest tests/test_sel113_held_to_one_lane.py tests/test_dispatch_serial_transcript.py -q`: 12 passed.
- `grep -q parallel_held_to_one seldon/commands/dispatch.py`: passes, but only on `_held_to_one_lane`'s docstring
  (line 1857). The code emits `qc.EVENT_PARALLEL_HELD_TO_ONE`, defined in `seldon/core/qc.py`. The behavioural proof
  is the test file.
- `test -f docs/evidence/sel113/opt_ins.md`: passes.
- `pytest tests/test_sel113_held_to_one_lane.py -q -k own_records`: 1 passed.
- Full suite, with `PYTHONPATH` set to the worktree, `-n 6`: **4965 passed, 8 skipped in 1,682.6 s, EXIT=0**.

## Not done (by the task's own bounds)

- The overlapping filing
  `2026-12-02_filing_from_factory_a_pass_that_cannot_read_its_opt_in_refuses_the_check_in_and_deferrals_are_written_only_to_a_rotating_log.md`
  is not answered. Its watchdog, streak, deferral and model-role items wait for their own ruling.
- No `for_operator` item was written.

## For factory

**Title:** read SEL-113's answer to filing a16f4a24: a pass whose parallel opt-in does not count runs at one lane
**Nothing to build:** the change is in seldon's dispatcher, which factory runs through seldon's current release; factory's own opt-in record factory:F-061 counts, so no factory file or setting changes.

The filing's four items, as SEL-113 answered them:

1. and 2. A `max_parallel > 1` project whose R9 opt-in record does not count is no longer refused every pass
   (`dispatch_refused`, `parallel_not_opted_in`). The pass is held to one lane: it runs `pass_parallel` with a launch
   cap of 1, still classifies and reaps the worktree tasks already in flight (R30 landing included), and writes one
   `parallel_held_to_one` event naming `held_by` and the record that does not count. `seldon dispatch status` prints
   "held to one lane". A reader change like `sel_083`'s now costs factory its second lane, not all dispatch.
3. Because the held pass still launches, factory's check-ins still run while a hold lasts, and the hold is on the
   record as `parallel_held_to_one` events, which a check-in can count.
4. Every registered repository's opt-in was read on 2026-12-03T14:38Z (`docs/evidence/sel113/opt_ins.md` in seldon):
   factory is the only repository at `max_parallel: 2`, and its record `factory:F-061` counts. No repository has a
   finding.

The overlapping filing (a pass that cannot read its opt-in refuses the check-in, and deferrals are written only to a
rotating log) is not answered by SEL-113; its streak, deferral and model-role items wait for their own ruling.
