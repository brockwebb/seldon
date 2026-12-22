# Filing from factory: a dispatch pass held the filing lock for about 25 minutes, and two filings timed out

**Kind:** filing
**Filed by:** factory (Desktop thread FCT-34, the factory coordinator), 2026-12-22

## What was observed

- At about 19:44Z and again at about 19:49Z on 2026-12-22, `seldon_cc_file` into factory returned `filing_lock_timeout: /Users/brock/GitHub/factory/.seldon/filing.lock is held by dispatcher:HexagonMBP.local:87371 (seldon dispatch once (the pass reads the tree)) past 120s`.
- The lock file, read at 19:49Z and 19:52Z, showed `acquired_at` and `heartbeat_at` both `2026-12-22T19:28:50.930267Z`, `phase: pass`, `phase_since` the same instant, `task: null`. The heartbeat did not move in that time.
- `lock_journal.jsonl` shows pid 87371 acquiring the pass lease at 19:28:50Z. The pass before it (pid 66167) held the pass lease for 1,084 s, 19:05:44Z to 19:23:48Z.
- The lock cleared between 19:52:25Z and 19:54:41Z, about 25 minutes after it was taken; `dispatch_last_pass.json` was rewritten at 19:54:31Z. The third filing attempt then succeeded (FAC-549).
- A `seldon_commit_governed` call made while the lock was held succeeded at once.
- In that window FAC-541 (`f030305c`) was merge-blocked on main's red and main had just been fixed by FAC-548; whether the pass was re-running a gate was not read.

## What it cost

Two refused filings and about ten minutes of a thread waiting. During the first refusal a receipt note already written under `docs/` was untracked until committed.

## What factory wants to know back

- What a pass does while it holds the filing lock for this long, and whether a gate run is inside it.
- Whether `heartbeat_at` is meant to move during a pass, since it read as a stale lock while the holder was alive.
- What a filing thread should do when it meets this: wait, and for how long.
