# RESULT: SEL-142, filing 4584424b is answered: finished work waiting to land goes first, a replay says what it lands, its held notice names it, and no write defaults to `human`

**Task:** SEL-142 (`5c1ea701`). **Branch:** `worktree-sharded-booping-grove`.
**Commits:**
- `52cd8b76`: Parts A, B and C, their three test files, the decision file, AD-034 ADDENDUM 30 and its register record.
- `3c5edbe8`: SEL-098's `declared`-order test pin updated to ADDENDUM 30 (see Checks).
- Then this RESULT.

**Addenda:** ADDENDUM 01 (`..._ADDENDUM_01_lands_is_one_key_with_sel138_replays.md`), read before starting and
followed: option (b), SEL-138's resolver, the refusal on the `work_refusal` path, its four tests, and
`tests/test_one_piece_of_work_filed_once.py` in Part B's check run.

Recall used: seldon:AD-034-R46, seldon:AD-036-R16, seldon:2026-12-03_SEL-124_sel112s_sel113s_and_sel115s_returns_are_filed_and_an_answering_session_cannot_stop_without_its_for_consumer_section_RESULT

- AD-034-R46 is the order Part A extends: `fifo`'s `first` set and `optimistic.kept_candidates` are reused, and the
  ruling is an amendment of R46 (amendment 30.1), not a new rule.
- AD-036-R16 and the SEL-124 RESULT: this answer files its own return and its RESULT carries a `## For factory`
  section with a body, or the Stop gate holds it.
- The SEL-098 RESULT, AD-038-R48, SEL-126, SEL-067 ADDENDUM 01 and AD-029 did not change the approach (no registered
  header was edited; `fifo`'s signature was kept, so SEL-098's 2-argument fakes in other tests still work).

Spend: 249,397 tokens at the Part C boundary (`seldon dispatch part-complete`, wall 5,554 s), against the 1.4M estimate.

## Part A: finished work waiting to land goes first under `declared` too

**Decision: yes.** `docs/evidence/finished_work_first/decision.md`; ruled as AD-034 ADDENDUM 30
(`docs/design/AD-034_ADDENDUM_30_finished_work_waiting_to_land_goes_first_under_declared.md`), amendment 30.1 of
AD-034-R46, recorded with `seldon decision amend seldon:AD-034-R46 --decided-by cc:5c1ea701`. The record was written
to `docs/decisions/register/pending/` (the merge numbers it, LOOP-001).

**The order.** Under `declared`, these go first among build launches, FIFO by `created_at` among themselves, behind the
coordination lane:
- the redrive of a task whose newest `dispatch_finished` did not land and named a branch that still exists
  (`refs/heads/<branch>`);
- an open task with a `lands` edge to a blocked task (Part B).

A project with neither orders exactly as before. `optimistic` keeps SEL-098's reading (`optimistic.redrive_first`),
unchanged.

**Code:**
- `seldon/core/dispatch.py` `finished_first(events, landing, branch_exists)`.
- `seldon/commands/dispatch.py` `_redrive_first(project_dir, cfg, driver, database)`, which `evaluate_queue` passes to
  `fifo` as `first`. Every pass and status view gets the order from that one stage (AD-038-R46).

**Grounds.** Two sources:
- Factory's measurement, cited and not re-measured: block to landing 521.6 h against 284.2 h to first act over 33
  landings, and FAC-155 ADDENDUM 01's conflicts 0, 2, 8 with each wait.
- SRPT (Schrage 1968; Schrage and Miller 1966) and its non-preemptive form SPT (Smith 1956). The dispatcher does not
  preempt, so SPT is the one that applies.

**SRPT citation: not verified.**
- `seldon prior-art search --library` found no row for it in `seldon-biblio` or the shared `library` graph. The
  receipts are in the decision file, section 3.2.
- Wintermute was refused at the tool gate (`network_refused`), because Network is `none`.
- The citations are stated from memory, as the filing's were. Section 3.2 records this.

**Tests.** `tests/test_finished_work_lands_first.py`, 9 tests:
- the set: a kept branch that exists, one that is gone, a landed finish, a finish with no branch, a later landing;
- the lands class;
- the order, behind the lane;
- the unchanged order;
- `optimistic` reads SEL-098's set and never the new one;
- a real-graph, real-git pass reading.

**Red on base.** A `git archive` copy of `13446fd8` with only the new tests added: 7 failed. The 2 that passed pin
behaviour that already held: the lane-then-first order through `fifo`, and the unchanged FIFO.

## Part B: a replay says what it lands, and its held notice names it

**The header form, ADDENDUM 01 option (b).**
- The header is `**Lands:** <task number, 8-hex id or cc_tasks stem>`.
- `Lands` is added to `filing.SUPERSEDES_HEADERS_DEFAULT`. It is always read, even where `filings.supersedes_headers`
  is configured, so two open tasks landing one blocked task are refused `work_taken` by any ref form.
- Refs resolve with SEL-138's resolver, factored out of `work_refusal` as `filing.resolve_ref`.
- Why not `**Replays:**` itself: SEL-138 defined `Replays` with no condition on the replayed task's state. Part B's
  refusal would narrow it retroactively. Decision file, section 5.

**The refusal, `lands_not_blocked`.**
- Raised in `filing.work_refusal`, before anything is created, when a lands ref resolves to no registered task or to a
  task that is not `blocked`.
- The message names the ref and the task's state.
- No change to `register_task_file` was needed for it.

**The edge.**
- After the task is created, registration writes a `lands` relationship (new in `seldon/domain/research.yaml`) to each
  blocked task. It carries `branch` (the blocked task's newest `worktree_kept` branch) and `via`:
  - `header`: the target was named by `**Lands:**`;
  - `branch`: the text named a kept branch whose own task is blocked (SEL-138's rule).
- Readers: `filing.landing_tasks` and `filing.landed_by`.
- **Outside Touches:** writing the edge needed one call in `seldon/commands/cc.py` `_register_task_file`, after the
  `**After:**` edges, plus `lands` in its return dict. The same commit also touched `seldon/domain/research.yaml`.
  Both files are outside the task's Touches, which the merge records as undeclared writes. They are the only places a
  registration-time edge and its type can be declared.

**The held notice** (`seldon/commands/dispatch.py` `_held`). When an open task lands a blocked task (it has a `lands`
edge to it), the blocked task's `dispatch_held` ring:
- carries `landed_by`, the replay's id, name, file and branch;
- has owner `coordinator`, not `HELD_OWNER_PERSON`;
- does not run the notifier and does not escalate;
- has a remedy from `D.landed_remedy` that names the replay, says to let it land and then supersede, and says not to
  redrive.

A ring with no lander is unchanged. If reading the edges fails, the alarm prints the failure and each ring keeps its
owner.

**Tests.** `tests/test_replay_says_what_it_lands.py`, 14 tests:
- readers;
- the remedy;
- an edge from the header, carrying branch and `via`;
- an edge from a kept branch named in the text;
- no edge when the branch's own task is not blocked;
- `lands_not_blocked` for an unknown ref and for an `accepted` task, writing nothing;
- `work_taken` for a second lander by number, by id and by stem;
- an ended lander no longer lands;
- the held ring for a landed task: owner coordinator, `landed_by`, the remedy, not escalated, not notified;
- the held ring with no lander: still a person's.

**Red on base:** 12 failed; the 2 that passed are the "no edge" and "still a person's" controls.

## Part C: no write defaults to `human`

**The rule.** `seldon.config.resolve_cli_actor()` returns, in order:
1. the process's bound identity `SELDON_ACTOR` (non-empty, new, `config.ACTOR_ENV`);
2. `cc` inside a Claude Code session;
3. `human`.

These now resolve through it, and an explicit `--actor` still wins:
- `seldon/commands/task.py`: every write. `CLI_ACTOR = "human"` is gone; `cli_actor()` replaces it.
- the `--actor` defaults of `artifact create`, `artifact update`, `events migrate-legacy-ids` and `link create` (a
  callable default);
- `dispatch redrive`: default None, resolved in its body.

**The session's recorded identity: considered, not built.** The dispatcher gives its launch id to the session it
launches as `SELDON_SESSION_ID`, so a lookup of earlier events in that session would answer `dispatcher`. It would also
cost a full store parse on every CLI write. Decision file, section 6.

**Tests.** `tests/test_no_write_defaults_to_human.py`, 20 tests:
- the resolver;
- every listed option's default, inside a session and with no marker;
- the filing's case: the tick's `cc register` then `task supersede` in one `session_id` stamp one actor, both with
  `CLAUDECODE` (`cc`) and with `SELDON_ACTOR=coordinator-tick`;
- an explicit `--actor` wins;
- a task write and an artifact write stamp `cc`;
- with no marker, still `human`;
- a redrive with no `--actor` stamps `cc`.

**Red on base:** 10 failed. The test file names `ACTOR_ENV`, so in the base copy only it was given as a literal so the
tests could collect. The 10 that passed are the `human` controls, the explicit-actor test, the empty `SELDON_ACTOR`
case and the resolver's existing `cc` cases.

**`"human"` literals left, and why:**
- `seldon/paper/sync.py` (3 function defaults) and `seldon/commands/paper.py:317`, `:833`: paper sync and build, which a
  person runs on prose.
- `seldon/commands/result.py:330-375` (register and its provenance links) and its `--actor` default at `:450`: result
  registration, run by the person who owns the number.
- `seldon/commands/session.py:343`: the session closeout entry.
- `seldon/commands/release.py:403`: release records.
- `seldon/core/precedence.py:822`, `:947`: function defaults. Every CLI caller passes `actor=`.
- `seldon/core/sync.py:192`: a replay fallback for events written with no actor.

All of these are outside this task's Touches. If a tick or a session runs `result register` or `paper sync`, it now
stamps `human` the same way the task commands did. The fix there is the same `resolve_cli_actor` default, and it is
left for a task whose Touches name those files.

## Checks

- `check: test -f docs/evidence/finished_work_first/decision.md`: present.
- `check: /opt/anaconda3/bin/python -m pytest tests/test_finished_work_lands_first.py -q -p no:cacheprovider`: 9 passed.
- `check: /opt/anaconda3/bin/python -m pytest tests/test_replay_says_what_it_lands.py -q -p no:cacheprovider`: 14
  passed; with `tests/test_one_piece_of_work_filed_once.py` (ADDENDUM 01 amendment 4): 43 passed.
- `check: /opt/anaconda3/bin/python -m pytest tests/test_no_write_defaults_to_human.py -q -p no:cacheprovider`: 20
  passed.
- Full suite (`python -m dotenv -f .env run -- python -m pytest tests/ -q -p no:cacheprovider -n 6`, PYTHONPATH set to
  this worktree, on `52cd8b76`): **5,375 passed, 8 skipped, 2 failed, in 3,987 s.** The two failures:
  - `tests/test_sel098_kept_hold.py::test_the_holders_redrive_goes_first_among_launches` pinned `declared` as plain
    FIFO (launch `z`), the order ADDENDUM 30 changes on purpose. `3c5edbe8` updates the assertion to `k`, with the
    reason in its docstring.
  - `tests/test_replay_check.py::test_replay_check_leaves_no_scratch_database_behind` saw a `seldon-repl...` scratch
    database it did not make. It lists every scratch database on the shared server, so another replay running at
    the same moment trips it. It touches nothing this task changed.
  Both files re-run on `3c5edbe8`: 58 passed. The suite was not re-run whole after `3c5edbe8`, which changes one
  assertion in one test file. The dispatcher's gate runs it before the merge.

## Not done

- No factory file was written. Factory's side is the return below.
- No registered header was edited.
- `optimistic`'s order and every repository's `dispatch.concurrency` are unchanged.
- No `for_operator` item was written.
- The `"human"` literals listed under Part C, outside Touches.
- The SRPT, SPT and Kanban citations are unverified (Network `none`).

**Returns:** `seldon cc return 5c1ea701` filed factory OODA-309 (task `8344d022`,
`factory/cc_tasks/2026-12-05_OODA-309_filing_4584424b_is_answered_finished_work_waiting_to_land_goes_first_a.md`).
Filing `4584424b` stays open until this task merges (`filings_close_at_merge`).

## For factory

**Part A: the order a factory replay now gets.** Under `declared` (every factory repository today), seldon's
dispatcher launches finished work waiting to land first. That is a task whose newest finish did not land and whose kept
branch still exists (once redriven), or an open task with a `lands` edge to a blocked task. These go FIFO among
themselves, behind the coordination lane (OODA tasks), and ahead of every other build task. Ruled as AD-034
ADDENDUM 30. The grounds are DIAG-003's 521.6 h against 284.2 h and FAC-155's 0, 2, 8, in
`docs/evidence/finished_work_first/decision.md`. That file also asks for the SRPT (Schrage 1968; Schrage and Miller
1966), SPT (Smith 1956) and Sugimori 1977 citations to be verified and ingested, because seldon's library holds none of
them and the task had no network.

**The header the replay filers write** (the check-in and `coordinator_tick.py`), in the header block, before the first
`## ` heading:

    **Lands:** <the blocked task's number, 8-hex id or cc_tasks stem>

For example, `**Lands:** REVIEW-006-F1` or `**Lands:** 28f6ff9e`.
- The ref resolves in the graph of the repository the replay is filed into, which is the blocked task's own
  repository (squiddy for REVIEW-006-F1). A cross-repository `<repo>:<ref>` form is not read.
- At `seldon cc file` / `cc register` it writes a `lands` edge from the replay to the blocked task, with properties
  `branch` (the blocked task's kept branch) and `via: header`.
- A replay with no header that names the kept branch `worktree-<...>` in its text also gets the edge (`via: branch`).
  Write the header anyway.
- A `**Lands:**` naming a task that is not `blocked` is refused `lands_not_blocked:`. Use `**Supersedes:**` or
  `**Replays:**` for a task that is not blocked.
- A second open task landing the same blocked task is refused `work_taken:`, as two replays are.

**Reading the edge instead of names.** `scripts/silent_intervals.py` `names_kept_branch` can read the edge:

    MATCH (r:ResearchTask)-[e:LANDS]->(b:ResearchTask) RETURN r.artifact_id, b.artifact_id, e.branch, e.via

or `seldon.core.filing.landed_by(driver, database, [blocked ids])` and `landing_tasks(driver, database)`.

**The held notice.** For a blocked task an open replay lands, `dispatch_held`:
- carries `landed_by` (the replay's id, name, file, branch);
- has `owner: coordinator`, with `escalated: false`;
- runs no notifier;
- has a remedy naming the replay and saying not to redrive.

Factory's count of person-owned holds should read `owner`. Such a ring is not a person's wait.

**Which actor a tick write now records.**
- A seldon CLI write with no `--actor` records `SELDON_ACTOR` when it is set, else `cc` inside a Claude Code session,
  else `human`. This covers `task supersede`, `withdraw`, `close`, `update`, `create`, `precede`, `chain`, `unprecede`,
  `wait-on`, `unwait`, `artifact create/update`, `link create`, `events migrate-legacy-ids` and `dispatch redrive`.
- `coordinator_tick.py` should set `SELDON_ACTOR=coordinator-tick` in the environment it runs seldon commands in. Its
  `cc register --actor coordinator-tick` and its `task supersede` in one session then record one actor. Without it, the
  tick's supersede records `cc` inside a Claude Code session and `human` outside one.
- A check-in session needs nothing set: its writes record `cc`.
- Still `human` whatever the session: `result register`, `paper sync`/`build`, `session` closeout and `release`
  records. They are listed in the RESULT and outside this task.
