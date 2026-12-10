# SEL-214 step 4: the replay. Each seldon red since 2026-12-01, its failed files run alone on its tip and its base, twice

Run on 2026-12-10, 06:38Z to 08:12Z, from this branch's code (`tools/replay.py`, `tools/summarise.py`). It read the
primary's event store (AD-040 placement) and wrote no record. The checkpoint is `replay.jsonl`, one row per block,
keyed `<store index>:<gate_run id>`. Stdout: `replay_stdout_pilot.txt`, `replay_stdout_run.txt`,
`replay_stdout_resume.txt`. The table: `replay_table.md`.

**Population.** Every `dispatch_finished` `merge_blocked` `regate_red` in seldon's store from 2026-12-01: 14 blocks.
- Git still holds every tip (the red `gate_run`'s `commit`) and every base (its `base`).
- 3 named no failed file (SEL-094 twice, SEL-099: a gate that never started pytest). They ran nothing and stay
  `unclassed`, as the rule says.
- 11 ran.

**Procedure.** For each block, `gate_plan.alone_pair` ran the failed files alone:
- at the tip, then at the base, each in a throwaway checkout;
- with seldon's `dispatch.gate.test_command` (`-n 4`, the primary's `.env`, the checkout's own code first on
  `PYTHONPATH`);
- with a ceiling of 600 s per run;
- twice.

"Records class" is `gate_plan.red_class` over the records before the block, at its time, with what the branch
changed (`git diff base...tip`): today's reading. The machine's 1-minute load was 60 to 85 throughout. Other
repositories' gates and a squiddy record pass were running; that is the contention a merge round meets.

**Checkpointing as run.**
- A 3-block pilot ran first. Its first attempt found a tool bug: a relative log path, which the recorder resolved
  inside the throwaway checkout. That pilot row was discarded and re-run with the log at an absolute path.
- The full run was killed (SIGKILL to its process group) during block 9 of 14. By then the wall clock made it
  unlikely that the remaining six blocks, oldest first, would reach SEL-168R and SEL-204, the prediction's two named
  blocks.
- The killed block's throwaway checkout was removed by hand (`git worktree remove --force`).
- The resume (`--newest-first`, with a wall ceiling of the 90 minutes less what was spent) skipped the 8 keys the
  checkpoint held and ran the other 6.
- Total wall time across the three invocations was about 83 minutes, inside the 90-minute ceiling. No block's commit
  was missing.

## The blocks

| store line | task | DIAG-006 mechanism | failed files | records class | try 1 | try 2 | same? | pair s (1, 2) | red gate s | pair / gate |
|---|---|---|---|---|---|---|---|---|---|---|
| 16443 | SEL-076 | T | 1 | unshared | flake | flake | yes | 44, 40 | 2141 | 0.02, 0.02 |
| 17455 | SEL-094 | G | 0 | unclassed | (no file: nothing runs) | | | | 1 | |
| 17515 | SEL-094 | G | 0 | unclassed | (no file: nothing runs) | | | | 0 | |
| 17686 | SEL-099 | G | 0 | unclassed | (no file: nothing runs) | | | | 0 | |
| 19533 | SEL-136 | G | 52 | branch | none (tip past 600 s) | none (tip past 600 s) | yes | 604, 607 | 1929 | 0.31, 0.31 |
| 20329 | SEL-145 | T | 1 | unshared | flake | flake | yes | 56, 57 | 2465 | 0.02, 0.02 |
| 20391 | SEL-148 | T | 1 | **main** | flake | flake | yes | 50, 49 | 2320 | 0.02, 0.02 |
| 22539 | DIAG-004 | T | 1 | unshared | flake | flake | yes | 356, 315 | 3309 | 0.11, 0.10 |
| 22565 | SEL-155 | T | 1 | unshared | flake | flake | yes | 162, 176 | 3687 | 0.04, 0.05 |
| 22611 | SEL-162 | T | 1 | unshared | flake | flake | yes | 153, 165 | 3655 | 0.04, 0.05 |
| 22651 | SEL-166 | T | 1 | **main** | flake | flake | yes | 136, 161 | 3700 | 0.04, 0.04 |
| 22756 | DIAG-008 | T | 1 | unshared | flake | flake | yes | 385, 343 | 3565 | 0.11, 0.10 |
| 22809 | SEL-168R | B | 1 | **unshared** | branch | branch | yes | 19, 21 | 2479 | 0.01, 0.01 |
| 22934 | SEL-204 | B | 3 | **unshared** | branch | branch | yes | 453, 436 | 2648 | 0.17, 0.16 |

Per file:
- SEL-204's `test_sel014r_replay_overnight_chain.py` failed alone on the tip (both tries) and passed alone on the
  base. Its `test_sel054_identity_and_controls.py` and `test_sel184_...` passed alone on the tip: flakes. This is
  SEL-204's own RESULT (lines 38 to 45): test_sel014r was "this branch's", the other two were not.
- SEL-168R's red is `test_sel171_a_code_change_plans_the_tests_that_reach_it.py`: 8 to 9 s alone, red on the tip,
  green on the base. (The task text names `test_sel014r` for both. SEL-168R's own failed file is `test_sel171`.)
- Every base run that ran passed. No red in this window repeated alone on main's base.

## Predicted beside found

| | predicted (the task's Hypothesis) | found |
|---|---|---|
| of the reds run that were not the branch's class (DIAG-006 mechanisms T and G), classed main's or a flake | at least 3 in 4 | **8 of 9** (all 8 T: flake; G SEL-136: no class, its tip run passed the ceiling both times) |
| each pair of runs | under 10 minutes | **20 of 22 pairs** (median 162 s, longest that finished 453 s). The 2 over are SEL-136's 52-file runs, killed by the ceiling at 600 s (pair 604 and 607 s). |
| SEL-168R and SEL-204, today `unshared` | the branch's | **the branch's, on both tries, both** |
| **refuted if:** fewer than half the reds run give the same class on two tries | | **11 of 11** gave the same result twice (10 the same class, SEL-136 no class twice). Not refuted. |
| **refuted if:** the pair takes longer than a quarter of the red gate's own seconds at the median | quarter of the median red gate (2,648 s) = 662 s | **median pair 162 s** (0.044 of its gate; max 0.315, SEL-136 at the ceiling). Not refuted. |

## What it says

1. **Today's records class is wrong in 6 of the 10 blocks the runs classed.**
   - 4 are flakes the records called `unshared`, which is harmless: R42 treats them alike.
   - 2 are flakes the records called `main` (SEL-148, SEL-166). The other task's red that "explained" them was the
     same timing test failing under load in another gate.
   - 2 are the branch's own reds that the records called `unshared` (SEL-168R, SEL-204). R42 as amended by
     ADDENDUM 38 would have re-gated these for a whole gate (2,479 s and 2,648 s) before parking them.
2. **No main's red in this window.** This replay found no red that repeated alone on its base. SEL-163's main class
   (from another task's red) gave `main` twice here, and both were flakes. ADDENDUM 38's 15 main classes were in the
   other eight repositories, which this replay did not run (the task scopes it to seldon).
3. **The flakes are DIAG-006's mechanism T** (a bound in seconds or a race), all 8. One rerun alone agreed with a
   second rerun alone every time. Luo's warning (a flaky test with a low chance to flip needs more than a few
   reruns) is about deciding a test is NOT flaky. Here the reading that matters is the pass, and a pass alone on the
   failing tip is the flake label Luo reports Google using.
4. **A wide red is the ceiling's case.** SEL-136's 52 failed files (a gate whose subprocesses imported main's seldon,
   SEL-147) could not finish alone inside 600 s, so the class stays the records' (`branch`, correct there). A ceiling
   is what keeps that cost bounded.

## Limits of this replay

- It ran on 2026-12-10's machine, sibling repositories and Neo4j, against commits up to nine days old. A test that
  read a sibling's state then may read different state now. The two runs of a pair share today's environment, so
  the pair's comparison holds; whether the original red would have repeated in that day's environment is not known.
- Two tries per block is the task's design. It measures whether one pair agrees with the next, not the flake rate.
- seldon only, since 2026-12-01: 11 runnable blocks.
