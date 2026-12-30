# Real receipts, judged against a renamed graph (SEL-366, 2026-12-30)

From `judge.py` in this folder. "Notes" are lines in tracked `.md` files at HEAD, "saved" are lines in
`state/prior_art_receipts.jsonl`; both say `graph library`. "Refused" is for the name alone, over ALL of them.

- **real**: the graph where it is today.
- **renamed**: DN-075's rename, one commit in a scratch repository, with this branch's seldon and squiddy as it is.
- **renamed + squiddy**: the same, with a stand-in for the change squiddy still needs (RESULT, "For squiddy").

## The name

| Repository | Notes | Saved | Refused, seldon before | Refused, seldon now | Now, link gone |
|---|---|---|---|---|---|
| seldon | 87 | 55 | 142 | 0 | 0 |
| squiddy | 67 | 131 | 0 | 0 | 0 |
| factory | 53 | 16 | 69 | 0 | 0 |
| critical-thinking-ai | 8 | 24 | 32 | 0 | 0 |
| icsp_notebook | 3 | 13 | 16 | 0 | 0 |
| slosh-pipe | 0 | 1 | 1 | 0 | 0 |
| hazbrief-mcp | 52 | 0 | 52 | 0 | 0 |
| **all** | 270 | 240 | 312 | 0 | 0 |

In squiddy the name was not refused before, because the link was read as a second graph.

## The sample, judged in full (the search run again)

| Repository | Release named | Real | Renamed | Renamed + squiddy |
|---|---|---|---|---|
| seldon | `20261110_sq133r_b.r1_2026-11-13` | pass | pass (superseded) | pass |
| seldon | `20261110_sq133r_b.r1_2026-11-13` | pass | pass (superseded) | pass |
| seldon | `20261226_sq280_2026-12-26` | pass | pass | pass |
| squiddy | `20261110_sq133r_b.r1_2026-11-13` | pass | pass (superseded) | pass |
| squiddy | `20261219_sq236_b_2026-12-19` | pass (superseded) | pass (superseded) | pass (superseded) |
| squiddy | `20261225_sq274_2026-12-25` | pass | pass (superseded) | pass |
| factory | `20261110_sq133r_b.r1_2026-11-13` | pass | pass (superseded) | pass |
| factory | `20261110_sq133r_b.r1_2026-11-13` | pass | pass (superseded) | pass |
| factory | `20261203_sq178_relocate_2026-12-03` | pass | pass (superseded) | pass |
| critical-thinking-ai | `20261110_sq133r_b.r1_2026-11-13` | pass | pass (superseded) | pass |
| critical-thinking-ai | `20261219_sq236_b_2026-12-19` | pass (superseded) | pass (superseded) | pass (superseded) |
| critical-thinking-ai | `20261219_sq236_b_2026-12-19` | pass (superseded) | pass (superseded) | pass (superseded) |
| icsp_notebook | `20261203_sq178_relocate_2026-12-03` | pass | pass (superseded) | pass |
| icsp_notebook | `20261203_sq178_relocate_2026-12-03` | pass | pass (superseded) | pass |
| icsp_notebook | `20261203_sq178_relocate_2026-12-03` | pass | pass (superseded) | pass |
| slosh-pipe | `20261226_sq280_2026-12-26` | pass | pass | pass |
| hazbrief-mcp | `20261106_sq125_c_2026-11-06` | pass | pass (superseded) | pass |
| hazbrief-mcp | `20261106_sq125_c_2026-11-06` | pass | pass (superseded) | pass |
| hazbrief-mcp | `20261110_sq133r_b.r1_2026-11-13` | pass | pass (superseded) | pass |

19 receipts. Renamed, 14 of them change from `pass` to `pass (superseded)`: their own release cannot be read again, and today's holds
all their rows. With squiddy's change none differs from the real graph.

## Receipts that can pass only on their own release

A line on an older release that lists a row the served release no longer holds. None says `graph library`. Three that name no
graph are such: two in squiddy, one in hazbrief-mcp (`judge.py --unnamed`). All three are `release_unavailable` on the
real graph today, because the `index:` block has changed since their release, and stay so in both renamed layouts.
