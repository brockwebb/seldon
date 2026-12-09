# AD-037 ADDENDUM 14: a seldon release reaches each consumer at stated times, after its own gate has passed on it

**Date:** 2026-12-09. **Status:** Accepted. Implemented by SEL-161
(`cc_tasks/2026-12-06_SEL-161_a_seldon_release_reaches_the_other_repositories_at_stated_times_after_each_ones_own_gate_has_passed_on_it.md`).
**Amends:** AD-037-R26 (a process reads `current`: it now reads its repository's own link first) and AD-037-R27
(`current` moves after a smoke in every dispatching repository: now in seldon and every repository that follows
`current`; a pinned repository is tried at its own times). **Reads, does not amend:** AD-037-R29, R32; AD-034-R38
(the scheduled run on main, whose scratch checkout and lock the trial shares). New rulings AD-037-R33 to R35.
**Code:** `seldon/release.py` (`consumer_key`, `consumer_release`, `pin_consumer`, `rollback_consumer`,
`pinned_releases`, `resolve(..., cwd)`, `repin`, `prune`); `seldon/commands/release.py` (`gated`, `pin_newcomers`,
`follow_current`, `rollout_times`, `slot`, `seldon_commits`, `trial_if_due`, `release promote|rollback --repository`,
`release status`); `seldon/commands/dispatch.py` (`_release_trial`, the consumer branch of `_config_unreadable`);
`seldon/commands/dispatch_gate.py` (`_main_lock`, `_check_out_main`, `trial_gate`); `seldon/core/gate_plan.py`
(`run(..., env)`); `seldon.yaml` `release.rollout_at_utc`.
**Tests:** `tests/test_sel161_a_release_is_promoted_after_the_consumers_gate.py`.
**Evidence:** `docs/evidence/sel161/` (`observed.md`, `red_run.txt`, `tools/`).

## 1. Observed

`docs/evidence/sel161/observed.md`. Since SEL-114 (2026-12-03) one link, `current`, names the release every
dispatcher on the machine starts on, and seldon's own pass moves it at every seldon merge that touches the package,
after importing every module and running `dispatch status` in each dispatching repository. 54 promotions in 6.2 days
(10 a day in the after-action's 3.75-day window), each reaching every consumer at its next pass, with no test of any
consumer run on it. On 2026-12-05 SEL-146 (`74dae23e`) removed a keyword factory's `tests/test_fac279_parts_gate.py`
passes; `current` moved within one poll, and factory's next merge gate, on a branch that changed only `cc_tasks/`,
was red in 7 of 7 tasks for two hours. The 78 (now 114) `release_rolled_back` records the after-action counted were a
test writing into seldon's real store, not roll-backs (`observed.md` section 4).

## 2. Cause

The merge of seldon is the promotion to every consumer. The smoke proves a candidate imports and that its
`dispatch status` runs; it cannot see a consumer's tests, and nothing else stands between a seldon merge and a
consumer's merge gate (`gate_plan.run` inherits the pass's `PYTHONPATH`, the release it started on).

## 3. Prior art

### Internal (first)

- AD-037 ADDENDUM 11 (SEL-114): immutable releases and an atomic `current`; this note adds links beside it.
- AD-034 ADDENDUM 13 (SEL-055, R38): the full suite on main in a fresh scratch checkout, on a schedule, under a lock;
  the trial is that run with a different seldon on the path, and shares its checkout and lock.
- SEL-127's `release.keep`: a top-level `release:` key, which the release running when it merges reads past.
- AD-037 ADDENDUM 13 (SEL-176, R32): a release that cannot read a repository's configuration; section 2 there names
  the consumer side as "SEL-161's question".
- The after-action of 2026-12-06 (`docs/reviews/2026-12-06_after_action/report.md` sections 6 and 9, proposed task 6).

### Named, not held (requires verification)

The task's Network is `none`; none of these is held in the library or the inbox (`~/kg-archive/inbox/unmatched/`
was listed and holds neither the Google nor the Uber paper the task names).

- **Scheduled, CI-gated dependency updates** (Renovate's `schedule` and `automerge`, GitHub Dependabot): each
  dependent repository takes a new version of a dependency at stated times, and only when its own CI passes on it.
  The shape adopted: the consumer's own gate is the acceptance, at stated times, per consumer.
- **Staged rollout / canarying** (Beyer et al., *The Site Reliability Workbook*, 2018, "Canarying Releases"): a new
  version reaches a subset first, and moves on only on evidence. Here seldon itself is the first stage.
- **Testing a change against what depends on it before it lands**: Google TAP (Memon et al., "Taming Google-scale
  continuous testing", ICSE-SEIP 2017) and Uber's SubmitQueue (Ananthanarayanan et al., "Keeping master green at
  scale", EuroSys 2019). Departure, stated: those run dependents' tests before the producer's merge; this runs them
  before the consumer moves, because each consumer has its own dispatcher and gate and seldon's merge gate cannot hold
  their environments.

## 4. Options

- **Chosen: one link per consumer; the consumer's own pass trials the candidate at stated times.** The consumer's
  pass already has its gate command, its `worktree_links` and its scratch-checkout machinery, and its load stays in
  its own lane; seldon's pass is not held for an hour by another repository's gate.
- **Seldon's pass runs every consumer's gate before promoting.** Rejected: hazbrief-mcp's gate alone has a p90 of
  4,410 s; seldon's single lane would hold its pass lease for hours, and it would need every consumer's environment.
- **Read consumers' code for removed names before a seldon merge** (factory's first shape). A useful second line,
  not built: a grep sees names, not behaviour, and the task asked for the consumer's gate.
- **Fewer, batched promotions of `current` for everyone.** Rejected: a batch still reaches a consumer whose tests
  never ran on it.

## 5. Hypothesis and refutation

With a consumer pinned, a seldon merge moves `current` and seldon, and the consumer keeps running the release it ran;
at the first pass at or after a stated time the consumer's gate runs on `current` in a scratch checkout of its main,
and it moves if and only if that gate passes. Refuted if, in the planted tests, the consumer's link moves at the
merge, moves on a red gate, or the gate is shown to import anything but the candidate. The planted control (the same
gate under the consumer's own release passes in the same checkout where the candidate's fails) holds.

## 6. Ruling

- **AD-037-R33. Each registered repository that declares `dispatch.gate_command`, other than seldon's own checkout, runs its own link under the releases home (`consumers/<its path>`), which only its trial, its configuration's refusal or a person moves; a process started through the console script runs `SELDON_RELEASE` if named, else the link of the nearest repository at or above its working directory, else `current`.**
  Seldon's pass pins each such repository with no link to the release it runs (`current`) before it moves `current`
  (`release_pinned`, `by: first`); with nothing promoted yet it pins nobody. A repository with no declared gate has no
  link and follows `current` (promotion at merge, as before); the smoke at promotion runs in seldon and in those. A
  release a link or a link's previous names is never pruned. By hand: `seldon release promote <sha> --repository
  <name>` (build, `dispatch status` there, move the link) and `seldon release rollback --repository <name>`.
- **AD-037-R34. At the first pass of a pinned repository at or after each stated time in seldon's `release.rollout_at_utc` (UTC), when its link is not `current`, the pass runs `dispatch status` and then its declared gate under `current` in a scratch checkout of its main; it moves its link to `current` only if both pass, and otherwise writes one `release_trial` naming the failed test files and the seldon commits in the candidate, and notifies once.**
  One trial per slot, read from the repository's own `release_trial` records. It runs where the scheduled run (R38)
  does, under the same conditions (no claim, no lane session) and the same scratch checkout's lock; a busy lock leaves
  it for the next pass and records nothing. The gate's environment is the candidate's (`release.child_env`: its root
  first on `PYTHONPATH`). It writes no `gate_run`, so a red trial never opens R39's closure on the consumer's main.
  Every `release_trial` carries `slot`, `repository`, `candidate`, `from`, `commits`, `outcome` (pass, fail, error),
  `step` (smoke, gate, trial), `failed_files`, `main`, `log_path`, `last_line` and `seconds`. Missing or malformed
  times: no trial runs and each pass says why.
- **AD-037-R35. A pinned repository whose `dispatch:` block its own release cannot read moves its link to `current` (`release_pinned`, `by: config_unreadable`, with the refusal), and its next pass starts there; nothing else of that pass runs (R32).**
  Its own main already asks for a newer seldon than its link; without this it would refuse every pass and never
  reach a trial. A link already on `current` is left alone and the pass refuses as R32 says.

## 7. Monitoring

The numbers (the after-action's proposed task 6): consumer moves a day, per repository, from `release_pinned`
(`by: trial`); before, every promotion moved every consumer (8.7 to 10 a day); predicted after, at most 4 per pinned
repository, each after its own gate. And consumer merge gates red within 2 hours of a move: before, 7 (factory,
12-05); predicted after, 0 caused by seldon for a pinned repository. `release_trial` records with `outcome: fail` are
the reds the trial absorbed, each naming its files and seldon commits. Read with `docs/evidence/sel161/tools/`.

## 8. Not in this addendum

- A consumer session's own `pytest` still imports the interpreter's editable install (seldon's live checkout), since
  a session's environment carries no `PYTHONPATH` (R14). Its merge gate runs its link; its in-session tests do not.
- squiddy, ai-readiness-kg and arnold declare no `dispatch.gate_command`, so they follow `current` (the task's stop
  condition): each needs a declared gate command to be pinned.
