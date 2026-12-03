# DIAG-002 evidence

Made on 2026-12-03 by the DIAG-002 session (seldon, read-only over every registered repository). Every script reads
only; none spends tokens. `<factory>` is factory's primary checkout. All figures are for
`--now 2026-12-03T04:22:00Z`, 14 days.

| file | what it is | how it was made |
|---|---|---|
| `silent_intervals_rows.csv`, `silent_intervals_totals.md` | factory's count, every kind, re-run for the window (the task's step 1) | in factory: `scripts/silent_intervals.py count --now 2026-12-03T04:22:00Z --csv ... --md ...` |
| `breakdown.py`, `breakdown.txt` | the 988 `queue_not_moving` rows by who the count says ended each, repository, duration and day | `breakdown.py silent_intervals_rows.csv` |
| `attribute.py`, `episodes_attributed.csv`, `attribution.md` | each episode of factory's own `queue_history` with: the first write the count took as its ender, the share of the episode in which a slot was free (from each build's own `in_progress` time, one slot for factory before `parallel_since`), and seconds by what the dispatcher's passes read. `attribution.md` holds the tables the RESULT quotes | `attribute.py --factory <factory> --now ... --pmset pmset_sleep_wake_2026-11-28_to_12-02.txt --out .` |
| `pmset_sleep_wake_2026-11-28_to_12-02.txt` | the machine's Sleep, Wake and DarkWake lines; the power log starts 2026-11-28 | `pmset -g log`, lines matching `(Sleep|Wake|DarkWake)\s{2,}` |
| `probe_running.py`, `probe_running.txt` | per repository, the episodes in which builds were `in_progress` in every slot for over half the episode; squiddy's long episodes one per line | `probe_running.py --factory <factory> --now ... --repo squiddy` |
| `replay_dated_back.py`, `replay_dated_back.txt` | the decisive observation for condition 1: a hand-made one-slot record through factory's `queue_history`, with its control | `replay_dated_back.py --factory <factory>` |
| `probe_no_candidate.py`, `probe_no_candidate.txt` | for episodes where the passes printed `nothing eligible`: when each waiting task's file was registered and what the passes printed for it | `probe_no_candidate.py --factory <factory> --now ... --episodes episodes_attributed.csv --show 40` |
| `make_outputs.py` | runs the four probes above and writes their `.txt` | `make_outputs.py <factory> 2026-12-03T04:22:00Z` |

Two cautions on reading them:

- `breakdown.txt`'s section "factory rows that started before parallel_since and were read as `1 of 2 slot(s)
  running`" (136 rows) is the row's last reading, taken an instant before it closed, and is not a measure of the
  one-slot days. The measure is in `episodes_attributed.csv`: factory rows before `parallel_since` whose
  `slot_free_share` is under 0.5 (126 rows, 63.7 h).
- `attribution.md` sections 4, 5 and 7 class time by the pass in force and give a gap longer than three polls to
  "no pass started". In a one-slot repository a pass runs its session inside itself, so most of that time is a build
  running (class A in sections 11 to 16), which is why sections 11 to 16 are the ones to read.
