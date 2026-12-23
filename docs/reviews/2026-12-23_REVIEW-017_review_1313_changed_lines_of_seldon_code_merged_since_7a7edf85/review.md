# REVIEW-017: 1313 changed lines of seldon's code merged since 7a7edf85

**Task:** `cc_tasks/2026-12-23_REVIEW-017_review_1313_changed_lines_of_seldon_code_merged_since_7a7edf85.md`. **Date:** 2026-12-23.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work
bar), F-010 (a finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report,
`reviewer.md`, verbatim; the tests' red run on the base code, `red_before_fix.txt`; the Issues' checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `7a7edf85` (exclusive) to `f7ae1c87`, an ancestor of `main` (`git merge-base --is-ancestor`,
  exit 0): SEL-273, SEL-274, SEL-275, SEL-276, SEL-278 and REVIEW-016's own fixes.
- **Counted files:** 27 files, 1,313 added and deleted lines, counted again by script to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_dec_span2/change.diff`, read by one fresh general-purpose
  subagent. Its prompt was the scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the
  diff path, then `review_prompt_generic.md`, verbatim. It used 347,797 tokens and 98 tool calls, and ran neither the suite nor
  subagents.
- The reviewer read this worktree at `5b2e97f8`, one merge (SEL-277) past the range's end. The locations in
  `findings.yaml` are lines there, so this task's fixes moved some of them.

## How each finding was checked

The report holds 18 findings. A script checks that each is a source of at least one of the 16 rows here. One report
finding (L2-1) held three separate faults, and two (L4-3, L7-3) restate others.

- **F-01 to F-05 (fixed here):** each has a test that failed on the base code.
- **F-06:** read here. The pass returns before the lease, so before its release step, and the reviewer reproduced the
  refusal with an effort value this code does not know. `tests/test_review016_the_operators_word_and_a_lost_holders_session.py`
  already shows one bad value anywhere in the registry refusing the pass.
- **F-07:** read here (one lookup of the direct parent, where `Table.readers` asks every ancestor); the reviewer
  reproduced it.
- **F-08:** run here. All three calls were admitted under an empty allowlist, and of two identical `curl` commands
  only Bash's was reported. The `ws` input is in the Monitor tool's own schema in this session's CLI.
- **F-09 to F-14:** read here, not run.
- **F-15, F-16:** every earlier `findings.yaml` was searched; both repeat REVIEW-016.
- **Severity:** the reviewer called F-03 minor. It is major here, as REVIEW-016 F-01 was: the machine launched past the
  operator's stop.
- **pyflakes:** the three unused imports the reviewer reported are deliberate re-exports, each marked `noqa: F401`; not a finding.

## Classes and the work bar

F-01 to F-03 are `operator_authority`, F-04 and F-05 `unbounded_spend`; none is `data_loss`. F-06 to F-08 are major and of
class `other`, as REVIEW-016 classed the network gate's F-19, and go to one follow-up, SEL-279. The other rows are minors
or notes with no failing test, or duplicates.

In F-06 the reviewer also asked that the release step run when `holds_dir` itself cannot be read. That part is
declined: whether he stopped the machine is then unknown, and AD-038-R57 as amended has nothing run.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | operator_authority | `seldon/commands/dispatch.py:4108` | The claim wrote the state the pass had read before its gates ran, and the transition never compares that with the graph. A task withdrawn, blocked or superseded while a gate ran (up to two hours) was put in progress and launched. The claim now reads the state again and refuses. | fixed; test `tests/test_review017_what_changed_during_a_pass_is_read_before_it_acts.py::test_a_task_withdrawn_while_the_pass_gated_is_not_launched` |
| F-02 | major | CONFIRMED | operator_authority | `seldon/commands/dispatch_worktree.py:4549` | The regate read its candidates once and then ran each one's checks, so kept work withdrawn while its checks ran was put back in progress and merged into main. The state is now read again after the checks. | fixed; test `tests/test_review017_what_changed_during_a_pass_is_read_before_it_acts.py::test_kept_work_withdrawn_while_its_checks_ran_is_not_merged` |
| F-03 | major | CONFIRMED | operator_authority | `seldon/commands/dispatch.py:1355` | The stop files were read once, at the start of a pass. One placed while the pass gated did not stop the launch that followed. The claim now reads them again, the project's and the machine's. | fixed; test `tests/test_review017_what_changed_during_a_pass_is_read_before_it_acts.py::test_a_stop_file_placed_while_the_pass_gated_stops_the_launch` |
| F-04 | minor | CONFIRMED | unbounded_spend | `seldon/commands/dispatch.py:4006` | If anything raised in _run after the session was spawned (on_spawn's record write, on_init's link and record), the holder failed and the session ran on with nothing inspecting it and, for on_spawn, no record for the next pass to end it by. _run now ends the session before it raises. | fixed; test `tests/test_review017_what_changed_during_a_pass_is_read_before_it_acts.py::test_a_session_whose_holder_fails_after_the_spawn_is_ended` |
| F-05 | minor | CONFIRMED | unbounded_spend | `seldon/commands/dispatch_worktree.py:315` | pass_parallel launches exclusive tasks in place but never asked whether an in-place holder still lived. Above one lane a dead one's claim held the queue for ever and its session was never ended. It now runs the serial pass's reap. No project was seen hit by it: seldon runs one lane. | fixed; test `tests/test_review017_what_changed_during_a_pass_is_read_before_it_acts.py::test_above_one_lane_a_dead_in_place_holders_session_is_ended_and_its_task_blocked` |
| F-06 | major | CONFIRMED | other | `seldon/core/usage_limit.py:212` | The machine stop's path is one registry key, but reading it validates the whole registry, which a release takes from the live checkout. A value only newer code accepts makes the running release refuse every pass (machine_stop_unread), seldon's own included, before the step that would promote the newer code. | fixed; test `tests/test_sel279_each_decision_reads_the_fact_itself.py::test_seldons_own_pass_promotes_past_a_registry_value_it_cannot_read` |
| F-07 | major | CONFIRMED | other | `seldon/core/gate_reach.py:652` | For an added or deleted code file the planner asks which tests list its direct parent only. A file in a directory that did not exist when the reach table was recorded selects none of the tests that walk the tree above it, so a scoped merge gate can miss them. | fixed; test `tests/test_sel279_each_decision_reads_the_fact_itself.py::test_a_file_in_a_new_directory_selects_the_tests_that_list_the_directory_above` |
| F-08 | major | CONFIRMED | other | `seldon/core/controls.py:919` | The network gate admits a local tool by name. Under Network none it admits Monitor with a ws url (a WebSocket to any host) and Agent with isolation remote (probed), and egress_outside skips Monitor's commands although the comment above LOCAL_TOOLS says it reads them. | fixed; test `tests/test_sel279_each_decision_reads_the_fact_itself.py::test_every_form_is_a_planted_control_and_the_plain_forms_must_go_through` |
| F-09 | minor | CONFIRMED | other | `seldon/commands/dispatch.py:2911` | A launch enforces the Network allowlist its row held at evaluation, so a header amended while the pass gated is held to its old value for that launch. | wont_fix: recorded below the work bar (DN-016): no test was written. The task's state and the stop files are read again at the claim (F-01, F-03); evaluating before the pass's merges is AD-034 ADDENDUM 46's own choice (section 4), and a task can be blocked while its header is edited, which the claim now sees. |
| F-10 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:775` | When a dead holder's landing is deferred, whether its session was signalled is dropped, and supervisor_lost carries no such field, so the log can say no session was ended when one was. | wont_fix: recorded below the work bar (DN-016): read, not run. The session is ended either way; only the record of it is incomplete. |
| F-11 | note | CONFIRMED | other | `seldon/commands/dispatch.py:2806` | _build_beside_lane returns on a lost usage-limit trial without _record_and_push, which its two sibling sites call at that point, so the premise review's records wait for the next pass. | wont_fix: recorded below the work bar (DN-016): read, not run. The next pass's reconcile commits the same lines. |
| F-12 | minor | CONFIRMED | other | `seldon/commands/dispatch.py:866` | A merge step that raises is printed as NOT done and tried again every pass. A dead supervisor's landing that fails each time leaves its task in progress and adds a supervisor_lost record per pass, with no streak and no ring. | wont_fix: recorded below the work bar (DN-016): no such repeat is on the record, and the bulkhead's retry on the next pass is tested (tests/test_no_gate_runs_under_the_filing_lock.py). Printing the failure is AD-034 ADDENDUM 46 section 4. |
| F-13 | minor | CONFIRMED | other | `seldon/commands/release.py:255` | A consumer whose release link is broken runs current until someone reads release status: the record repeats at each promotion and nobody is notified, though AD-037-R34 has its own gate run before it moves. | wont_fix: recorded below the work bar (DN-016): read, not run. Passing over a broken link is SEL-273's decided behaviour (REVIEW-016 F-11); a notice would be new behaviour, not a fault a test shows. |
| F-14 | note | CONFIRMED | other | `seldon.yaml:667` | The comment above review: says nothing in seldon reads these five keys; the block holds six, and factory reads them, so a misspelt key is caught by nothing here. | wont_fix: recorded below the work bar (DN-016): a miscounted comment; factory's review_due.py owns the reading of the block. |
| F-15 | minor | CONFIRMED | other | `README.md:15` | README's Install goes from pip install to the full suite, with no first project and no expected output. | duplicate: the same claim at the same place as REVIEW-016 F-58 (wont_fix there) |
| F-16 | minor | CONFIRMED | other | `seldon.yaml:1064` | context_command is one machine's absolute interpreter and script path. | duplicate: the same claim at the same place as REVIEW-016 F-59 (wont_fix there) |
<!-- findings-table:end -->
