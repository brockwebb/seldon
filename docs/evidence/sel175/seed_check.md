# SEL-175: SEL-169's seeds, planned against the table the packaged recorder made

The task's stop condition: "The recording disagrees with SEL-169's table on the 22 real seeds (any miss): stop and
report the seed." It does not: **22 of 22 real seeds caught, 0 missed files, 0 full plans.**

**How.** SEL-171's own tool, unchanged: `python docs/evidence/sel171/tools/seed_check.py <worktree> /tmp/sel175/seeds
docs/evidence/sel175/data/seed_check.json`. It reads this branch's `seldon.yaml` gate block (table
`state/reach_table.json.gz`, recorded on `38a53fb0`), writes each of SEL-169's 25 seeds with SEL-169's own edit on a
branch from the table's commit, plans it with `gate_plan.plan`, and counts a miss when a test file SEL-169's whole-suite
judging found failing is not selected. Nothing is run but git and the planner: tokens 0.

| seed | kind | selected (SEL-171's table) | selected (this table) | failing | missed |
|---|---|---|---|---|---|
| S01 | in_process (a copy of the package) | 68 | 68 | 20 | 0 |
| S02 to S12 | in_process | 4, 2, 71, 54, 2, 52, 2, 1, 20, 13, 2 | the same | 4, 1, 68, 6, 1, 6, 2, 1, 20, 6, 1 | 0 |
| S13 to S15 | git hooks (a grandchild) | 119, 118, 118 | the same | 24, 118, 118 | 0 |
| S16 to S18 | Stop gate, tool gate, mcp-call (children) | 16, 66, 20 | the same | 1, 4, 19 | 0 |
| S20 to S22 | script, helper, constant | 1, 101, 10 | the same | 1, 96, 6 | 0 |
| S25 | the copied gate plugin (`copies`) | 6 | 6 | 6 | 0 |
| S19, S23, S24 | void (broke no test in SEL-169's runs) | 0, 48, 55 | 0, 48, 56 | 0 | - |

Every real seed selects the same number of test files from both tables. The one difference is void seed S24 (one file
more), which says nothing about safety.
