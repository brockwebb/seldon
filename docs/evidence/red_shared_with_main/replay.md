# SEL-163 step 4: the new reading replayed over the recorded reds

**Run:** 2026-12-10 (UTC), on this branch's code (`gate_plan.red_class`, `gate_plan._green_reading`), by
`tools/replay.py` over the event stores of the nine repositories DIAG-001 read (aacps-ai-policy, ai-readiness-kg,
arnold, critical-thinking-ai, factory, hazbrief-mcp, icsp_notebook, seldon, squiddy; five hold no `regate_red`).
Output: `replay.json` (every row), `replay_rows.md` (`tools/summarise.py`: per window, with each block's row),
`replay_distinct.txt` (`tools/distinct.py`: the two windows together, each block once). Recipe, from the worktree root:

```
PYTHONPATH=$(pwd -P) python docs/evidence/red_shared_with_main/tools/replay.py /Users/brock/GitHub \
  docs/evidence/red_shared_with_main/replay.json aacps-ai-policy ai-readiness-kg arnold critical-thinking-ai factory \
  hazbrief-mcp icsp_notebook seldon squiddy
python docs/evidence/red_shared_with_main/tools/summarise.py docs/evidence/red_shared_with_main/replay.json
python docs/evidence/red_shared_with_main/tools/distinct.py docs/evidence/red_shared_with_main/replay.json
```

Each block is classed with the records **before** it, at its own time, with a 24 h window and the R39 closure as it
then stood. What the branch changed is `git diff --name-only <base>...<commit>` of the red gate's record; git answered
for every row. "Hours a re-gate would have cut" = the next recorded act on the task (a redrive, a launch, a finish, a
state change) minus the first green reading after the block, floored at 0. It assumes the re-gate ran at the green
reading's time (in fact at the next pass after it, and taking a gate's minutes) and was green. The next round's real outcome is printed beside it. "On main" is
read against each repository's main today; a commit that a fast-forward took onto main was on main from that merge.

## Window 1: factory DIAG-001's 14 days, 2026-11-18T11:43Z to 2026-12-02T11:43Z

| | count |
|---|---|
| `regate_red` blocks | 22 |
| no `gate_run` record to read (before SEL-041's records) | 5 |
| classed **main's** (every failed file red in another task's gate inside 24 h) | 6 |
| classed **unshared** (failed files named, none the branch's, not all red elsewhere) | 9 |
| classed **unclassed** (no failed file named: SEL-094's two gates that ran no test) | 2 |
| classed **the branch's** | 0 |
| re-gated by R42 as amended (main's + unshared) | **15**, each with a green reading after the block |
| hours from the green reading to the next act on those 15 | **21.5** (main's 0.0; unshared 21.5) |
| their next round as it happened | merged 10, red again 4, no round 1 |

DIAG-001's "9 of 10 second reds were main's, the machine's or the gate's": the new reading classes REVIEW-003's, SEL-074's
(both) and SEL-076's first `test_dispatch_parallel.py` reds main's (each red in another task's gate earlier that day),
SEL-076's second (`test_friction002_auto_mode.py`), SEL-051's and HB-246's unshared, and SEL-094's unclassed (no test
ran). In this window every main's block was redriven by a hand before main was next green (0.0 h to cut), so the
saving here is in hands, not hours: 15 redrives the pass would have made itself.

## Window 2: the after-action report, 2026-12-01T00:00Z to 2026-12-06T07:00Z

| | count |
|---|---|
| `regate_red` blocks | 26 |
| classed **main's** | 10 |
| classed **unshared** | 10 (CTAI-078 among them) |
| classed **unclassed** | 4 |
| classed **the branch's** | 2 (CTAI-067 on `test_ctai067.py`, its own; SEL-136 on 52 failed files, at least one of which it changed) |
| re-gated by R42 as amended | **20**, each with a green reading after the block |
| hours from the green reading to the next act on those 20 | **61.9** (main's 13.9; unshared 47.9) |
| of those, after the operator's stop of 2026-12-06T02:42Z, when no pass ran | 10.0 (SEL-148); **51.9 h** a pass could have cut |
| their next round as it happened | merged 19, no round 1 |

The longest: CTAI-078 (green 03:13Z, redriven by hand 18:32Z: **15.3 h**), SEL-148 (10.0 h, under the stop),
OODA-324 (3.1 h), OODA-255 (0.8 h).

**N4.** Red whole-suite gates in this window: 31 of 325 whole-suite gates (nine repositories). N4's reading (another
task's red on a shared file within 24 h **either side**): 16. The new reading, which can use only reds **before** it
and a branch that changed no failed file: 10 main's, all among N4's 16; 2 the branch's. The report's "19 of 321" is
ISO week 49 (from 2026-11-30) in four repositories, so its population differs from this window's by a day and five
repositories. Window 1: 32 red of 129, N4 11, new reading 7 main's (all among N4's).

## The two windows together (each block once)

43 distinct blocks: main's 15, unshared 17, unclassed 4, the branch's 2, no record 5. The 32 R42 re-gates had a green
reading every time, and **71.4 h** from it to the next act (61.4 h outside the operator's stop). For 21 of the 32 a
hand (cc 25, desktop 3, human 4 of the next acts) redrove before main was green: each of those started a new session
against a main that was still red. Next round of the 15 main's: merged 13, red again 2. Of the 17 unshared: merged 14,
red again 2, no round 1. Every main's block was classed by another task's red; no run on a block's base is on record
in any of the nine stores, so the base reading classed none (see the stop condition in the RESULT).
