# Evidence for seldon DIAG-001 (why `idle_slot:exclusive` keeps waiting)

Read-only over factory's records, 2026-12-03T03:28Z to 04:50Z. Nothing here was written into factory except the three
fix tasks the RESULT lists and one Hive note. Line numbers of factory's live files are as read in that hour; the dispatcher's pass log
rotates, so the extracts below are the durable copy.

| file | what it is | made by |
|---|---|---|
| `silent_intervals_totals.md` | factory's interval count re-run for the 14 days to 2026-12-03T03:30:39Z | `scripts/silent_intervals.py count --root <factory> --md ...` (factory's own script, unchanged) |
| `idle_slot_rows.csv` | the 28 `idle_slot_with_candidates` rows of that count (25 factory, 3 seldon) | the same run's `--csv`, filtered by kind |
| `episodes.md` | each factory idle interval beside what ended it, the hours the machine slept inside it, session durations, and the Exclusive marks of three days' task files | `episodes.py idle_slot_rows.csv <factory> pmset_sleep_wake_...txt` (the full count CSV and the full power log were its inputs) |
| `long_passes.md` | every pass that held factory's pass lease over 15 minutes, and what the tick said in the gap after it | `long_passes.py <factory> 2026-12-01T10:00` |
| `pass_log_2026-12-02T2216Z_to_2258Z.txt` | factory `logs/seldon_dispatch.log` lines 5137 to 5300, `sweep: kept` lines removed | `sed`, `grep -v` |
| `events_2026-12-02T2216Z_to_2259Z.txt` | factory's event store for the same window, one short line per event, with its line number | `events.py <factory> 2026-12-02T22:16 2026-12-02T22:59 --skip link_created,recall_listed` |
| `lock_journal_lines_612_632.jsonl` | factory `.seldon/lock_journal.jsonl` lines 612 to 632: the pass lease and the merge lock around the episode | `sed` |
| `tick_log_line_476.json` | the tick that filed this diagnosis (factory `state/tick_log.jsonl` line 476) | `sed` |
| `pmset_sleep_wake_2026-12-01_02.txt` | the machine's Sleep, Wake and DarkWake lines for the two days (local time, -0500) | `pmset -g log`, filtered |
| `passes_2026-12-01T1830Z_to_2110Z.txt` | each pass of the 1 December episode: its headline and its `waits` lines | `passes.py <factory> --since ... --until ...` |
| `passes_2026-12-02T1930Z_to_2026-12-03T0340Z.txt` | the same for the night of 2 to 3 December | `passes.py` |
| `verify_unset.sh` | the task's third acceptance check, run as written and then with `SELDON_PRIMARY_CHECKOUT` removed (RESULT section 5 and `## Checks`) | run from the worktree: `sh docs/evidence/diag001/verify_unset.sh` |

`<factory>` is factory's primary checkout. The four scripts take every path as an argument and write nothing but
their standard output.
