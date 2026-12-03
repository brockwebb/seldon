# RESULT: SEL-114, a dispatcher process runs one promoted release of seldon from start to finish, and a finished task whose supervisor died is landed by the next pass

**This task's own merge moves the live checkout under processes that are not yet pinned.** Before the dispatcher
merges it, let factory's live supervisors finish. After the merge, remove the stop once a release is promoted.
Recipe for the coordinator:

1. In a shell, before the merge: `touch /Users/brock/GitHub/factory/.seldon/DISPATCH_STOP`. Then wait until
   `cd /Users/brock/GitHub/factory && seldon dispatch status` shows no live worktree lease.
2. After the merge, wait for seldon's next pass (300 s or less). Then run
   `cd /Users/brock/GitHub/seldon && python -m seldon release status`. It must print a `current:` sha. A `HELD:` line
   instead names the repository whose smoke failed and its last line.
3. Then: `rm /Users/brock/GitHub/factory/.seldon/DISPATCH_STOP`.

No plist, wrapper, `launchctl` or reinstall is needed, and nothing changes in any consumer repository.

**Task:** SEL-114. **Answers:** seldon:2026-12-02_filing_from_factory_a_running_supervisor_imports_seldons_live_checkout_and_a_merge_to_seldon_main_kills_it_at_its_own_merge (filing `1d8927b5`).
**Branch:** `worktree-hidden-mixing-widget`, based on main at `e6cfb77b`. **Commits:** `cb916861` (Part A),
`04174438` and `b4327c84` (Part B), `f80fbd72` (Part C), and this RESULT.
**Addenda:** none (`ls cc_tasks/ | grep 2026-12-03_SEL-114` lists the base task only).

Recall used: squiddy:R-348, squiddy:2026-12-01_SQ-167_a_kit_pass_that_passes_every_test_is_recorded_fail_when_seldon_merges_during_it_the_cause_is_counted_and_fixed_from_sq069s_design_RESULT, seldon:AD-037-R14, seldon:AD-037-R18, seldon:AD-034-R5

- R-348 and SQ-167 gave the release its form: a `git clone --shared` at one commit, first on `PYTHONPATH`. They also
  gave the post-exec assertion, modelled on `_assert_imports_environment`.
- AD-037-R14 is why `python -m seldon` is never repinned and a session never gets `PYTHONPATH`.
- AD-037-R18 is why the launch record and the lease now name their `release`.
- AD-034-R5 is why Part C hands the branch to the unchanged merge round instead of merging some other way.
- AD-038-R3, AD-034-R6, SEL-097 and SEL-098 did not change the approach.

Spend: 322,947 tokens at Part C's boundary (`seldon dispatch part-complete --part C`, wall 4,013 s), against the 1.5M
estimate. Part A's boundary read 202,753 and Part B's 259,714. The stop rule (stop after Part B past 1.1M) did not
apply.

## The premise settled first

`PYTHONPATH=<clone> /opt/anaconda3/bin/python -P -c "import seldon; print(seldon.__file__)"` printed the clone's path,
with `-P` and without it. Without `PYTHONPATH` it printed the editable install's `/Users/brock/GitHub/seldon`. So
`PYTHONPATH` beats the editable install, and the build went ahead.

## Part A: one release per process

- **The reproduction:** `tests/test_sel114_release_pin.py`. Red run: `docs/evidence/sel114/red_run_before_fix.txt`.
  - It uses a two-module package shaped like `events`/`reconcile`. A child imports `events` and waits. The test
    commits a change that adds a name to `events` and makes `reconcile` import it.
  - The planted control (started with `PYTHONPATH` at the checkout, as supervisors were) dies with
    `ImportError: cannot import name 'B'`.
  - A child started through the release pin exits 0 and prints the commit it started with.
  - A second child, started after a promotion, prints the new commit.
- **`seldon/release.py`** (standard library only, no other seldon import):
  - `build` clones with `--shared --no-checkout` into a temporary directory under the home. It checks out the sha
    detached, writes `RELEASE.json`, compiles the bytecode (a read-only tree cannot cache it), removes write
    permission, and only then renames the directory to `<home>/<sha>`.
  - `current` and `previous` are symbolic links. `promote` and `rollback` move them with `os.replace`.
- **`repin()`** runs from `seldon.cli.LazyGroup.main` when `args` is None. That is the console script; click's runner
  passes arguments and is not touched.
  - It acts only when `__main__` has no spec and `argv[0]` is `seldon`, so `python -m seldon` and pytest are
    excluded.
  - It skips a process that already has `SELDON_RELEASE_PINNED` set.
  - It takes the release `SELDON_RELEASE` names, or else `current`, and `execve`s `python -P -m seldon <args>` with
    the release first on `PYTHONPATH`. The new process asserts its `seldon.__file__` is under the release, and exits 2
    naming both paths if not.
  - With no release, it prints `release: unpinned (<why>)`.
  - A broken `current` (a link to something that is not a release) is treated as unpinned and named. A dispatcher
    that runs nothing would be worse.
- **What a pass hands on:**
  - `supervisor_env` puts the release root first on the supervisor's path and adds `SELDON_RELEASE` and
    `SELDON_RELEASE_PINNED`.
  - The worktree lease, the in-place pass lease and `dispatch_launched` carry `release: <sha>`. They carry it only
    when the pass runs a release, so before the first promotion every record is as before. The serial transcript
    test passes unchanged.
  - Each hook line becomes `env PYTHONPATH=<release root> <python> -P -m seldon dispatch <sub> ...`.
  - The session's environment (`_session_env`, used by `_run`) drops `PYTHONPATH` and the pin markers and sets
    `SELDON_RELEASE`. Before this task, a supervisor's session inherited `PYTHONPATH=<primary checkout>`. So a seldon
    worktree's bare `pytest` imported main's code (the "worktree hooks run main code" trap). That leak is closed too.
- **Checkout data:** `docs/evidence/sel114/checkout_readers.md` lists every site. The grep finds 42; the task said 43.
  - Four sites read the source checkout recorded in `RELEASE.json`: `models.models_home`, `qc.SELDON_ROOT`,
    `adopt._kit_dir` and `ontology._seldon_repo_dir`.
  - The other 38 read the package's own files.
  - A test runs the four from a copy of the package that has a `RELEASE.json`.
- **Step 6:** a test greps `seldon/` for `REL.current`, `REL.resolve` or `release.current` outside the two release
  modules. It finds none.

## Part B: build, then promote; the switch-over

- **`seldon/commands/release.py`, `promote_if_due`:**
  - It runs from `dispatch once` through `_release_step`, under the pass lease and before the filing guard and any
    launch.
  - It runs only when the project is the checkout the running code comes from.
  - It compares the branch's newest commit touching `seldon/` or `pyproject.toml` with `current`. When they differ:
    build, then `release_built`, then smoke, then `release_promoted` (`from`, `to`). On a failure it writes
    `release_held` (the repository, its last line and exit, the `current` kept) and sends one notification.
  - A held candidate is not smoked again by a pass. A fix is a new commit, or `seldon release promote <sha>` by hand.
- **The smoke:** import every module of the package under the candidate in one process, then run
  `dispatch status` in each repository of the one list (`seldon.yaml` `prior_art.internal_roots_from`, which is
  factory's `portfolio.repositories`).
  - A repository whose `seldon.yaml` has no `dispatch:` block is skipped and named. Measured: icsp_notebook exits 1 on
    `dispatch status` for exactly that reason (`docs/evidence/sel114/status_probe.txt`). Without the skip, every
    candidate would be held forever. This is a grounded narrowing of "every registered repository" to the ones where
    a dispatcher runs seldon.
- **Measured on this branch, nothing promoted:**
  - The smoke was run for real, against all nine registered repositories, with a releases home under `/tmp`
    (`docs/evidence/sel114/promotion_probe.txt`).
  - The build took 1.3 s and 79 MB.
  - The smoke passed in 191 s: 8 repositories ran and icsp_notebook was skipped.
  - Each `dispatch status` took 6 to 24 s and left every tree unchanged.
- **`SMOKE_TIMEOUT_S = 300`** is a named constant with that basis beside it. It is deliberately not a `seldon.yaml`
  key: a key that the pass merging this task does not know would stop that very pass at its sweep (the 11-29 case).
  It can move to config after the first promotion.
- **`release_unpinned`** is a standing condition, written once per distinct reason. Its state file sits beside the
  lease, and a pass that runs a release clears it. This departs from the task's "a pass also writes one
  `release_unpinned` event". Read literally, every consumer pass would commit one event every 300 s while promotion
  is held, which DN-006 ADDENDUM_03 forbids ("the poll logging its own silence").
- **After its own merge** (`sweep_after_merge`, `own_code_moved`): when the merge changed `seldon/`,
  `pyproject.toml` or `seldon.yaml` in the checkout the running code comes from, the pass records and pushes and
  prints that the sweep is the next pass's.
  - The test reproduces 11-29 with a `dispatch.stations` key the code does not know. The planted control, a merge of
    a doc file, still sweeps and raises `DispatchConfigError`.
  - The test's key is `sel114_a_key_only_the_merged_code_knows`, because 11-29's `premise_wait_timeout_s` is known
    by today's code.
- **The commands:** `seldon release status | build | promote <sha> | rollback`.
  - `status` prints `current`, `previous`, the newest package commit, any held candidate, and each live lease's
    release in each registered repository.
  - A command's own records go to seldon's store as `human`.
- **The addendum:** `docs/design/AD-037_ADDENDUM_11_a_dispatcher_process_runs_one_pinned_release_from_start_to_finish.md`
  holds R26 to R30, the count, the options and their reasons, and the prior art (internal first, the rest named as
  standard practice and not fetched).
  - The five register records are pending under `docs/decisions/register/pending/`. They were written by
    `docs/evidence/sel114/tools/make_records.py` against the final note.
  - R30 was written into the note before Part C was built, so the records would not have to be made twice.

## Part C: a finished task whose supervisor died is landed by the next pass

- **The test:** `tests/test_sel114_supervisor_lost.py`. Red run: `docs/evidence/sel114/red_run_supervisor_lost.txt`.
  It makes the state for real:
  - A pass runs the stub session to a green end, and its merge round raises, as the supervisor's import did.
  - A worktree lease then names a dead pid, with `worktree: null`.
  - Before the fix, the stale path printed exactly the factory line:
    `STALE: ... is gone (holder_gone); blocked; worktree None and lease kept`.
- **`lost_landing`** reads the record. It finds the branch from the launch's `dispatch_worktree_named`, then checks:
  - `EXIT=0` in the session log after the launch's header;
  - the RESULT is committed on the branch;
  - a passed Stop gate and a recorded `part_complete` (`is_green`).
  
  It also applies what an ordinary finish requires:
  - a model receipt that is ok (the spec comes from the lease, or else from `dispatch_launched`);
  - no hard stop and no andon;
  - no breaker trip with work that was not green;
  - a task state of `in_progress` or `blocked`.
- **When all hold**, `_reap_stale` writes one `supervisor_lost` (holder, prior outcome, branch, the supervisor log's
  last line) and calls `land_lost`. `land_lost` hands the branch to `_merge` under the pass's own lease. The round's
  evidence rule is unchanged. The finish carries `finished_by: pass`. No session is started and no tokens are spent.
- **When the round's gate record is not yet made** (AD-034-R18: the pass holds the filing lock here):
  - `record_ready_under_lock` writes `gate_record_pending` and the task is blocked as before, with `landing` on the
    finish.
  - The pass's record step then runs the gate, and the next pass merges it: `land_lost_pending` runs beside the
    breaker's re-merge.
- **`seldon dispatch regate <task>`** also lands a task blocked `released_unfinished` or `holder_gone` under the same
  conditions. It refuses one that misses any condition, naming which.
- **Planted controls, each blocked exactly as before:** a session that exited 1; a branch whose RESULT was removed; a
  Stop gate whose last verdict is `block`. A holder that is alive is left alone. All six tests pass.
- **Changed for every dead holder:** each `holder_gone` and `released_unfinished` finish now carries `landing`, either
  `{missing: [...]}` or `{pending, worktree, branch}`. It says why the pass did not land the task.

## For factory (the filing's two asks)

1. **The ruling:** AD-037-R26 to R29 above. A standing dispatcher, a supervisor, its hooks and its session's `seldon`
   calls run one promoted release from start to finish. `current` moves only after a smoke in every dispatching
   repository.
2. **OODA-200 and FAC-189.** `seldon dispatch lease reap` plus a redrive is not needed once this has merged. If either
   is still blocked with its worktree on disk and its RESULT committed, run in a shell:
   `cd /Users/brock/GitHub/factory && seldon dispatch regate c1e499fc` (OODA-200).
   Then the same line with FAC-189's id. It lands the task with no session, or refuses and names what is missing. If
   either was already redriven, there is nothing to do.

## Checks

- `python -m pytest tests/test_sel114_release_pin.py -q -p no:cacheprovider`: 18 passed.
- `grep -q 'cannot import name' docs/evidence/sel114/red_run_before_fix.txt`: passes.
- `test -s docs/evidence/sel114/checkout_readers.md`: passes.
- `python -m pytest tests/test_dispatch_serial_transcript.py -q -p no:cacheprovider`: 2 passed.
- `python -m pytest tests/test_sel114_promotion.py -q -p no:cacheprovider`: 10 passed.
- `ls docs/design/AD-037_ADDENDUM_*pinned_release*.md`: passes.
- `grep -q release_promoted seldon/commands/dispatch.py seldon/commands/release.py seldon/release.py`: passes.
- `python -m pytest tests/test_sel114_supervisor_lost.py -q -p no:cacheprovider`: 6 passed.
- `grep -q supervisor_lost seldon/commands/dispatch_worktree.py`: passes.
- Full suite (`python -m pytest tests/ -q -p no:cacheprovider -n 6`, with this worktree on `PYTHONPATH`, at `f80fbd72`): 4,799 passed, 8 skipped, 0 failed, in 1,908 s; `EXIT=0`.

## Not done, and follow-ups

- **Not done, as the task says:** no promotion by hand, no `launchctl`, no other repository edited, no plist or
  wrapper touched, and no release deleted.
- **Follow-ups**, in the task's order:
  1. The MCP child runs the promoted release (amends AD-038-R3).
  2. Release retention, with the disk measured first (79 MB each).
  3. A console-script stub, so a starting process reads no file of the moving checkout: today `seldon/__init__.py`,
     `seldon/cli.py` and `seldon/release.py` are read live before `repin()` runs.
  4. A return to squiddy on pinning its kit pass to the promoted release.
- **The return to factory** is filed by the dispatcher at the merge from this RESULT (AD-036-R16). This session did not
  write into factory's tree.
