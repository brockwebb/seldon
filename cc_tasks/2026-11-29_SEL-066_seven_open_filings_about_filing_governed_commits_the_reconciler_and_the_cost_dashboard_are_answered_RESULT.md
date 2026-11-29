# RESULT: SEL-066, seven open filings about filing, governed commits, the reconciler and the cost dashboard are answered

**Task:** `cc_tasks/2026-11-29_SEL-066_seven_open_filings_about_filing_governed_commits_the_reconciler_and_the_cost_dashboard_are_answered.md`
(`a91b2ef7`), with its ADDENDUM 01 (AD-038-R49 holds the protected-path decision, so `fe6517a8` is built here).
**Branch:** `worktree-glimmering-snacking-flamingo`. Commits: `c44087d` (Part A), `5acb43e` (Part B), `845e7a9`
(AD-038 ADDENDUM 19 and three pending records), and this RESULT.
**Recall used:** none. The hits were the decisions the task already names (AD-038-R1, AD-024, AD-036-R16) and SQ-155
and SQ-148 as format models; none changed the approach.

## What was done

Six of the seven filings are fixed, each with a red test first. One (`b4951088` item 1) is ruled and not built, under
the task's governing line. Every red test was run against main's code (`e987d3a`), using a `git archive` copy with only
the new test files and the two new leaf modules (`seldon/core/wildmatch.py`, `seldon/core/reference_class.py`) added,
so a test fails on missing behaviour, not on an import. Part A: 11 red, 29 pass (the matcher's unit cases, the negative
controls and the exact-path preservation test). Part B: 6 red, 4 pass (the window test's control and the two "nothing
added" controls).

| Filing | Answer | Code | Red test(s) |
|---|---|---|---|
| `fe6517a8` protected paths need `bank/grants/**` | **Built AD-038-R49.** `dispatch.protected_paths` (git `wildmatch` patterns). The merge round refuses a branch that changed one as `protected_path_written`, naming the paths. The check runs on the branch's own changes (fork..HEAD), before the rebase, so before any gate. It holds in every lane: a coordination-lane branch whose `writes` list the path is refused all the same. Lane `writes` stay on `fnmatch`, as R49 says. `seldon verify` warns on a pattern that matches no tracked path. | `seldon/core/wildmatch.py` (the one matcher); `seldon/core/lane.py` (`load_protected`, `protected_written`, `unmatched_protected`); `seldon/core/dispatch.py` (load); `seldon/commands/dispatch_worktree.py` (merge round); `seldon/commands/verify.py` (`check_protected_paths`) | `test_a_build_branch_that_writes_for_operator_done_is_refused_before_any_gate` (R49's named case; its gate command fails if run, so the outcome proves the order), `test_a_lane_branch_whose_writes_list_bank_grants_is_refused_all_the_same`, `test_seldon_verify_names_the_pattern_that_protects_nothing` |
| `687837e8` `commit-governed` paths take no glob | An entry of `desktop_commit.paths` holding `*`, `?` or `[` is a wildmatch pattern, read by R49's matcher (addendum item 2: no second glob dialect). `for_operator/[0-9]*.md` (or `for_operator/*.md`) takes the dated items and leaves `done/` out. Every exact entry is matched as an exact path first, so an exact name holding a glob character still works. A glob written as a directory (`a/*/`) is refused. | `seldon/core/desktop_commit.py` (`_declared_paths`, `_glob_kind`, `kind_of`) | `test_a_glob_takes_the_items_and_leaves_done_out`, `test_a_glob_written_as_a_directory_is_refused`; `test_every_exact_path_and_directory_works_as_before` passes on main and here (the preservation rule) |
| `7647be0f` `commit-governed` cannot commit a tracked deletion | A path under the allowlist that git tracks (index or HEAD) and the working tree has deleted is committed as a deletion: `git rm --cached`, in the same pathspec-limited commit, through the hooks. An operator's move is one commit. A deletion is not read, scanned or registered. An untracked absent path still refuses `not_found`, and so does a deleted path outside the allowlist or a deleted register file. `dispatch.commit_paths` takes the deletions only from a caller that checked them (`deletions=`), so no other caller's behaviour changes. | `seldon/core/desktop_commit.py` (`_tracked`, `commit_governed`, `Outcome.deleted`); `seldon/core/dispatch.py` (`commit_paths`) | `test_an_operators_move_is_one_governed_commit`, `test_a_deletion_outside_the_roots_or_never_tracked_is_still_refused` |
| `8a575457` a renumbered task keeps its old number inside its own check | **AD-038-R18 amended (ADDENDUM 19) and built.** A `number_taken` retry now also carries the file's references to its own old name. Its old stem (the RESULT path in a check, an addendum name) and the old number inside a glob word (`*SEL-059*ADDENDUM*.md`) follow the new number. A bare `SEL-059` is left, because after `number_taken` it names the task that holds the number (Fowler's Rename: references that resolve to the renamed thing, not every equal string). Each carried line is one more `next_number` change in `registration_retried`. SEL-060 itself was merged (`dispatch_finished` `merged` in seldon's store); nothing is owed for it. | `seldon/core/ooda.py` (`rereferenced`, called from `repair`) | `test_a_renumbered_task_carries_its_new_number_into_its_own_checks_and_addendum_glob` (SEL-060's lines 21 and 42 as fixtures, plus an `**After:**` naming the holder, which must not change) |
| `47a3f64a` the dashboard counts each turn once per content block | `collect_tokens` now sums `transcript_tokens`, which keys each assistant message on `message.id`, then the line's `requestId`, then its `uuid`, and takes its usage once. A line with none of these counts as its own message. The broad `except Exception` around the file read is narrowed to `OSError` (Standards §4). | `scripts/observability_collect.py` (`message_key`, `transcript_tokens`) | `test_a_two_block_message_whose_usage_is_repeated_is_counted_once` (factory's case), `test_collect_tokens_stores_the_once_per_message_figure` (through `metrics.db`), `test_a_line_with_no_message_id_falls_back_to_request_id_then_uuid_then_counts_alone` |
| `b4951088` item 2: why HB-230's `REGISTER.md` was left | **Read, and named in c7's reason.** It was neither of factory's two readings. hazbrief's history shows a race: the reconciler committed record `00580` at 14:03:29Z (`d25dfe75`). The Desktop session's `seldon decision` then wrote `00581`, `00582` and the render. c7 read the tree at 14:03:34Z, and the next pass committed all three (`1f1a20c7`, 14:08:42Z). The 14:03 to 15:44 span is c2's: HB-230 also waited on a predecessor. c7 now names a governed path written after the pass reconciled ("written after this pass reconciled (class decision_register); the next pass commits it"). `dispatch_stuck` now carries each path's reason (`unreconciled`), so a recount can read it rather than guess. | `seldon/commands/dispatch.py` (`_written_after`, `_unreconciled`, `_stuck` payload) | `test_a_governed_path_written_after_the_reconcile_is_named_with_that_reason` |
| `b4951088` item 1: a reconciler class for an uncommitted Desktop write | **Ruled, not built: AD-038-R50 (ADDENDUM 19).** R1's classes are machine-written state, and a Desktop note is not, so the class needs a rule of its own, as R23 did for filings. The task's governing line builds no fix that needs a decision none held. R50: the lease holder commits an untracked file under the `desktop_commit` allowlist whose mtime is older than a declared quiet period (`reconcile.desktop_quiet_s`), one commit per file, through `commit_governed` with its refusals unchanged; a refusal stays on c7. Prior art: OpenGitOps principle 4, Watchman's `settle` and lsyncd's `delay` (from memory, unverified). | none | none (a follow-up task builds it, red test first on HB-230's shape) |
| `9ba1d312` registration could print the reference class | **Built, with no dependency on factory's code.** `registration.reference_class.command` is an opaque command the project declares, as `dispatch.premises` and `desktop_commit.scan.command` are, with `{task}` for the task file. seldon's code neither imports nor names factory. Registration (`seldon cc register`, `cc file`, both MCP tools) prints its output under a header that says the estimate stays the author's. Exit 2, any other failure, a timeout or a malformed block prints `not read` with the reason and never refuses. Relative paths resolve against the primary checkout (`worktree.anchor`), as the hive's commands do. seldon's `seldon.yaml` declares factory's `estimate.py --from-state`. A filing prints none. | `seldon/core/reference_class.py`; `seldon/commands/cc.py` (`register_task_file`); `seldon/mcp_server.py`; `seldon.yaml` | `test_cc_register_prints_the_reference_class` (through `register_task_file` and the graph); unit tests for exit 2, a missing program and a malformed block |

### The dashboard on one recorded turn (Part B's measurement)

Read with `/tmp/sel066_measure_turn.py` over SEL-065's own transcript
(`~/.claude/projects/-Users-brock-GitHub-seldon--claude-worktrees-melodic-cooking-quilt/fc4d8dfd-84d5-4cb8-b1ec-49ca349253be.jsonl`),
in factory's measure (input plus cache writes plus output):

| | old (per line) | new (per message) |
|---|---|---|
| turn `msg_011ChWhMLH1qpi3wCFZo7sBN` (5 lines: thinking, 4 tool uses) | 16,450 | 3,290 |
| the whole transcript (166 messages, 345 lines) | 958,873 | 434,320 (old is 2.21 times new) |

In that transcript, 113 of 166 messages span more than one line, and the repeated `usage` was identical on every line
of each, so taking the last line's usage is the same as taking any one. factory's week (119.6M stored against its
bank's 60.1M, 1.99 times) is the same defect at scale.

## Decisions

AD-038 ADDENDUM 19 (`docs/design/AD-038_ADDENDUM_19_a_renumbered_task_carries_its_own_references_and_a_desktop_write_left_uncommitted_is_reconciled.md`),
with three pending records for the merge to number (`docs/decisions/register/pending/`):

- `00001_..._seldon-ad-038-r50_accept.yaml`: **AD-038-R50**, ruled, not built.
- `00002_..._seldon-ad-038-r18_amend.yaml`: **AD-038-R18** amended (its statement now carries a renumbered file's own
  references) and built here.
- `00003_..._seldon-ad-038-r49_amend.yaml`: **AD-038-R49**'s consumer list amended to name its build. Its statement is
  unchanged.

The other fixes needed no new decision. The globs reuse R49's matcher and semantics, as ADDENDUM 01 item 2 directs;
no reason for other semantics was found, and `pathspec` was weighed and not added (Section 8: a dozen lines over `re`,
tested against git's documented cases). The deletion, the dashboard, c7's reason and the printed reference class are
fixes inside existing rules (DESK-001, AD-024, AD-038-R1, and printing only).

## Gate

`python -m seldon gate run`. The plan was `full`, because every code path under `seldon/`, `scripts/` and
`seldon.yaml` is unmatched by a slice (AD-034-R32). It ran `dispatch.gate_command` (`-n 6`) twice:

1. **Run 1** (record `8a0c5520`, 3,402 s): 3,904 tests, **one red**:
   `tests/test_verify_event_log.py::test_all_checks_include_the_two_new_ones`. It pins the number of `seldon verify`
   checks, and the new protected-paths check makes it 24. That test was updated, with its history comment, in
   `test: SEL-066 the verify check count is 24 ...`. It passes alone (14 passed).
2. **Run 2** (record `a768ce11`, 3,011 s, on the fixed tree): 3,904 tests, **two red**, both timing tests under
   load: `tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid` (`main_kept_moving` after
   three attempts) and `tests/test_worktree_shared_state.py::test_the_ledger_lock_holds_under_two_processes_in_two_worktrees`.
   Both passed in run 1 and both pass run alone on this branch (2 passed, 68.7 s). Neither touches a changed path: the
   merge round's new check reads `protected_paths`, which that test's project does not declare. The union-merge test
   being red alone on a loaded main is already recorded from SEL-065.

So no test is red on this branch's code. A third full run (about 55 minutes) was not made. The dispatcher's merge round
re-runs the gate on any overlap with main.

## What is left, and notes

- **R50 is not built.** A follow-up seldon task builds it, red test first on HB-230's shape (an untracked design-note
  addendum under `docs/design/`) and a refusal that stays on c7.
- **Rule numbers.** ADDENDUM 19 labels R50. If SEL-067 (open in this repository) merges first with R50, the register's
  ids are kept distinct by the merge's numbering. The addendum's label would then need an erratum.
- **The dashboard's attribution of worktree sessions.** While reading the transcripts I saw that `collect_tokens` maps
  a transcript directory to a project by its exact path. A dispatched session's directory
  (`-Users-brock-GitHub-seldon--claude-worktrees-<name>`) falls in `other`, so seldon's per-project figure leaves out
  every worktree session. Not fixed here: it is outside `47a3f64a`'s ask. It is worth a filing if the per-project split
  is read.
- **Spend:** 255k tokens (input, cache writes and output) at the RESULT, read by `stations.session_tokens` from this
  session's dispatch log, against the 1.0M estimate (0.26 of it; the class's median actual is 245k). 27.5M cache
  reads are not counted. The two full gates were about 107 minutes of wall clock and no tokens.

## Returns filed

One return to factory: `factory/cc_tasks/2026-11-29_FAC-96_seven_open_filings_about_filing_governed_commits_the_reconciler_and_th.md`
(task `b885aa6d`). It was filed with `seldon cc return <this task> --answers seldon:<filing stem>`, once per filing.
The first call (for `fe6517a8`) wrote and registered it, and each later call closed its filing against it. All seven
filings (`8a575457`, `7647be0f`, `687837e8`, `fe6517a8`, `b4951088`, `9ba1d312`, `47a3f64a`) read `completed` in
seldon's graph, read back after the calls. The return's `After:` includes `seldon:a91b2ef7`, so under AD-036-R35 it
launches only once this task is on main.

## For the consumer

Seven filings from factory are answered: six fixed, one ruled. Each is closed by the return below, and the table above
says what answered each.

### For factory

**Spend:** est. 0.15M agent tokens. Basis: SEL-065's return (0.2M estimated) did the same reading; this adds two config edits.
**Network:** none

SEL-066 answered seven factory filings: `8a575457`, `7647be0f`, `687837e8`, `fe6517a8`, `b4951088`, `9ba1d312` and
`47a3f64a`. This return waits on SEL-066 itself (`seldon:a91b2ef7`, AD-036-R35), so it launches only once that work is
on seldon's main.

0. Check that SEL-066 is merged: `seldon/core/wildmatch.py` exists on seldon's main and `seldon/core/lane.py` has
   `MERGE_PROTECTED_PATH_WRITTEN`. If not, stop and write the RESULT saying so.
1. **fe6517a8 (and 12dc162d's build):** AD-038-R49 is built (ruling: AD-038 ADDENDUM 18 §3; build: SEL-066). Declare
   `dispatch.protected_paths: ["bank/grants/**", "for_operator/done/**"]` in factory's `seldon.yaml`. The list holds in
   every lane, including the coordination lane whose `writes` list `bank/grants/**`, so an OODA branch that writes the
   grants is refused `protected_path_written`. Moving the OODA's bank writes to the tick is factory's call. Until it
   moves them, an OODA that runs `bank.py size`, `move` or `resize` on its branch will be refused at merge. Run
   `seldon verify` once: it warns on a protected pattern that matches no tracked path. Update DN-004 ADDENDUM 03 "What
   it does not close" to cite R49 as live.
2. **687837e8:** `desktop_commit.paths` takes wildmatch globs (`*` does not cross `/`). Replace `for_operator/` with
   `for_operator/*.md` (or `for_operator/[0-9]*.md`), so `done/` is no longer committable through the governed path.
   Every other entry keeps its meaning.
3. **7647be0f:** `seldon commit-governed <old> <new>` commits a move: the tracked deletion and the new file in one
   commit. Retire the `KLUDGE` in `scripts/coordinator_tick.py` `operator_moves_step` and call the governed commit
   instead. The filing names that step as the teardown. With item 2's glob, `for_operator/done/<name>.md` is outside
   the allowlist, so a move into `done/` needs `for_operator/done/*.md` added, or the tick keeps its own commit for the
   `done/` half. That is factory's choice: say which in the RESULT.
4. **8a575457:** a renumbered task's own RESULT path and its addendum glob now follow the new number (AD-038-R18 as
   amended, ADDENDUM 19). SEL-060 itself was merged; nothing is owed for it.
5. **b4951088:** item 2 is read. HB-230's `REGISTER.md` was written after the pass reconciled (a race with a Desktop
   session's `seldon decision`), and the next pass committed it. c7 and `dispatch_stuck` now name each path's reason
   (`unreconciled`). Item 1 is ruled (AD-038-R50) and not built. Keep the `stuck:dirty_tree:task_or_design_write`
   disposition in `scripts/lessons.yaml` pointing at the filing, citing R50, until a seldon task builds it.
6. **9ba1d312:** `seldon cc register` and `cc file` print factory's `estimate.py --from-state` output under
   "Reference class", from seldon's `registration.reference_class` block. factory can declare the same block in its own
   `seldon.yaml` if it wants the line on its own registrations.
7. **47a3f64a:** seldon's dashboard counts each assistant message once (by `message.id`). Drop the "double counts"
   clause from factory's CLAUDE.md once seldon's next collection has run. On SEL-065's transcript the old count was
   2.21 times the new.

Write the RESULT with what was checked and what was changed in factory.
