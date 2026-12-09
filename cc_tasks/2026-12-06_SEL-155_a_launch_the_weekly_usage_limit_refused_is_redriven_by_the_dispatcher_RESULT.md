# RESULT: SEL-155, a launch the weekly usage limit refused is redriven at its reset, and nothing is launched into a refused limit

Answers filing `b274a116`
(`cc_tasks/2026-12-05_filing_from_factory_a_launch_the_weekly_usage_limit_refuses_is_blocked_and_nothing_relaunches_it_at_the_reset.md`).
Ruled in AD-038 ADDENDUM 26 (AD-038-R53, R54).
Returned to factory as FAC-340 (`69fb0fe8`, `factory/cc_tasks/2026-12-09_FAC-340_a_launch_the_weekly_usage_limit_refused_is_redriven_by_the_dispatcher.md`).
The first launch filed it with `seldon cc return`. It is still in factory's tree, so this launch did not file it again.
It runs after seldon:6da00a59, and the filing closes at the merge.

Recall used: seldon:AD-034-R21, seldon:AD-038-R2, seldon:2026-12-06_SEL-154_sel_149_s_bounded_lock_test_is_reproduced_alone_on_main_and_on_sel_145_RESULT

- AD-034-R21: the new stop is a *timed* reason (`TIMED_REASONS`), kept beside SEL-040's *probed* one, and out of
  SEL-040's resume count.
- AD-038-R2: adding a reason is a ruling, so it is recorded as R53.
- SEL-154: a timing-bound red is reproduced alone on main and on the branch before anything is changed. That is how
  this launch found that the first gate's red came from this branch, and why.

## This launch: a redrive after the first launch's `regate_red`

The first launch (kept branch `worktree-robust-sprouting-sphinx`, issue `c9463b39`) finished green. Its merge gate
then failed one test:
`tests/test_sel098_optimistic_launch.py::test_two_undeclared_tasks_launch_together_under_optimistic_and_both_merge`,
`not settled after 90 s`. This launch:

1. **Ported the work onto main by cherry-pick.** Since the first launch, SEL-205 had moved the finish cascade into
   `seldon/core/finish_rule.py:classify_finish`. The usage-limit step is now step 5a of that cascade. It is a fourth
   lazy reader, `usage_limit()`, asked only for a non-zero exit, after the andon and before SEL-040's interruption
   reading: the same position it had inline. `finish_session` passes the reader. When the rule returns
   `usage_limit`, `finish_session` records the refusal for every dispatcher. The rule still imports only the
   standard library, and `FR.USAGE_LIMIT == UL.USAGE_LIMIT` is pinned in its tests.
2. **Found the red's cause, which was this branch.** Run alone and interleaved with main, the branch's test took 62
   to 107 s against main's 53 to 72 s, and the pass lease was held 22.5 to 26.1 s against 19.3 to 20.2 s.
   cProfile placed the difference in `decisions.Register._verify_pending`: 14.6 s and 2,875 YAML parses, against 0
   on main. The SEL-155 code itself costs 0.02 s (the hold) and 0.04 s (the parallel pass's redrive).
   - The branch's two pending decision records (R53, R54) made `_verify_pending` parse the whole register chain a
     second time on every register read.
   - The dispatcher reads the register at every config load (`qc.parallel_records`), in the pass and in each
     supervisor.
   - Under the gate's load, that held b's post-merge round past the 90 s bound.
   - Every branch that files a decision record paid the same cost.
   Full record: `docs/evidence/usage_limit_stop/first_gate_red_cause.md`.
3. **Fixed the cause.** `Register.verify` now reads the chain once (`_read_chain`), and both checks use that read.
   The findings are unchanged. The red test is
   `tests/test_loop001_register_seq.py::test_verify_on_a_branch_with_a_pending_record_reads_each_chain_file_once`.
   Before the fix each chain file was read twice (`docs/evidence/usage_limit_stop/register_double_parse_red.txt`).
   - **Hypothesis, stated before the run:** `_verify_pending` drops under 0.5 s and the pass returns to main's range.
     It is refuted if the pass stays at 22 s or more.
   - **Result:** `_verify_pending` took 0.08 s and `verify` 17.7 s (main 20.0 s). In interleaved runs the pass lease
     was held 14.2 to 18.3 s (main 14.2 to 17.1 s) and the test took 37.1 to 50.3 s (main 36.9 to 47.5 s).
4. **Brought the addendum up to date.** Its Code line names `finish_rule.classify_finish`, and its Tests line counts the
   rule's 3 tests. The records hash the whole note, so the stale R53 and R54 records were removed and filed again
   after the recorded verify.

## What changed (both launches)

- **The reading** (`seldon/core/usage_limit.py`, new).
  - `read_stream` takes the newest `rate_limit_event` whose `rate_limit_info.status` is `rejected`, with its
    `rateLimitType` and `resetsAt` (as ISO UTC).
  - It never reads `overageStatus`, which reads `rejected` on an `allowed_warning` event too (SEL-147's log, line 52).
  - `classify` returns the limit only for a session that exited non-zero, had no served model, no model turn and no
    committed RESULT, and carried a reset time.
- **The finish** (`finish_rule.classify_finish` step 5a; `dispatch_worktree.finish_session`).
  - A refused launch is finished `usage_limit`: its outcome, its `failure`, and a block reason such as
    `usage_limit: seven_day refused until 2026-12-05T02:00:00Z`.
  - The limit is recorded on the finish as `usage_limit`, and `usage_limit` is in `OUTCOMES`.
- **The redrive** (`seldon/core/redrive.py`).
  - `usage_limit` joins `AUTO_REDRIVE_REASONS`, and the new `TIMED_REASONS`.
  - It is redriven only once `UL.due` says the finish's `resets_at` has come, and once per stop.
  - `session_failed` stays out of the set.
- **Not a resume** (`interruption.resume_plan`).
  - A usage-limit finish does not count toward AD-034-R22's two resumes.
  - When the refused launch was itself a resume, the launch after the reset still resumes the interrupted session's
    kept tree.
- **The hold** (`dispatch._usage_limit_holds`). It runs before any launch, in the serial pass, the parallel pass and
  the coordination lane (`dispatch_lane.py`). While a refused limit's reset is ahead, the pass:
  - prints the limit;
  - records `refused`, `outcome_detail: usage_limit`, and a `usage_limit` field in `.seldon/dispatch_last_pass.json`;
  - launches nothing.

  A record that cannot be read holds nothing, and is printed on every pass.
- **Erratum found on the way.** The parallel pass ran no automatic redrive, because only the serial `_pass` called
  `_auto_redrive`. seldon has run the parallel pass since SEL-181, so its own interruptions, outages and satisfied
  waits were not answered automatically there. `pass_parallel` now calls it at the serial pass's point.
- **The register** (`seldon/core/decisions.py`, this launch). The chain is read once per `verify`.

## Step 5: where every dispatcher reads the refusal, and why

The record is `usage_limit.json`, in the parent of the model registry's `refresh.holds_dir`. On this machine that is
`~/.local/share/seldon/usage_limit.json`.

- Every repository's dispatcher launches the one CLI, installed under `~/.local/share/seldon/claude-cli/`, under one
  account. So a refusal is a fact about the machine.
- Every dispatcher already reads that directory for its run holds (AD-035-R13).
- The path derives from configuration (`holds_dir`), so a test's models home isolates it.
- It is not in a repository's `.seldon/`, which the other repositories do not read.
- It is not in the event store, because the hold is a standing condition (DN-006 decision 7).
- It is written atomically. A newer refusal replaces it, unless one still in force resets later.

## Tests

- `tests/test_usage_limit_stop_is_redriven_at_its_reset.py`: 10 tests.
  - Its fixture is SEL-147's real refused launch, cut by `docs/evidence/usage_limit_stop/cut_fixture.py`.
  - It failed 9 tests on the base (`docs/evidence/usage_limit_stop/red_before_fix.txt`).
- `tests/test_finish_rule.py`: 3 new rule tests (the outcome and its record; asked after the andon and never for a
  zero exit; a failure with no limit goes on to the interruption reading). It also has the name pin, and one updated
  ask-order assertion.
- `tests/test_loop001_register_seq.py`: 1 new test, red before the register fix.
- The neighbouring run at `-n 6`, through dotenv, is given in the next section.
- **Not run:** the whole suite. The standards leave that to the merge gate.

## Neighbouring run

**250 passed in 298 s** (`-n 6`, through dotenv, on commit `313c77d7`). The 17 files:

- this task's own file, `test_finish_rule.py`, `test_loop001_register_seq.py`;
- `test_sel098_optimistic_launch.py`, whole, including the test that failed the first gate;
- `test_dispatch_launch.py`, `test_sel040_interrupted_session_resumed.py`, `test_friction001_redrive.py`;
- `test_dispatch_parallel.py`, `test_dispatch_serial_transcript.py` (which holds the serial pass byte for byte);
- `test_premise_wait_releases_parallel_slot.py`, `test_sel113_held_to_one_lane.py`, `test_sel054_launch_path.py`;
- `test_return_prefix_skips_coordination_lane.py`, `test_sel062_part_b.py`, `test_friction001_reconcile.py`;
- `test_sel042_verify_pending_and_name_limit.py`, `test_decision_register.py`.

The failing test was also run alone 3 times on this branch before the register fix (all passed, in 84 to 107 s).

## The addendum and its verify

- `docs/design/AD-038_ADDENDUM_26_a_launch_the_usage_limit_refused_is_redriven_at_its_reset.md`.
- **Internal prior art:** SEL-040 / AD-034-R21; squiddy DN-042 ADDENDUM 01's quota pause; factory DN-004's reading
  of `rate_limit_event` (read, not adopted).
- **External prior art:** RFC 6585 section 4 and RFC 9110 section 10.2.3, cited from memory (Network `none`). The
  library arm's search found no HTTP retry specification. Its receipts are in the note.
- **Verify:** `seldon prior-art verify` on the AD-038 family passed, with ledger event `1e179a46`. Every receipt of
  the base and its 26 addenda passed (`docs/evidence/usage_limit_stop/verify_ad038_family.txt`).
- **Decision records:** two accepts, R53 and R54, in `docs/decisions/register/pending/`, filed after the verify.
- **Files outside the Touches line** (Touches is the concurrency declaration, so each is named here):
  - `seldon/core/usage_limit.py` (new);
  - `seldon/core/interruption.py`;
  - `seldon/core/finish_rule.py`;
  - `seldon/core/decisions.py`;
  - `seldon/commands/dispatch_lane.py`;
  - `tests/fixtures/usage_limit_stop/`;
  - `tests/test_finish_rule.py`;
  - `tests/test_loop001_register_seq.py`.

## Not done, on purpose

- No task blocked on 2026-12-05 was redriven or reclassed (What NOT to do).
- The spend ceiling, the band and the resume count are unchanged.
- `Register.events()` still parses the chain a second time after `verify()`, as it does on main. This launch removed
  only the parse that a pending record added.

## Spend

Estimate 0.6M tokens.

- **This launch**, at Part A's `part_complete`: 191,858 tokens and 3,649 s of wall time. Most of the wall time went
  to timing the sel098 test. The recorded AD-038 verify took about 4 minutes.
- **The first launch**, at its `part_complete`: 259,252 tokens and 3,458 s.
- **Together:** 451,110 tokens, 0.75 of the estimate.

## For factory

FAC-340 carries the kit's decisions on the filing's points 1 and 2. They are unchanged by this launch.

0. Before acting on them, check that the code is merged: `grep -q "def in_force" ../seldon/seldon/core/usage_limit.py`.
   That checks a function name, never a commit sha, because the dispatcher rebases.
1. A `usage_limit` block is the account's stop. The dispatcher redrives it at `resets_at` (`dispatch_redrive` with
   `stop_reason: usage_limit`, `automatic: true`). An episode such a redrive ends is ended by the machine, not by a
   hand.
2. While the newest refusal's reset is ahead, every dispatcher on the machine holds new launches, factory's lane
   included. The pass records `outcome: refused`, `outcome_detail: usage_limit`.
3. New since FAC-340 was filed: a branch holding pending decision records no longer pays a second register parse on
   every config load (`decisions.Register.verify`). Factory's dispatcher reads seldon's code, so its passes on such
   branches get the same saving.
