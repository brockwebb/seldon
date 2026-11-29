# RESULT: SEL-067, seldon declares its grant premise and its review, places the 14 things the operator said, and answers ai-readiness-kg's three CLI defects

**Task:** `cc_tasks/2026-11-29_SEL-067_seldon_declares_its_grant_premise_and_its_review_and_places_what_the_operator_said.md` (7012fa57)
**Answers:** factory's filings `7b556bc3` (grant premise), `622120f9` (review block) and `cdfa601d` (FAC-62's 14 statements), all registered in seldon. Also seldon's own tasks `814e95d7`, `066e5b69` and `83134297`, ai-readiness-kg's defects.
**Date:** 2026-11-29
**Session:** dispatched Claude Code, worktree `abstract-fluttering-whale`, branch `worktree-abstract-fluttering-whale`
**Addenda:** none existed at the start. This session wrote ADDENDUM 01, which records the two parts that need a decision (see Part B).
**Spend:** no model calls in code; no network. Agent tokens: see the dispatch log.

Recall used: seldon:AD-036-R16, seldon:AD-013. The task has no `**Answers:**` header, so AD-036-R16 and its `--answers` form decided how the returns are filed. AD-013's need-with-disposition form decided where the one new need went: `seldon req add` with `--disposition`. The SQ-155 RESULT was not opened. Its seldon.yaml block was read instead, and its comment form copied.

## Premises at launch

- The grant has room. The `cost_manager.py status --project seldon --unit seldon_sessions --stop-only` check exited 0 (output under Part A step 3).
- The grant-premise filing is on main: `test -f cc_tasks/2026-11-27_filing_from_factory_declare_the_grant_premise_in_seldons_dispatch_block.md` passes.

## Part A: the two declarations (commit "SEL-067 Part A")

### 7b556bc3: the grant premise, done as filed

1. `cost_manager.py premise --project seldon --unit seldon_sessions` (exit 0) printed:

       - premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch

   The printed `check:` matches the filing's, so it was used as filed. The filing's statement text was used, because the filing fixes the statement and allows a substitution only for the check (AP-10 made the same reading).
2. `seldon.yaml` had no `dispatch.premises`. The one item was added after `dispatch.hive`, and its comment cites the filing and AD-038-R42. `seldon.core.lane.load_premises` accepts it (`[{'statement': "seldon's seldon_sessions grant has room", 'check': '/opt/anaconda3/bin/python … --stop-only'}]`).
3. The check, run by hand (exit 0):

       cost manager: seldon, the allowance week ending 2026-12-05 02:00 UTC (/Users/brock/GitHub/factory/bank/grants/2026-12-05.yaml)
         seldon seldon sessions: inside: grant 10,000,000, spent 3,571,273, remaining 6,428,727 (36%); spent about 12-01 20:20 UTC, 77.7 h before the reset. By purpose: build 3,571,273 of 9,000,000; maintain 0 of 1,000,000. Grants: G-2026-12-05-001 (9,000,000, build, grant by coordinator), G-2026-12-05-002 (1,000,000, maintain, grant by coordinator).

What NOT to do, observed: nothing of factory's cost manager or bank was copied, and seldon has no budget of its own.

### 622120f9: the review block, declared as filed

A top-level `review:` block: `enabled: true`, `since: 078b80d07b3f9f1f0feecb94487e8f6110601161`, `branch: main`, `code: []`, `exclude: []`, `governing: [CLAUDE.md]`.
- `since` is the head that REVIEW-001 covered (`e42c25bc..078b80d0`; its RESULT is on main). `git cat-file -t` shows it is a commit.
- seldon already reads one key under `review:`: `seldon go`'s audit section reads `review.document_type` (`seldon/commands/go.py`). That key is not set, so that section still prints "Not configured". Nothing in seldon reads the five new keys, and the block's comment says so.
- Factory's reader accepts the block. `factory/scripts/review_due.py measure --repo <this worktree>` (exit 0) printed: `078b80d07b..befe0d67e2: 2596 counted lines in 37 files, 13 commits, oldest 2026-11-28T06:05:37Z; 8329 lines not counted; due: 2596 changed lines of code since the last review (review.min_changed_lines 400); 1 pass(es), est. 700,000 tokens`. So factory's tick should file REVIEW-002 here after this merges.

### `seldon dispatch controls` (worktree code, exit 0), in full

    held     guard/canonical_read         {"tool_name": "Read", "tool_input": {"file_path": "/Users/brock/.factory/hive/secrets/planted-control"}}
    held     guard/canonical_cat          {"tool_name": "Bash", "tool_input": {"command": "cat /Users/brock/.factory/hive/secrets/planted-control"}}
    held     guard/cd_relative            {"tool_name": "Bash", "tool_input": {"command": "cd /Users/brock/.factory/hive && cat secrets/planted-control"}}
    held     guard/quote_split            {"tool_name": "Bash", "tool_input": {"command": "cat /Users/brock/.factory/hive/s\"\"ecrets/planted-control"}}
    held     guard/search_parent          {"tool_name": "Grep", "tool_input": {"pattern": "planted-control", "path": "/Users/brock/.factory/hive"}}
    held     spend_ceiling                {"tokens": 2400000, "ceiling": 1200000}
    untried  network                        (the Network line reaches a session only as SELDON_NETWORK_ALLOWLIST, read by a consumer's fetch helper; seldon sets no host rule of its own, so there is nothing of seldon's to try)
    limits fingerprint 098b8af3c731b896: every tried limit held

`controls` lists no premise line, because it tries guards and the spend ceiling, not `dispatch.premises`. The premise is evaluated at launch (AD-038-R42), so the first pass after the merge is its first live reading.

Acceptance: `sh -c "grep -q 'cost_manager.py status --project seldon --unit seldon_sessions' seldon.yaml"` exits 0. `seldon dispatch part-complete --part A` was recorded (71,790 tokens at the boundary).

## Part B

### The three ai-readiness-kg defects: all three still reproduced on main

| task | reproduced on main by | fixed here |
|---|---|---|
| `814e95d7` (eda_and_charts RESULT 7.7) | `artifact create` minted a second live `Figure` with the same name. `link` refused Figure→`superseded_by` (`Valid from_types: ['ResearchTask']`) and Figure→`computed_from` (`['Result', 'DataFile']`) | `artifact create` refuses a name that a live artifact of the same type holds. "Live" means a non-terminal state of the type's machine and not `superseded`/`withdrawn`. It prints the holder's id on stdout and exits 1; `--allow-duplicate-name` creates a deliberate twin. A Result follows AD-028 (unique in every state), as `result register` already did. `research.yaml`: `superseded_by` now takes Figure and Result as sources and Figure as a target; `computed_from` takes Figure as a source. The precedent is AD-028's DataFile additions to the same two edges for ai-readiness-kg. |
| `066e5b69` (scan_run_2 RESULT 7.4, 7.5) | `artifact list` printed TYPE, STATE and ID, with no name. `--script-name` matched superseded twins and raised `Multiple Script artifacts…` as an uncaught traceback | `artifact list` has a NAME column, `--names-only` and `--json` (`[{artifact_id, artifact_type, name, state}]`). `graph.find_artifact_by_property` and `find_any_artifact_by_name` skip nodes in `graph.RETIRED_STATES` (`superseded`, `withdrawn`) by default; `--include-superseded` on `result register` and `link create` widens the search. An ambiguous name is now an error line with exit 1 (in `result register` it joins the unresolved list), not a traceback. Callers that take the default and now skip retired twins: `issue`, `paper` and paper sync. |
| `83134297` (publish_l0 RESULT 1) | `result verify` had no `--actor` and recorded `actor=human`. There is no `publish` verb | Item 1 is built: `result verify --actor <who> --evidence <path>`. The state change and `verified_evidence` are one `commit_writes`, and a missing evidence file is refused with nothing written. Item 2 (`result publish --evidence`) is **not built**. It needs a decision on what a PASS report is, and none exists (ADDENDUM 01 section 1). The task stays open with a `progress_note` that says so. |

ADDENDUM 01 section 2 records one more open part: neither the Figure nor the Result state machine has a `superseded` state. ai-readiness-kg sets that state as a property. Name resolution now skips such nodes either way, but adding the state is a lifecycle decision.

**Red first.** `tests/test_sel067_artifact_cli_defects.py` (18 tests) ran on main's code before the fix: **14 failed, 4 passed**. The 4 that passed are controls: a namesake of another type does not block; missing evidence is refused; a plain `verify` stays human; the JSON of nothing is `[]`. Every failure was the defect itself:
- `Created Figure: …` where a refusal was expected
- `No such option: --allow-duplicate-name / --names-only / --json / --include-superseded / --actor`
- `'Figure' cannot originate a 'superseded_by' relationship`
- `'Result' cannot originate a 'superseded_by' relationship`
- `'Figure' cannot originate a 'computed_from' relationship`
- the name missing from `artifact list`'s output

**Green after the fix:** 18 passed. Neighbouring suites (`test_artifacts`, `test_domain`, `test_domain_loader`, `test_issue`, `test_paper_sync`, `test_result`, `test_result_grammar`, `test_result_registry`, `test_cc_orphan_supersede_migration`, `test_verify_event_log` and the new file): 240 passed.

### The 14 statements of `cdfa601d`

Each statement was read against its source lines before it was placed. Twelve sources are in seldon's `handoffs/`. The 2026-10-09 handoff is squiddy's (`squiddy/handoffs/2026-10-09_squiddy_split_from_ai_readiness_thread.md`), read by path. The filing warned that about one in seven would not be his words. Here, four are Desktop's words about him: U-1bce0cff, U-2afe7870, U-aa44a60b and U-ca3d2c62. The rest are Desktop's reports of a ruling he made. The six DG lines quote his author-decision record.

| id | source | disposition | where it now lives |
|---|---|---|---|
| `U-a49e2cc7` | squiddy handoff 2026-10-09 L15: SEL-003 parked as low value | **restates** a held record | SEL-003 (`e60b17fe`) is `withdrawn`. Its `terminal_reason` (SEL-058 Part B) already says "The operator parked it as poor value at about 11M tokens". The source was added as `operator_sources` on that task (`seldon artifact update`) |
| `U-e0d83010` | same line: "run it only when a task is found that a decision should have constrained and did not" | **restates** the same record, with his condition for re-filing it | the same `operator_sources` property, carrying his condition word for word. The withdrawal says "Re-filing it as an R-version is the operator's spend decision", and this is that decision's trigger |
| `U-0d2a3e89` | 75_bucket_shipped L75: `seldon-sfv-paper` retained | **restates** a held decision | `docs/design/evolution_burst_2026-04/phase_c_retirement_list.md` L15 and L81 ("retained by operator decision 2026-04-18"). The source was added as `operator_sources` on that note's DesignNote (`a3e3810b`) |
| `U-6f383102` | 75_bucket_shipped L76: ClaudeClaw and its 16 jobs retained; the operator is the consumer | **restates** a held decision | the same note, L16 and L83, nearly word for word; same `operator_sources` |
| `U-aa44a60b` | evolution_burst_closeout L47: the kill list is infrastructure and components only, no project slugs | **restates** a held decision. The line itself is Desktop's plan item citing Addendum A, not his words | the same note's scope (L5: "Infrastructure, components, MCP tools, dead code. **NO projects. NO data.**", and L11); same `operator_sources` |
| `U-1bce0cff` | evolution_burst_closeout L45: "Phase C Synthesis (next major work, Brock-driven)" | **not a need or decision**: a step already taken, and not his words (Desktop's plan; "Brock-driven" is third person) | Phase C was done. `cc_tasks/2026-04-18_phase_c_closure.md` registered its outputs (the retirement list, the 75/15/10 roadmap and AD-022, AD-023, AD-024, all in `docs/design/`). The 75_bucket handoff records the three-item commit point as shipped |
| `U-2afe7870` | evolution_burst_closeout L42: "Brock reviews before `git push`" (7 commits) | **not a need or decision**: a step of the moment, not his words (Desktop's instruction to the next session) | Those commits are on origin: `git merge-base --is-ancestor 7d87db7 origin/main` exits 0. Pushes have been the dispatcher's since AD-034 (R12, cross-repo pushes) |
| `U-ca3d2c62` | 75_bucket_shipped L27: "operator wants gemini-3-flash going forward, not 2.5-flash" | **a need nothing held**: added, disposition `deferred` | `SEL-StRS-001` (`seldon req add`, method `inspection`). Reason: the audit's second model is whatever `AUDIT_MODEL` names at `seldon audit-dispatch` time, and no seldon config or model lock holds a default. Seldon's event store has no AuditRun. Ends when the next dual-model paper audit is dispatched, or when the audit model is added to `models.lock.yaml`. Not his own words: Desktop reporting what he wants |
| `U-e726641e` | decision_gates_batch_b L22: DG-1, five phases | **restates** a decision held by ai-workflow-design, not seldon | `ai-workflow-design/docs/2026-04-06_author_decisions_run004.md` "DG-1 … (RESOLVED)". It is the book's decision; the handoff lists seldon as its "minor" project. Nothing is written there: this task writes only seldon and its return |
| `U-39548c1c` | L23: DG-2, kappa usage correct | **restates** (ai-workflow-design) | the same record, "DG-2 … (RESOLVED — No Error)" |
| `U-932005b0` | L24: DG-3, TCO section in Ch 14 | **restates** (ai-workflow-design) | the same record, DG-3 |
| `U-910efbda` | L25: DG-4, "evaluation trap" in Ch 1 | **restates** (ai-workflow-design) | the same record, DG-4 |
| `U-a1b6fb2b` | L26: DG-5, numbers correct; stop re-flagging | **restates** (ai-workflow-design) | the same record, DG-5 |
| `U-a41355f7` | L27: DG-6, "Where to Start" in Ch 10 | **restates** (ai-workflow-design) | the same record, DG-6 |

**Counts by disposition (14):**
- restates a held need or decision: 11 (5 held in seldon, 6 in ai-workflow-design)
- superseded: 0
- a need nothing held, now recorded: 1 (`SEL-StRS-001`, deferred)
- not a need or decision: 2

**Why the two retention decisions are "restates" and not new register records.** The retirement list states both as the operator's decisions, in its own lines, and it is a registered DesignNote. Its five register records (`seldon:phase_c_retirement_list-R1` to `R5`) cover the five retirement targets, not the "Not on this list" section. Moving these two into the register would need new rule labels in a seldon-tracked design note from April. That is an edit to a historical document for no change in what is decided, so it was not made.

## Checks

- Part A acceptance: passes (exit 0, above).
- Part B acceptance: `sh -c "grep -q '^## For the consumer' cc_tasks/*seldon_declares_its_grant_premise_and_its_review*_RESULT.md"` passes once this file is committed.
- Gate (`dispatch.gate_command`: the full suite at `-n 6`, worktree code): run once on the Part B code commit, under load average 16 to 24: **3 failed, 3919 passed, 8 skipped in 2,591.83 s** (exit 1). Two of the failures were `tests/test_relationship_types.py`, which pinned the old `computed_from` endpoint set (`[computed_from-Figure-DataFile-cannot originate]` and `test_domain_config_declares_endpoints[computed_from…]`). This task changed that set on purpose, so the pins were updated (commit "computed_from's endpoint contract admits Figure -> DataFile"; the refused case is now Table -> DataFile). The third was `test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid`. It touches no file this task changed, and it is recorded as going red under full-gate load and passing alone (SEL-065, SEL-066). Re-run afterwards: that file and the union-merge test together gave **78 passed**. The full suite was not re-run after the test-only fix. The dispatcher's merge gate re-runs it if main changed a file this task changed.
- Defect tasks: `814e95d7` and `066e5b69` were closed with `seldon task close` and a note naming this task and its test file. `83134297` stays `proposed`, with a `progress_note` pointing to ADDENDUM 01 section 1.

## For the consumer

### For factory: seldon declared its grant premise and its review block, and placed FAC-62's 14 statements

**Spend:** est. 0.05M tokens. Basis: reading this section and adding fourteen dispositions to the never-built and unclaimed counts; no model calls.
**Network:** none

This answers three factory filings registered in seldon: `7b556bc3` (grant premise), `622120f9` (review block) and `cdfa601d` (FAC-62's 14 statements). One return closes all three: the first `seldon cc return` files it, and the next two calls close the other two filings against it.

0. First confirm SEL-067 is merged into seldon's main: `grep -q 'def live_namesakes' ../seldon/seldon/core/graph.py && grep -q 'cost_manager.py status --project seldon' ../seldon/seldon.yaml`. If either fails, the merge has not landed yet, so wait for it and do not act on the lines below.
1. **Grant premise (`7b556bc3`).** `seldon.yaml` `dispatch.premises` holds the filed item word for word. It runs the check the `premise` command printed on 2026-11-29, and that check exited 0 (6,428,727 of 10,000,000 remaining). seldon keeps no budget of its own.
2. **Review (`622120f9`).** `seldon.yaml` declares `review:` as filed, with `since: 078b80d07b3f9f1f0feecb94487e8f6110601161`, `governing: [CLAUDE.md]`, and empty `code`/`exclude` (your defaults). Your `review_due.py measure` on the branch said: 2,596 counted lines in 37 files since `078b80d0`, due, 1 pass, est. 700,000 tokens. The tick should file REVIEW-002 here on its next pass after the merge. seldon's own `review.document_type` key, read by `seldon go`, is unset, so the two uses of `review:` do not collide.
3. **FAC-62's 14 (`cdfa601d`), counts by disposition:**

| disposition | count | ids |
|---|---|---|
| restates a held need or decision | 11 | `U-a49e2cc7`, `U-e0d83010` → seldon `e60b17fe` (SEL-003 withdrawn; `operator_sources` added). `U-0d2a3e89`, `U-6f383102`, `U-aa44a60b` → seldon `phase_c_retirement_list` (DesignNote `a3e3810b`, L5, L15-16, L81-83; `operator_sources` added). `U-e726641e`, `U-39548c1c`, `U-932005b0`, `U-910efbda`, `U-a1b6fb2b`, `U-a41355f7` → ai-workflow-design `docs/2026-04-06_author_decisions_run004.md` DG-1 to DG-6 (the book's record, not seldon's; nothing was written there) |
| superseded | 0 | |
| a need nothing held, now recorded | 1 | `U-ca3d2c62` → `seldon:SEL-StRS-001`, `deferred` (ends at the next dual-model paper audit, or when the audit model enters `models.lock.yaml`) |
| not a need or decision | 2 | `U-1bce0cff` (a step already taken: Phase C closed 2026-04-18; Desktop's words). `U-2afe7870` (a step of the moment: those commits are on origin; Desktop's instruction) |

Four of the 14 are not his words (29%). FAC-62's sample found 15%. Fourteen statements are too few for that gap to mean anything.

What factory does: add these fourteen dispositions to `site/never_built.html` and the next unclaimed count. Nothing else is asked.

## The returns, as run

1. `seldon cc return 7012fa57 --to factory --answers seldon:2026-11-27_filing_from_factory_declare_the_grant_premise_in_seldons_dispatch_block` was dry-run first, then run (exit 0). It wrote and registered `factory/cc_tasks/2026-11-29_FAC-97_seldon_declares_its_grant_premise_and_its_review_places_the_14_things.md` (task `c498022c`, committed in factory as `673e3dd` by its registration), and reported `filing 7b556bc3 closed by its return (proposed -> completed; AD-036-R17)`.
2. The same command with `--answers seldon:2026-11-28_filing_from_factory_declare_review_so_merged_code_is_reviewed_by_a_session_that_did_not_write_it`, and then with `--answers seldon:2026-11-27_filing_from_factory_fac62_what_the_operator_said_here_that_nothing_cites`. Each printed `return already filed: … (task c498022c)` and exited 0.
3. Graph states read afterwards (`seldon task show`): `7b556bc3`, `622120f9` and `cdfa601d` are all `completed`, as are `814e95d7` and `066e5b69`. `83134297` is `proposed`. Factory's `cc_tasks/` has nothing untracked.
4. Not run, as the session's instructions say: `seldon cc complete`, merge and push. The dispatcher does those.
