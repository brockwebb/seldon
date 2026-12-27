# SEL-344: the 24 relaunches replayed under the new rule

2026-12-27. `tools/replay.py` cloned the repositories into this task's scratch folder, put each kept branch back in a worktree of its
name, and asked the rule's own code where the redrive would go, on the records as they stood. The clones are removed. No gate was
run and no repository was changed. Rows of private repositories carry ids and counts only.

## Predicted and actual

| | Predicted | Actual |
|---|---|---|
| As filed: merged by the pass with no session | 0 | 0 |
| As filed: a session in the kept tree | 24 | 24 |
| As filed: a new tree | 0 | 0 |
| With no addendum: merge path / session | 13 / 11 | 13 / 11 |
| Of those 13, apply to main and needed no change | 3 to 5 | 4 (rows 9, 18, 19, 23) |

## What it says

- **Every one of the 24 goes on in its kept tree.** Before, none did.
- **None would have skipped its session**, because each had an addendum. The rule reads an addendum as something to do, and cannot tell
  one that only says "bring the commits over" from one that asks for a change.
- **Four sessions had nothing to do but land the work.** They spent 307,844 of the 1,911,723 tokens. Redriven with no addendum they
  would have gone to the merge path. Whether their gate would then have been green is not known: the replay runs none.
- **Two more were blocked by a cause fixed elsewhere** (rows 11 and 12, the gate's own interpreter) and are classed `branch`, because
  the branch changed a failed file. `--regate` is for these. They spent 134,385 tokens.
- **Four would have gone to the merge path and most likely been red again** (rows 1, 2, 16, 17): the branch needed a line. That costs a gate, and
  the block then stands as it did. A check-in that knows this writes the addendum, as it did.
- What a session saves by starting in its kept tree is not measured here. It no longer copies commits over; it still settles
  conflicts, does what the addendum asks and runs its checks.

"Changed files beyond the kept ones" counts files whose change differs between the kept branch and the one that landed, the RESULT
aside. Row 9's 51 are another task's branch, landed with it on purpose.

## The rows

| # | Repo | Block | Class | Tokens | As filed | With no addendum | Kept commits apply to main | Relaunch changed files beyond the kept ones | It ended |
|---|---|---|---|---|---|---|---|---|---|
| 1 | factory 6769aaf7 | regate_red | unshared | 66499 | session | merge | yes | 1 | merged |
| 2 | factory 8cae1124 | regate_red | unshared | 66162 | session | merge | yes | 1 | merged |
| 3 | seldon a77e1280 | register_invalid | - | 54406 | session | session | yes | 1 | merged |
| 4 | seldon f50700e2 | rebase_conflict | - | 61633 | session | session | no | 2 | merged |
| 5 | seldon cdf93031 | regate_red | branch | 62431 | session | session | yes | 2 | merged |
| 6 | seldon 187f0811 | regate_red | branch | 58178 | session | session | yes | 2 | merged |
| 7 | seldon 04d62af2 | regate_red | flake | 82208 | session | merge | no | 4 | merged |
| 8 | seldon 8cb596fe | regate_red | branch | 78355 | session | session | no | 1 | merged |
| 9 | seldon d78e86a2 | regate_red | flake | 71810 | session | merge | yes | 51 | merged |
| 10 | seldon 50fcaf0c | regate_red | unclassed | 174069 | session | merge | no | 1 | merged |
| 11 | squiddy 7926634d | regate_red | branch | 74131 | session | session | yes | 1 | merged |
| 12 | squiddy 6490c0e9 | regate_red | branch | 60254 | session | session | yes | 0 | merge_blocked rebase_conflict |
| 13 | squiddy 77acd9b1 | regate_red | branch | 64366 | session | session | no | 1 | merged |
| 14 | squiddy 6490c0e9 | rebase_conflict | - | 64087 | session | session | no | 1 | merged |
| 15 | squiddy 3babbc44 | rebase_conflict | - | 74158 | session | session | no | 1 | merged |
| 16 | critical-thinking-ai 4ec4b797 | regate_red | unshared | 67416 | session | merge | yes | 3 | merged |
| 17 | critical-thinking-ai 51de3890 | regate_red | unshared | 77360 | session | merge | yes | 2 | merged |
| 18 | arnold 7420c207 | ungated | - | 81291 | session | merge | yes | 1 | merged |
| 19 | arnold afd5501a | ungated | - | 89298 | session | merge | yes | 1 | merged |
| 20 | arnold 8e5aefe8 | ungated | - | 99293 | session | merge | no | not readable | merge_blocked regate_red |
| 21 | arnold d87cb3bb | ungated | - | 91522 | session | merge | no | 4 | merge_blocked regate_red |
| 22 | arnold d87cb3bb | rebase_conflict | - | 111670 | session | session | no | 4 | merge_blocked regate_red |
| 23 | arnold d87cb3bb | regate_red | unshared | 65445 | session | merge | yes | 0 | merged |
| 24 | arnold 3eac87ea | ungated | - | 115681 | session | merge | no | 7 | merged |
