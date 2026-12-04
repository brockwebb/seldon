# RESULT: SEL-134, filing bc29d19c is answered: the Stop gate judges the tree's dirt after its checks have run, and names the check that wrote it

**Task:** SEL-134. **Branch:** `worktree-smooth-conjuring-brook`.
**Commits:** `5659e937` (Part A: the change and its test), then this RESULT.
**Addenda:** none (no `*SEL-134*ADDENDUM*.md` exists).

Recall used: seldon:2026-11-26_SEL-052_what_factory_reported_this_week_is_answered_RESULT, squiddy:2026-12-02_SQ-177_record_pass_on_a_covered_commit_reads_the_pass_and_a_check_never_writes_the_ledger_RESULT, seldon:2026-12-03_SEL-126_a_return_written_by_seldon_cc_return_declares_itself_not_exclusive_and_filing_99960d24s_questions_are_answered_RESULT

- SEL-052 is where `dirt` and `_session_dirt` came from. I kept its predicate and its failure row unchanged for dirt
  that was already there.
- SQ-177 is why I could tell squiddy its open case is closed. R-352 means a covered commit writes nothing, so a
  session that commits its pass ends clean.
- SEL-126 gave the shape of the `## For` sections.
- The other hits (AD-034-R26, AD-036-R16, SQ-114, SQ-114R, SQ-131) did not change the approach.

Spend: 113,230 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 2,658 s), against the 0.5M estimate.

## Part A: the tree is judged after the checks

**What was wrong.** `stop_gate_command` evaluated `dirt=_session_dirt(...)` as an argument, which is before
`S.stop_gate` ran any Part check. The scoped gate (`_stop_gate_plan`) also runs before that call. So a check that
wrote a tracked file was first seen by the merge round, after the session had exited.

**What changed:**
- `seldon/core/stations.py`:
  - New `DirtWatch`. It starts from the reading taken before anything ran (`dirt`). It reads again with `read_dirt`
    after the scoped gate, when one ran, and after each Part check. A path missing from the reading before a step
    and present in the reading after it is attributed to that step.
  - A failed reading (None) keeps the previous reading, so no step is blamed for a path nobody saw it write.
  - A step whose paths a later step cleaned is dropped (`attributed()` keeps only paths still dirty at the last
    reading).
  - The tree is judged on the last reading.
- Rows:
  - Unattributed dirt (present before the checks, or seen at no step) gets the SEL-052 row, unchanged:
    `git status --porcelain ... commit or remove before ending: <paths>`. It names no check.
  - Each attributed check gets its own failing row, `<command> (left the tree dirty)`. The tail names the Part, the
    check and the paths, and says a check must only read.
  - Both kinds of row are in `failed`, so they fall under the same ceiling and the same no-progress rules as a
    failing check.
- The `stop_gate` record has two new fields beside `dirt`: `dirt_before` (the first reading) and `dirt_by_check`
  (`[{part, command, paths}]`). Both are present only when dirt is judged.
- `seldon/commands/dispatch_stations.py`: `stop_gate_command` reads `_session_dirt` before `_stop_gate_plan`. It
  passes that reading as `dirt` and a closure over the same `_session_dirt` as `read_dirt`, but only when the first
  reading is not None.
- Outside a dispatched branch worktree the first reading is None. Then `read_dirt` is not passed and nothing is
  judged, as before.
- The one predicate is still `worktree.dirty_paths` minus the launch's linked paths, which is the merge round's own.

**Cost.** One `git status` per check and one for the gate. That is small beside any check.

**Tests** (`tests/test_stop_gate_dirt_after_checks.py`, 6 tests, driven through the real Stop hook command in a
dispatched branch worktree):
1. Two checks, a reader then a writer that appends to a tracked `ledger.txt`, both passing. The gate blocks, and the
   reason names the writer and `ledger.txt`. `dirt_by_check` names only the writer.
2. A writing check at the ceiling ends the session with a hard stop whose `failed` names it.
3. A reader alone passes, with `dirt_by_check == []` (the negative control).
4. An untracked `stray.txt` that was there before the checks is reported with the SEL-052 text and names no check.
5. Both kinds at once are reported, each as its own row.
6. In the primary checkout (not a dispatched worktree) nothing is judged. The record carries no `dirt` and no
   `dirt_by_check`.

Before the change, 5 of the 6 failed and the outside-a-worktree case passed. The SEL-052 and FRICTION-002 Stop-gate
tests still pass (16 passed together).

**Checks:**
- `check: python -m pytest tests/test_stop_gate_dirt_after_checks.py -q`: 6 passed.
- Full suite (`python -m dotenv -f .env run -- python -m pytest tests/ -q -n 6 -p no:cacheprovider`), run before the
  commit: 5245 passed, 8 skipped, 1 failed, in 2,236 s.
  - The one failure was `test_dispatch_stuck_and_journal.py::test_a_project_with_no_dispatch_block_is_left_alone`.
    It reads "uncommitted changes under seldon/" because the change was not yet committed (a known trap).
  - After commit `5659e937`, that file passes: 17 passed.

**Decision record.** None written. This is SEL-052's rule with its reading moved to the point it guards, and it
does not change what the gate judges.

**Returns:**
- **factory: filed.** `seldon cc return <task>` filed factory FAC-263 (task `b1f16b36`). It completed at filing
  (nothing to build). Filing `bc29d19c` stays open until this task merges (`filings_close_at_merge`).
- **squiddy: refused.** `seldon cc return <task> --to squiddy --answers
  seldon:2026-12-03_filing_from_squiddy_registration_should_refuse_a_task_whose_check_runs --dry-run` refused with
  `answers_unresolved: --to squiddy is not the repository the filing bc29d19c was filed by (factory)`. One return
  serves one consumer (AD-036-R36), and this task's `Answers:` resolves to factory.
- **The squiddy filing is left open, on purpose.** Its own ask, a registration refusal of writing checks, is not
  built here. The `## For squiddy` section below is the answer to its open case. squiddy reads it from this RESULT,
  or from the filing once a task answers or closes it.

**Not done.** The Touches header names `docs/evidence/stop_gate_dirt_after_checks/`. Nothing needed writing there:
the filing already records the incident.

## For factory

**Nothing to build:** the Stop gate now reads the session tree after the scoped gate and after each Part check. A check that leaves a tracked file dirty fails the gate while the session is alive. The failure names the check and the path, and is recorded as `dirt_by_check` in `stop_gate`.

- Filing `bc29d19c` is answered by seldon commit `5659e937` (SEL-134), once merged.
- What factory will see:
  - A `merge_blocked: uncommitted_changes` whose cause is a writing check should stop. It becomes a Stop-gate
    block or `no_progress` on the session that ran the check.
  - The `stop_gate` record now has `dirt_before` and `dirt_by_check` beside `dirt`. A coordinator reading why a
    session was held can name the writer from `dirt_by_check[].command`.
- FAC-182's template rule (no writing check) is still worth keeping. Since SEL-134, a writing check is caught by the
  gate and does not block the merge, but it still costs the session a round.

## For squiddy

**Nothing to build:** the case SQ-177 left open is closed by this change.

- The open case was a session that skipped its own pass, in a task that still names `kitpass record-pass` as a
  check. The Stop gate's run appended to `kit/ledger/passes.jsonl` after the session's last turn, and the merge was
  refused.
- What happens now: the Stop gate sees that line and refuses the stop. The reason names the check and
  `kit/ledger/passes.jsonl`, and the session is still alive. It can commit the line; under R-352 the next run on a
  covered commit writes nothing, so the next Stop passes.
- If the session cannot make the check write nothing, the repeated round ends as `no_progress` and the branch is not
  merged. That is a recorded Stop-gate verdict on the session, not a merge-round refusal after it.
- **Squiddy's registration ask** (refuse a `check:` containing `dispatch.gate_record.command`): it is no longer
  needed to close this case. It would still save the session one round each time. It is not built here. If squiddy
  still wants it, refile it as its own filing, preferably as a project-declared list of writing commands, as the
  filing suggested.
