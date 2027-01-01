# SEL-398: squiddy's answer, checked on 2027-01-01 (squiddy main at 1c1cc5a5)

| squiddy's answer | Checked here |
|---|---|
| commit `30577111` | on main as `03797f4d` (16:26 UTC); the first sha is not on main |
| the block is a copy with `repositories:` added | yes; the two files' `recall:` blocks, parsed, differ only in `selection` and `audit`, which squiddy's lacks |
| reads squiddy, seldon, arnold, factory | the same four |
| selection `lexical` | no `selection:` in the block, so `lexical` |
| context manager's command and 30 s limit unchanged | the same values |
| the reference and the copy hand over the same records | the same 24 ids in the same order, in squiddy's `recall.txt` |
| SQ-322 loses AD-036-R68, which it used | yes |

The search was run again with squiddy's own `docs/evidence/sq329/search.py`, its `seldon.yaml` on main and this branch's seldon code:
`search_on_main.txt`. Its 24 records are those squiddy recorded, in the same order.

The seldon release in use (`a5ee7803`) holds SEL-370, so it reads `repositories:`. No squiddy task has been registered since the change, so
no real registration shows a factory record yet; these are replays.

The last squiddy search before the change was SQ-329's own registration, 16:03 UTC.
