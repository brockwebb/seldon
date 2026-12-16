# SEL-261: predicted beside actual

Every reading is in `after.txt` (after the change) and `before.txt` (at base `1713432e`, before it). Both were run
with `PYTHONPATH` set to this worktree, so the tools imported the changed `seldon`, on a machine in `EST`. The
hypothesis was written before the change, in `hypothesis.md`.

| # | Predicted | Before | Actual, after |
|---|---|---|---|
| 1 | `forms.py forms`: 0 of 8 read as no date | 2 of 8 (FAC-341, FAC-468) | **0 of 8** |
| 1 | the five local whole days unchanged | FAC-173, FAC-349, FAC-414 `2026-12-16`; FAC-415 `2026-12-20`; SEL-061 `2026-12-05` | **the same five values** |
| 1 | FAC-397 (`date -u +%Y%m%d`) names UTC midnight | `2026-12-13` (read by factory as the machine's midnight, 05:00Z) | **`2026-12-13T00:00:00Z`** |
| 1 | (not predicted) FAC-341, FAC-468 | None, None | `2026-12-10T23:00:00Z`, `2026-12-16T18:03:00Z` |
| 2 | `replay.py --at 2026-12-16T06:27:33Z`, "as it is": FAC-468 held, age 15 s | FAC-468 waiting since 05:33:40Z; age 457 s | **FAC-468 held ("waits until 2026-12-16T18:03:00Z"); age 15 s**, the same as DIAG-012's stand-in |
| 2 | (not predicted) the 06:48:47Z raise, replayed | FAC-468 alone waiting (DIAG-012 `replay.txt`) | **no waiting work read** |
| 3 | `dated_wait_until(FAC-468)` at 2026-12-16T12:00Z: its moment | None | **`2026-12-16T18:03:00Z`** |
| 3 | the same after 18:03Z: None | None | **None** at 18:03Z and at 18:04Z |

Not refuted. The refutation was "a local whole-day premise answering anything but its `YYYY-MM-DD`" (none does) or "a
dated wait on disk released before its own check would pass". For each of the eight, the answer is the first moment
its check passes: `date -u +%Y%m%d%H -ge 2026121023` passes at 23:00Z, `date -u +%Y%m%d%H%M -ge 202612161803` at
18:03Z, `date -u +%Y%m%d -ge 20261213` at 00:00Z, and a local `date +%Y%m%d` at the machine's midnight, which is how
factory's `premise_until_time` reads a bare date (FAC-465).

`consumers.py` (DIAG-012's tool, which passes whole days) now answers `2026-12-16T18:03:00Z` for FAC-468 on
2026-12-15 and None on 2026-12-16, because a day passed as `now` is read as the end of that local day (SEL-258's form).
`write_return` now passes the moment of the return instead, so on 2026-12-16 before 18:03Z the answer is the moment
(row 3).

The number that shows the fix worked in production is not here: raises of `queue_not_moving` or `idle_slot` in
factory's `state/tick.json` whose waiting work holds a task with a launch premise later than the raise. Before: the
2026-12-16T06:27:33Z raise (and the 06:48:47Z one, DIAG-012 section 4). Predicted: 0 in the 14 days after the merge.
Factory's next diagnosis or recount of the kind reads it.
