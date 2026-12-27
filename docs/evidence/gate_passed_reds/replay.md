# What an earlier red costs a gate, and what it catches

**Read by:** `replay.py` (SEL-337 step 1), over the `gate_run` events of five repositories from 2026-12-13T19:00Z to
2026-12-27T19:00Z. 446 gates had a budget; in 434 the candidates cost more than it, and those are planned again here.
`rows.jsonl` holds one row per gate, with every file that ran for an earlier red.

**What each rule does with a file that failed lately and that the change did not edit:**

- **(a)** as it was: it runs whatever it costs.
- **(b)** once a later run on main, or on a branch that has since landed, passed it, it comes first inside the budget.
- **(c)** it comes first inside the budget, passed or not.

| Rule | Planned test-seconds | Saved | Gates over budget | Reds the change caused that it would have let through |
|---|---:|---:|---:|---:|
| (a) | 228,751 | 0 | 62 | 0 |
| (b) | 193,554 | 35,197 | 30 | 0 |
| **(c), taken** | **189,941** | **38,810** | **25** | **0** |

The task fixed the choice before this was read: the rule that saves the most among those that let through no red the change
itself caused. That is (c), by 3,613 test-seconds. The 25 gates still over budget are there for files the change edited, or
for main's red.

- **Nearly all of it is seldon's:** 37,321 of the 38,810. squiddy saves 1,178, factory 186, slosh-pipe 126 and
  critical-thinking-ai nothing, since its window is 0 and no last red reached a budgeted gate there.
- **It is session time, not the queue's.** Stop gates save 34,382, gates run by hand 3,505, re-gates 923, merge gates 0.
- **330 of the 397 reruns were of a file that had passed since** on main or a landed branch. 30 failed again.

## The reds a rule would have left out

Compared with (a), (b) leaves out one red file and (c) two. All three are in two seldon gates of 2026-12-26, and the change
caused none of them.

| Gate | File | Left out by | Whose fault |
|---|---|---|---|
| 08:08:38, SEL-314 | `test_sel098_optimistic_launch.py` | (c) | The machine's. One wait of 90 s ran out at a load near 150 on 10 cores. SEL-314 timed the test with and without its change, three pairs: 240, 189, 219 s before and 239, 190, 224 s after (`docs/evidence/pass_step_times/settle.txt`). |
| 10:16:09, SEL-315 | `test_sel098_optimistic_launch.py` | (c) | The machine's. The next gate passed on a commit that differs from the red one only in the task's RESULT (86505fec to 93812705). |
| 10:16:09, SEL-315 | `test_sel098_kept_hold.py` | (b) | The same. |

SEL-321 then found the cause in the tests: fixed waits that a loaded machine outlasts
(`docs/evidence/red_main_dispatcher_waits/waits.md`). Main had failed the same tests at 06:48Z, before either change.

Four more red files are left out under all the rules, (a) too. Their gates were planned by older releases, which charged or
ordered files differently. They do not bear on the choice.

## What (c) costs that the choice did not ask about

**A branch's own red may not be run again.** If a file failed in this branch's last gate and does not fit, the next gate can pass
without it. Twice in 14 days (c) would have done that: seldon 2026-12-26T11:06:19 (`test_sel098_kept_hold.py`, 878 s) and squiddy
2026-12-24T07:42:18 (`test_sq050r_wide_bucket_bulk.py`, 132 s). Neither red came from the change: the first is above, and
squiddy's REVIEW-014 records that the fault predates it. The gate names such a file in `owed`, so main's whole run follows.

Keeping those files outside the budget (`c_own` in the script) would cost 751 test-seconds more in the 14 days and put two more gates over
budget. It was priced after the results were read, so it was no candidate.

## How far to trust the numbers

- **The plans are made again, not read.** All rules use the planner of 2026-12-27 on each gate's own candidates, table, settings and
  history. Under (a) it makes the recorded plan in 69 of the 70 gates since 2026-12-26T17:00Z, after SEL-329 landed. Before, the rules were
  others, so fewer match.
- **Test-seconds are not wall time.** The reach table's clock runs slower than a gate's (SEL-329).
- **The shipped rule was checked against this script:** `gate_budget.apply` makes the plan of (c) in 434 of 434 gates.
- **The sample of reds is small.** 30 reruns failed again. The 24 of factory and squiddy fit the budget and run under every rule.
- **A pass is read from the rows the runner wrote** (`gate_plan.files_passed`) or from a passing whole run, and only in a run that began
  after the red. A gate whose logs are gone shows no pass, so "not passed since" may be too high.

## The tables

`b_own` is (b) with the branch's own red kept outside the budget; it makes the same plans as (b) in every gate.

| Repository | Budgeted gates | Over what they had to choose from (binding) | Not readable | Rule (a) makes the recorded plan | Over budget under (a) | under (b) | under (c) |
|---|---|---|---|---|---|---|---|
| seldon | 83 | 83 | 0 | 37 of 83 | 34 | 11 | 8 |
| squiddy | 99 | 91 | 0 | 15 of 91 | 11 | 6 | 4 |
| factory | 198 | 198 | 0 | 46 of 198 | 10 | 8 | 8 |
| slosh-pipe | 11 | 11 | 0 | 7 of 11 | 3 | 1 | 1 |
| critical-thinking-ai | 55 | 51 | 0 | 13 of 51 | 4 | 4 | 4 |

| Repository | Planned test-seconds, (a) | (b) | (b), own branch's red kept | (c) | Reds of the gate left out, (b) | (b), own kept | (c) |
|---|---|---|---|---|---|---|---|
| seldon | 130,981 | 97,182 | 97,182 | 93,660 | 94,364 | 3 | 3 | 4 | 4 |
| squiddy | 24,917 | 23,830 | 23,830 | 23,738 | 23,785 | 2 | 2 | 2 | 2 |
| factory | 51,482 | 51,296 | 51,296 | 51,296 | 51,296 | 0 | 0 | 0 | 0 |
| slosh-pipe | 2,909 | 2,784 | 2,784 | 2,784 | 2,784 | 0 | 0 | 0 | 0 |
| critical-thinking-ai | 18,463 | 18,463 | 18,463 | 18,463 | 18,463 | 0 | 0 | 0 | 0 |
| all | 228,751 | 193,554 | 193,554 | 189,941 | 190,692 | 5 | 5 | 6 | 6 |

| Repository | Files run for an earlier red (file and gate) | Test-seconds | Passed since on main or a landed branch | Passed since only on a branch not landed | Not passed since | Failed again in the gate | of those, passed since |
|---|---|---|---|---|---|---|---|
| seldon | 100 | 63,511 | 88 (56,742 s) | 3 (2,245 s) | 9 | 6 | 2 |
| squiddy | 136 | 6,704 | 91 (4,968 s) | 22 (741 s) | 23 | 17 | 0 |
| factory | 151 | 5,427 | 143 (5,261 s) | 1 (40 s) | 7 | 7 | 3 |
| slosh-pipe | 10 | 557 | 8 (557 s) | 0 (0 s) | 2 | 0 | 0 |
| critical-thinking-ai | 0 | 0 | 0 (0 s) | 0 (0 s) | 0 | 0 | 0 |
| all | 397 | 76,198 | 330 (67,528 s) | 26 (3,026 s) | 41 | 30 | 5 |

| Gate | File | Cost | Newest red before it | Same branch's red | Passed since | Would run under |
|---|---|---|---|---|---|---|
| seldon 2026-12-14T03:50:05 stop_gate fafc3c36 | tests/test_dispatch_serial_transcript.py | 173 | 2026-12-14T03:43:04 red_alone worktree-deep-drifting-crane 9a13b115 | no | no | a, b, b_own, c, c_own |
| seldon 2026-12-14T03:50:05 stop_gate fafc3c36 | tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py | 32 | 2026-12-14T03:43:04 red_alone worktree-deep-drifting-crane 9a13b115 | no | no | a, b, b_own, c, c_own |
| seldon 2026-12-14T08:35:08 stop_gate 11c42946 | tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py | 32 | 2026-12-14T03:50:05 stop_gate worktree-snappy-exploring-bubble fafc3c36 | no | 2026-12-14T08:02:13 stop_gate worktree-floating-popping-dusk 686a2ef7 | a, b, b_own, c, c_own |
| seldon 2026-12-26T08:08:38 stop_gate 9ee32a1d | tests/test_sel098_optimistic_launch.py | 461 | 2026-12-26T06:48:59 scheduled main e3af2f69 | no | no | a, b, b_own |
| seldon 2026-12-26T10:16:09 stop_gate 687d7004 | tests/test_sel098_kept_hold.py | 878 | 2026-12-26T06:48:59 scheduled main e3af2f69 | no | 2026-12-26T09:50:44 scheduled main c19a6e88 | a, c, c_own |
| seldon 2026-12-26T10:16:09 stop_gate 687d7004 | tests/test_sel098_optimistic_launch.py | 461 | 2026-12-26T08:08:38 stop_gate worktree-enumerated-greeting-rabbit 9ee32a1d | no | not landed: 2026-12-26T08:54:46 merge_gate worktree-enumerated-greeting-rabbit fbfa9862 | a, b, b_own |
| squiddy 2026-12-21T15:17:06 cli ff35aee0 | tests/test_sq010_kit_pass.py | 112 | 2026-12-21T15:14:24 stop_gate worktree-squishy-drifting-cocoa 9fdaf160 | yes | no | a, b, b_own, c, c_own |
| squiddy 2026-12-24T07:24:50 cli a322c662 | tests/test_sq050r_wide_bucket_bulk.py | 132 | 2026-12-24T07:21:31 stop_gate worktree-cosmic-popping-quill 2bc1c983 | yes | no | a, b, b_own, c, c_own |
| squiddy 2026-12-26T12:34:23 merge_gate 212ba14a | tests/test_a_served_work_carries_its_notices.py | 18 | 2026-12-26T12:17:58 merge_gate worktree-imperative-wibbling-anchor 22002ad2 | no | not landed: 2026-12-26T12:32:42 stop_gate worktree-quiet-spinning-plum 0b589789 | a, b, b_own, c, c_own |
| squiddy 2026-12-26T12:34:23 merge_gate 212ba14a | tests/test_a_silent_agency_takes_no_doi_off_an_entry.py | 77 | 2026-12-26T12:17:58 merge_gate worktree-imperative-wibbling-anchor 22002ad2 | no | not landed: 2026-12-26T12:32:42 stop_gate worktree-quiet-spinning-plum 0b589789 | a, b, b_own, c, c_own |
| squiddy 2026-12-26T12:34:23 merge_gate 212ba14a | tests/test_l001_openalex_admin.py | 9 | 2026-12-26T12:17:58 merge_gate worktree-imperative-wibbling-anchor 22002ad2 | no | not landed: 2026-12-26T12:32:42 stop_gate worktree-quiet-spinning-plum 0b589789 | a, b, b_own, c, c_own |
| squiddy 2026-12-26T12:34:23 merge_gate 212ba14a | tests/test_serve.py | 28 | 2026-12-26T12:17:58 merge_gate worktree-imperative-wibbling-anchor 22002ad2 | no | not landed: 2026-12-26T12:32:42 stop_gate worktree-quiet-spinning-plum 0b589789 | a, b, b_own, c, c_own |
| squiddy 2026-12-26T12:34:23 merge_gate 212ba14a | tests/test_sq269_a_batch_build_writes_the_authors_openalex_gave.py | 8 | 2026-12-26T12:17:58 merge_gate worktree-imperative-wibbling-anchor 22002ad2 | no | not landed: 2026-12-26T12:32:42 stop_gate worktree-quiet-spinning-plum 0b589789 | a, b, b_own, c, c_own |
| squiddy 2026-12-26T13:11:14 merge_gate ef1617e8 | tests/test_a_served_work_carries_its_notices.py | 18 | 2026-12-26T12:34:23 merge_gate worktree-quiet-spinning-plum 212ba14a | no | not landed: 2026-12-26T13:09:21 stop_gate worktree-tender-fluttering-sedgewick 7946ddcb | a, b, b_own, c, c_own |
| squiddy 2026-12-26T13:11:14 merge_gate ef1617e8 | tests/test_a_silent_agency_takes_no_doi_off_an_entry.py | 82 | 2026-12-26T12:34:23 merge_gate worktree-quiet-spinning-plum 212ba14a | no | not landed: 2026-12-26T13:09:21 stop_gate worktree-tender-fluttering-sedgewick 7946ddcb | a, b, b_own, c, c_own |
| squiddy 2026-12-26T13:11:14 merge_gate ef1617e8 | tests/test_l001_openalex_admin.py | 9 | 2026-12-26T12:34:23 merge_gate worktree-quiet-spinning-plum 212ba14a | no | not landed: 2026-12-26T13:09:21 stop_gate worktree-tender-fluttering-sedgewick 7946ddcb | a, b, b_own, c, c_own |
| squiddy 2026-12-26T13:11:14 merge_gate ef1617e8 | tests/test_serve.py | 28 | 2026-12-26T12:34:23 merge_gate worktree-quiet-spinning-plum 212ba14a | no | not landed: 2026-12-26T13:09:21 stop_gate worktree-tender-fluttering-sedgewick 7946ddcb | a, b, b_own, c, c_own |
| squiddy 2026-12-26T13:11:14 merge_gate ef1617e8 | tests/test_sq269_a_batch_build_writes_the_authors_openalex_gave.py | 10 | 2026-12-26T12:34:23 merge_gate worktree-quiet-spinning-plum 212ba14a | no | not landed: 2026-12-26T13:09:21 stop_gate worktree-tender-fluttering-sedgewick 7946ddcb | a, b, b_own, c, c_own |
| squiddy 2026-12-26T13:32:15 merge_gate ce87be46 | tests/test_a_served_work_carries_its_notices.py | 23 | 2026-12-26T13:11:14 merge_gate worktree-tender-fluttering-sedgewick ef1617e8 | no | not landed: 2026-12-26T13:29:20 stop_gate worktree-enumerated-bubbling-cook 166c9f38 | a, b, b_own, c, c_own |
| squiddy 2026-12-26T13:32:15 merge_gate ce87be46 | tests/test_a_silent_agency_takes_no_doi_off_an_entry.py | 99 | 2026-12-26T13:11:14 merge_gate worktree-tender-fluttering-sedgewick ef1617e8 | no | not landed: 2026-12-26T13:29:20 stop_gate worktree-enumerated-bubbling-cook 166c9f38 | a, b, b_own, c, c_own |
| squiddy 2026-12-26T13:32:15 merge_gate ce87be46 | tests/test_l001_openalex_admin.py | 9 | 2026-12-26T13:11:14 merge_gate worktree-tender-fluttering-sedgewick ef1617e8 | no | not landed: 2026-12-26T13:29:20 stop_gate worktree-enumerated-bubbling-cook 166c9f38 | a, b, b_own, c, c_own |
| squiddy 2026-12-26T13:32:15 merge_gate ce87be46 | tests/test_serve.py | 28 | 2026-12-26T13:11:14 merge_gate worktree-tender-fluttering-sedgewick ef1617e8 | no | not landed: 2026-12-26T13:29:20 stop_gate worktree-enumerated-bubbling-cook 166c9f38 | a, b, b_own, c, c_own |
| squiddy 2026-12-26T13:32:15 merge_gate ce87be46 | tests/test_sq269_a_batch_build_writes_the_authors_openalex_gave.py | 9 | 2026-12-26T13:11:14 merge_gate worktree-tender-fluttering-sedgewick ef1617e8 | no | not landed: 2026-12-26T13:29:20 stop_gate worktree-enumerated-bubbling-cook 166c9f38 | a, b, b_own, c, c_own |
| factory 2026-12-25T02:25:23 stop_gate f5cbda83 | tests/test_fac72.py | 40 | 2026-12-24T14:44:45 stop_gate worktree-pure-hugging-brook 36838a57 | no | 2026-12-25T01:58:33 stop_gate worktree-tranquil-rolling-kitten f9781e73 | a, b, b_own, c, c_own |
| factory 2026-12-25T11:00:31 stop_gate 2d2eb542 | tests/test_fac72.py | 40 | 2026-12-25T02:25:23 stop_gate worktree-temporal-weaving-pixel f5cbda83 | no | 2026-12-25T10:48:13 merge_gate worktree-streamed-fluttering-gizmo 03e23bd4 | a, b, b_own, c, c_own |
| factory 2026-12-26T01:11:44 stop_gate a528b51c | tests/test_fac72.py | 40 | 2026-12-25T11:00:31 stop_gate worktree-twinkling-tickling-turtle 2d2eb542 | no | 2026-12-25T17:50:54 scheduled main 538cfa9a | a, b, b_own, c, c_own |
| factory 2026-12-26T12:49:24 stop_gate 14425c8c | tests/test_a_repository_that_enters_needs_no_row.py | 2 | 2026-12-26T12:47:58 stop_gate worktree-wild-knitting-bubble 61bfbff7 | no | no | a, b, b_own, c, c_own |
| factory 2026-12-26T12:51:27 stop_gate 4b452dc3 | tests/test_a_repository_that_enters_needs_no_row.py | 2 | 2026-12-26T12:49:24 stop_gate worktree-expressive-drifting-cupcake 14425c8c | yes | no | a, b, b_own, c, c_own |
| factory 2026-12-26T12:51:36 stop_gate c9e68ba4 | tests/test_a_repository_that_enters_needs_no_row.py | 2 | 2026-12-26T12:49:24 stop_gate worktree-expressive-drifting-cupcake 14425c8c | yes | no | a, b, b_own, c, c_own |
| factory 2026-12-26T12:52:25 stop_gate db9ebca6 | tests/test_a_repository_that_enters_needs_no_row.py | 2 | 2026-12-26T12:51:36 stop_gate worktree-wild-knitting-bubble c9e68ba4 | yes | no | a, b, b_own, c, c_own |

## Red files each rule leaves out, all gates

| Gate, branch and file | Left out under |
|---|---|
| seldon 2026-12-25T18:50:24 c1d3c163 worktree-glowing-whistling-mountain tests/test_sel291_a_gate_that_fails_refuses.py | a, b, b_own, c, c_own |
| seldon 2026-12-25T20:07:12 c225d383 worktree-jaunty-fluttering-candle tests/test_an_order_written_during_a_pass_is_kept.py | a, b, b_own, c, c_own |
| seldon 2026-12-26T08:08:38 9ee32a1d worktree-enumerated-greeting-rabbit tests/test_sel098_optimistic_launch.py | c, c_own |
| seldon 2026-12-26T10:16:09 687d7004 worktree-precious-wibbling-moore tests/test_sel098_kept_hold.py | b, b_own |
| seldon 2026-12-26T10:16:09 687d7004 worktree-precious-wibbling-moore tests/test_sel098_optimistic_launch.py | c, c_own |
| squiddy 2026-12-26T12:17:58 22002ad2 worktree-imperative-wibbling-anchor tests/test_l001_openalex_admin.py | a, b, b_own, c, c_own |
| squiddy 2026-12-26T12:17:58 22002ad2 worktree-imperative-wibbling-anchor tests/test_serve.py | a, b, b_own, c, c_own |
