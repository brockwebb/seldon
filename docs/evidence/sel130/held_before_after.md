# SEL-130 Part B step 3: the held tasks under main's code and under this branch's code (read-only)

Both readings are `seldon dispatch status` in squiddy's primary checkout, 2026-12-04, about fifteen minutes apart,
with the same claim in flight (`cb06d7f3`, squiddy's running session) and the same open-task count (41, 12
candidates). Neither run writes anything. Before: the installed seldon (main). After: this branch, run as
`PYTHONPATH=<worktree> python -P -m seldon dispatch status` (`/tmp/sel130/status_branch.py`).

## squiddy

| task | id | before (main, 05:01 EST) | after (this branch, 05:16 EST) |
|---|---|---|---|
| SQ-181 retire and texts_held leave no state | `6e356612` | ineligible on c6,c7,**c14** | ineligible on c6,c7 |
| SQ-182 a descriptive revision | `db5acefe` | ineligible on c6,c7,**c14** | ineligible on c6,c7 |
| SQ-186 full-page OCR for one entry | `64ac0cf1` | ineligible on c6,c7,**c14** | ineligible on c6,c7 |
| REVIEW-008-F1 admission end holds the lease | `260a2f72` | ineligible on c6,c7,**c14** | ineligible on c6,c7 |

Before, each row carried `NO c14: {"unverified": [{"note": "docs/design/2026-10-10_DN-043_...", "why": "prior-art
verdict is fail: docs/design/2026-10-21_DN-043_ADDENDUM_03_revision_retirement_and_holds.md:30 library receipt
malformed: rows must be a comma-separated list of row ids, or none; ..."}]}`. After, the same note is printed as
`listed (not a hold): docs/design/2026-10-10_DN-043_...: prior-art verdict is fail: ...`, and no criterion carries it.

c6 and c7 are the in-flight session's: c6 is its claim (`cb06d7f3`, since 08:41Z), and c7 is the dirty tree it leaves
(`seldon_events.jsonl`). Every other candidate in squiddy fails on the same two at both readings. So when that session
ends, the four tasks are candidates under this branch's code: they fail on nothing else. Under main's code they would
still be refused on c14.

squiddy's `seldon go` backlog under this branch (`/tmp/sel130/backlog.py`, 1.2 s) lists 13 note families without a
passing verdict, DN-043 among them, each "Nothing is held on them (AD-036-R44)".

## seldon SEL-118

SEL-118 (`ba8227a9`) is `completed` in seldon's graph. It was held on AD-020 ADDENDUM 01's family, the dispatcher
filed SEL-121 for it (2026-12-03T10:11:05Z), SEL-121 recorded a passing family verdict (`b497d1088160`), and SEL-118
then launched and merged. It cannot be shown as a candidate now because it is no longer open. Under this branch it
would not have been held: `evaluate` has no c14 (test
`test_a_task_whose_governing_family_fails_is_a_launch_candidate`). seldon's own `dispatch status` on 2026-12-04 shows
no candidate held on c14 under main either.
