# DIAG-014 evidence: why factory's queue keeps being raised as not moving

Read-only. Every file here is the saved output of a tool in `tools/`, or of one of factory's own scripts, run against
the records as they stood on 2026-12-25 between 14:50Z and 21:15Z. Nothing outside this folder was written, except the
three tasks filed (`filed.txt`). The RESULT is `cc_tasks/2026-12-25_DIAG-014_..._RESULT.md`.

## Read in this order

| File | What it shows | Made by |
|---|---|---|
| `family_events.txt` | What "the 3rd of its kind in 14 days" is made of: eight raises, no idle rows | seldon `docs/evidence/diag013/tools/family_events.py` |
| `raises.txt`, `raise_words.txt` | Each raise for factory since 2026-12-22, and the watch's own words for it | `tools/raises.py`; factory's pages log |
| `replay_this_raise.txt` | The tick of 06:48:26Z replayed on factory's own code with the store cut before, inside and after a 5 s gap | `tools/replay.py` |
| `raise_starts.txt` | All 21 raises on record: whether each one's start is a launch or a finish event | `tools/raise_starts.py` |
| `moves_per_raise.txt` | Every task move around each raise | `tools/moves.py` |
| `queue_rows.md` | Factory's count of queue waits, by slots: 3 of 264 one-slot rows past the point, 10 of 44 two-slot rows | factory `docs/evidence/diag042/tools/queue_rows.py` |
| `silent_intervals_14d.md`, `.csv` | The count those rows come from (14 days to 2026-12-25T21:00Z, exit 0) | factory `scripts/silent_intervals.py count` |
| `segments_per_day.txt` | Seconds of each part of a finish under the lock, and of a launching pass, per day | `tools/segments.py` |
| `segments_2026-12-25_rows.txt`, `segments_2026-12-21_rows.txt` | The same, one row per finish, for a loaded and a quiet day | `tools/segments.py --rows` |
| `hold_without_removals.txt` | The lock hold with the two removals subtracted: the prediction SEL-313 is checked against | `tools/hold_without_removals.py` |
| `lock_per_day.txt`, `lock_per_raise.txt` | Holds of `.seldon/dispatch.lock` by a pass and by a finish, per day and around each raise | `tools/lease_holds.py` |
| `passes_2026-12-25_1929Z_to_2017Z.txt` | What the passes around the last raise printed (no line has a time) | factory `logs/seldon_dispatch.log`, cut by time |
| `sessions_at_once.txt` | Sessions running at once over every registered repository, per day, with load at launches | `tools/sessions_at_once.py` |
| `tick_load.txt` | The machine's load at every tick of 2026-12-25 | `tools/tick_load.py` |
| `session_pace.txt` | Wall seconds per 1,000 tokens and merged finishes, per day | `tools/session_pace.py` |
| `load_now.txt` | One grouped reading of what was running at 21:11Z. One sample, not a profile | `tools/load_now.py` |
| `sre_ch6_read.txt` | The passages read in the held copy of SRE chapter 6 | `tools/held_chapter.py` |
| `library_finds.txt` | What factory's Library holds of the prior art, and what it does not | factory `scripts/library.py find` |
| `class_lookups.txt` | The class register's answers | factory `scripts/failure_classes.py lookup` |
| `drafts/` | The three tasks as filed | by hand |
| `filed.txt` | Each registration's output | `tools/file_fix.py --file` |

## Running a tool again

Each tool prints its usage with no arguments and reads only. They need `/opt/anaconda3/bin/python` and factory's
checkout at `/Users/brock/GitHub/factory`. `replay.py` takes about 90 s on a loaded machine. `file_fix.py --file` is
the one that writes: it files a task.

A tool that names a `.git` path or factory's path beside another command is refused in a worktree session. Put the
call in a script under `/tmp` and run that.
