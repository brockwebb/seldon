# RESULT: SEL-218, filing d59d94e1 is answered: a consumer pinned to a release is not held by seldon's release step, no consumer is held by the reach table's recording, and the rest of the pass phase still holds

Task `1d60c796`. Ruled in AD-037 ADDENDUM 16 (Amendments 16.1 and 16.2 of AD-037-R17). The register's two amend
records are pending on the branch (`docs/decisions/register/pending/00001_24c810a8120da7a9_seldon-ad-037-r17_amend.yaml`,
`00002_6cc169a660e37909_seldon-ad-037-r17_amend.yaml`). ADDENDUM 01 (run your own checks) was read and followed; see
`## Checks`.

Recall used: seldon:AD-037-R17, seldon:2026-12-06_SEL-161_a_seldon_release_reaches_the_other_repositories_at_stated_times_after_each_ones_own_gate_has_passed_on_it_RESULT

How these changed the approach:
- AD-037-R17's ground ("only while the producer can be changing what the consumer reads") is the test each stretch
  was put to. The gate and session phases were let through on that ground in SEL-043, and the recording passes the
  same test, so it takes the gate's phase.
- SEL-161's consumer links are what make the release step safe for some consumers and not others. A pinned consumer
  runs its own link, which a promotion does not move. A follower runs `current`, which it does move. So the rule
  narrows for a pinned consumer only, which is what the task's "Nothing is narrowed for a consumer that is not
  pinned" asks.

## The answer, in one paragraph

From 2026-12-09 to 08:13Z on 2026-12-10, factory had 24 passes refused naming seldon in phase `pass`. 8 of them fell
in seldon's release step (build, smoke, promote), and that step writes nothing under seldon's primary checkout. A
consumer with its own release link is now let through that stretch. The other 16 fell in pass work that commits
tracked files (`seldon.yaml`, task files, OODA addenda, prior-art lines), and those still refuse whole. The reach
table's recording now runs in the `gate` phase. Run by the dispatcher, it would otherwise have refused every
consumer for about 45 minutes.

## Hypotheses

| | predicted | found |
|---|---|---|
| 1. the re-record's recording refuses no consumer pass | 0 refused for the recording, against about 8 today | **built and tested**: the lease reads `gate` (call site `reach_record`) for the recording and the table's build, and `pass` for the copy and commit. No dispatcher re-record ran in the window to count. Refuted only if the recording writes a path under the primary that a consumer reads, and it writes `.seldon/reach_record/<sha>/` only (`reads_and_writes.md` (b)). |
| 2. the count of the 16 that fell in a stretch writing nothing a pinned consumer reads | stated before step 4's code | **5 of 16**, all in the release step (`replay.md` section 2). Not 0, so the ruling narrows. |

What the replay found that the prediction did not say:
- **On 2026-12-09 factory was not pinned.** Its first link is `release_pinned` by `first` at 22:51:56Z, after all
  16 refusals. Under the amended rule the 5 would still have been refused that day, because factory was then a
  follower the promotion moved. On 2026-12-10 factory was pinned all day, and 3 of its 8 refusals fell in the
  release step.
- **The release stretch is short in seconds but long per hold.** It is 2,559 s of the 29,732 s the lease was held
  on 2026-12-09 (9%). It is also exactly the long holds: 804 s of a 932 s hold, 518 s of a 1,545 s hold. Factory
  fires about every 5 minutes, so one long smoke refuses it two or three times in a row.
- **A 15-minute unrecorded stretch.** The 13:19:43Z hold ran 17 minutes past its `release_held` record (13:28:21Z)
  with no record at all. The next record is a sweep's `worktree_removed` at 13:43:34Z. The journal cannot say what
  the pass did in that time. The release stretch's seconds are measured to the last record, so they are a lower
  bound.

## What changed

- `seldon/commands/dispatch_gate.py`: `record_reach(..., phase=)` runs the recording and the table's build inside
  `phase(progress_log)`. `run_scheduled` passes `W._gate_phase(..., CALL_SITE_REACH_RECORD = "reach_record",
  <scratch>/progress.log, None)`. The copy into the primary and the commit run after the block, back in `pass`.
- `seldon/core/dispatch.py`: `STRETCH_RELEASE`, `PASS_STRETCHES`, `mark_stretch(path, stretch)` and `in_stretch`.
  They write a `stretch` field on this process's lease while it is in `pass`. `mark_phase` now ends any stretch
  (`stretch: None`), and the in-place rewrite is factored into `_rewrite_lease`.
- `seldon/core/stations.py`: `PINNED_PASS_STRETCHES = ("release",)`. `_pinned(project)` reads
  `release.consumer_release(release.home(), project)`, and a link to a non-release reads as unpinned (fail-safe).
  `_holds(..., pinned)` lets a pinned consumer through the release stretch. `environment_premise(..., pinned=)`
  takes an injectable reading, and `_lease_view` adds `stretch`.
- `seldon/commands/dispatch.py`: `_promote_release` runs `promote_if_due` inside `D.in_stretch(...,
  STRETCH_RELEASE)`. Both of its callers hold the pass lease: `_release_step` and `_promote_under_lease`.
- `docs/design/AD-037_ADDENDUM_16_…md`, the two register records, and `docs/evidence/pass_phase_holds/`.

**Why a stretch and not a new phase** (ADDENDUM 16 section 4): R17's reader treats any phase it does not list as not
holding. A new phase `release` would let a follower, or a consumer on an older release, through a promotion it should
wait for. With the phase kept at `pass`, an older reader holds as before.

**Files outside Touches** (the merge record will list them as `undeclared_writes`): `seldon/commands/dispatch.py`.
It is where the release step is called (`_promote_release`). The task placed "the marks in `seldon/core/dispatch.py`",
so the marking functions are there and this file has only the call. Also `state/prior_art_queries.jsonl` (the
searches' own record commits).

## Tests

**Red first.**
- `tests/test_a_reach_re_record_does_not_hold_a_consumer.py` failed on main's code with `the lease read 'pass' while
  recording` (1 failed, 1 passed).
- The new tests in `tests/test_sel043_environment_window.py` failed at collection on main's code: `module
  'seldon.core.dispatch' has no attribute 'STRETCH_RELEASE'`.

**Green.**
- The re-record file passed 2 of 2.
- The SEL-043 file passed 21 of 21, including the Neo4j serial-holder test, with none skipped.
- `tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py` passed (41 together with the two files above,
  172.67 s).
- `tests/test_dispatch_serial_transcript.py` passed 2 of 2. It reads the premise record and the lease phases.

What they cover:
- The re-record holds no consumer while recording or while building the table, and holds one while committing.
  The refusal view names call site `reach_record` and the recorder's `progress.log`. The lease is back in a plain
  `pass` afterwards.
- The release stretch lets a pinned consumer through and holds one that is not pinned.
- These still hold a pinned consumer: an unknown stretch, the merge phase (with or without a stretch), and a lease
  with no phase.
- The default `pinned` reading follows `SELDON_RELEASES_HOME`: no link means unpinned, a link to a non-release means
  unpinned, and a link to a release means pinned.
- `mark_stretch` only writes this process's lease in `pass`, refuses an unknown name, and is ended by a phase change.
- `_promote_release` runs `promote_if_due` inside the stretch and ends it.

**Not run:** the whole suite (the standards direct it).

## Checks

The Part's three `check:` lines, run exactly as written in this worktree after the last code commit (`bdbf4fff`):

| command | exit |
|---|---|
| `python -m pytest tests/test_a_reach_re_record_does_not_hold_a_consumer.py -q -p no:cacheprovider` | 0 (2 passed) |
| `python -m pytest tests/test_sel043_environment_window.py -q -p no:cacheprovider` | 0 (21 passed) |
| `test -f docs/evidence/pass_phase_holds/reads_and_writes.md` | 0 |

This launch's release is `870a633bb35c`, which carries SEL-224 (`5004e09d` is its ancestor). So the Stop gate reads
these list-item checks and runs them too. Both happened.

## For factory

**Does a consumer's pass that finds its producer in phase `pass` keep refusing whole?** Mostly yes. There are two
exceptions.

1. **seldon's release step.** It builds a release, smokes it and moves `current`. It is now marked on seldon's lease
   as phase `pass`, stretch `release`. While factory has its own release link, which it has since 2026-12-09T22:51Z,
   that stretch does not refuse factory's pass. A repository with no link (squiddy today) still waits for it,
   because the promotion changes what that repository's next process runs.
2. **The reach table's recording** in seldon's scheduled run. It is now phase `gate`, which refuses no one. Only the
   table's copy and commit, which take seconds, are `pass`.

Everything else seldon's pass does still refuses factory's pass whole. That covers the sweep, the reconcile, the
cadence (it commits `seldon.yaml`), the OODA source (it commits addenda), the premise review, the prior-art verify,
the launches and the supervisors' inspection. So does the merge phase, and so does a lease with no phase. On
2026-12-09 that was 11 of the 16 refusals. Those stretches commit files that factory reads from seldon's checkout,
and the timers firing in step is what lands factory's fire on them. That part of the filing (Floyd and Jacobson's
random interval) is not built here. It is left to a task of its own, as the task directs.

**What factory should see.** The rule runs in factory's own pass, so it takes effect only when factory's link moves
to a release holding this commit. That happens at factory's next trial after the merge (`release.rollout_at_utc`:
00:00, 06:00, 12:00, 18:00 UTC), once its gate passes on it. seldon's own pass marks the stretch from the first pass
that runs the promoted release.

From the day after that:
- `refusals.py` should show factory's per-day count of `environment_in_flight` naming seldon in phase `pass` at
  about two thirds of what the same number of seldon releases gave before: 5 of 16 and 3 of 8 were the release
  stretch.
- No refusal in factory's store should carry `"stretch": "release"` in its held view.

A day with no seldon release shows no change. If such a refusal does appear while factory has a link, that refutes
it (`replay.md` section 4).

## The number to watch

factory's passes refused `environment_in_flight` naming seldon in phase `pass`, per day. Before: 16 of 64 on
2026-12-09, and 8 of 35 by 08:13Z on 2026-12-10. Read it with:

`python docs/evidence/diag007/tools/refusals.py ../factory <since>`

To see which stretch each refusal fell in:

`python docs/evidence/pass_phase_holds/tools/replay.py ../factory . <day>`

## Prior art

- The Library has no copy of Floyd and Jacobson 1994. `scripts/library.py find`, which is read-only, found 0 works
  in a catalog of 13,037. The task's `have` is not a subcommand of factory's `library.py`, whose commands are find,
  host, want and shelves; `want` was not used.
- The graph arm returned no text of it either, and its receipts are in the addendum.
- It is cited as "requires verification" and nothing here follows it.
- Running `find` rebuilt squiddy's union catalog at `~/.squiddy/catalog/union_catalog.json`. That is a side effect
  outside every repository; nothing was written in factory or squiddy.
- The internal prior art the ruling follows is AD-037 ADDENDUM 05 (R17's ground), `seldon/release.py`'s immutable
  releases with one `current` link, and AD-037 ADDENDUM 14 R33 (a consumer is pinned before `current` moves).
- `seldon prior-art verify` passed on the AD-037 family with ADDENDUM 16 (exit 0, ledger commit `b26eae37`).

## Not done, and noticed

- **A factory pass with `--dry-run` was not traced** (step 1(a)). `dispatch once --dry-run` still takes factory's
  pass lease, which is a write in factory and could refuse one of its real fires. What factory reads was established
  from its resolved release, its `RELEASE.json`, `import seldon`'s path and the code (`reads_and_writes.md`).
- **The timers.** The 11 of 16 refusals that fell in other pass work are kept. The remedy is the launchd interval's
  phase, which is a task of its own (this task's "What not to do").
- **`seldon models refresh`** commits `models/models.lock.yaml` daily, under no lease. A pinned consumer reads that
  file. Nothing on record was harmed by it, so it is noted in `reads_and_writes.md` and not acted on.

## Spend

The estimate was 0.8M tokens. At Part A's `part_complete`, 267,698 tokens and 1,458 s of wall time had been used:
0.33 of the estimate.

**Failure class:** factory:queue | seen before: first | cause: station (a) held a consumer for the whole of its
producer's pass phase, including the release step (2,559 s of 29,732 s held on 2026-12-09, and 5 of factory's 16
refusals) and the reach re-record's recording, neither of which writes what a pinned consumer reads | change: removes
the cause for those two stretches (the release stretch for a pinned consumer, the recording for every consumer); the
other 11 of 16 are kept by ruling | sfv: none
