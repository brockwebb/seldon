# SEL-195: before and after

**Base:** `4691e752`. **Branch:** `7d029961` (the extraction, the rule tests and the retirement). **Runs:** one at a
time, each in a `git archive` copy under `/tmp/sel195/brk/` (`tools/breaks.py`, `tools/run.sh`). Their JUnit files
are in `data/junit/`. The prediction is `prediction.md`, committed (`92fe7710`) before the first change.

## 1. The wiring breaks (base): which test carries each wiring claim

From `hand_made_breaks.txt` (`tools/breaks_report.py`). Each break ran over the files that reach `_merge` in the reach
table (`state/reach_table.json.gz`, recorded at `38a53fb0`) and name its claim (`tools/reach_files.py`).

| break | what it breaks | files / tests run | failed | decision |
|---|---|---|---|---|
| WB1 | the re-gate on overlap is skipped | 22 / 325 | `[green]`, `[red]` | the re-gate case is kept |
| WB2 | a red re-gate does not block | 22 / 325 | `[red]` only | `[red]` kept: the only carrier |
| WB5 | a green re-gate blocks | 22 / 325 | `[green]` only | `[green]` kept: the only carrier |
| WB3 | the first union check's block is skipped | 2 / 32 | none | (see below) |
| WB3b | the round never reads a union verdict (both call sites) | 2 / 32 | the duplicate-id test only | duplicate-id test kept: the only carrier |
| WB4 | a housekeeping-only move always starts a new round | 4 / 47 | the busy-ledger test and 5 others: `test_sel038_journals_and_held_releases.py` 3, `test_sel042_stopped_session_never_merges.py` 1, `test_sel078_store_lock.py` 1 | **busy-ledger test retired** |

**WB3 is caught by no test.** The round checks the union files a second time inside the lease, after its own journal
commit has moved main. That second check catches what the first one misses. So the first call site's block is a
wiring claim that no test makes alone. In every test that reaches it, main also moves inside the lease. This is a
coverage gap, not a behaviour change, and the RESULT flags it.

**Narrowing.** The break files were limited to files that name the claim. A test outside that set could also catch a
break, and narrowing can only miss it. Missing one makes a test look like the sole carrier, so it is kept rather than
retired. So the error only ever keeps tests. WB4's catchers came from four files, and five tests caught it, so
narrowing did not decide that retirement.

## 2. The branch carries the same claims

| break | run | failed |
|---|---|---|
| WB1 on the branch's call site | the re-gate test (2) | `[green]`, `[red]` |
| WB3b on the branch's call site | the duplicate-id test (1) | it |
| WB4 on the branch's call site | the 4 files (46; the busy-ledger test retired) | the same 5 other whole-pass tests |

## 3. The rule breaks: base, then branch

On the base, each run was `test_worktree_shared_state.py` plus plan item 5's four whole-pass tests. On the branch, it
was `test_merge_decision.py`, `test_worktree_shared_state.py` and the three kept whole-pass tests.

| rule break | base: failed | branch: failed |
|---|---|---|
| RB1: union files counted in the overlap | **none** | 4 in-process tests (`test_merge_decision.py`) |
| RB2: `shared_paths` not housekeeping | the busy-ledger test only | 2 in-process tests |
| RB3: a duplicate id passes the union verdict | the duplicate-id test | 2 in-process tests and the duplicate-id test |

- On the base, **RB1 was caught by none of the tests run.** A gate that passes either way leaves the outcome
  unchanged, and the only visible effect is the `regated` flag on tasks that no test asserts on. The rule test is
  stronger than the whole-pass tests it replaces, as SEL-183's trial found (AD-041 section 8, lesson 5).
- RB2 shows the rule claim the retired test carried alone. That claim is now carried in process.

## 4. Seeds (branch; each alone; the kept whole-pass tests and the rule file, 14 tests)

| seed | function | failed |
|---|---|---|
| S04 | `core/dispatch.py:read_stuck_state` | all 3 kept whole-pass tests |
| S13 | `commands/hooks.py:hooks_pre_commit` | all 3 |
| S14 | `commands/hooks.py:hooks_commit_msg` | all 3 |
| S15 | `commands/hooks.py:hooks_prepare_commit_msg` | all 3 |
| S21 | `tests/dispatch_scaffold.py:install_commit_gate` | all 3 |
| S01 | `core/adopt.py:_kit_dir` | none |
| S02 | `core/completion_gate.py:merged_finish` | none |
| S03 | `core/decisions.py:number_register` | none |
| S08 | `core/lane.py:review_project_premises` | none |

S01, S02, S03 and S08 are SEL-188R's R5 stage-wide seeds. They never failed `test_dispatch_parallel.py` or
`test_disp003_regate.py` in SEL-169 either (`docs/evidence/sel163/data/seeds_judged.json`, `failing_by_text`). The
files that caught them are files this seam does not change. So "none" is the expected result, not a miss.

## 5. Seconds

`data/timing.txt` (`tools/item5_seconds.py`). Each timing run was `-n 4` over `test_dispatch_parallel.py` and
`test_disp003_regate.py`, and the branch run also included `test_merge_decision.py`.

| run | tests | test-s | busy-ledger test | duplicate-id | `[green]` | `[red]` |
|---|---:|---:|---:|---:|---:|---:|
| base | 16 | 344.3 | 18.05 | 21.74 | 30.93 | 19.80 |
| base, second run (load average about 7) | 16 | 759.4 | 49.96 | 51.66 | 74.58 | 57.09 |
| branch | 26 | 284.7 | retired | 16.66 | 25.08 | 19.36 |
| SEL-186 gate (whole suite) | | | 16.27 | 11.56 | 24.51 | 22.61 |
| SEL-193 gate (after seam 2) | | | 16.30 | 12.16 | 26.72 | 26.81 |

- **The two base runs differ by 415 test-s.** That is more than SEL-193's 199. So the file totals cannot resolve a
  16 s saving, and the saving is read from the retired test's own seconds.
- **The new rule file:**
  - In the loaded branch run, it took 3.1 test-s. The call times were all at or under 0.005 s. The seconds were
    per-worker setup charged to the first test each worker ran (0.64, 0.86 and 1.59 s).
  - In a quiet `-n 4` run of the file alone, it took 0.32 s of setup (0.08 s on each of four workers) and 1.17 s of
    wall time.
  - In a whole-suite gate, the workers' session setup is already paid, so the file costs about its call times plus
    function-scoped autouse fixtures.

## 6. Selection share (`data/selection_share.txt`, `tools/rule_share.py`, `tools/shares.sh`)

| change to | before | after |
|---|---|---|
| `_merge` (and `regate_decision`, `housekeeping_only`) | 50 files, 4,463 s, 43.8 % | 4,447 s, 43.7 % |
| `union_verdict` / `check_union_text` | 54 files, 4,610 s, 45.2 % | 4,594 s, 45.1 % |

The reach table predates `merge_rule.py`. So a rule function's reachers are the reachers of the functions that call
it, plus the new rule file. At SEL-186's parallelism of 5.75, 4,447 test-s is about **12.9 minutes** of selected
tests.
