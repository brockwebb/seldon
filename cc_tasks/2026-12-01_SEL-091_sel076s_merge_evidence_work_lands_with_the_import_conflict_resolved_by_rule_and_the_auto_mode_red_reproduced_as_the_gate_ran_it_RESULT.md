# RESULT: SEL-091. The `test_friction002_auto_mode` red was an order-dependent test, not SEL-076's code: a dispatcher claim another test left in the worker's test database made `dispatch once` refuse on c6 and launch nothing. Reproduced pinned and under seeded `-n 6`, fixed in `tests/conftest.py`, full suite green (4540 passed)

**Finding, in plain words.**

1. **SEL-076's work is on main** (SEL-090 landed it). Nothing was replayed here (ADDENDUM 01 step 2).
2. **The named refusal.** When the two tests go red, the pass prints `nothing eligible (2 open, 1 candidate(s))`
   and refuses task `a` with **`dirty_tree: c6,c7`**, `dirty: seldon_events.jsonl`. c6 means a dispatcher claim is
   in flight. `_claim_in_flight` (`seldon/commands/dispatch.py:194`) reads every `ResearchTask` with
   `state: in_progress` and `claimed_by: dispatcher:*` in the graph database. With a claim in flight the pass skips
   the reconcile, so the test's own registration line stays uncommitted (c7). The pass exits 0 and writes no event,
   so the list at line 76 or line 102 is empty.
3. **Where the claim comes from.** It comes from two tests in `tests/test_dispatch_launch.py`:
   `test_a_record_is_not_committed_while_a_claim_is_in_flight` and
   `test_the_dispatcher_does_not_commit_into_a_checkout_a_claim_is_in_flight_in`. Both set task `t1` to
   `in_progress, claimed_by: dispatcher:elsewhere:1` on purpose and leave it there. The test database is shared by
   every test on one xdist worker. Those tests clear it *before* they run (`clean_test_db`). The two auto-mode tests
   did not ask for `clean_test_db`, so whatever the worker's previous test left was still there. A victim follows a
   polluter on the same worker only in some random orders. That is why the tests passed alone 40 of 40 times
   (SEL-076R) and failed in one full gate out of three.
4. **It is not a shared-name collision.** The leftover task is `t1`, not `"a"`. The red does not depend on the test's
   task name (ADDENDUM 02 was right to drop the rename experiment).
5. **Only the test meets it, not a real dispatcher.** Every real project has its own graph database (`seldon.yaml`
   `neo4j.database`, one per project across `~/GitHub`; the `slosh-pipe` worktrees share one because they are copies
   of one project). In a real database, a dispatcher claim in flight belongs to that project, and holding on c6 is the
   intended behaviour (DN-006 decision 10). The defect was test isolation. Load did not cause it, and neither did
   SEL-076's code.
6. **Fix (Part B).** `tests/conftest.py` `_neo4j_tests_start_on_an_empty_graph` is an autouse fixture. It applies
   `clean_test_db` to every test that uses `neo4j_driver`. `tests/testdb.py`'s docstring already claimed this was
   true ("Every Neo4j-backed test in this suite calls `MATCH (n) DETACH DELETE n` before it runs"), but it held only
   for tests that asked for the fixture. 51 tests had the victim's shape: `neo4j_driver`, a dispatch pass, and no
   `clean_test_db` (`/tmp/sel091/victims.py`, an AST scan). The largest groups are 11 in
   `test_dispatch_stuck_and_journal.py` and 5 in `test_disp004r_cross_repo_push.py`. One fixture fixes all 51, so
   they are not patched one at a time.

**Prior art.** This is an order-dependent flaky test, a victim/polluter pair, in the terms of Gyori et al.,
"Reliable Testing: Detecting State-Polluting Tests to Prevent Test Dependency" (ISSTA 2015). The repair is the one
iFixFlakies automates (Shi et al., ESEC/FSE 2019): give the victim the *cleaner's* setup. Here the cleaner is
`clean_test_db`. A deterministic reproduction needs the order pinned, which is why the regression test runs the pair
in a child pytest with `-p no:randomly -p no:xdist`.

**Task:** `cc_tasks/2026-12-01_SEL-091_sel076s_merge_evidence_work_lands_with_the_import_conflict_resolved_by_rule_and_the_auto_mode_red_reproduced_as_the_gate_ran_it.md` (`e2843c57`).
**Branch:** `worktree-cheerful-wishing-starlight`, launch tip `e9e87246`. Not merged or completed here.
**Addenda read:** ADDENDUM 01 (SEL-090 lands the branch; this task keeps the diagnosis and the fix) and ADDENDUM 02
(SEL-090 landed linearly; the pass's own refusal replaces the rename). Both were applied. I also read SEL-090's
RESULT, SEL-076R's RESULT, and SEL-076's ADDENDUM 01 (both files) and ADDENDUM 02.

Recall used: seldon:2026-12-01_SEL-076R_sel076s_merge_evidence_work_lands_from_its_kept_branch_after_the_two_auto_mode_test_failures_are_diagnosed_before_anything_is_changed_RESULT

That RESULT said running each test alone reproduces nothing and that the red needs the gate's `-n 6` and random
order. So I measured the worker's leftover state between tests instead of rerunning the tests alone.

**Spend:** this session's tokens only. The code made no model or network calls. The tokens are in the dispatch log.

## Part A

| Step | Done | Evidence |
|---|---|---|
| ADD-01 step 3: is SEL-076's work on main? | Yes. Boundaries checked with `git merge-base --is-ancestor`: before = `fa73ae50`, after = `ca1abae5`, both ancestors of the launch tip. `seldon/` and `tests/` at the launch tip are identical to `ca1abae5` | this session |
| 1 Replay | void (ADDENDUM 01 step 2) | n/a |
| 2 SEL-081 pyflakes test | `test_sel081_no_pyflakes_message_in_the_package`: 1 passed | this session |
| 3 Seeded `-n 6` runs | see the tables below | `/tmp/sel091/*.log` |
| 4 The refusal (ADD-02's replacement) | a local diagnostic made both tests print `res.output` and the store's events when their list was empty. Each red named `dirty_tree: c6,c7`. The diagnostic was removed before the fix commit (`git checkout`), and the committed test file is unchanged | finding items 2 and 3 |

**Census.** `/tmp/sel091/leakcensus.py` is a pytest plugin that records, after every test, any dispatcher claim left
`in_progress` in that worker's database. On every run it named the same two polluters above, and only those two.

**The gate log could not give the neighbours.** Lines 155 to 266 of
`logs/dispatch/2026-11-30_SEL-076_..._tracked_file.gate.log` hold only the two tracebacks: worker `gw1` and the
`tmp_path`s. They hold no seed and no per-worker test order. So "its xdist neighbours" were taken as two sets:

- (a) the 67 files that use `tests/dispatch_scaffold.py`, the dispatcher slice;
- (b) the polluter's file and the victim's file alone (`test_dispatch_launch.py`, `test_friction002_auto_mode.py`;
  41 tests).

Both sets ran under `-n 6` with pytest-randomly at a fixed seed. Before = an archive of `fa73ae50`, after = an archive
of HEAD (`= ca1abae5` in code), each with the diagnostic copied in. The host was loaded by other sessions' suites
throughout, which is the condition the gate ran in.

**(b) Polluter and victim files, five seeds per side.** Counts are `test_friction002_auto_mode` failures / runs.

| Seed | before (`fa73ae50`) | after (`ca1abae5`) |
|---|---|---|
| 1 | 0 (41 passed) | 0 (41 passed) |
| 2 | 0 | 0 |
| 3 | 0 | 0 |
| 4 | 0 | **1**: `test_a_classifier_breaker_becomes_a_line_stop_with_the_classifiers_reason` on gw4, right after polluter `test_the_dispatcher_does_not_commit_into_a_checkout_a_claim_is_in_flight_in` on gw4. Refusal `dirty_tree: c6,c7` |
| 5 | 0 | 0 |

**(a) Dispatcher slice.** These runs took 16 to 68 minutes each under the combined load, so I stopped them after
two seeds per side and gave the remaining seeds to set (b), which is the order the red needs.

| Seed | before | after |
|---|---|---|
| 1 | auto-mode 0 failures (969 passed) | auto-mode 0 failures (1121 passed, from the worktree) |
| 2 | auto-mode 0 failures (969 passed) | auto-mode 0 failures (1118 passed) |
| 3 | not run | auto-mode 0 failures (1118 passed) |

Every slice run from an archive copy also failed the same 3 cases of
`test_sel025_..._dirty_its_own_tree.py::test_this_repositorys_gitignore_ignores_every_log_path`. That test asks
`git check-ignore` about this repository, and an archive copy is not a git repository. The worktree run (after, seed 1)
passed it. This is an artifact of the scratch tree, not a finding.

**One red in ten seeded focused runs, and only on the after side, does not mean SEL-076's code is involved.** The
cause is in neither side's diff. Both polluters and both victims are byte-identical in `fa73ae50` and `ca1abae5`. The
order-pinned run below goes red on both sides' code the same way. Whether a victim lands right after a polluter on the
same worker is chance: xdist's worker assignment and timing decide it.

**Order-pinned reproduction (the one-change experiment).** In one pytest process with `-p no:randomly`:

- polluter `test_a_record_is_not_committed_while_a_claim_is_in_flight`, then both victims: **2 failed, 1 passed**.
  Both victims refused on `dirty_tree: c6,c7`.
- control, the same victims after a non-polluting neighbour from the same file
  (`test_the_commit_is_reported_on_stdout_where_the_wrapper_log_carries_it`): **3 passed**.

The one thing changed is whether the previous test left a dispatcher claim, and the red follows it.

**A seed alone does not replay the red** (ADDENDUM 01 step 6, ADDENDUM 02 item 3). I re-ran set (b) on the unfixed
after tree at seed 4, the seed that went red, twice: **41 passed both times**. pytest-randomly fixes the collection
order, but xdist's `load` scheduling hands tests to whichever worker is free, so which test follows which on a worker
changes from run to run. For a gate red of this kind to be replayable from its log, the log would need:

- the pytest-randomly seed (`-p randomly` prints it in the header, which `-q` with xdist did not show);
- the per-worker execution order: the node ids each `gwN` ran, in order. Examples are `-v` output with its `[gwN]`
  prefixes, or a `--report-log` file, whose entries carry the worker id;
- the test's own refusal output. The test discarded `res.output`. This RESULT's diagnostic shows that
  `nothing eligible` plus the per-task refusal line names the cause at once.

**Next step (not done here; no FUTURE item filed, per the task):** the gate command could record the seed and a
`--report-log` beside the gate log, so that the next order-dependent red can be replayed from the record. That change
is the gate's, and it is a decision for whoever owns `dispatch.gate_command`.

## Part B

| Step | Done | Evidence |
|---|---|---|
| 1 Red first | `tests/test_sel091_neo4j_tests_start_on_an_empty_graph.py` runs polluter then both victims in a child pytest with the order pinned. **Before the fix: failed**, with the child reporting `IndexError` at `test_friction002_auto_mode.py:76` and `:102`, "2 failed, 1 passed". **After: 1 passed** | this session |
| 1 Fix | `tests/conftest.py` `_neo4j_tests_start_on_an_empty_graph` (autouse): `request.getfixturevalue("clean_test_db")` for every test whose fixtures include `neo4j_driver`. pytest sets autouse function fixtures up before the test's other function fixtures, so a fixture that seeds the graph seeds it after the clear. No module-, class- or session-scoped fixture seeds this database (grep of `scope=` fixtures: the two in `test_cc_orphan_supersede_migration.py` and the one in `test_verify_reltype_migration.py` load a script or a domain config). There is no skip, no expected-failure mark, no retry and no index guard. The two auto-mode tests are unchanged | commit `0eb75915` |
| 2 Seed that went red, on the fix | set (b) at seed 4 on the fixed worktree, 3 runs: **41 passed, 41 passed, 41 passed** | `/tmp/sel091/summary.txt` |
| 2 SEL-076's own tests | `test_sel076_part_a.py`, `test_sel076_part_b.py` and the new test: **161 passed** (`-n 4`) | this session |
| 2 Full suite once | `pytest tests/ -q -p no:cacheprovider -n 6`, `PYTHONPATH` set to this worktree, dotenv loaded, randomly on: **4540 passed, 8 skipped, 0 failed in 1 h 25 min (host loaded), EXIT 0**. That is SEL-090's 4539 plus the new test | `/tmp/sel091/full_suite.log` |
| Acceptance | `python -m dotenv run -- python -m pytest tests/test_friction002_auto_mode.py -q -p no:cacheprovider`: **6 passed** | this session |

`pyflakes` reports no message for the new test file. On `tests/conftest.py` it reports four messages at lines 18, 54
and 59. All four predate this change: they are imports kept for fixtures and hooks that are registered by name, and
are marked `# noqa` for flake8.

## Supersession, read from the graph (ADDENDUM 01 step 5, ADDENDUM 02 item 3)

Read from `seldon-seldon-self` at the end of this session:

- **SEL-076 (`68107b7d`): `blocked`, with no supersession edge.** Two completed tasks precede it (`67c836a4`,
  `5320cbf4`). SEL-090's RESULT says SEL-090 supersedes SEL-076 once it merges. SEL-090 is `completed`, but the graph
  records no supersession of SEL-076, so as of now SEL-090 has **not** superseded it in the graph.
- **SEL-076R (`973525d1`): `completed`.** It is closed, not superseded.
- SEL-090 (`9b6db42b`): `completed`, and it `precedes` this task.

I superseded nothing by hand. For the check-in that reads this RESULT: SEL-076's work is on main, and SEL-076 still
sits `blocked`, so it is that check-in's to close or supersede.

## What was not done

- SEL-076's Parts were not redone and nothing was replayed (ADDENDUM 01 step 2).
- The other 49 victims were not edited one by one. The fixture covers them, and the full suite is the evidence.
- No FUTURE item, and no SPEC-001 or secrets-standard work.

## Commits

- `0eb75915`: the fix and its red-first test.
- Last: this RESULT.
