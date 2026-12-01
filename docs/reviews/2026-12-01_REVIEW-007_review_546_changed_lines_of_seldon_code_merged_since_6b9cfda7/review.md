# REVIEW-007: seldon's code merged from 6b9cfda7 to 4d5691aa, reviewed by a session that did not write it

**Task:** `cc_tasks/2026-12-01_REVIEW-007_review_546_changed_lines_of_seldon_code_merged_since_6b9cfda7.md`
**Method:** factory DN-007 / F-048, harness FAC-63: the diff alone given to a fresh subagent with
`review_prompt_change.md` and `review_prompt_generic.md`; every finding then read against the live line by this
session. Record: `findings.yaml` beside this file. Reviewer's report, verbatim: `reviewer_part1.md`.

## Coverage

- `git merge-base --is-ancestor 4d5691aa4866008686df6ace16cfb28da28927c7 main` held (exit 0).
- `git diff --no-renames 6b9cfda7 4d5691aa` over the task's counted globs, less its exclusions: **546 changed lines in
  7 files**, matching the task's count: `scripts/sel083_measure_read_events.py` (45), `seldon.yaml` (5),
  `seldon/commands/dispatch.py` (70), `seldon/commands/dispatch_worktree.py` (27), `seldon/core/controls.py` (160),
  `seldon/core/dispatch.py` (88), `seldon/core/qc.py` (151). The range is SEL-080 (the guard reads a file tool's path
  literally and follows the directory-stack builtins; REVIEW-005 F-01, F-02) and SEL-083 (REVIEW-006 F-03 to F-07,
  F-09: coordinator-hold escalation, the live-set disk reservation, the R9 first-opt-in cap and baseline line, the
  `return_unfiled` remedy).
- Under 3,000 lines, so one group: `/tmp/snap_k7q2/change.diff` (867 lines of diff).
- One fresh general-purpose subagent, prompt in the task's order (scope paragraph naming `CLAUDE.md` and
  `~/GitHub/CLAUDE.md`, the change prompt with the diff path, the generic prompt verbatim). It ran the eight lenses in
  turn and the removed-guard table: 133,987 tokens, 35 tool calls, 5 min 23 s. It did not run the suite (this session
  did).

## Verification

Each lens finding was read against the live line in this worktree (= main at 4d5691aa for these files):

- **L2-1** (F-01): `live_launches` (`seldon/commands/dispatch.py:223-231`) reads claims, live worktree leases and
  `running_ids` only. The serial launch (`seldon/commands/dispatch.py:1847-1890`) names its task in the pass lease
  (`lease.heartbeat(task=...)`) and keeps its `extra` in memory; `grep` finds no per-worktree lease written for it, so
  the pass lease is the only record of it beyond the claim. Holds on reading. Whether a serial session's task leaves
  `in_progress` while it still runs was not reproduced, so PLAUSIBLE. The lane case the code already covers
  (`dispatch_lane.unclaimed_lane_leases`) is the same shape.
- **L3-1 / L7-2** (F-02): probed with this snapshot's `controls.refusal` against a guarded directory under a temporary
  `$HOME` (`/tmp/probe_k7q2/p.py`): `cd ~ && cat vault/secrets/x` refused; `cd && cat vault/secrets/x`,
  `builtin cd ~ && cat vault/secrets/x` and `command cd ~; cat vault/secrets/x` not refused. CONFIRMED. The bare `cd`
  is a choice `_stack_move`'s docstring states (`seldon/core/controls.py:291-292`); neither form is planted or in
  `KNOWN_GAP_SPELLINGS` (`:119`).
- **L1-1 / L4-2** (F-03): `parallel_opted_in` returns False above `PARALLEL_FIRST_MAX` without a comparison
  (`seldon/core/qc.py:416-417`), `_pass` then refuses the pass (`seldon/commands/dispatch.py:1649-1659`), and the
  `first_max` hold line (`:2767-2773`) says "opted in ... at max_parallel: 2" and the configured value. The refusal is
  the R9 hold's ordinary form (exit 0, a refusal event, the line on stderr), so the reviewer's "contradiction" is a
  line that does not say nothing launches; downgraded to minor. CONFIRMED.
- **L2-3** (F-04): `parse_baseline_words` (`seldon/core/qc.py:362-376`) never reads `days` against
  `PARALLEL_BASELINE_DAYS`. CONFIRMED.
- **L2-2** (F-05): `parallel_readings` stores `str(r.get("date") or "")` and sorts on it (`seldon/core/qc.py:236-243`);
  `parallel_cap` returns `PARALLEL_FIRST_MAX` on a first date that does not parse (`:262-266`). Whether a register can
  hold an undated accepted record was not checked; PLAUSIBLE.
- **L4-1** (F-06): `tests/test_sel083_held_reservation_remedy.py:293-296` asserts on `inspect.getsource`. CONFIRMED.
- **L5-2** (F-07): `scripts/sel083_measure_read_events.py:25` hardcodes the store name. CONFIRMED.
- **L1-2** (F-08), rejected: factory is the only consumer above `max_parallel: 1` (each `~/GitHub/*/seldon.yaml` read);
  its record `factory:F-061` parses under this snapshot (`PYTHONPATH=<worktree>`, run from factory's checkout:
  `parallel_readings` gives days 7, 278 launches, 13 merge-blocked; `parallel_opt_ins` gives `{'factory'}`). Nothing
  is revoked, and a non-conforming future record is refused with its reason rather than silently.
- **L3-2** (F-09), rejected: same probe, `Read $HOME/vault/secrets/x` is not refused, which is SEL-080's intended
  literal reading of a file tool's path (REVIEW-005 F-01); a file tool does not expand `$`.
- **L5-1** (F-10) and **L7-1** (F-11): the code is as described; each fix is a new decision (an event reference in an
  AD-037-R9 record; a second stored property beside `block_reason`, AD-038-R7). Declined `wont_fix` with the record
  each would change.
- The reviewer's untested case "a lane task blocked with a reason lacking the `dispatcher: ` prefix never escalates"
  is the intended rule (AD-038 ADDENDUM 23; comment at `seldon/commands/dispatch.py:2256-2259`: a declared hold is
  lifted by whoever placed it); not a finding.
- Lenses 6 and 8 reported nothing. The two pyflakes hits the reviewer saw (`seldon/commands/dispatch.py:3099`, `:3101`)
  are in code outside the diff, carry `noqa` codes the repository's gate honours (SEL-081), and are not findings.

## Classes

No finding is of a class this task fixes itself (`data_loss`, `unbounded_spend`, `operator_authority`):

- F-01 is the c12 reservation releasing early: a launch admitted against free space less too small a reservation.
  REVIEW-006 classed the same consequence `other` (its F-04, F-05), keeping `data_loss` for direct destruction (a
  deleted directory, a kill of a reused process group; REVIEW-001, REVIEW-003). This record does the same.
- F-02 is a guard spelling passed. REVIEW-003 (F-03, F-04) and REVIEW-005 (F-01, F-02) classed guard spellings
  `other`: AD-038-R44 declares the guard a denylist of spellings, not complete mediation, and PL-018 is its fix.
- F-03 to F-05 concern the R9 cap, which can only hold a project at a lower `max_parallel`; none spends.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | PLAUSIBLE | other | `seldon/commands/dispatch.py:223` | SEL-083's live_launches (the set disk_reserved now reads the store against) holds dispatcher claims in flight, live worktree leases' tasks and running_ids, but not the task the serial pass names in its own pass lease (lease.heartbeat(task=...), dispatch.py:1847; a serial launch writes no per-worktree lease). A serially launched session whose task leaves in_progress while it still runs is reported stale and reserves nothing, so a lane launch beside it is admitted by c12 against disk that session can still fill; before SEL-083 the store-only reading never released a running session's reservation | queued: 2026-12-01_SEL-086_the_serial_launch_keeps_its_disk_reservation_and_the_r9_cap_reads_its_window_and_dates |
| F-02 | major | CONFIRMED | other | `seldon/core/controls.py:292` | _stack_move reads only words[0] and leaves a bare cd unfollowed, so `cd && cat <guarded>`, `builtin cd ~ && cat <guarded>` and `command cd ~; cat <guarded>` pass the guard while `cd ~ && cat <guarded>` is refused (probe in review.md); none of the three is planted or listed in KNOWN_GAP_SPELLINGS, so limits_tried reports ok over a gap the parser can see. The bare cd was a stated choice before SEL-080; the wrapped forms are unrecorded. Root cause is the denylist parser (PL-018) | queued: 2026-12-01_SEL-087_the_session_guard_follows_a_bare_cd_and_a_wrapped_cd_or_lists_them_as_known_gaps |
| F-03 | minor | CONFIRMED | other | `seldon/commands/dispatch.py:2767` | A project opted in by a first record but configured above PARALLEL_FIRST_MAX is held (`first_max`) and _pass (dispatch.py:1649) refuses every launch, while the hold line reads "opted in (AD-037-R9) at max_parallel: 2 until a comparison record exists ... configured 3" and never says that nothing launches; no test drives _pass at max_parallel 3 with a valid opt-in | queued: 2026-12-01_SEL-086_the_serial_launch_keeps_its_disk_reservation_and_the_r9_cap_reads_its_window_and_dates |
| F-04 | minor | CONFIRMED | other | `seldon/core/qc.py:362` | parse_baseline_words accepts a baseline line over any window ("last 1 days: ...") and nothing compares its days with PARALLEL_BASELINE_DAYS, so an opt-in or comparison measured over a window other than the 7 days AD-037-R9 as amended fixes is accepted | queued: 2026-12-01_SEL-086_the_serial_launch_keeps_its_disk_reservation_and_the_r9_cap_reads_its_window_and_dates |
| F-05 | minor | PLAUSIBLE | other | `seldon/core/qc.py:243` | parallel_readings sorts readings by their date string with "" for a missing date, and parallel_cap returns PARALLEL_FIRST_MAX when the first stated reading's date does not parse, so one undated or malformed record pins the cap at 2 whatever comparison exists, and no finding names it | queued: 2026-12-01_SEL-086_the_serial_launch_keeps_its_disk_reservation_and_the_r9_cap_reads_its_window_and_dates |
| F-06 | minor | CONFIRMED | other | `tests/test_sel083_held_reservation_remedy.py:293` | test_sel083_the_unfiled_block_is_written_with_the_prefix_constant asserts on inspect.getsource text, not on the block reason _finish_merged_unreturned stores, so it passes for any spelling avoiding the literal and fails on a harmless refactor (~/GitHub/CLAUDE.md section 5) | queued: 2026-12-01_SEL-086_the_serial_launch_keeps_its_disk_reservation_and_the_r9_cap_reads_its_window_and_dates |
| F-07 | note | CONFIRMED | other | `scripts/sel083_measure_read_events.py:25` | The F-09 measurement script hardcodes "seldon_events.jsonl" where SEL-081 made events.EVENTS_FILENAME (and event_store.path) the one name of the store | queued: 2026-12-01_SEL-086_the_serial_launch_keeps_its_disk_reservation_and_the_r9_cap_reads_its_window_and_dates |
| F-08 | major | PLAUSIBLE | other | `seldon/core/qc.py:247` | The reviewer holds that requiring the printed baseline line in an AD-037-R9 opt-in record is retroactive and can silently revoke an existing consumer opt-in whose statement paraphrases or wraps the line | rejected: Run against the live registers: factory is the only consumer configured above 1 (factory/seldon.yaml:75, max_parallel 2; every other consumer's seldon.yaml is 1), and its one record anchored at AD-037-R9, factory:F-061, parses under this snapshot's qc.parallel_readings (days 7, 278 launches, 13 merge-blocked) and qc.parallel_opt_ins returns {'factory'}; no opt-in is revoked. A wrapped line in a future record is refused loudly by parallel_findings (qc.py:421, "states no baseline ... opts nothing in"), not silently; the record states the line as printed, which is the amended rule (AD-037 ADDENDUM 10) |
| F-09 | minor | PLAUSIBLE | other | `seldon/core/controls.py:487` | SEL-080 reads a file tool's path literally (_resolve_literal), so `Read $HOME/<guarded>` is no longer refused; the reviewer asks that either reading (literal or shell-expanded) refuse | rejected: A file tool does no shell expansion: `$HOME/<guarded>` names a directory literally called `$HOME` under the session's cwd, not the guarded path, which is SEL-080's accepted premise (REVIEW-005 F-01, _resolve_literal's docstring at controls.py:220-226, tests/test_sel080_part_a.py). Refusing on the expanded reading would refuse paths that do not reach the guarded root, the over-refusal SEL-080 removed; the finding rests on a hypothetical tool that expands `$` |
| F-10 | minor | CONFIRMED | other | `seldon/core/qc.py:255` | An opt-in's and a comparison's baseline are parsed from the record's text and never traced to a measurement in the event store, so a record may state figures nothing measured; the reviewer asks for an event reference on each | wont_fix: AD-037-R9 as amended (AD-037 ADDENDUM 10, register 00466_seldon-ad-037-r9_amend.yaml) requires the record to state the baseline as `seldon dispatch status` prints it, and the record carries its receipt (factory:F-061 cites docs/evidence/fac143/dispatch_status_2026-12-01T0916Z.txt#L9). Requiring an event reference that code checks is a new decision this task may not take; it goes to the operator only if a misstated baseline is ever seen |
| F-11 | minor | CONFIRMED | other | `seldon/core/dispatch.py:2136` | held_remedy picks a remedy by prefix-matching free-text block reasons, with a legacy "merged, " branch; the reviewer asks for a structured block_outcome property beside block_reason | wont_fix: held_remedy's docstring (dispatch.py:2136-2142) records SEL-083's choice: the outcome leads the one stored property (block_reason, AD-038-R7) after BLOCK_REASON_PREFIX, with every writer using the constant; a second graph property changes AD-038-R7's record and is a new decision this task may not take. The legacy branch reads blocks already in graphs and is tested (tests/test_sel083_held_reservation_remedy.py) |
<!-- findings-table:end -->

## Follow-ups

- **SEL-086**: F-01, F-03 to F-07.
  `cc_tasks/2026-12-01_SEL-086_the_serial_launch_keeps_its_disk_reservation_and_the_r9_cap_reads_its_window_and_dates.md`
- **SEL-087**: F-02.
  `cc_tasks/2026-12-01_SEL-087_the_session_guard_follows_a_bare_cd_and_a_wrapped_cd_or_lists_them_as_known_gaps.md`
