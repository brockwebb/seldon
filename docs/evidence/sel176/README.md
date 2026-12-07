# SEL-176 evidence

The decision is `docs/design/AD-037_ADDENDUM_13_...md` (AD-037-R32). This directory holds what it rests on.

| file | what |
|---|---|
| `count_before.txt` | every pass in seldon's dispatch logs that ended on `DispatchConfigError` (`tools/count_config_error_passes.py`, run 2026-12-07 against the primary checkout's `logs/`): 3 at SEL-171, 2 at SEL-175, 2 on 11-29/11-30 before releases |
| `prior_art_searches.txt` | the task's five prior-art queries and three more, both arms (`tools/prior_art.sh`); the library arm's one usable hit is RFC 9162 section 5, read from `graphs/seldon-biblio/corpus/parsed/doc_rfc9162_1.json` block 305 |
| `red_run_before_fix.txt` | the new test file against main's code: 6 failed, 2 passed (the two that passed are the kill-switch guards, true before and after) |
| `prediction.md` | the replay's predicted outcomes, written before the first run |
| `replay_sel171/` | release `c73a75ec` against main `b576053e` (SEL-171's case): `replay_log.txt` and each pass's output |
| `replay_sel175/` | release `b576053e` against main `60de0bda` (ADDENDUM 01's case), the same way |
| `tools/replay.sh`, `tools/run_replay.py` | the replay; `CASE_MAIN`, `CASE_RUN`, `CASE_DIR` select the case (defaults: SEL-171's). `python run_replay.py <worktree>` from the worktree, with `SELDON_PRIMARY_CHECKOUT` set |

## The replay, and what differs from the real pass

- A `git clone --shared` of the primary at `CASE_MAIN` under `/tmp`, its origin removed, `refs/seldon/events` fetched
  (the store, AD-040; the first attempt lacked it, and its failure to write the record also stopped the promotion,
  which is why the record is now behind a bulkhead and tested).
- Its own releases home (`SELDON_RELEASES_HOME`), holding `CASE_RUN` (before arm) and then `CASE_RUN` with this
  branch's `seldon/` diff applied by `git apply --3way` (after arm). Each pass is the `seldon` console script, which
  repins to `current` (AD-037-R26), from the clone, through `python -m dotenv -f .env run`.
- Two edits to the clone's `seldon.yaml`, neither under `dispatch.gate`: `notify` is `'true'` (no banner reaches the
  operator from a replay) and `prior_art.internal_roots_from` names a list holding the clone alone. The other
  repositories' smoke passed at the real promotions (02:59Z and 06:23Z); smoking the primary checkout now would read
  SEL-175's key with `b576053e` and hold the candidate for a reason that is not the case under test.
- The checkouts the block names beside the primary (`../squiddy` for `standing_band_ref`, `../factory`, ...) are
  linked beside the clone. Without them the first attempt's candidate was held on `standing_band_ref`; that run is
  not the evidence.
- "The pass after" is `seldon dispatch status` under `current`, not `dispatch once`: it reads the same block with the
  same loader, and a real pass from a clone would act on the graph the clone's configuration names.

## Outcome against the prediction

| case | arm | predicted | actual |
|---|---|---|---|
| SEL-171 | before, 3 passes | rc=1 each, `current` stays | rc=1, 1, 1; `current` `c73a75ec` |
| SEL-171 | after, pass 1 | rc=0, one record naming `dispatch.gate.coverage_map`, promoted to `b576053e` | rc=0; `dispatch_config_unreadable` key `dispatch.gate.coverage_map`; `release_built`, `release_promoted` -> `b576053e` |
| SEL-171 | after, status on `current` | rc=0 | rc=0 under `b576053e` |
| SEL-175 | before, 3 passes | rc=1 each | rc=1, 1, 1; `current` `b576053e` |
| SEL-175 | after, pass 1 | rc=0, key `dispatch.gate.coverage_map.record`, promoted to `cb8ea887` | rc=0; as predicted; `release_promoted` -> `cb8ea887` |
| SEL-175 | after, status on `current` | rc=0 | rc=0 under `cb8ea887` |

Not predicted: each promotion printed `old releases NOT removed: the leases of seldon cannot be read`. Retention
(SEL-127) reads every repository's lease with the running code and skips on any error; nothing is removed on a guess,
and the next promotion retains as usual.
