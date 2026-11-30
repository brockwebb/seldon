# RESULT: SEL-074, five open filings are answered: a return that answers two filings, the held ring, the dashboard's `other`, the protected-paths check, and FC-26

**Task:** `cc_tasks/2026-11-29_SEL-074_five_open_filings_are_answered_a_return_that_answers_two_the_held_ring_the_dashboards_other_protected_paths_and_fc26.md`
(`247c3b91`), with its ADDENDUM 01 (close hazbrief-mcp's `fcb996b5` by HB-249's return, with no second factory
return).
**Branch:** `worktree-proud-imagining-lake`. Commits: `0685a44` (Parts A and B: code, tests, three addenda, eight
pending register records), `deea558` (a completed filing re-run reads "already closed"; the collector docstring's path), and this RESULT.
**Recall used:** none. The hits were the decisions the task names (AD-036-R16, AD-038-R49, AD-024, AD-037-R9, AD-029)
and SEL-065/SEL-066 as format models. QC-001's hit (AD-037, `qc.py`) is the FC-26-L1 consumer the task already
names. None changed the approach.

## Round three (ADDENDUM 03)

Round three redid neither Part and ran no `seldon return` or `seldon cc file`.

- Step 1: `seldon task show dec54b2d` (SEL-078) reads `state: completed`.
- Replay: noted this branch's tip `e50dce8` (main at round-three launch), `git reset --hard worktree-wild-humming-teapot`
  (`ff53c50`), `git rebase e50dce8`: all 11 commits applied with no stop. Replayed tip before this section: `c9bc3f2`.
- Step 5, the formerly failing test alone five times (`python -m dotenv run -- env PYTHONPATH=. python -m pytest "tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid" -q -p no:cacheprovider`):
  1. `1 passed in 65.07s`. Load 13.18 16.68 27.82.
  2. `1 passed in 63.08s`. Load 12.23 15.79 26.67.
  3. `1 passed in 63.75s`. Load 14.92 15.94 25.92.
  4. `1 passed in 68.56s`. Load 13.71 15.28 24.93.
  5. `1 passed in 62.78s`. Load 15.25 15.47 24.24.
- Five of five green, under more load than any round-two run. If the merge gate is red again on this test, ADDENDUM 03
  says the next check-in files it against SEL-078's RESULT, not a fourth round here.

## Round two (ADDENDUM 02)

The merge gate's one red was `tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid`
(`main_kept_moving`). Round two redid neither Part and filed no return or filing.

- Replay: noted this branch's tip `049253d` (main at round-two launch), `git reset --hard worktree-proud-imagining-lake`
  (`c60ae5f`), `git rebase 049253d`: all 10 commits applied with no stop. Replayed tip before this section: `09ddaf8`.
- Step 4, the test alone five times (`python -m dotenv run -- env PYTHONPATH=. python -m pytest "tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid" -q -p no:cacheprovider`):
  1. `1 failed in 89.78s`. Task `a` `merge_blocked`, reason `main_kept_moving`, attempts 3; task `b` merged. Load 13.44 9.64 13.76.
  2. `1 passed in 45.36s`. Load 10.64 9.85 13.41.
  3. `1 passed in 41.77s`. Load 11.15 10.07 13.30.
  4. `1 passed in 42.07s`. Load 9.66 9.81 13.04.
  5. `1 passed in 39.78s`. Load 9.17 9.74 12.86.
- Step 5 judgement: one red in five, and its reason is `main_kept_moving`. That is the known intermittent at its known
  rate (SEL-048: 2 of 20 alone; Issue `88c9f4d8`). The red came on the run with the highest load. No comparison run on
  main was needed. The merge gate re-runs.

## What was done

All five filings are answered. The four code filings are fixed, each with a test that failed on the base first. FC-26
is superseded in the register by an operator-stated record. Three fixes needed a ruling that amends a held one
(AD-036-R16 and R18, AD-038-R36). Each is recorded as an amendment, with grounding in its addendum and a diff in the
register (operator doctrine: amendments self-execute). None is a new decision outside a held one, so none was left
unbuilt.

Red proof: `/tmp/sel074/red.py` extracts the branch base (`3fd1ec0`, main at launch) with `git archive`, copies in
`tests/test_sel074_four_filings.py` alone and runs it there: **12 failed, 3 passed**. The 3 passing are the list
grammar's negative controls (an unqualified item refused before and after). Each failure is the defect itself, not an
import error:

- 029f48fe: "the loader left the caller's dict as written" failed, and `check_protected_paths` returned `not checked:
  ... coordination_lane has unknown key(s) ['_re']`, factory's message word for word.
- b5456536: `KeyError: 'owner'` (the ring carried no owner, and both tasks rang `notify`); `BLOCK_REASON_PREFIX` absent.
- 4d672464: `KeyError: 'proj'` (the worktree transcript went to `other`); `claude_dir_key` absent.
- d1a92cfa: the list header parsed as `None` and registration refused it ("is not one qualified ref"). The second run
  was refused: "--answers 'producer:...two' differs from the task file's own `**Answers:** producer:...one`; the file's
  header stands". That is hazbrief HB-249's refusal, reproduced.

| Filing | Answer | Code | Red test(s) |
|---|---|---|---|
| `d1a92cfa` (aacps-ai-policy) a task that answers two filings can return and close only one | **Option 1, built: AD-036-R36 (AD-036 ADDENDUM 19), amending R16 and R18.** `**Answers:**` takes a list, `<repo>:<ref>, <repo>:<ref>`, whose filings share one consumer. Two consumers are refused `answers_unresolved`, because a task has one return (`find_return` keys it on the task id). `cc return --answers` repeats, and each value ADDS to the header and never replaces it. The one return names every filing and closes each one still open in the producer's graph. A filing named after the return was filed is closed by that same return, and no second return is written. Registration records every filing in `answers_external`, comma-separated. | `seldon/core/dispatch.py` `parse_answers`, `ANSWERS_GRAMMAR`; `seldon/core/returns.py` `resolve_all`, `_resolve_one`, `_close_each`, `write_return`, `render(also=)`; `seldon/commands/cc.py` (registration; `--answers` `multiple=True`); `seldon/domain/research.yaml` | `test_the_answers_header_takes_a_list` (3), `test_a_second_filing_named_after_the_return_is_closed_by_that_return` (HB-249's shape), `test_a_header_naming_two_filings_files_one_return_that_closes_both` (AP-10's shape), `test_filings_with_two_consumers_are_refused_before_anything_is_written` |
| `b5456536` (factory) the held ring reached the operator for a coordinator check-in | **AD-038-R52 (AD-038 ADDENDUM 22), amending R36.** A held task whose graph name matches `dispatch.coordination_lane.name_pattern` is the coordinator's. Its ring is still recorded (`dispatch_held`, now with `owner: coordinator`), and `notify` is not run. Every other held task carries `owner: person` and rings as before. On factory's second question, `lane_wrote_outside` does **not** wait on a person: it is the lane's own session writing outside its declaration, and the coordinator clears it, as FAC-87R did. Erratum, built: `held_remedy` now reads past the `dispatcher: ` prefix the dispatcher writes, so a `merge_blocked` ring shows the merge remedy. The prefix is named once (`BLOCK_REASON_PREFIX`), and `block_reason` writes with it. | `seldon/commands/dispatch.py` `_held`, `block_reason`; `seldon/core/dispatch.py` `held_remedy`, `BLOCK_REASON_PREFIX`, `HELD_OWNER_*` | `test_the_merge_remedy_matches_the_reason_the_dispatcher_writes`, `test_a_held_lane_task_is_recorded_for_the_coordinator_and_never_rings_the_operator` (a real `seldon dispatch once` pass: one OODA task, one person's task, both held 20 minutes, and one notification) |
| `4d672464` (factory) the dashboard puts every worktree session under `other` | **Built, with factory's prior art** (`bank_statement.py` `repository_of`). A transcript counts to the deepest registered project directory that holds its first `cwd`. With no `cwd` on any line, it is matched by directory name: the project's key exactly, or its key followed by `--claude-worktrees-`. The key is Claude Code's encoding, where every non-alphanumeric character becomes `-`. The old `/`-only encoding also missed `.` and `_`, as observed with `~/.claude/projects/-Users-brock-GitHub-icsp-notebook`. The transcript is still read once (`_tap_cwd`). | `scripts/observability_collect.py` `claude_dir_key`, `project_of`, `_tap_cwd`, `collect_tokens` | `test_a_worktree_session_counts_to_its_project_not_to_other` (worktree by `cwd`, worktree by name, nested project, stray to `other`), `test_the_claude_directory_key_encodes_every_non_alphanumeric_character` |
| `029f48fe` (factory) verify's protected-paths check never runs in a lane project | **Built as factory asked:** `load_dispatch_config` deep-copies the block before loading into it, so a second load of one parsed config reads the config as written. This is the root cause, not a per-check re-parse. `cc.py`'s own `copy.deepcopy(config)` workaround (SEL-011) is now redundant, and it is left as is (harmless). | `seldon/core/dispatch.py` `load_dispatch_config` | `test_loading_one_parsed_config_twice_reads_the_same_block`, `test_seldon_verify_runs_the_protected_paths_check_after_the_gate_check_in_a_lane_project` |
| `993778c4` (factory) FC-26 against the operator's root-cause-first decision | **Superseded** (Part B, below). | none | none (a register answer) |

### Part B: FC-26

**AD-032 FC-26 is superseded by AD-032-R1** (`seldon decision supersede --from ... --operator-stated`; AD-032 ADDENDUM 01).
`seldon decision show seldon:AD-032-FC-26` now prints `[superseded]  superseded by: seldon:AD-032-R1`. The record is
operator-stated, with these receipts: factory's dictation lines 23 and 25, factory F-052 (register seq 79), the
addendum's ruling line, and this task. AD-032-R1 reads as follows. A lesson closes first by a fix of its cause, logged
and validated by a test that fails on the code before the fix. A gate, check or dispatcher criterion is added only where
one is required, because the cause cannot be fixed or a required TEVV loop needs it, and the lesson's record says which.
It says nothing about what a required gate contains. FC-26's coverage report is not carried over, because a figure that
counts only gates would count the band-aids F-052 ends.

**FC-29 is amended in the same pass** (factory's item 2). Item (4) now reads "the fix validated by a planted control
that fails on the old code, and a gate only where AD-032-R1 requires one". Its closing clause reads "without the fix's
validation and its run" in place of "a linked gate id and its control run". A test that fails on the old code stays:
it is the validation F-052 keeps.

**Choice made:** supersede, not amend and not withdraw. The operator's words were "That should be superseded with ...".
FC-26 was proposed and never accepted, so `supersede` is the event that leaves a reader both the old text and what
replaced it. **No code changed for it.** FC-26's only code consumer is `seldon/core/qc.py` (with
`tests/test_qc_calibrate_judge.py`). It names the lesson it consumes, FC-26-L1, which is an accepted record of its own
and is unaffected. Nothing in seldon's code enforced FC-26: the conformance gate in its "Check" line was never built.

## Decisions (register, all pending on the branch; the merge numbers them)

| Record | Event | Note |
|---|---|---|
| `seldon:AD-036-R36` | accept | AD-036 ADDENDUM 19 §3 |
| `seldon:AD-038-R52` | accept | AD-038 ADDENDUM 22 §3 |
| `seldon:AD-032-R1` | supersede (new, operator-stated) | AD-032 ADDENDUM 01 §3; supersedes `seldon:AD-032-FC-26` |
| `seldon:AD-032-FC-26` | supersede (by AD-032-R1) | written by the same command |
| `seldon:AD-036-R16` | amend `--by AD-036-R36` | clause "the header names one filing"; consumers added |
| `seldon:AD-036-R18` | amend `--by AD-036-R36` | clause "`--answers` refuses one that differs from the file's header" |
| `seldon:AD-038-R36` | amend `--by AD-038-R52` | clause "a task in blocked rings notify" |
| `seldon:AD-032-FC-29` | amend `--by AD-032-R1` | item (4) and the closing clause |

`seldon decision check`: `register: clean`. The internal prior-art searches are receipted in each addendum's
`## 2. Prior art` under `### Internal`. The external prior art is cited from memory, because the task's Network line is
`none`: Hohpe and Woolf's Aggregator and Correlation Identifier; the SRE book ch. 6 and Alertmanager's routing tree;
ISO 9001 clause 10.2 CAPA, 21 CFR 820.100 and Deming's point 3. A first run of `/tmp/sel074/record.py --only r36` matched
the AD-036-R36 accept step's key as well as the AD-038-R36 amend. The duplicate accept was refused ("id
seldon:AD-036-R36 is already used") and wrote nothing. The amend was then run under its own key.

## Gate

The project's gate command (`python -m pytest tests/ -q -p no:cacheprovider -n 6`, the primary's `.env`, the worktree
on `PYTHONPATH`):

- **First full run, on `0685a44`:** 1 failed, 4,184 passed, 8 skipped in 3,193 s (53 min). The failure was
  `tests/test_init.py::TestNoHardcodedPathsInDefaults::test_source_does_not_name_any_home_directory[observability_collect.py]`:
  the `claude_dir_key` docstring named `/Users/b/`. It is fixed in `deea558`.
- After the fix: the touched and neighbouring files (`test_sel074_four_filings`, `test_init`, `test_sel013r`,
  `test_sel023`, `test_sel052_returns`, `test_sel065`, `test_sel066_part_b`) gave 170 passed. Before the first full run,
  the held-alarm, lane, protected-path and SEL-062 files gave 196 passed and 4 failed. All 4 failures were the
  single-ref grammar pins this task amends, and `0685a44` updated them.
- **Confirming full run, on `b3e6ba2` (everything but this line):** **4,185 passed, 8 skipped, 0 failed** in 3,682 s (61 min), EXIT=0 (`/tmp/sel074/full2.log`).

## The two closures ADDENDUM 01 and Part A ask for

Both were run with this branch's code (`PYTHONPATH=<worktree> python -m seldon cc return ...`, cwd the producer
repository), before the merge.

1. **hazbrief-mcp `fcb996b5`, by HB-249's return.** In `/Users/brock/GitHub/hazbrief-mcp`:
   `seldon cc return cc_tasks/2026-11-30_HB-249_hb246s_finished_work_lands_on_main_from_its_kept_branch_and_the_two_fac107_statements_are_placed.md --answers hazbrief-mcp:fcb996b5`
   (exit 0). Output: `filing fcb996b5 closed by its return cc_tasks/2026-11-30_FAC-117_... (proposed -> completed;
   AD-036-R17)` and `return already filed: .../factory/cc_tasks/2026-11-30_FAC-117_...md (task 7d8deba6)`. hazbrief's
   event store now records `fcb996b5` going `proposed -> accepted -> in_progress -> completed` at 2026-11-30T06:27:02Z,
   actor `cc`. **State after: `completed`.** No second factory return was written: the existing return was found by
   HB-249's id and reused. The four lines are uncommitted in hazbrief's store, beside its dispatcher's own lines, for
   its reconciler (AD-038-R1). The header filing `465665a4` was already `completed`, and nothing changed for it.
2. **aacps-ai-policy `380fd425` (the grant premise), by AP-10's return.** In `/Users/brock/GitHub/aacps-ai-policy`:
   `seldon cc return cc_tasks/2026-11-29_AP-10_..._the_operator_said.md --answers aacps-ai-policy:1625fd48 --answers aacps-ai-policy:380fd425`
   (exit 0, `return already filed: .../factory/cc_tasks/2026-11-29_FAC-91_...md (task 37fa0047)`). **`380fd425` was
   already `completed`** before this session. aacps AP-11 (commit `5a20287`, 2026-11-30T00:01:45Z) closed it against
   AP-10's return through the old code's existing-return path, which a task with no `**Answers:**` header could
   already use. This run changed nothing: aacps's tree stayed clean. Its output printed "(completed -> completed)" for
   both filings, which was misleading. Fixed in `deea558`: `close_filing` now treats `completed` as closed, and a re-run says "was already closed". The HB-249-shaped test asserts it, and that assertion was red first.

## Returns filed

Two returns, filed from this worktree with this branch's code, each in one call (AD-036-R36 at work):

- **factory:** `factory/cc_tasks/2026-11-30_FAC-132_fc_26_is_superseded_and_the_held_ring_the_dashboard_and_protected_path.md`
  (task `5ec44ad7`, committed by its registration, factory `20b401e`). The command was `seldon cc return <this task> --to factory
  --answers seldon:<b5456536 stem> --answers seldon:<4d672464 stem> --answers seldon:<029f48fe stem> --answers
  seldon:<993778c4 stem>`. One return was written, and it closed all four filings
  (`proposed -> completed`, 2026-11-30T07:28:27Z to 07:28:29Z). Its `After:` carries `seldon:247c3b91` (AD-036-R35).
- **aacps-ai-policy:** `aacps-ai-policy/cc_tasks/2026-11-30_AP-12_one_return_now_closes_every_filing_its_task_answers.md`
  (task `c9429408`, committed `5ecc01f`, completed at filing as nothing to build, `42d2afe`). It closed `d1a92cfa`
  (`proposed -> completed`, 07:28:54Z).

All five filings read `completed` in seldon's event store, read back after the calls: `d1a92cfa`, `b5456536`,
`4d672464`, `029f48fe` and `993778c4`. The closing lines are in this branch's `seldon_events.jsonl`, committed with this
RESULT.

## What is left, and notes

- **factory's coordinator must read its channel.** After R52, a held lane task reaches no one's screen. It is the
  `dispatch_held` line with `owner: coordinator` in factory's event store, and it is still listed blocked by `seldon
  dispatch status` and `seldon go`. factory's tick skips OODA tasks by design (DN-003 decision 4 item 3). The return
  asks factory to decide how its coordinator reads these lines. Until it does, a held lane task is seen only by someone
  who reads the event log or the status. That is a smaller hole than a day-old ring the operator cannot act on, and it
  is factory's to close.
- `cc.py`'s `copy.deepcopy(config)` before `load_dispatch_config` (SEL-011) is now redundant. It is kept, because it is
  correct and removing it would be churn.
- The dashboard attributes a transcript by its FIRST `cwd`. A session that `cd`s into another registered repository
  part-way through counts to where it started. Per-line attribution, as factory's bank statement does, would need
  `transcript_tokens` to split by line. It is not done, because nothing reads the split for a decision (factory's
  filing, "What factory does meanwhile").
- Subagent transcripts (`<session>/subagents/*.jsonl`) are still not globbed by `collect_tokens`. This predates the
  task and was not asked for.

## For the consumer

Five filings are answered, and the table and Part B above say how. **What factory's F-047 and FAC-StRS-076 now read:**
seldon's register no longer carries a rule that a lesson closes only as a gate. AD-032 FC-26 is `superseded` by
**AD-032-R1** (accepted, operator-stated, receipts on factory F-052 and the 2026-11-29 dictation): a lesson closes first
by a fix of its cause, logged and validated by a test that fails on the old code. A gate, check or criterion is added
only where one is required (the cause cannot be fixed, or a required TEVV loop needs it), and the lesson's record says
which. FC-29 item (4) reads "the fix validated by a planted control that fails on the old code, and a gate only where
AD-032-R1 requires one". F-047 item 8 (root cause first) and FAC-StRS-076 therefore agree with seldon's register. A
factory record that cites FC-26 as seldon's rule (DN-006 decision 4, FAC-75) should cite AD-032-R1.

### For factory

**Title:** FC-26 is superseded and the held ring, the dashboard and protected paths are fixed in seldon
**Spend:** est. 0.1M agent tokens. Basis: four citations to re-point and one `seldon verify` read; no model calls of its own.
**Network:** none

SEL-074 answered four factory filings: `b5456536` (the held ring), `4d672464` (the dashboard's `other`), `029f48fe`
(verify's protected-paths check) and `993778c4` (FC-26). This one return closes all four (AD-036-R36). It waits on
SEL-074 itself (`seldon:247c3b91`, AD-036-R35).

0. Check that SEL-074 is merged: `grep -q 'def resolve_all' ../seldon/seldon/core/returns.py` and
   `grep -q 'HELD_OWNER_COORDINATOR' ../seldon/seldon/core/dispatch.py`. If either fails, stop and write the RESULT
   saying so.
1. **993778c4 (FC-26):** `seldon decision show seldon:AD-032-FC-26` prints `[superseded]` and `superseded by:
   seldon:AD-032-R1`. Re-point factory's citations of FC-26 as seldon's rule (DN-006 decision 4, FAC-75, and F-047 or
   FAC-StRS-076 wherever they quote it) to AD-032-R1, quoting its statement (`seldon decision show seldon:AD-032-R1`).
   FC-29 item (4) is amended to match. Record the change in factory's own register as factory records amendments.
2. **b5456536 (the held ring):** AD-038-R52. A held task in factory's coordination lane (`^OODA-\d+`) no longer runs
   `notify`. Its ring is the `dispatch_held` line in factory's `seldon_events.jsonl` with `"owner": "coordinator"`
   (`seldon dispatch status` also lists it blocked). Decide how factory's coordinator reads these lines; the tick
   skips OODA tasks by design (DN-003 decision 4 item 3). Say what you decided in the RESULT. `lane_wrote_outside` is
   ruled the coordinator's to clear, not the operator's. The `merge_blocked` remedy in the ring now names the merge
   fix rather than the generic one.
3. **029f48fe (protected paths):** run `seldon verify` once in factory and read its `Protected paths` line. It should
   read `pass: 2 protected pattern(s), each matching a tracked path (AD-038-R49)` (or warn on a pattern that matches
   nothing), not `not checked: ... ['_re']`. Drop the fresh-parse workaround the filing describes, if factory wrote
   one down.
4. **4d672464 (the dashboard):** nothing to build. The dashboard's per-project token split now counts each dispatched
   worktree session to its repository, by the session's `cwd`. A figure read from it before this merge undercounts
   every project. factory's bank statement stays its spend source.

### For aacps-ai-policy

**Title:** one return now closes every filing its task answers
**Nothing to build:** seldon built the option aacps asked for first, and `380fd425` was already closed by AP-11 against AP-10's return.
**Spend:** est. 0.0M tokens. Basis: completed at filing; nothing to run.

aacps-ai-policy's filing `d1a92cfa` (a task that answers two filings can return and close only one) is answered with
its option 1. `**Answers:**` takes a list of filings with one consumer, and `seldon cc return --answers` repeats and
adds to the header. One return names and closes every filing its task answers, including one named after the return
was filed, and no second return is written (seldon AD-036-R36, AD-036 ADDENDUM 19; R16 and R18 amended). How
`380fd425` gets closed: it already was. AP-11 closed it on 2026-11-30T00:01:45Z (commit `5a20287`) against AP-10's
return `factory:37fa0047`. SEL-074 re-ran AP-10's return naming both filings, and it confirmed both `completed` and
changed nothing. A future task that answers two aacps filings with one consumer names both in its `**Answers:**`
header, and the dispatcher's finish closes both.
