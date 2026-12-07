# FAC-296: seldon's queue, measured from its event store

Written by `docs/evidence/fac296/seldon_flow_measure.py --since 2026-11-30 --now 2026-12-07T16:00:00+00:00`. Zero tokens. UTC.

Event lines read: seldon 21274 (unparseable: 0); critical-thinking-ai 4910 (unparseable: 0); squiddy 14940 (unparseable: 0); hazbrief-mcp 15369 (unparseable: 0).

## 1. Filings in and closed per UTC day

A filing is a task created with `task_kind: filing`. Closed means its first change to a terminal state (completed, withdrawn, superseded). `open at end` counts every filing ever filed and not yet closed.

| UTC day | filed (from factory) | closed | open at end | non-filing tasks created | tasks merged | launches |
|---|---|---|---|---|---|---|
| 2026-11-30 | 6 (5) | 5 | 6 | 7 | 6 | 11 |
| 2026-12-01 | 5 (5) | 2 | 9 | 21 | 18 | 18 |
| 2026-12-02 | 15 (14) | 0 | 24 | 18 | 17 | 22 |
| 2026-12-03 | 8 (7) | 2 | 30 | 22 | 16 | 21 |
| 2026-12-04 | 8 (7) | 9 | 29 | 21 | 18 | 20 |
| 2026-12-05 | 17 (17) | 9 | 37 | 8 | 11 | 21 |
| 2026-12-06 | 0 (0) | 5 | 32 | 17 | 12 | 15 |
| 2026-12-07 | 0 (0) | 0 | 32 | 13 | 3 | 5 |
| total | 59 (55) | 32 | | | | |

Filed -> closed, for the filings closed since 2026-11-30: n=32, median 59.08 h, p80 80.55 h, max 115.29 h, sum 1828.1 h.

Who closed them: 15 by `cc` (by an answering task's return); 9 by `cc` (no answering task recorded); 8 by `dispatcher` (by an answering task's return).

## 2. Every open filing and its age

Open filings at 2026-12-07T16:00Z: 32 ([('factory', 30), ('squiddy', 2)]). Age: n=32, median 64.31 h, p80 100.18 h, max 168.91 h, sum 2458.0 h. Older than 24 h: 32; older than 72 h: 15.

A seldon task file (not a RESULT, an addendum or another filing) that names the filing's id or file: an open task names 7; only finished or unregistered files name 19; nothing names 6.

| filing | from | filed | age h | task files that name it (state) | name |
|---|---|---|---|---|---|
| 2aa30e8a | squiddy | 2026-11-30T15:05Z | 168.9 | SEL-116 (completed), SEL-115 (completed), SEL-105 (completed) | filing from squiddy a relative shared ontology source is resolved agai |
| 8d5a7a97 | factory | 2026-12-02T02:05Z | 133.9 | SEL-113 (completed), SEL-137 (completed), SEL-105 (completed) | filing from factory a pass that cannot read its opt in refuses the check in and deferrals  |
| d53f7a66 | factory | 2026-12-02T09:06Z | 126.9 | SEL-102 (completed) | filing from factory a change to the gate command cannot pass a merge gate that runs mains  |
| a3998de4 | factory | 2026-12-02T11:55Z | 124.1 | SEL-163 (blocked), SEL-102 (completed) | filing from factory a red merge gate is retried without being classed and two ways a gate  |
| 7e62621f | factory | 2026-12-03T07:36Z | 104.4 | SEL-168 (blocked), SEL-152 (completed) | filing from factory a registered tasks exclusive and touches can be changed only by editin |
| 4a5a4b5f | factory | 2026-12-03T08:06Z | 103.9 | SEL-152 (completed) | filing from factory registration recall prints a failure class arm above its hits |
| dc4c5ad8 | factory | 2026-12-03T11:49Z | 100.2 | SEL-122 (completed), SEL-165 (blocked), SEL-152 (completed) | filing from factory the breaker reading matches its own text inside a tool result so a ses |
| 6414b62a | factory | 2026-12-03T11:50Z | 100.2 | SEL-152 (completed) | filing from factory registration warns of a c7 refusal when the event store is outside the |
| cdeb2ec7 | factory | 2026-12-03T22:48Z | 89.2 | SEL-166 (blocked), SEL-152 (completed) | filing from factory the session fixture that deletes its own pytest basetemp unlocks anoth |
| c5d8f1b8 | factory | 2026-12-04T00:40Z | 87.3 | SEL-152 (completed) | filing from factory superseding an answering task by its replay drops the filings return |
| 61723744 | factory | 2026-12-04T00:59Z | 87.0 | SEL-167 (blocked), SEL-152 (completed) | filing from factory a stop gate whose part had no check that ran says pass and nothing ann |
| c9b931e4 | factory | 2026-12-04T01:36Z | 86.4 | SEL-152 (completed) | filing from factory a repository can be adopted for dispatch with no merge gate and nothin |
| ec971277 | factory | 2026-12-04T05:43Z | 82.3 | SEL-152 (completed) | filing from factory a dispatched session can signal processes it did not start |
| daedf226 | factory | 2026-12-04T05:43Z | 82.3 | SEL-152 (completed) | filing from factory a task deferred for concurrency is recorded nowhere factorys tick read |
| 99f90f8b | factory | 2026-12-04T15:16Z | 72.7 | SEL-152 (completed) | filing from factory a redrive of a merge blocked task launches a fresh |
| e05db53f | squiddy | 2026-12-04T22:56Z | 65.1 | SEL-152 (completed) | filing from squiddy a gate record project has no route to complete a held task under r41 |
| 3b939985 | factory | 2026-12-05T00:26Z | 63.6 | SEL-152 (completed) | filing from factory a return written for an answering task that has al |
| 454661b4 | factory | 2026-12-05T02:25Z | 61.6 | SEL-152 (completed) | filing from factory a task merged and then held return unfiled has no act that ends the ho |
| 36081464 | factory | 2026-12-05T02:31Z | 61.5 | SEL-152 (completed) | filing from factory a dispatched session s copies in the temporary fol |
| cb542863 | factory | 2026-12-05T02:44Z | 61.3 | SEL-152 (completed) | filing from factory a kept run s registered follow ups reach main s re |
| cca0dbbd | factory | 2026-12-05T04:16Z | 59.7 | SEL-152 (completed) | filing from factory after sel 112 two kinds of finished tree stay on disk |
| cf8ad351 | factory | 2026-12-05T05:01Z | 59.0 | SEL-152 (completed) | filing from factory a return whose steps run a build a release or an e |
| 39b75131 | factory | 2026-12-05T07:29Z | 56.5 | SEL-152 (completed) | filing from factory a stop gate that recorded no plan stands in for the gate command and m |
| b274a116 | factory | 2026-12-05T10:13Z | 53.8 | SEL-155 (blocked) | filing from factory a launch the weekly usage limit refuses is blocked and nothing relaunc |
| ccb65b31 | factory | 2026-12-05T11:49Z | 52.2 | none | filing from factory a return takes the majority prefix which in factory is the coordinatio |
| 4f82a76a | factory | 2026-12-05T13:30Z | 50.5 | none | filing from factory finished work first decision md line 66 quotes fin |
| 3d50239c | factory | 2026-12-05T18:34Z | 45.4 | SEL-163 (blocked) | filing from factory ad 034 r42 never redrives in a project with no slices |
| 6471562e | factory | 2026-12-05T18:51Z | 45.1 | none | filing from factory the cause of factory s dirty tree of 2026 12 05 as |
| f8637fd8 | factory | 2026-12-05T18:57Z | 45.0 | none | filing from factory the operator wants one thing called library factor |
| d5747148 | factory | 2026-12-05T19:10Z | 44.8 | 2026-12-06_SEL-160_a_seldon_re (unregistered) | filing from factory sel 146 removed a parameter factory s merge gate t |
| 3131b993 | factory | 2026-12-05T21:13Z | 42.8 | none | filing from factory a lane task waiting on a running lane task gets no line in the pass |
| 4da8d355 | factory | 2026-12-05T23:20Z | 40.7 | none | filing from factory seldons one lane is ninety percent busy and a filing takes a median of |

## 3. Per launched task: where its time went

For every non-filing task with a launch since the window opened. `wait` is created -> first launch (a redriven task's later waits are in `launches`). `session` is the sum of `dispatch_finished.wall_clock_s`. `gate` is the sum of its `gate_run` seconds at call site `merge_gate`. `launch->end` is first launch -> last finish. `outcomes` is every finish in order.

Tasks: 113. Launched more than once: 16. Merge-gated more than once: 7.

- created -> first launch: n=113, median 7.50 h, p80 10.59 h, max 173.01 h, sum 1040.2 h
- session time per task: n=113, median 0.97 h, p80 1.44 h, max 6.32 h, sum 124.5 h
- merge-gate time per task: n=113, median 0.00 h, p80 0.63 h, max 2.95 h, sum 28.5 h
- first launch -> last finish: n=113, median 1.24 h, p80 2.92 h, max 34.45 h, sum 354.6 h
- created -> merged, for the 101 whose last finish is `merged`: n=101, median 9.73 h, p80 14.69 h, max 174.88 h, sum 1288.0 h

The 25 longest by first launch -> last finish:

| task | created | wait h | launches | session h | merge gates | gate h | launch->end h | outcomes |
|---|---|---|---|---|---|---|---|---|
| SEL-145 | 12-04T20:03 | 5.63 | 3 | 2.04 | 2 | 1.29 | 34.45 | session_failed -> merge_blocked:regate_red -> merged |
| SEL-136 | 12-04T08:46 | 9.65 | 2 | 1.51 | 2 | 1.04 | 34.36 | merge_blocked:regate_red -> merged |
| SEL-147 | 12-04T20:06 | 5.78 | 2 | 0.90 | 1 | 0.72 | 22.32 | session_failed -> merged |
| SEL-074 | 11-29T23:56 | 6.08 | 3 | 2.76 | 3 | 2.95 | 18.20 | merge_blocked:regate_red -> merge_blocked:regate_red -> merged |
| SEL-146 | 12-04T20:04 | 5.71 | 2 | 0.94 | 1 | 0.69 | 16.47 | session_failed -> merged |
| SEL-076 | 11-30T10:04 | 4.66 | 2 | 1.94 | 2 | 1.45 | 16.19 | merge_blocked:regate_red -> merge_blocked:regate_red |
| SEL-148 | 12-05T02:17 | 22.06 | 2 | 1.50 | 2 | 1.29 | 15.12 | merge_blocked:regate_red -> merged |
| SEL-144 | 12-04T19:43 | 5.87 | 2 | 1.10 | 1 | 1.00 | 14.85 | session_failed -> merged |
| SEL-143 | 12-04T19:14 | 6.26 | 2 | 0.98 | 1 | 0.77 | 12.65 | session_failed -> merged |
| SEL-142 | 12-04T18:50 | 6.57 | 2 | 1.56 | 1 | 0.68 | 10.82 | session_failed -> merged |
| SEL-141 | 12-04T18:23 | 6.92 | 2 | 0.87 | 1 | 0.81 | 8.51 | session_failed -> merged |
| SEL-172 | 12-07T00:42 | 7.45 | 1 | 6.32 | 1 | 0.89 | 7.62 | merged |
| SEL-094 | 12-01T23:55 | 8.04 | 3 | 1.68 | 3 | 0.06 | 6.84 | merge_blocked:regate_red -> merge_blocked:regate_red -> merged |
| SEL-099 | 12-02T10:11 | 3.20 | 3 | 0.69 | 3 | 0.13 | 5.67 | merge_blocked:regate_red -> merge_blocked:rebase_conflict -> merged |
| SEL-140 | 12-04T14:17 | 10.92 | 2 | 1.00 | 1 | 0.71 | 4.78 | session_failed -> merged |
| DIAG-002 | 12-03T01:04 | 3.26 | 1 | 0.85 | 0 | 0.00 | 4.28 | stop_gate_unpassed -> merged |
| SEL-079 | 11-30T18:49 | 7.35 | 1 | 3.92 | 0 | 0.00 | 3.93 | merged |
| SEL-169 | 12-06T17:56 | 0.42 | 1 | 3.84 | 0 | 0.00 | 3.84 | parts_not_in_merge |
| REVIEW-004 | 11-30T03:25 | 6.40 | 2 | 2.78 | 0 | 0.00 | 3.76 | interrupted -> merged |
| SEL-139 | 12-04T13:46 | 10.75 | 2 | 1.44 | 0 | 0.00 | 3.66 | session_failed -> merged |
| SEL-077 | 11-30T10:05 | 9.68 | 1 | 1.36 | 1 | 0.87 | 3.25 | merged |
| SEL-175 | 12-07T01:56 | 1.14 | 1 | 2.47 | 1 | 0.57 | 3.05 | merged |
| SEL-101 | 12-02T11:56 | 7.22 | 1 | 1.30 | 0 | 0.00 | 2.92 | merged |
| SEL-120 | 12-03T08:57 | 10.78 | 1 | 1.02 | 0 | 0.00 | 2.53 | merged |
| SEL-073 | 11-29T22:13 | 5.26 | 1 | 1.54 | 1 | 0.86 | 2.40 | merged |

## 4. Tasks launched or merge-gated more than once, and why

| task | launches | merge gates | gate h | outcomes in order | each merge gate's failed files (or outcome) | redriven by |
|---|---|---|---|---|---|---|
| REVIEW-004 | 2 | 0 | 0.00 | interrupted -> merged |  | dispatcher(auto) |
| SEL-074 | 3 | 3 | 2.95 | merge_blocked:regate_red -> merge_blocked:regate_red -> merged | test_dispatch_parallel.py; test_dispatch_parallel.py; pass | desktop, desktop |
| SEL-076 | 2 | 2 | 1.45 | merge_blocked:regate_red -> merge_blocked:regate_red | test_dispatch_parallel.py; test_friction002_auto_mode.py | cc |
| SEL-094 | 3 | 3 | 0.06 | merge_blocked:regate_red -> merge_blocked:regate_red -> merged | fail; fail; pass | cc, cc |
| SEL-099 | 3 | 3 | 0.13 | merge_blocked:regate_red -> merge_blocked:rebase_conflict -> merged | fail; pass; pass | cc, human |
| SEL-136 | 2 | 2 | 1.04 | merge_blocked:regate_red -> merged | test_cadence_pass.py+test_desk004r_tool_commits_what_it_writes.py+test_disp001_launch.py; pass | cc |
| SEL-139 | 2 | 0 | 0.00 | session_failed -> merged |  | desktop |
| SEL-140 | 2 | 1 | 0.71 | session_failed -> merged | pass | desktop |
| SEL-141 | 2 | 1 | 0.81 | session_failed -> merged | pass | desktop |
| SEL-142 | 2 | 1 | 0.68 | session_failed -> merged | pass | desktop |
| SEL-143 | 2 | 1 | 0.77 | session_failed -> merged | pass | desktop |
| SEL-144 | 2 | 1 | 1.00 | session_failed -> merged | pass | desktop |
| SEL-145 | 3 | 2 | 1.29 | session_failed -> merge_blocked:regate_red -> merged | test_sel149_a_filing_leaves_no_registered_uncommitted_file.py; pass | desktop, cc |
| SEL-146 | 2 | 1 | 0.69 | session_failed -> merged | pass | desktop |
| SEL-147 | 2 | 1 | 0.72 | session_failed -> merged | pass | desktop |
| SEL-148 | 2 | 2 | 1.29 | merge_blocked:regate_red -> merged | test_sel149_a_filing_leaves_no_registered_uncommitted_file.py; pass | cc |

Every finish since the window opened, by outcome: 101 merged; 10 merge_blocked:regate_red; 10 session_failed; 5 return_unfiled; 3 stop_gate_unpassed; 2 parts_not_in_merge; 1 interrupted; 1 merge_blocked:rebase_conflict; 1 classifier_breaker; 1 hard_stopped.

- merge gates at tier `full`: n=43, median 0.65 h, p80 0.86 h, max 1.15 h, sum 28.2 h; not passed: 10
- merge gates at tier `scoped`: n=5, median 0.06 h, p80 0.07 h, max 0.09 h, sum 0.3 h; not passed: 0
- every gate run on record since the window opened, by (call site, tier, outcome): 39 ('stop_gate', 'scoped', 'pass'); 36 ('merge_gate', 'full', 'pass'); 14 ('merge_gate', 'full', 'fail'); 10 ('stop_gate', 'scoped', 'fail'); 9 ('cli', 'full', 'pass'); 5 ('cli', 'full', 'fail'); 5 ('merge_gate', 'scoped', 'pass'); 3 ('cli', 'scoped', 'pass'); 2 ('scheduled', 'full', 'pass'); 1 ('cli', 'full', 'timeout'); 1 ('cli', 'scoped', 'fail') (whole store).

## 5. The lane: busy, idle, and idle with work waiting

Busy is the union of every launch -> the finish that follows it (the finish is written after the merge round, so the merge gate is inside it). Idle is the rest of the window. `open tasks` at a moment are non-filing tasks created and not yet launched, blocked or closed; some of them wait on an order edge or a premise and could not have launched, so `idle with a task open` is an upper bound on avoidable idle.

Window 2026-11-30T00:00Z to 2026-12-07T16:00Z: 184.00 h. Busy 161.24 h (88%), of which sessions 124.55 h and merge gates 28.53 h. Idle 22.76 h (12%), of which 20.24 h with at least one task open.

Per UTC day:

| UTC day | busy h | session h | merge-gate h | idle h | idle with a task open h |
|---|---|---|---|---|---|
| 2026-11-30 | 22.49 | 14.15 | 5.51 | 1.51 | 1.51 |
| 2026-12-01 | 21.07 | 17.26 | 3.65 | 2.93 | 2.93 |
| 2026-12-02 | 21.73 | 18.11 | 0.57 | 2.27 | 2.27 |
| 2026-12-03 | 21.21 | 18.94 | 2.00 | 2.79 | 2.79 |
| 2026-12-04 | 21.36 | 16.81 | 2.29 | 2.64 | 2.64 |
| 2026-12-05 | 21.29 | 13.37 | 7.53 | 2.71 | 2.71 |
| 2026-12-06 | 18.02 | 14.37 | 4.96 | 5.98 | 3.46 |
| 2026-12-07 | 14.06 | 11.54 | 2.02 | 1.94 | 1.94 |

The 12 longest idle gaps:

| from | to | h | of it with a task open h | dispatcher events inside (stuck, refused, held, session_failed) |
|---|---|---|---|---|
| 12-06T08:06 | 12-06T10:43 | 2.60 | 0.09 | {'held ring': 1} |
| 12-06T22:11 | 12-07T00:45 | 2.56 | 2.56 | {'held ring': 11} |
| 12-01T21:06 | 12-01T22:13 | 1.11 | 1.11 | {'refused:environment_in_flight': 1} |
| 12-07T02:36 | 12-07T03:05 | 0.48 | 0.48 | {'stuck:dirty_tree': 4, 'held ring': 2} |
| 11-30T00:00 | 11-30T00:26 | 0.44 | 0.44 | {'held ring': 1} |
| 12-07T06:08 | 12-07T06:33 | 0.41 | 0.41 | {'stuck:dirty_tree': 4, 'held ring': 1} |
| 12-05T20:21 | 12-05T20:33 | 0.21 | 0.21 |  |
| 12-03T22:15 | 12-03T22:26 | 0.19 | 0.19 |  |
| 12-05T00:20 | 12-05T00:31 | 0.18 | 0.18 |  |
| 12-05T01:53 | 12-05T02:03 | 0.18 | 0.18 | {'held ring': 2, 'refused:environment_in_flight': 1} |
| 12-03T04:46 | 12-03T04:56 | 0.18 | 0.18 |  |
| 12-05T16:26 | 12-05T16:37 | 0.17 | 0.17 |  |

## 6. Merge gates red on the same test files in two or more tasks (ADDENDUM 01)

A red that two different tasks' merge gates share is not one branch's: it is main's, the environment's or a flaky test's. Each row is one set of failed files in one repository; a new episode starts when more than 12 h pass between two reds of the same set. `span` is the first red gate's start to the last red gate's end. What turned main red is not in the event store and is named only where it was read.

| repository | failed files | tasks | red gates | first red started | last red ended | span h | gate h spent | tasks |
|---|---|---|---|---|---|---|---|---|
| seldon | test_dispatch_parallel.py | 2 | 3 | 11-30T08:34 | 11-30T17:25 | 8.85 | 2.84 | SEL-074, SEL-076 |
| seldon | (no failed file named: fail) | 2 | 3 | 12-02T08:58 | 12-02T13:51 | 4.89 | 0.00 | SEL-099, SEL-094 |
| seldon | test_sel149_a_filing_leaves_no_registered_uncommitted_file.py | 2 | 2 | 12-05T21:47 | 12-06T01:47 | 4.00 | 1.33 | SEL-145, SEL-148 |
| critical-thinking-ai | test_review003f1_ctai009.py | 2 | 2 | 12-02T04:32 | 12-02T06:03 | 1.51 | 0.44 | CTAI-058, REVIEW-007 |

Red merge gates whose failed-file set no other task shared within 12 h (a branch's own red, or a red no second task met): 2 in seldon; 2 in critical-thinking-ai.

