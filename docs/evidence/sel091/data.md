# SEL-092 Part A: what the tracked event store has cost, and what it has bought

**Task:** `cc_tasks/2026-12-01_SEL-092_where_the_event_store_lives_is_decided_from_sel079s_table_the_record_of_fourteen_fixes_and_held_prior_art_and_the_change_is_planned.md`.
The directory is `sel091` as the task's Touches and checks name it (ADDENDUM 01).
**How it was made:** `docs/evidence/sel091/data.py`, read-only, run from this worktree on 2026-12-01 at main `ad22fbaf`;
its whole output is `docs/evidence/sel091/data_out.txt` (every week of every repository). The repository list is
factory's `portfolio.repositories`, the one list (SEL-052). The fix list in section 3 was assembled by hand from
`git log main` and the decision register, and every row names its commit or record so it can be checked.

## 1. The table

### 1.1 `record:` commits and journal-only commits on main, since each store entered git

`record:` is the subject the reconcile gives the commit of machine-written lines (AD-038-R1). "Journal-only" is a
commit whose every changed path is a journal file (`seldon_events.jsonl`, `state/prior_art_queries.jsonl`,
`state/prior_art_verdicts.jsonl`, `governed/ledger/events.jsonl`), whatever its subject; it also counts registration,
return and Desktop commits of store lines.

| repository | store entered git | commits on main | `record:` | share | journal-only | share | merge-blocking or pass-stopping records naming the store or a sibling journal |
|---|---|---|---|---|---|---|---|
| seldon | `cecc3e12`, 2026-03-15 | 2,389 | 1,072 | 45% | 1,276 | 53% | 1 block (`union_invalid`) and 4 tasks blocked `regate_red` by the store's race tests (8 records) |
| factory | `daa31d7`, 2026-11-01 | 2,791 | 1,450 | 52% | 1,684 | 60% | 10 `dirty_tree` stuck entries on the store; 1 `union_invalid` on a test fixture named `seldon_events.jsonl` |
| hazbrief-mcp | `40dcebc0`, 2026-10-19 | 3,031 | 1,219 | 40% | 1,517 | 50% | 2 `ff_refused` (HB-155, HB-189), 1 `uncommitted_changes` on the store, 3 stuck on the query log |
| squiddy | `eec7ff41`, 2026-09-11 | 2,175 | 687 | 32% | 904 | 42% | 4 stuck on the store, 1 on the query log, 1 `rebase_conflict` on the store |
| critical-thinking-ai | `c60fb02`, 2026-11-25 | 668 | 334 | 50% | 390 | 58% | none |
| ai-readiness-kg | `b3aa1f84`, 2026-07-02 | 1,056 | 365 | 35% | 425 | 40% | 1 stuck on the query log |
| aacps-ai-policy | `8869c47`, 2026-11-01 | 104 | 30 | 29% | 50 | 48% | none |
| icsp_notebook | `5a36ae1`, 2026-04-17 | 427 | 1 | 0% | 41 | 10% | none (no dispatcher) |
| arnold | not tracked | - | - | - | - | - | not counted |

Seldon's own weeks show when the cost began: no `record:` commit until 2026-W41, then 31%, 58%, 50%, 31%, 57%, 49%,
44% and 66% of each week's commits (W42 to W49). The share follows the reconcile (AD-038-R1, 2026-10-17), which turned
every machine-written line into a commit of its own. SEL-079 ADDENDUM 01 counted 298 of 661 since 2026-11-23 at
`0d76566`; the same count at `ad22fbaf` is 448 of 899 (50%). Factory's two weeks since it began dispatching in
parallel (W48, W49) are 1,812 and 890 commits, 53% `record:` each.

### 1.2 Seconds each hooked record commit took

**No store records it.** No payload key in any of the nine stores times a commit (`data.py`, `timing_fields`:
"none" for every repository). What exists is measured evidence, not a running record:

| measurement | value | where |
|---|---|---|
| HOOK-001, 10 commits through the hooks, no load, 2026-10-09 | median 0.90 s, p95 1.03 s | `docs/evidence/hook001/hook_timing.json` |
| SEL-079, one store line through the hooks, main `a80031e`, load1 77 / 170 | 9.5 s / 12.8 s (median of 3) | `docs/evidence/sel079/commit_cost.py`, RESULT A2 |
| the same commit with `core.hooksPath=/dev/null` | 0.1 s | the same |
| SEL-079's fix (lazy CLI), through the hooks, load1 185 | 1.4 s | the same |
| the record commit inside the parallel test, tracked against untracked, after the fix | 1.7 s against 0.3 to 0.4 s | SEL-079 RESULT, B2 and A5 |

### 1.3 Every block, stuck entry and refusal whose reason names the store or a sibling journal

From `data_out.txt`; the store line of each record is printed there. `worktree_kept` repeats its `dispatch_finished`
and is not counted twice. A `regate_red` is counted only when its task's gate log (in the primary, gitignored, so
only each task's newest gate) names a test in `tests/test_dispatch_parallel.py`, the tests of the store's race and
of its hooked commits under load (SEL-078, SEL-079).

| repository | date | record | reason | task | files named |
|---|---|---|---|---|---|
| seldon | 2026-11-24 | dispatch_finished | union_invalid | 8315cc7a | seldon_events.jsonl |
| seldon | 2026-11-27 (two) | dispatch_finished | regate_red | e32c45ea (SEL-051) | test_union_merge_of_two_event_appends_is_valid |
| seldon | 2026-11-29 | dispatch_finished | regate_red | 32e90ff1 (REVIEW-003) | test_union_merge_of_two_event_appends_is_valid |
| seldon | 2026-11-30 (two) | dispatch_finished | regate_red | 247c3b91 (SEL-074) | test_union_merge_of_two_event_appends_is_valid |
| seldon | 2026-11-30, 12-01 | dispatch_finished | regate_red | 68107b7d (SEL-076) | test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge |
| squiddy | 2026-10-16 | dispatch_stuck | dirty_tree:event_log | 3944bfc2 | seldon_events.jsonl |
| squiddy | 2026-10-23 | dispatch_finished | rebase_conflict | 00203aed | seldon_events.jsonl |
| squiddy | 2026-11-05 (three tasks) | dispatch_stuck | dirty_tree:event_log | a0ecbe41, 9d368f6c, 57050003 | seldon_events.jsonl |
| squiddy | 2026-11-26 | dispatch_stuck | dirty_tree:event_log | 89aa7486 | state/prior_art_queries.jsonl |
| hazbrief-mcp | 2026-11-09 (three tasks) | dispatch_stuck | dirty_tree:event_log | 1daf117b, f0d4d910, 24491e99 | state/prior_art_queries.jsonl |
| hazbrief-mcp | 2026-11-11 | dispatch_finished | ff_refused, 3 attempts | 49768b52 (HB-155) | none recorded; git named the query log (AD-034 ADDENDUM 09) |
| hazbrief-mcp | 2026-11-16 | dispatch_finished | ff_refused, 3 attempts | f61999a7 (HB-189) | seldon_events.jsonl |
| hazbrief-mcp | 2026-11-18 | dispatch_finished | uncommitted_changes | b56a61a4 | seldon_events.jsonl |
| ai-readiness-kg | 2026-10-11 | dispatch_stuck | dirty_tree:event_log | 93333bc9 | state/prior_art_queries.jsonl |
| factory | 2026-11-02 | dispatch_stuck | dirty_tree:event_log | 7a9a839d (FAC-03) | seldon_events.jsonl |
| factory | 2026-11-25 | dispatch_finished | union_invalid | 30c47f60 | tests/fixtures/bank/beta/seldon_events.jsonl (a fixture, not the store) |
| factory | 2026-11-27, 11-28, 12-01 (nine tasks) | dispatch_stuck | dirty_tree:event_log | 3038b082, dbc64f31, 43645a21, 50fbc006, 0aa169b2, a9701752, 73a45538, 21f73563, dbed3242 | seldon_events.jsonl |

Totals, store or sibling journal: **6 merges blocked in production** (seldon's `union_invalid`; hazbrief's two
`ff_refused` and one `uncommitted_changes`; squiddy's `rebase_conflict`; and, not the store itself but the same
driver, factory's fixture `union_invalid`), **4 seldon tasks blocked `regate_red`** by the race tests (7 block
records; those gates ran 1,900 to 5,176 s each), and **19 stuck entries** (each a pass the dispatcher did not
launch, at a 300 s poll). Seldon's own store holds no production `ff_refused` or
`main_kept_moving`, as the coordinator's counter-evidence said; its cost was in its tests and its time.

## 2. What reads the store, and what depends on its being in git

### 2.1 Readers that read the file on disk (they follow the file wherever it is)

`seldon/core/events.py` `read_events` and its callers: `seldon go` and the portfolio brief (`core/portfolio.py`,
which reads every listed repository's store from its checkout), `handoff`, `recall` and `recall_audit` (the
RECALL-001 usage counts), `qc chart` (AD-038-R6 toil chart), `verify` (event-log checks, `commands/verify.py:1962`),
the stations (`core/stations.py`, `commands/dispatch_stations.py:570`), the completion gate, `redrive`, the
dispatcher's pass (held, stuck streaks, launches, leases; `core/dispatch.py`), `events audit` and `replay-check`
(`core/replay_check.py`: the graph is a projection of the store), `models` (lock bumps), `returns`, and the MCP
server's read tools. None of these needs git; each opens `<project>/seldon_events.jsonl` (`EVENTS_FILENAME`,
`projects.py:67`).

### 2.2 What depends on the store being a tracked file in the working tree

1. **How a worktree session's lines reach main.** A dispatched session appends to its worktree's copy
   (`append_events` writes `project_path / EVENTS_FILENAME`, and the session's project is its worktree). Those lines
   reach main only by the branch's merge, through `merge=union` (`.gitattributes`, AD-034-R7) and the round's
   validity check (`union_invalid`). SEL-079 A5's untracked runs had to send each session's note to the primary's
   store instead (FRICTION-001's route), and then "nothing is merged by union".
2. **A kept worktree's lines.** `kept_events.worktree_lines` reads the tree's file and the branch tip's copy;
   `reconcile_kept_events` and `drop_reconciled` (AD-038-R25, SEL-034, SEL-046) exist because a branch carries store
   lines main may already hold.
3. **The reconcile's append-only proof.** `core/dispatch.py` `appended_events` compares the working copy with
   `git show HEAD:<store>`: a change qualifies for a `record:` commit only if the file begins with HEAD's bytes.
   HEAD's blob is the baseline that "append-only" is checked against.
4. **Every writer that commits its own lines:** registration (`cc.py`, DESK-002 Part B), returns into a consumer
   (`returns.py:627`), `desktop_commit`, `governing_commit`, `decision`, and the reconcile (AD-038-R1). The pre-commit
   hook validates staged store lines and the pass declares the union attribute (`core/hooks.py:542`).
5. **The merge round's window:** `_record_journals` (AD-034-R19), the store lock from journal commit to fast-forward
   (R43, R44), the dedupe commit (R27), the union validity check (R7).
6. **History and its copy off the machine.** Every line is in git's history and goes to origin on every push. A
   fresh clone carries the store, so `replay-check` can rebuild the graph from it; a worktree starts with main's
   store as of its base.
7. **Checks at a past commit.** The internal prior-art arm reads files at a commit, but its include list does not
   hold the store (`seldon.yaml` `prior_art.internal.default_include`; the comment there: "a receipt cites a file
   line, which the event store's JSON lines are not"). No receipt cites a store line. `verify` reads the store on
   disk, not at a commit. So no check re-runs "at that commit" against the store.
8. **Consumers in other repositories.** Every consumer keeps its own store in its own repository (table 1.1). The
   portfolio brief and `cc return` read or write a consumer's store in that consumer's checkout. No repository reads
   another's store through git.

## 3. The fixes of this class, with dates

The class: a fix or ruling made because a system-written journal (the store, or the prior-art query log and verdict
ledger beside it) is a tracked file in a working tree that more than one process or branch writes.

| # | date | fix | what it closed | record |
|---|---|---|---|---|
| 1 | 2026-09-15 | a pass with nothing eligible writes no event | the dispatcher's own append kept its tree dirty, so `dirty_tree` stayed true | `72d5aa19` |
| 2 | 2026-10-07 | append-only files merge by union, checked before main moves | two branches' appends conflicting | AD-034-R7 (SEL-004) |
| 3 | 2026-10-14 | the query log lives in the calling repository; automatic writers commit what they write | a journal's appends leaving c7 dirty | AD-036-R10, R11 (DISP-c7) |
| 4 | 2026-10-16 | registration commits its own store lines | registration dirtying the tree | `68f4c922` (DESK-002 B) |
| 5 | 2026-10-17 | the dispatcher reconciles machine-written state before c7 | every writer's dirt stopping passes | AD-038-R1 (FRICTION-001 A) |
| 6 | 2026-10-20 | the query log merges by union | rebase conflicts on the query log | `7f6676f6` (DISP-003R C) |
| 7 | 2026-10-23 | every governed repository declares its journals `merge=union` | the same conflicts in other repositories | AD-034 ADDENDUM 05 (ATTR-001) |
| 8 | 2026-11-08 | the verdict ledger commits beside its note | verdict lines left dirty | `b6faa16b` (SEL-029 B) |
| 9 | 2026-11-09 | a kept worktree's store lines reach main or are discarded on record | lines lost or doubled with kept branches | AD-038-R25 (SEL-034) |
| 10 | 2026-11-12 | every journal class is committed before the fast-forward | `ff_refused` on the query log (HB-155) | AD-034-R19, R20 (SEL-038) |
| 11 | 2026-11-12 | the verdict ledger merges by union | rebase conflicts on it (HB-166) | AD-036-R23 (SEL-038 D) |
| 12 | 2026-11-21 | the round writes nothing between its journal commit and its fast-forward | the round refusing its own fast-forward (HB-189) | AD-034-R27 (SEL-042) |
| 13 | 2026-11-24 | the round drops lines main already holds, whichever task reconciled them | `union_invalid` on duplicated lines | `83a637c1` (SEL-046) |
| 14 | 2026-11-30 | every append takes the store lock; the round holds it through the fast-forward | `ff_refused` from other processes' appends | AD-034-R43 (SEL-078) |
| 15 | 2026-11-30 | a hook loads only the hooks command | 8 to 13 s per hooked record commit under the lease | `6e44d8be` (SEL-079) |
| 16 | 2026-12-01 | one store path, a bounded wait for its lock | an unbounded wait, a lock on the wrong file | AD-034-R44 (SEL-081) |

**The count of fourteen: confirmed in size, corrected in span.** The coordinator's list was not written down, so
its members cannot be compared one for one. This enumeration finds 14 from 2026-09-15 to AD-034-R43 (13 if it starts
on 09-16, as the addendum says), and 16 to today. R19, R27 and R43 do close the same commit-to-fast-forward window
for three writers (the journals, the round's own dedupe line, other processes' appends), in 18 days.

## 4. What the tracked placement has cost, and what it has bought

It has cost sixteen fixes in eleven weeks, each closing one more way that a file written by many processes and also
versioned by git can be caught between those two roles; about half of every consumer's commits on main (40 to 60
percent since dispatch began), each one a hooked commit made under the pass lease; six blocked merges in
production, four seldon tasks blocked by the tests of its race, nineteen passes that did not launch; and, until
SEL-079, 8 to 13 seconds per record commit under load, now 1.4 to 1.7 seconds against 0.3 to 0.4 untracked. What
it has bought is real and specific. Git is the transport that brings a worktree session's lines to main (union merge
of the branch), the baseline that proves an append is an append (HEAD's blob), the history and the off-machine copy
(push to origin), and the reason a fresh clone or a new worktree can rebuild the graph from the log. Nothing reads
the store at a past commit, no receipt cites it, and no repository reads another's store through git. So what git
gives the store is transport, an append-only baseline and a backup; the working-tree placement is what costs, because
it makes every append a change to the tree that the merge, the clean-tree check and the fast-forward all have to
reason about.
