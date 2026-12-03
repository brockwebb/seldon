# SEL-114: a dispatcher process runs one promoted release of seldon from start to finish, and a finished task whose supervisor died is landed by the next pass

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-03 (UTC). **Authored by:** factory coordinator, Desktop thread FCT-13, 2026-12-02, from a root cause analysis by a Fable session.
**Answers:** seldon:2026-12-02_filing_from_factory_a_running_supervisor_imports_seldons_live_checkout_and_a_merge_to_seldon_main_kills_it_at_its_own_merge
**Filing answered:** `1d8927b5`, `cc_tasks/2026-12-02_filing_from_factory_a_running_supervisor_imports_seldons_live_checkout_and_a_merge_to_seldon_main_kills_it_at_its_own_merge.md` (FAC-189 died the same way seven minutes after the filing's first instance).
**Why:** every consumer process imports seldon from the checkout seldon's own dispatcher merges into. Counted from the
record, 2026-11-27 to 2026-12-02: 21 results changed because that checkout moved (16 squiddy kit runs, 14.55 h, SQ-167;
2 crashes of seldon's own pass after its own merge, 11-29 and 11-30; 1 factory refusal of every pass for 57 minutes,
filing `a16f4a24`; 2 factory supervisors dead at their own merge after a passed gate, 12-02). 180 of 729 dispatched
runs since 11-20 spanned a commit under `seldon/`. One path was fixed by one consumer (squiddy DN-066 R-348).
**Governing:** AD-037-R18 (a launch records the producer revision it read; ADDENDUM 05 section 3 says the isolation,
"installing a pinned copy per launch", is not built: this task builds it); AD-037-R14 (a check runs the tree's own
code); AD-038-R3 (an MCP tool runs in a fresh process); AD-034-R5, R6 and ADDENDUM 03 (merge on green, block and keep,
kept work is regated in place); squiddy SQ-069 and DN-066 R-348 (a clone at one commit, 1.3 s and 85 MB measured).
This task records a new rule as the next AD-037 addendum.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 1.5M tokens. Basis: SEL-098 (a change to the merge round with planted controls) was estimated at 1.5M
and SEL-097 at 1.0M; the build reference class has actual median 226k and 80th percentile 351k (SEL-113's reading);
this has three Parts, each above the median: a process entry and its launch lines, a promotion step in the pass, and
the stale-holder path of the merge round. If Part A's tests are green and the meter is past 1.1M, stop after Part B and
say in the RESULT that Part C is owed as its own task.
**Network:** none
**Exclusive:** yes
**Touches:** seldon/release.py, seldon/cli.py, seldon/commands/release.py, seldon/commands/dispatch.py, seldon/commands/dispatch_worktree.py, seldon/core/dispatch.py, tests/test_sel114_release_pin.py, tests/test_sel114_promotion.py, tests/test_sel114_supervisor_lost.py, docs/design/, docs/decisions/, docs/evidence/sel114/, cc_tasks/
**Parts:** A 0.45, B 0.3, C 0.25.
**Premises:**
- premise: the filing this task answers is on seldon's main | check: sh -c "ls cc_tasks/2026-12-02_filing_from_factory_a_running_supervisor_imports_seldons_live_checkout_and_a_merge_to_seldon_main_kills_it_at_its_own_merge.md" | at: launch
- premise: the supervisor is still started with the launching pass's package root on its path | check: sh -c "grep -qF 'pkg_root = str(Path(seldon.__file__)' seldon/commands/dispatch_worktree.py" | at: launch

Glob and read every sibling `*SEL-114*ADDENDUM*.md`. Read first, in full: the filing;
`docs/design/AD-037_ADDENDUM_05_*.md` (sections 1 and 3, R18); the comment block at the top of `seldon/mcp_server.py`
(lines 17 to 30); `_launch_worktree` and `dispatch_supervise` in `seldon/commands/dispatch_worktree.py` (lines 660 to
760) and its stale-holder path (lines 500 to 530); `_session_settings` in `seldon/commands/dispatch.py`;
`scripts/jobs/seldon_dispatch.sh`; squiddy `docs/design/2026-12-01_DN-066_*.md` and `pin_environment`,
`_clone_environment`, `_assert_imports_environment` in squiddy `squiddy/kitpass.py`.

## The cause, and what was read

Every line here was read by a diagnosis session from the repositories and logs; check it before relying on it.

- How a process gets seldon today. The standing dispatcher is `/opt/anaconda3/bin/seldon dispatch once`, an editable
  install of `/Users/brock/GitHub/seldon` (every wrapper and plist under each repository's `scripts/jobs/`). A
  supervisor is `sys.executable -m seldon dispatch supervise` with `PYTHONPATH` at the launching pass's package root
  (`dispatch_worktree.py:693-701`): the path is fixed, its contents are not. A hook is
  `sys.executable -P -m seldon dispatch <sub>`, a new process from the live tree at each call. The package holds 727
  function-level imports of `seldon` (103 in `commands/dispatch.py`, 62 in `commands/dispatch_worktree.py`).
- The death, 2026-12-02. `ac2d071c` (SEL-101) reached main at 22:04:27Z and changed `seldon/core/reconcile.py` line
  235 to `from seldon.core.events import store_in_tree, store_relpath`. Factory's supervisors for OODA-200 (started
  22:00:15Z) and FAC-189 (started 21:54Z) held the old `events` in memory and first imported `reconcile` at their own
  merge (`_merge` -> `_record_journals` -> `_record_own_lines` -> `reconcile` -> `governed_paths`):
  `ImportError: cannot import name 'store_relpath'`. A pass does not die there because it imports `reconcile` at its
  start (`dispatch.py:1816`).
- The reverse case, 2026-11-29 and 11-30. Seldon's own pass merged a task that added a `dispatch.stations` key with
  the code that reads it; the same process then loaded the merged `seldon.yaml` in its sweep with the old code and
  exited 1 on "unknown key(s)" (`logs/dispatch/seldon_dispatch.20261201T161054Z.log` lines 14232 and 14486).
- The fresh-start case, 2026-12-01. `bc30ef7` changed how the opt-in record is read; every factory pass that started
  after it refused for 57 minutes. Nothing stood between "merged" and "run by every consumer".
- Not confirmed: whether `PYTHONPATH` beats the editable install in `/opt/anaconda3`. The supervisor's launch and
  squiddy SQ-167 both rely on it. Settle it first:
  `PYTHONPATH=<a clone> /opt/anaconda3/bin/python -P -c "import seldon; print(seldon.__file__)"` must print the
  clone's path. If it does not, say so in the RESULT and stop before Part A's build.

## The design, and what was rejected

**Chosen: releases and one pointer (standard practice: immutable versioned releases, a `current` link switched
atomically, build then promote).** A release is a `git clone --shared` of seldon's checkout at one commit, under
`$SELDON_RELEASES_HOME` (default `~/.seldon/releases/<sha>`), made read-only, never edited. `current` is a symbolic
link to one release. A process reads `current` once, as its first act, and runs that release until it exits. Its
children (supervisor, hooks, the session's own `seldon` calls) are given the same release by name. `current` moves
only after a candidate has been built and has passed a smoke run in every registered repository.

Rejected, with the reason:
- Import everything at process start. It would have saved the two supervisors. It does nothing for a child process
  started after the merge (a hook, a check, a supervisor launched late in a long pass), for the 11-29 case, or for
  the 57 minutes. SEL-079 made the CLI lazy on purpose.
- Catch the ImportError and retry or reload. A guard on one symptom; `importlib.reload` does not rebind names taken
  with `from ... import` (the reason given in `mcp_server.py`).
- Hold seldon's merges while any consumer has a task between launch and merge. SQ-069 measured that kind of lease at
  106.4 and 533.1 minutes of waiting; factory alone runs 60 to 77 tasks a day, so seldon would seldom merge.
- A clone per pass at seldon's HEAD (SQ-069's form for every pass). It isolates a running process but promotes
  nothing, so the 57-minute kind stays; six repositories at a pass every 300 s would make about 1,700 clones a day
  unless cached by commit, and a cache by commit is the releases directory.
- A wheel in a virtualenv per consumer. Standard where machines differ. Here it adds six environments to keep in step
  and a build, and `seldon/models.py`, `seldon/core/qc.py` (`SELDON_ROOT`) and `seldon/core/adopt.py` read files of
  the checkout that a wheel does not carry.

Why a clone and not an export without `.git`: `dispatch.py` (`dispatcher_code`, near line 3055) and
`mcp_call.code_line` ask git for the commit of the code that is running, and they keep working unchanged in a clone.

## Part A: the reproduction, and one release per process

1. Write `tests/test_sel114_release_pin.py` first and see it fail. Save the failing run's output as
   `docs/evidence/sel114/red_run_before_fix.txt`. The fixture is a temporary git repository holding a package of two
   modules shaped like the real pair: `events.py`, and `reconcile.py` whose function imports from `events` inside its
   body. A child process imports `events`, waits for a signal file, then calls the function that first imports
   `reconcile`. While it waits, the test commits a change that adds a name to `events.py` and makes `reconcile.py`
   import it.
   - The planted control (it must keep failing the old way, so the test proves it can see the death): started the way
     a supervisor is started today, with `PYTHONPATH` at the checkout, the child exits non-zero and its output holds
     `cannot import name`.
   - The wanted behaviour (red before the build): started through the release pin, the child exits 0 and prints the
     commit it started with, which is the commit before the change.
   - A second child started after the change and after a promotion runs the new commit.
2. `seldon/release.py`, standard library only, no import of any other seldon module:
   - `build(checkout, sha, home)`: clone with `--shared --no-checkout` into a temporary name under `home`, check out
     `sha` detached, write `RELEASE.json` (`sha`, `built_at`, `source`), remove write permission, then rename to
     `home/<sha>`. A half-built release never has its final name. A release that exists is returned as it is.
   - `current(home)`: the real path `home/current` points at, or None.
   - `promote(home, sha)`: make a link under a temporary name and `os.replace` it onto `current`; keep the release it
     replaced as `previous`.
3. `repin()`, called as the first statement of `seldon.cli.main`, before any other seldon import runs:
   - It acts only when the process was started as the `seldon` console script. `python -m seldon` runs the code on
     its own path, as now (AD-037-R14: a check runs the tree's own code; `commands/verify.py` relies on it). A call
     of `main` with arguments from a test (click's runner) is not touched.
   - A process already pinned (`SELDON_RELEASE_PINNED` set) is not touched.
   - If `SELDON_RELEASE` names a release that exists, use it. Otherwise use `current`.
   - With a release in hand: `os.execve` the same interpreter with `-P -m seldon` and the same arguments,
     `PYTHONPATH` led by the release root, `SELDON_RELEASE=<sha>`, `SELDON_RELEASE_PINNED=1`. After the exec, if
     `seldon.__file__` is not under the release root, exit 2 naming both paths (squiddy's
     `_assert_imports_environment` is the model).
   - With no release (none promoted yet, or `SELDON_RELEASE=live`): run the live checkout as today and print one
     line on stderr, `release: unpinned (<why>)`. A pass also writes one `release_unpinned` event. A dispatcher that
     runs unpinned and says so is the state before the first promotion; a dispatcher that runs nothing is worse
     (filing `a16f4a24`: the check-in that would notice is itself dispatched).
4. What a pass hands to what it starts:
   - The supervisor already receives the pass's package root (`dispatch_worktree.py:697`). Add `SELDON_RELEASE` and
     `SELDON_RELEASE_PINNED` to its environment, write `release: <sha>` into the worktree lease and into
     `dispatch_launched`, and assert in a test that a pinned pass starts its supervisor on the release root.
   - Each hook command line built in `_session_settings` names the release on that line
     (`env PYTHONPATH=<release root> <python> -P -m seldon dispatch <sub> ...`).
   - The session's environment carries `SELDON_RELEASE=<sha>` and never `PYTHONPATH`: the session's own `seldon`
     calls then resolve to its launch release through `repin()`, and a seldon worktree's tests still import the
     worktree.
5. Data that belongs to the checkout stays with the checkout. A release is code. Go through every place the package
   derives a path from its own location (43 sites; the ones that mean "seldon's checkout" and not "this package's
   files" are `models.py:180`, `core/qc.py:405`, `core/adopt.py:38`, `commands/ontology.py:267`) and make those read
   the source checkout recorded in `RELEASE.json` (`SELDON_MODELS_HOME` already exists for the model lock; export it
   from `repin()`). List each site and its ruling in `docs/evidence/sel114/checkout_readers.md`.
6. A process moves to a new release only by ending. No code path reads `current` after `repin()`; a test greps for
   it. For the standing dispatcher that means the next launchd fire; for a task it means the next task. Nothing is
   moved mid-task.

Acceptance:
- `check: python -m pytest tests/test_sel114_release_pin.py -q -p no:cacheprovider` passes.
- `check: sh -c "grep -q 'cannot import name' docs/evidence/sel114/red_run_before_fix.txt"` passes.
- `check: sh -c "test -s docs/evidence/sel114/checkout_readers.md"` passes.
- `check: python -m pytest tests/test_dispatch_serial_transcript.py -q -p no:cacheprovider` passes.

## Part B: build, then promote; and the switch-over

1. Write `tests/test_sel114_promotion.py` first and see it fail.
2. Promotion is done by seldon's own pass, under its pass lease, before it launches anything. When the newest commit
   on the configured branch that touches `seldon/` or `pyproject.toml` is not the commit `current` names: build the
   candidate, smoke it, promote it.
   - The smoke run reads and writes nothing tracked: under the candidate, import every module of the package in one
     process, then run `dispatch status` in every registered repository (the one list, `seldon.yaml` near line 106).
     Every one must exit 0.
   - Events: `release_built`, then `release_promoted` (`from`, `to`), or `release_held` (the repository that failed
     and the last line it printed) with one notification per candidate. A held candidate leaves `current` where it
     was: consumers keep running the last release that passed.
3. Seldon's own pass after its own merge. When the merge it just made changed `seldon/` or `seldon.yaml`, the pass
   records, pushes and ends; it does not sweep or reload configuration with the code it started with, and it prints
   that the sweep is the next pass's. The test reproduces 11-29: merged configuration holding a key only the merged
   code knows; the pass exits 0.
4. `seldon release status | build | promote <sha> | rollback` (`seldon/commands/release.py`, registered in the lazy
   table of `cli.py`). `status` prints `current`, the branch's newest package commit, any held candidate, and the
   release each live lease in each registered repository is running. `rollback` points `current` at `previous`.
   Run as `python -m seldon release ...` from the checkout, these work when a release is broken.
5. The switch-over, with no window in which a consumer runs nothing:
   - Before any release is promoted, `repin()` finds none and every process runs the live checkout as today.
   - The first seldon pass after this task's merge builds and promotes the first release by step 2. No operator
     step, no plist or wrapper edit, no `launchctl`, no change in any consumer repository: every consumer enters
     through the same console script.
   - Each consumer's next fire (within its poll interval, 300 s) starts on the release. Passes and supervisors
     already running finish on what they started with.
   - Write in the RESULT, as its first paragraph: this task's own merge is a move of the live checkout under
     processes that are not yet pinned, and the coordinator should let factory's live supervisors finish before it
     (factory `.seldon/DISPATCH_STOP`), and remove the stop after `seldon release status` shows a promoted release.
6. Record the rule as the next AD-037 addendum, file name ending
   `a_dispatcher_process_runs_one_pinned_release_from_start_to_finish.md`, with the count in "Why", the options
   above with their reasons, and the rules in the register: a process reads `current` once; a child runs its
   parent's release; `current` moves only after build and smoke; `python -m seldon` is never repinned; data of the
   checkout is read from the checkout. Prior art is internal first (SQ-069, DN-066 R-348, AD-037-R18, AD-038-R3);
   the rest is standard practice and is named as that, with nothing fetched (Network: none).

Acceptance:
- `check: python -m pytest tests/test_sel114_promotion.py -q -p no:cacheprovider` passes.
- `check: sh -c "ls docs/design/AD-037_ADDENDUM_*pinned_release*.md"` passes.
- `check: sh -c "grep -q release_promoted seldon/commands/dispatch.py seldon/commands/release.py seldon/release.py"` passes.

## Part C: a finished task whose supervisor died is landed by the next pass

1. Write `tests/test_sel114_supervisor_lost.py` first and see it fail. Fixture: a worktree task whose session exited
   0, whose RESULT is committed on its branch, whose Stop gate passed (`stop_gate` and `part_complete` in the store),
   and whose lease names a process that is gone. Today the next pass blocks it `released_unfinished` and a person
   redrives it into a second session (FAC-189, 2026-12-02: one more session and 77 minutes, with three tasks waiting
   behind it).
2. In the stale-holder path (`dispatch_worktree.py`, lines 500 to 530): when the holder is gone and the record shows
   all of the above, the pass hands the kept branch to the merge path itself, under its own pass lease. The merge
   round's rule for evidence is unchanged: a full-tier `gate_run` pass for the exact tree is used, otherwise the
   gate runs. One `supervisor_lost` event carries the last line of the supervisor's log; `dispatch_finished` carries
   `finished_by: pass`. No new session and no tokens.
3. When any one of those conditions is missing, the task is blocked exactly as today.
4. The branch is found from the task's `dispatch_worktree_named` event. The lease is not enough: in both deaths of
   2026-12-02 the pass printed `worktree None`.
5. `seldon dispatch regate <task>` accepts a blocked task whose last finish is `released_unfinished` or
   `holder_gone` under the same conditions, for tasks blocked before this lands.
6. Planted controls (AD-038-R45): a session that had not exited 0 is blocked; a branch without a committed RESULT is
   blocked; an unpassed Stop gate is blocked; a holder that is alive is left alone.
7. Run the full suite (`python -m pytest tests/ -q`) as the last step before `seldon dispatch part-complete`.

Acceptance:
- `check: python -m pytest tests/test_sel114_supervisor_lost.py -q -p no:cacheprovider` passes.
- `check: sh -c "grep -q supervisor_lost seldon/commands/dispatch_worktree.py"` passes.

## What NOT to do

- Do not catch, retry or log-and-continue on `ImportError` or `AttributeError` anywhere. The cause is removed; the
  symptom is not guarded.
- Do not put `PYTHONPATH` in a session's environment, and do not repin `python -m seldon`. A seldon worktree's tests
  and checks run the worktree's code (AD-037-R14).
- Do not edit any other repository, any plist or any wrapper under `scripts/jobs/`, and do not reinstall anything in
  `/opt/anaconda3`. The switch-over needs none of them.
- Do not read `current` anywhere but `repin()`, and do not move a running process to another release.
- Do not write into a release after its rename, and do not build one inside any repository's tree.
- Do not promote by hand in this session, and do not run `launchctl`. The first promotion is the dispatcher's.
- Do not change the merge gate's trust rule, the MCP server, or squiddy's kit pass. Do not delete releases: retention
  is a follow-up.
- No limit, interval or count without a measured basis; where one is unmeasured, say so beside it.

## Not in this task (follow-ups, in order)

1. The MCP child runs the promoted release instead of HEAD, with `code:` naming it (amends AD-038-R3).
2. Release retention: keep `current`, `previous` and every release a live lease names; measure the disk (85 MB each
   by SQ-167's reading) before choosing a count.
3. The console script becomes a stub that does not import the live package at all, which removes the last
   milliseconds in which a starting process reads the moving checkout (needs one reinstall by the operator).
4. A return to squiddy: its kit pass can pin to the promoted release's commit and drop its own clone, if squiddy so
   rules.
