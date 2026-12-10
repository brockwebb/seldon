# RESULT: SEL-214, a red merge gate runs its failed test files alone on the merged tip and on main's base, and the block's class is read from the pair

Task `fa7e3217`. Ruled in AD-034 ADDENDUM 40 (Amendment 40.1 of AD-034-R42). The register's amend record is pending
on the branch (`docs/decisions/register/pending/00001_a46fae6c3e89a163_seldon-ad-034-r42_amend.yaml`). ADDENDUM 01
(run your own checks) was read and followed; see `## Checks`.

Recall used: seldon:2026-12-06_SEL-163_a_red_at_the_merge_gate_whose_failing_file_is_red_on_main_s_base_or_in_RESULT, seldon:AD-034-R42, seldon:AD-034-R26

How these changed the approach:
- SEL-163's RESULT and R42 as amended gave the `red_class`/`r42_due` machinery this builds on, and its stop
  condition ("record that run as a `gate_run` on the base, which `red_class`'s base reading then classes"). That is
  why the base run is a `gate_run`, not a new event type.
- AD-034-R26 is why that `gate_run` uses a call site (`red_alone`) that every evidence reader skips.

## Hypothesis: not refuted

The replay ran each seldon red since 2026-12-01 alone on its tip and its base, twice.
`docs/evidence/red_run_alone/replay.md` has the table.

| | predicted | found |
|---|---|---|
| reds run that were not the branch's, classed main's or a flake | at least 3 in 4 | **8 of 9**. All 8 of DIAG-006's mechanism T came back as flakes. SEL-136 (G, 52 files) got no class: its tip run passed the 600 s ceiling on both tries. |
| each pair under 10 minutes | all | **20 of 22 pairs**. Median 162 s; the longest that finished took 453 s. SEL-136's two pairs were 604 and 607 s, cut off by the ceiling. |
| SEL-168R and SEL-204, classed `unshared` today | the branch's | **the branch's, on both tries, both** |
| refuted if under half give the same class on two tries | | **11 of 11 the same.** 10 got a class; SEL-136 got none both times. |
| refuted if the pair costs more than a quarter of the red gate's seconds at the median | quarter of 2,648 s = 662 s | **median pair 162 s**, 0.044 of its own gate |

What it found that the prediction did not say:
- **No red in the window repeated alone on main's base.** Every base run passed.
- **SEL-148 and SEL-166 are flakes, not main's.** The records class both `main` today. The "other task's red" that
  explained each was the same timing test failing under load in another gate.
- **6 of the 10 classed blocks were misclassed by the records.** 4 flakes were called `unshared`, 2 flakes were
  called `main`, and 2 of the branch's own reds were called `unshared`. Those 2 would have cost R42 a whole gate each
  (2,479 s and 2,648 s) before parking.

Limits:
- Today's machine and siblings ran commits up to nine days old.
- Two tries measure agreement, not a flake rate.
- seldon only, 11 runnable blocks.

## What changed

- **`dispatch.gate.red_alone`** (`gate_plan.load_red_alone`). It is `none` by default, or `{timeout_s,
  test_command}`, where `test_command` defaults to `dispatch.gate.test_command`. A project without the key records
  exactly what it did before.
- **`_merge`'s `red_shared`**, at both `regate_red` sites. When the key is declared and the gate named failed files:
  - `gate_plan.alone_pair` runs those files alone, at the merged tip and then at the base, under the pass lease's gate
    phase;
  - each run gets its own throwaway checkout (`run_alone`: a `git worktree add --detach` under a fresh
    `seldon-red-alone-*` temp directory, removed in a `finally`), never the primary and never the kept worktree;
  - each run is a `gate_run` at call site `red_alone`, with the load at its start and end;
  - `class_from_alone` reads the class:
    - `branch`: fails alone at the tip, and passes alone at the base or the base does not hold the file;
    - `main`: fails alone at both. `red_class`'s base reading names the base run as evidence and as `merge.main_red`;
    - `flake`: passes alone at the tip. One `gate_red_flake` record is written per test file.
  - The block records `merge.red_alone` (both runs) and `red_class.records_class` (what the records alone said).
  - A run past its ceiling, a run naming none of its files, or a commit git will not check out leaves the records'
    class. A red naming no file runs nothing and stays `unclassed`.
- **`gate_plan.runs(alone=False)`** leaves `red_alone` records out, so no evidence reader sees them:
  `passing_record`, `last_failed_files`, `scoped_seconds`, `escapes`, `by_week`, `go`, and `completion_gate`'s lookup.
  Only `red_class`'s base reading asks for them.
- **R42.** `R42_CLASSES` adds `flake`. What the round does with a flake is decided in ADDENDUM 40 section 3:
  - the block stands, and R42 re-gates it once, after main's next green reading, as it already did for `unshared`;
  - no retry inside the round (the task forbids retrying a red until it passes; F-027 item 2);
  - R26 is unchanged, and a pass alone is never a pass of the tip.

  A `branch` class from the pair is never re-gated.
- **`seldon gate alone FILES [--tip] [--base] [--timeout-s] [--json]`** gives a hand the same reading for any red.
  It writes no record.
- **Not changed:**
  - `gate_budget.history` and `_wall_per_test_second` read every `gate_run` directly, so they count `red_alone`
    runs. History counting a file that failed alone as a failure is correct. The wall ratio gets a few more scoped
    runs. I left both as they are: they are outside Touches, and neither is evidence.
  - No test's own wait or ceiling, R42's once-only rule, any whole-suite run on a base, or seldon's `seldon.yaml`.

**Files outside Touches** (the merge record will list them as `undeclared_writes`):
- `docs/design/AD-034_ADDENDUM_40_...md`, which step 3 requires;
- the pending register record.

## Tests

`tests/test_a_red_merge_gate_runs_its_failed_files_alone_on_the_tip_and_on_the_base.py`: 17 tests.
- 10 read planted records.
- 6 drive the dispatcher on a scaffold project with no slices. Its gate and alone commands read the tree: `docs/a.md`
  saying BREAK makes the branch's red, a RED test file makes main's red, and a `FLAKY` file fails only the whole gate.
- 1 drives `seldon gate alone`.

**Red first.** Before any code, all 16 failed:
- 16 failed in 40.22 s;
- `AttributeError: module 'seldon.core.gate_plan' has no attribute 'CALL_SITE_RED_ALONE'`, plus `alone_class` and
  `load_red_alone` absent.

(The CLI test was added with the CLI.)

**Green.** 17 passed (dotenv, `-n 4`, 27.91 s). Each case in step 2:
- the branch's red in a file it did not change is `branch` and not re-gated: the dispatcher test, which also checks
  that both throwaway checkouts are gone;
- `main` with the base run as `red_class`'s base-run evidence and `main_red`;
- a flake: the two runs are on the block, one `gate_red_flake` names the file, `passing_record` refuses the
  alone pass, and R42 re-gates once;
- no failed file: nothing runs, the class is `unclassed`, and no `red_alone` record is written;
- the ceiling: `timeout_s: 1` against `sleep 30`; the tip is `timeout`, the base is not run, and the class is the
  records' `unshared`;
- no key: no `red_alone` on the block and no record.

**Seams.**
- SEL-163's file, gate plan, gate call sites, scheduled gate, gate records, regate, deferred full tier, budgeted
  share, gate record, merge decision and R41 finish: 193 passed in 154.82 s (`-n 6`, dotenv).
- After the last code change, SEL-163's, gate plan, call sites, gate records, scheduled gate and regate: 94 passed in
  60.47 s.

**Not run:** the whole suite (the standards direct it).

## Checks

The Part's `check:` lines are list items with no `Acceptance:` label. This launch's release (`01179261`, SEL-211)
does not carry SEL-224 (`git merge-base --is-ancestor 5004e09d 01179261` exit 1), so the Stop gate reads none of them.
I ran each one myself, exactly as written, in this worktree after the last code commit (`908deee4`):

- `test -s docs/evidence/red_run_alone/replay.md`: exit 0.
- `python -m pytest tests/test_a_red_merge_gate_runs_its_failed_files_alone_on_the_tip_and_on_the_base.py -q`:
  exit 0 (17 passed in 54.55 s).

## The replay (step 4), as run

The run was checkpointed by block into `docs/evidence/red_run_alone/replay.jsonl`; a re-run skips the keys it holds.
- **Pilot, 3 blocks.** It found a tool bug (a relative log path that the recorder resolved inside the throwaway
  checkout). The row was discarded and re-run.
- **Kill and resume.** The full run was killed during block 9, because oldest-first would not reach SEL-168R and
  SEL-204 inside the ceiling. A `--newest-first` resume with the remaining wall time skipped the 8 held keys and ran
  6. The killed block's checkout was removed by hand.
- **Inside the ceilings.** About 83 minutes of the 90-minute wall ceiling; no missing commits.
- **Machine load.** The 1-minute load was 60 to 85 throughout, with other repositories' gates running.
- **No SIGKILL test of the tool.** The checkpointed-runs skill asks for one; it was not written. The live kill and
  resume above is the only evidence that resume works.

## The number to watch after this lands

1. **`regate_red` blocks classed `unshared`, per week.**
   - Baseline: today's records class 8 of seldon's 11 runnable reds since 12-01 as `unshared`, about 6 a week.
   - Once the key is on, `unshared` remains only where the pair gave no class: a ceiling hit, a run that named none
     of the files, or a commit git would not check out.
   - Read it as `merge.red_class.class` on `merge_blocked` finishes, beside `merge.red_alone`.
2. **Hours from a block to its class.**
   - Today the records give a class at once, but a wrong `unshared` or `main` is settled only by R42's re-gate after
     main's next full pass. In seldon that pass is the scheduled run, due every 86,400 s.
   - With the key on, the class arrives with the block, 162 s later at the median.
   - Also count `gate_red_flake` records per test file. That is factory's register key.

## Switching it on (a separate change, after a promoted release carries this code)

Until then, a running release refuses the unknown `dispatch.gate` key and every pass dies (SEL-174R ADDENDUM 02).
After the promotion, the next seldon check-in adds this under `dispatch.gate:` in seldon's `seldon.yaml`:

```yaml
    # SEL-214 (AD-034 ADDENDUM 40): a red merge gate's failed files run alone on the merged tip and on main's base before
    # the block; the class is read from the pair. 300 s per run: the replay's slowest finished run was 247 s under load
    # 60 to 85, and a worst pair of 600 s stays inside a quarter of the median red gate (662 s). test_command defaults
    # to test_command above.
    red_alone:
      timeout_s: 300
```

## Spend

Estimate 0.6M tokens. At Part A's `part_complete`, 251,721 tokens and 6,628 s of wall time: 0.42 of the estimate.
Most of the wall time was the replay's runs (about 83 minutes).

**Failure class:** kind:merge_blocked:regate_red | seen before: 53 | cause: the key names the gate's outcome and not a cause; a red was classed from the records alone, never from a run, so the branch's own red in a file it did not change was `unshared` and a red that does not repeat alone looked like main's | change: catches its effects (the class now comes from the failed files run alone on the tip and on the base, where a project declares `dispatch.gate.red_alone`) | sfv: none
