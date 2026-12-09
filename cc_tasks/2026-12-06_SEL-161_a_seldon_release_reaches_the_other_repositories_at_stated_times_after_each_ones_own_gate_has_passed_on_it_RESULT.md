# RESULT: SEL-161, a seldon release reaches the other repositories at stated times, after each one's own gate has passed on it

**Task:** SEL-161 (`b7498272`). **Answers:** seldon:2026-12-05_filing_from_factory_sel_146_removed_a_parameter_factory_s_merge_gate_t
(factory's filing about SEL-146; this builds the filing's second shape).
**Branch:** `worktree-lazy-coalescing-crane`, forked from main at `03fa52ad`. **Commits:** `2fb1b0b7` (code, tests,
`seldon.yaml`, step 1), `ab4a2a59` (prior-art verify record), `d968dc76` (AD-037 ADDENDUM 14 and its five register
records), and this RESULT.
**Addenda:** none (`ls cc_tasks/ | grep 2026-12-06_SEL-161` lists the base task only).

Recall used: seldon:2026-12-03_SEL-114_a_dispatcher_process_runs_one_promoted_release_of_seldon_from_start_to_finish_and_a_finished_task_whose_supervisor_died_is_landed_by_the_next_pass_RESULT, seldon:2026-12-06_SEL-157_after_action_on_2026_12_01_to_12_06_what_went_wrong_in_what_order_what_fixed_it_and_how_a_fix_reaches_the_front_of_the_queue_RESULT, seldon:AD-034-R38, seldon:AD-034-R18

- SEL-114's RESULT gave the shape to extend: releases, `current`, `repin()` and the smoke.
- SEL-157's report gave the numbers (section 6) and the 78 roll-backs whose cause had not been read.
- AD-034-R38 (the scheduled run on main) is where the trial runs. It shares that run's scratch checkout and lock.
- AD-034-R18 is why the trial runs only after the filing lock is released.
- SEL-146's RESULT, AD-034-R26 and the superseded SEL-157 branch did not change the approach.

Spend: 259,008 tokens at Part A's boundary (`seldon dispatch part-complete --part A`, wall 5,120 s), against the
0.9M estimate.

## What changed

1. **One release link per consumer, AD-037-R33.** A gated repository gets its own release link:
   `~/.seldon/releases/consumers/<its path>`. A gated repository is a registered one that declares
   `dispatch.gate_command`, other than seldon's own checkout.
   - **First pin.** Seldon's pass pins each gated repository that has no link yet to the release it runs now. It does
     this before it moves `current`, and writes a `release_pinned` record with `by: first`.
   - **What `repin()` runs.** A named `SELDON_RELEASE` wins. Otherwise it takes the link of the nearest directory at
     or above where the process started. Otherwise it takes `current`. A dispatcher job starts in its own repository
     (`cd "$REPO" && seldon dispatch once`), and a worktree sits under its repository, so both find the link.
   - **Followers.** A repository with no declared gate has no link and follows `current`, as before. The smoke at
     promotion now runs in seldon and in these followers only.
   - **Retention.** A release that any link, or any link's previous, names is never pruned.
2. **The trial at stated times, AD-037-R34.** A pinned consumer's own pass checks for a trial after the scheduled-gate
   step, under the same conditions: no claim, no lane session, outside the filing lock. A trial runs when all three
   hold:
   - the consumer's link is not `current`;
   - a slot in `release.rollout_at_utc` has passed;
   - this slot has not been tried yet.

   The trial runs `dispatch status` under `current`. It then runs the consumer's declared gate on its main's head, in
   the scratch checkout the scheduled run uses and under the same lock, with the candidate first on `PYTHONPATH`.
   - **On a pass:** the link moves to the candidate (`release_pinned`, `by: trial`).
   - **On a fail:** the link stays, and one `release_trial` record names `failed_files`, the seldon `commits` in the
     candidate, `main`, `log_path` and `last_line`. The operator is notified once.
   - **Records:** a trial writes no `gate_run`, so a red trial never closes the consumer's main (R39). A busy lock
     leaves the trial to the next pass and records nothing.
3. **AD-037-R35.** A pinned consumer whose `dispatch:` block its own release cannot read moves to `current`, because
   its main already asks for a newer seldon. Without this, every one of its passes would refuse and it would never
   reach a trial.
4. **By hand.** `seldon release promote <sha> --repository <name>` and `seldon release rollback --repository <name>`
   are new. `seldon release promote <sha>` and `seldon release rollback` without the option still move `current`,
   unchanged. `seldon release status` prints, for each repository, `pinned to <sha>` or `follows current`.
5. **Configuration.** `seldon.yaml` now holds `release.rollout_at_utc: ["00:00", "06:00", "12:00", "18:00"]`, with
   its reason written beside it:
   - Before this change, there were 8.7 to 10 moves a day.
   - Four slots cap a consumer at four moves a day.
   - The slowest gate (hazbrief-mcp, p90 4,410 s) ends well inside six hours.
   - A seldon fix reaches a consumer within six hours, or at once by hand.

   It is a top-level `release:` key, as SEL-127's `keep` is, so the release running when this merges reads past it.
6. **The 78 roll-backs** (114 by now) were `tests/test_sel114_promotion.py` running `seldon release rollback` without
   `--checkout`. Each run recorded into the store of the checkout running the tests, which is seldon's real one.
   - None of the 228 shas they name is a seldon commit.
   - No real roll-back has happened.
   - The test now names `--checkout` and asserts that its record lands in the stand-in checkout's store
     (`docs/evidence/sel161/observed.md` section 4).
7. **AD-037 ADDENDUM 14** holds R33 to R35 and amends R26 and R27. The register records (R33 to R35 accepted, R26 and
   R27 amended) are pending under `docs/decisions/register/pending/`. `seldon decision check` reports the register
   clean. `seldon prior-art verify --no-record` on the AD-037 family passed.

## Promotions a day, before and expected after

| | before (`release_promoted`, seldon's store) | expected after |
|---|---|---|
| seldon itself | every package merge: 54 in 6.2 days (about 8.7 a day; 10 a day in the after-action's 3.75-day window) | unchanged: seldon runs its own head |
| followers (squiddy, ai-readiness-kg, arnold) | same 8.7 to 10 a day | unchanged (the stop condition) |
| pinned (factory, critical-thinking-ai, hazbrief-mcp, aacps-ai-policy) | same 8.7 to 10 a day, no test of theirs run first | at most 4 a day each, and only after their own gate passed on the candidate; a red trial keeps them where they are |

**How to measure it.**
- Count `release_pinned` records with `by: trial` per repository per day. The red trials the change absorbed are the
  `release_trial` records with `outcome: fail`.
- The second number is consumer merge gates red within 2 hours of a move. It was 7 at factory on 12-05. The
  prediction for a pinned repository is 0 caused by seldon.

## The consumers and the gate each runs

| repository | after this merges | gate its trial runs | measured full gate (median / p90) |
|---|---|---|---|
| factory | pinned | `/opt/anaconda3/bin/python -m pytest tests/ -q -p no:cacheprovider` | 489 / 896 s |
| critical-thinking-ai | pinned | `/Users/brock/GitHub/squiddy/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider` | 1,047 / 1,484 s |
| hazbrief-mcp | pinned | its `uv run pytest ... && uv run ruff ...` (timeout 7,200 s) | 3,561 / 4,410 s |
| aacps-ai-policy | pinned | squiddy's venv `python -m pytest tests/ ...` | 2 s |
| squiddy | follows `current` | none declared | — |
| ai-readiness-kg | follows `current` | none declared | — |
| arnold | follows `current` (dispatch disabled) | none declared | — |
| seldon | its own head | (its merge gate, as before) | — |
| icsp_notebook | not a dispatcher | — | — |

**How it switches on.** It needs two promotions after the merge. Nobody has to do anything.
1. The merge's own pass ends (R29). Seldon's next pass still runs the old release, so the old promotion moves
   everyone to this release, as today.
2. At the next seldon merge that touches the package, seldon's pass runs this release. It pins the four gated
   consumers to this release, then moves `current`.
3. From then on, each pinned consumer moves at its own stated times, after its own gate.

## What factory, squiddy and critical-thinking-ai must declare

- **factory: nothing.** It already declares `dispatch.gate_command`, so it is pinned at step 2 above. Its trial runs
  its full gate under its own `worktree_links`.
- **critical-thinking-ai: nothing.** The same applies.
- **squiddy: `dispatch.gate_command`, if it wants to be pinned.** Until then it follows `current`, as the task's stop
  condition says. The missing piece is named below as a proposed task. The trial needs nothing else from squiddy: it
  uses the scheduled run's defaults for the scratch checkout.

## Stop condition

squiddy, ai-readiness-kg and arnold declare no gate that can run outside their dispatcher, so they stay on promotion
at merge. Proposed task, not filed: **"squiddy (and ai-readiness-kg) declare `dispatch.gate_command` so their own
gate runs on each seldon candidate before they move (AD-037-R34)"**. squiddy has 13 test files that import seldon
and ai-readiness-kg has 26 (`observed.md` section 2); both have more seldon-facing tests than factory.

## Checks

- `python -m pytest tests/test_sel161_a_release_is_promoted_after_the_consumers_gate.py`: 14 passed. The red run is
  in `docs/evidence/sel161/red_run.txt`: 13 failed before the code existed, on missing functions; the wiring test was
  added after.
- The planted control in the failing-trial test: the same gate, in the same scratch checkout, passes under the
  consumer's own release. So the red comes from the candidate.
- Touched files, `-n 6`, with the primary `.env` loaded: 166 passed in 864 s, `EXIT=0`. The files run were:
  - `tests/test_sel161_a_release_is_promoted_after_the_consumers_gate.py`, `tests/test_sel114_promotion.py`,
    `tests/test_sel127_release_pass.py` and `tests/test_sel176_an_unreadable_config_value_does_not_stop_promotion.py`;
  - `tests/test_sel055_scheduled_gate.py`, `tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py` and
    `tests/test_sel174_the_merge_gate_runs_a_budgeted_share.py`;
  - `tests/test_review001_fixes.py`, `tests/test_sel062_part_b.py`, `tests/test_sel070_part_a.py` and
    `tests/test_dispatch_serial_transcript.py`.

  Earlier runs on the same code also passed these:
  - `tests/test_sel114_release_pin.py`, `tests/test_sel114_supervisor_lost.py`, `tests/test_sel041_gate_plan.py` and
    `tests/test_sel041_gate_call_sites.py` (148 passed with the release tests);
  - `tests/test_pa002_release_resolve.py` and `tests/test_sel064_release_sealed.py` (37 passed, 1 skipped).
- `seldon decision check`: register clean. `seldon prior-art verify --no-record` on the AD-037 family: PASS.
- **Not run:** the whole suite. The task's Spend line planned a 36-minute whole-suite gate inside the session, but the
  standing rule (`~/GitHub/CLAUDE.md` section 5) is that the merge gate selects and runs it. This change touches
  `seldon/` and `seldon.yaml`, so the dispatcher's gate is the full tier.

## Not done, and follow-ups

- **A consumer session's own `pytest` still imports the editable install**, which is seldon's live checkout. A session
  carries no `PYTHONPATH` (AD-037-R14). The merge gate and every `seldon` call run the link; the session's
  in-session tests do not. Proposed: give a consumer session `PYTHONPATH=<its launch release>` (amends AD-037-R14 for
  consumers only).
- **factory's first shape is not built:** a grep of the consumers' code for a removed name before a seldon merge.
  The trial now catches that red before a consumer moves.
- **The squiddy and ai-readiness-kg declarations** are the proposed task in the stop condition above.
- **Trial cost:** a pinned consumer's pass is held for the length of its gate, at most four times a day and only when
  there is a new candidate. For hazbrief-mcp that is about an hour, about as long as its scheduled run.
- No promotion or pin was made by hand, and no other repository was edited.

## For factory

(Filed from this section by `seldon cc return ... --to factory --answers seldon:2026-12-05_filing_from_factory_sel_146_removed_a_parameter_factory_s_merge_gate_t`
as factory FAC-343, task `ab9cd8b7`, completed at filing: nothing to build. Filing `d5747148` stays open until this
task merges, AD-036-R17.)

**Nothing to build:** factory already declares `dispatch.gate_command`, which is all a pinned consumer needs.

From the second seldon package promotion after this merges, factory runs its own pinned release, and that release
moves only when factory's own full gate passes on the candidate at 00:00, 06:00, 12:00 or 18:00 UTC.
- `seldon release status`, run in seldon's checkout, shows factory as `pinned to <sha>`.
- A red trial leaves factory where it was, writes one `release_trial` record in factory's store naming the failed
  test files and the seldon commits, and notifies once.
- To move at once, by hand, run in seldon's checkout:
  `cd /Users/brock/GitHub/seldon && python -m seldon release promote <sha> --repository factory`.

To go back one release:
`cd /Users/brock/GitHub/seldon && python -m seldon release rollback --repository factory`.
