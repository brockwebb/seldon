# main_red Issues still open after their red had ended (SEL-345)

Read on 2026-12-27 at 19:04 local, before anything was resolved, with `survey.py` in this directory. It compares each Issue's
`gate_run` with what that repository's own event store says ended the red.

**8 of the 9 open Issues were about a red that had ended.** One is live: hazbrief-mcp's `a0b95c03`.

- **seldon's three** (`76e27795`, `8b5dd12e`, `c3c0e31c`) had all ended. Each was resolved the same day under SEL-345, by
  `seldon issue update`, with a note naming what ended it.
- **Five in other repositories had ended and were left:** factory `17493cab` and `7f0a4a4f`, hazbrief-mcp `edf4be12`, slosh-pipe
  `8a75952c`, squiddy `07776fb6`.
- **hazbrief-mcp's `a0b95c03` is live.** Its main has been red on the record since 2026-12-18T04:32Z.

The five are resolved by their repository's next scheduled run once that repository's pass runs a seldon release that holds SEL-345; the live one when its main is green again.

| Repository | Issue | State | Red run | What its red is now |
|---|---|---|---|---|
| factory | `17493cab` | open | `3b839129` | ended 2026-12-14T04:52Z by the landing of task `ead0292f` |
| factory | `7f0a4a4f` | open | `05bfa88f` | ended 2026-12-16T02:34Z by scheduled run `214f6f83` |
| hazbrief-mcp | `edf4be12` | open | `5276e127` | ended 2026-11-29T20:33Z by the landing of task `0ca1de9c` |
| hazbrief-mcp | `a0b95c03` | open | `88c51720` | LIVE |
| seldon | `76e27795` | open | `0afc27a4` | ended 2026-12-14T04:28Z by the landing of task `00a9a9e9` |
| seldon | `8b5dd12e` | open | `4e2e0c35` | ended 2026-12-22T15:47Z by scheduled run `42954f09` |
| seldon | `c3c0e31c` | open | `e3af2f69` | ended 2026-12-26T09:50Z by scheduled run `c19a6e88` |
| slosh-pipe | `19bd78f8` | resolved | `None` | not in this store |
| slosh-pipe | `b72a1823` | resolved | `None` | not in this store |
| slosh-pipe | `8a75952c` | open | `49941acc` | ended 2026-12-26T02:09Z by scheduled run `df2ff4b2` |
| squiddy | `9de08a56` | resolved | `6f4adc6c` | ended 2026-12-21T13:24Z by the landing of task `90f92455` |
| squiddy | `86a971dd` | resolved | `4ce479a0` | ended 2026-12-23T01:29Z by the landing of task `ea4ad259` |
| squiddy | `07776fb6` | open | `4a0bc12b` | ended 2026-12-26T17:52Z by scheduled run `07eb81a7` |

Closures that have ended, by how:
- factory: 1 by a landing
- factory: 2 by a scheduled run
- hazbrief-mcp: 1 by a landing
- seldon: 1 by a landing
- seldon: 2 by a scheduled run
- slosh-pipe: 1 by a scheduled run
- squiddy: 2 by a landing
- squiddy: 1 by a scheduled run
- all: 11, of which 5 by a landing
