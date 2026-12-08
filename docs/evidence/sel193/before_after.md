# SEL-193 before and after: seam 4, launch planning

**Date:** 2026-12-08. **Prediction:** `prediction.md` (committed before the first change). **Breaks and seeds:**
`hand_made_breaks.txt`, from `data/breaks/*.xml` by `tools/breaks_report.py`. **Seconds:** `tools/seconds.py`.
**Tools:** `tools/breaks.py` (each break is one exact, once-only text replacement in a `git archive` copy under
`/tmp/sel193/brk/`, run with `PYTHONPATH` on the copy so hooks and supervisors import it); `tools/rb_all.sh`,
`tools/seeds_all.sh` (the runs, one at a time); `tools/run.sh`.

## 1. Each of the four tests, decided

| test | decision | why (the break that decided it) | the rule claim now in process |
|---|---|---|---|
| `test_overlapping_tasks_serialize[two_neo4j_tasks]` | **retired** | its wiring (W1) is `[overlapping_paths]`' word for word; only the declarations differ, which is a rule input | `test_dispatch_concurrency.py::test_the_later_of_two_overlapping_tasks_waits_while_the_first_runs_and_launches_after_it[two_neo4j_tasks]` |
| `test_overlapping_tasks_serialize` (was `[overlapping_paths]`) | **kept** | W1, the wait line and the next-pass launch. WB1 (the wait line unprinted): `grep -rn 'waits (' tests/` finds the line read only in `test_dispatch_parallel.py` | `...[overlapping_paths]` of the same new test |
| `test_an_exclusive_task_waits_for_running_ones_and_blocks_new_ones` | **kept** | WB4 (an exclusive launch takes the detached worktree branch, not `_launch_inplace`): this test alone fails over the 18 files that reach `pass_parallel`. WB2 (the pass plans without its running tasks) is **also** caught by `test_sel097_writes_edge_dispatch.py::test_the_successor_of_a_writes_edge_may_go_first_and_holds_its_predecessor_while_it_runs`, so that half of its wiring has another carrier; WB4's half has none | `test_dispatch_concurrency.py::test_an_exclusive_task_runs_between_the_running_task_and_a_later_disjoint_one` |
| `test_the_holders_redrive_goes_first_among_launches` | **kept** | WB3 (`evaluate_queue` hands `fifo` no `first`): this test alone fails over the 11 files that reach `_redrive_first` and name a redrive, a `Lands` edge or `finished_first` | `test_sel098_kept_hold.py::test_a_kept_redrive_goes_ahead_of_older_work_into_the_plan_under_both_modes` |

Retired 1, kept 3. Each kept test's docstring now names its wiring claim and its rule test (AD-041-R5).
`test_dispatch_parallel_held.py::test_every_dispatch_block_in_the_portfolio_is_held_at_one` failed in WB2 and WB4
only because the copy's directory (`wb2`, `wb4`) is read as a repository name with no AD-037-R9 opt-in; it is not a
catch (the known worktree-name trap, SEL-179).

## 2. Hand-made breaks of the rule (H3)

| break | caught on the base by the four scaffold tests | caught on the branch in process |
|---|---|---|
| RB1 `touches_overlap` returns nothing | both `[overlapping_paths]` and `[two_neo4j_tasks]` | 8 in-process tests, both new overlap cases among them |
| RB2 a waiting exclusive task holds nothing | exclusive, redrive | 6 in-process tests, both new composition tests among them |
| RB3 `fifo` ignores `first` | redrive | 3 in-process tests, the new redrive composition among them |
| RB4 `finished_first` reads no kept branch | redrive | 3 in-process tests, the new one among them |
| RB5 `redrive_first` finds nothing | redrive | 2 in-process tests, the new one among them |

Every break a scaffold test caught on the base is caught in process on the branch. H3 holds.

## 3. Seeds (SEL-169, the plan's list for these files: S04, S13, S14, S15, S21, each alone, on the branch)

Each failed all three kept whole-pass tests, and every failure names its seed (`SEL169_SEED_<id>` in the log). The
files still fail under every seed that failed them before.

## 4. Seconds

| run | three files, test-s | `test_dispatch_parallel.py` | `test_sel098_kept_hold.py` | `test_dispatch_concurrency.py` |
|---|---:|---:|---:|---:|
| base (worktree, `-n 4`, 14:51) | 512.0 | 312.9 | 195.8 | 3.3 |
| branch (copy, `-n 4`, 16:41) | 519.5 | 291.0 | 224.2 | 4.4 |
| base again (copy, `-n 4`, 16:48) | 711.4 | 392.8 | 314.8 | 3.8 |

**The plain A/B cannot resolve this seam.** Two runs of the same base tree differ by 199 test-s; the seam removes
about 25. SEL-192 found the same (±50 s per file) and SEL-187 the lock-step of side-by-side runs, so these ran one at a
time, and they still swing. So the saving is read from the unit, as SEL-192 advised:
- **removed:** `[two_neo4j_tasks]`, which no longer runs: 24.65 and 28.20 s in the two base runs here, **26.45 s in
  SEL-186's gate**, 51.4 in SEL-175's, 114.6 in SEL-172's;
- **added:** the four new in-process tests, 1.01 s together on the branch (the redrive composition 1.006 s on real
  git; the three plan sequences 0.006 s);
- **net: about 25.4 test-s in SEL-186's terms** (0.25 % of its 10,194), about 4.4 s of a six-worker gate's wall.

## 5. Selection (H4)

`data/reach_share_plan_launches.txt` (SEL-183's `reach_share.py`, the current `state/reach_table.json.gz`, SEL-186's
gate JUnit): a change to `plan_launches` selects 21 files, **1,757 test-s (17.2 %) before and 1,731 s (17.0 %)
after**. The table is not re-recorded by this task (a whole-suite run; SEL-175's scheduled re-record does it); the
after figure takes the retired test's seconds out of its file, which is what the re-record will see.

## 6. Predicted against actual

| hypothesis | predicted | actual | verdict |
|---|---|---|---|
| H1 decisions | retire `[two_neo4j_tasks]`; keep the other three | the same | holds |
| H1 reason, exclusive | WB2 caught by it alone | WB2 also caught by a sel097 whole-pass test; WB4 caught by it alone | the stated reason refuted; the decision holds on WB4 |
| H1 reason, redrive | WB3 caught by it alone | yes | holds |
| H2 saving | 26.45 s (SEL-186), 24 to 119 | 25.4 net (26.45 − 1.0) | inside the band |
| H2 per new test | at most 0.5 s | the redrive composition 0.81 s alone, 1.01 s in the branch run | **refuted for that test**: it reads a real kept branch (`_kept_repo`, about ten git calls), as its siblings in that file do (0.23 to 0.89 s on the base) |
| H2 file totals | fall by 20 to 130 s | +7.5 s against the first base run, −191.9 s against the second | **not testable as written**: the instrument's own swing (199 s) exceeds the band |
| H3 safety | every break and seed still caught | yes | holds |
| H4 selection | 17.0 % | 17.0 % (computed, not re-recorded) | holds |
