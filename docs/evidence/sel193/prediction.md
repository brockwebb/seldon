# SEL-193 prediction: seam 4, launch planning's rule claims move to in-process tests

**Date:** 2026-12-08. **Written before any change** to tests or code (the only runs before it: the base run of the
three files and the selection shares below; one wiring-break run, WB2, was started and its result not read).
**Task:** `cc_tasks/2026-12-08_SEL-193_seam_4_launch_plannings_rule_claims_move_to_in_process_tests.md` (no addenda).
**Governing:** AD-041-R1, R5, R7, R8; plan item 4; SEL-188R `plan_extension.md` step "Decide each two-claim test".

## What was counted (SEL-187 and SEL-192 both missed on the count; this one counts first)

The plan's item 4 names four whole-pass tests. SEL-188R classed all four as two-claim (`plan_extension.md` point 3).
Their seconds:

| test | SEL-186 gate (s) | SEL-175 (s) | this session's base, `-n 4` (s) |
|---|---:|---:|---:|
| `test_dispatch_parallel.py::test_overlapping_tasks_serialize[overlapping_paths]` | 28.66 | 47.8 | 20.95 |
| `test_dispatch_parallel.py::test_overlapping_tasks_serialize[two_neo4j_tasks]` | 26.45 | 51.4 | 24.65 |
| `test_dispatch_parallel.py::test_an_exclusive_task_waits_for_running_ones_and_blocks_new_ones` | 48.06 | 58.6 | 37.01 |
| `test_sel098_kept_hold.py::test_the_holders_redrive_goes_first_among_launches` | 44.03 | 69.9 | 39.90 |
| **together** | **147.2** | **227.7** | **122.5** |

Base run (`/tmp/sel193/out/base.xml`, copied to `data/base.junit.xml`): the three files, 78 passed in 262.8 s wall;
`test_dispatch_parallel.py` 312.9 test-s, `test_sel098_kept_hold.py` 195.8, `test_dispatch_concurrency.py` 3.3.

## Each test's two claims, read

| test | rule claim (moves in process) | already in process? | wiring claim (needs a pass) |
|---|---|---|---|
| `[overlapping_paths]` | `out/**` and `out/b.txt` overlap; the later one is deferred `overlap` with the earlier; once the earlier is gone the later launches | partly: `test_overlapping_tasks_serialize_and_the_later_one_says_why` (kg globs, one plan) | W1: a pass reads both Touches from the task files, launches one, prints `waits (overlap) on <id8>`, leaves the other `proposed`, and a later pass launches it after the first merged (marks `a.end <= b.start`) |
| `[two_neo4j_tasks]` | `neo4j` and `neo4j, out/b/` overlap on the named resource | partly: `test_two_neo4j_tasks_serialize` (one plan) | the same W1, word for word: only the declarations differ |
| exclusive | a task with neither header is exclusive; it waits `exclusive_waits` on a running task; a later disjoint one waits `exclusive` on it; with nothing running it launches alone; then the disjoint one launches | partly: three separate one-plan tests | W2: a worktree task running during a pass (read by `pass_parallel` from its claim and lease) holds the plan; the exclusive task's launch takes `pass_parallel`'s in-place branch, in a worktree; the two wait lines are printed |
| redrive | a kept branch that holds a path is `redrive_first`; `fifo` puts it ahead of an older task; under `optimistic` both undeclared launch, kept first; under `declared` `finished_first` puts it first and, both exclusive, only it launches | partly: `redrive_first` on real git, `fifo(first=)`, `finished_first`, the optimistic planner, each alone; never composed | W3: `evaluate_queue` hands `_redrive_first(...)` to `fifo` and the `--dry-run` plan's `would_launch` follows it, on a real kept branch, under both modes |

**Missing in-process tests, to add** (each composes the existing pure functions with the scaffold test's own inputs,
over the same sequence of plans): the two overlap declarations as a parametrized sequence of three plans; the
exclusive test's three plans; the redrive order under both modes, from `redrive_first` / `finished_first` on a real
kept branch through `fifo` to `plan_launches`.

## Hypotheses

**H1 (decision per test).** Rule: a test's pass is retired only if a hand-made break of its wiring claim is caught by
another whole-pass test that stays (SEL-188R step "Decide each two-claim test"). Predicted:
- `[two_neo4j_tasks]` **retired**. Its wiring claim is W1, made word for word by `[overlapping_paths]`, which carries it.
- `[overlapping_paths]` **kept**: the stage's overlap wiring (W1). Only `test_dispatch_parallel.py` reads the wait
  line: `grep -rn 'waits (' tests/` finds it there alone (WB1 is decided by that grep, since an unprinted line can fail
  only a test that reads it).
- exclusive **kept**: predicted the only whole-pass test that fails when `pass_parallel` plans without its running
  tasks (WB2). `test_status_shows_a_running_worktree_and_why_the_next_task_waits` reads the same deferral through
  `survey`, which WB2 does not touch.
- redrive **kept**: predicted the only whole-pass test that fails when `evaluate_queue` drops `first=` (WB3).
- *Refuted if* WB2 or WB3 is caught by a staying whole-pass test outside the kept carrier (then that test is retired
  and the RESULT names the carrier), or if `[two_neo4j_tasks]` catches a break that `[overlapping_paths]` and the
  in-process tests miss.

**H2 (seconds).** Saving = the retired tests' seconds, less the new in-process tests (at most 0.5 s each, under 2 s
together). Point: **[two_neo4j_tasks] alone: 26.45 test-s in SEL-186's terms (24.65 in this session's base,
51.4 in SEL-175's)**. Bounds: **24 to 119 test-s (SEL-186's terms)**: the low end if only `[two_neo4j_tasks]` goes,
the high end if WB2 and WB3 also find carriers and the exclusive and redrive tests go too (26.45 + 48.06 + 44.03).
That is 0.26 % to 1.2 % of SEL-186's 10,194 test-s, about 5 to 21 s of a six-worker gate's wall. Far under the plan's
99 to 180 (SEL-175 terms), as SEL-188R point 3 already said: those seconds come only if three of the four go.
- *Refuted if* the three files fall, between the base run and the branch run of the same kind, by less than 20 s or
  more than 130 s (this session's base terms), or a new in-process test takes more than 0.5 s.

**H3 (safety).** Every hand-made rule break (RB1 `touches_overlap` returns nothing; RB2 a waiting exclusive task holds
nothing; RB3 `fifo` ignores `first`; RB4 `finished_first` reads no kept branch; RB5 `redrive_first` finds nothing)
that one of the four scaffold tests catches on the base is caught after the seam by an in-process test. The seeds the
plan names that fail these files (S04, S13, S14, S15, S21; `docs/evidence/sel163/data/seeds_judged.json`) are broad:
each still fails the whole-pass tests that stay.
- *Refuted if* a break caught on the base by one of the four is caught after the seam only by a whole-pass test, or by
  none.

**H4 (selection).** With the current reach table (`state/reach_table.json.gz`) and SEL-186's gate JUnit
(`tools/reach_share.py`, SEL-183's): a change to `plan_launches` selects **21 files, 1,757 test-s, 17.2 %** today;
after retiring `[two_neo4j_tasks]` alone, **1,731 s, 17.0 %**: about 5 minutes of a six-worker gate (÷ 5.75, SEL-186's
measured parallelism). Against SEL-188R's end-state "1 to 2 minutes" (367 to 734 test-s) for a typical rule change,
this seam does not get there, and is not predicted to: the 21 files keep whole-pass tests that reach every rule.
- *Refuted if* the measured share after the seam is below 15 % or above 17.3 %.
