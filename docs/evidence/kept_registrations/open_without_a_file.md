# Open tasks whose task file main lacks

Read 2026-12-25, about 19:35 local time, by `survey.py` in this folder: every open task (`proposed`, `accepted`, `in_progress`, `blocked`)
in the graphs of the ten repositories in factory's registry, against each repository's main. Nothing was changed.

| Repository | Open tasks | Name a file | File not on main |
|---|---:|---:|---:|
| seldon | 51 | 47 | 0 |
| squiddy | 52 | 39 | 0 |
| hazbrief-mcp | 5 | 3 | 0 |
| ai-readiness-kg | 19 | 5 | 0 |
| icsp_notebook | 51 | 6 | 1 |
| arnold | 18 | 18 | 0 |
| aacps-ai-policy | 1 | 1 | 0 |
| critical-thinking-ai | 11 | 11 | 0 |
| red-green-button | 1 | 1 | 0 |
| factory | 29 | 12 | 0 |

## The one

- **icsp_notebook `fdbc99ac`**, "reextraction with improved models", `blocked` since it was parked.
  - Its file is `parked/2026-09-09_reextraction_with_improved_models.md`. It is on disk. Git has never held it, because `parked/` is ignored
    (`.gitignore` line 222).
  - No kept branch is involved, and this change does not touch it.
  - **What clears it:** nothing needs to while it is parked. A blocked task is not looked at by the pass, so the new alarm does not ring for it. To
    take it up again, file it as a new task file in `cc_tasks/`, or withdraw it.

No open task lacks its file because of a kept finish today. Each earlier one was ended by a merge, a person or a withdrawal.

## What kept finishes did before this change

`history.py` reads every `worktree_kept` in the same stores and the tasks that kept session had registered (`history.jsonl`).

- Kept sessions had registered 48 tasks.
- For 29 of them main already had the file when the branch was kept.
- **17 waited without a file** until something brought it: median 1.8 hours, longest 5.6.
- **2 never got one:** squiddy `a53271fd` and `7d1c7fe9`, the filing's own cases, superseded by hand.
- 15 of those 19 name the kept task in `After:`, so they would have waited for it anyway. Four do not: factory FAC-306, squiddy SQ-269 and arnold's
  `9a26bcda` and `5930a079`. Those four are the ones a missing file held back.
