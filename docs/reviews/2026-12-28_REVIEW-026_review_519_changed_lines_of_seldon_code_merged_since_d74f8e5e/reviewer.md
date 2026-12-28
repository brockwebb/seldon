# Review: seldon snapshot `a64b12bc`, diff `/tmp/seldon_span_r11/change.diff`

I worked through all eight lenses in turn, with no subagents. No tests or lint were run, on instruction. Nothing was written to the repository, and `git status` is clean.

## What I ran

Everything ran through `review_run.py`. A case that works shows only that case.

- **Imports:** each of the 15 changed Python modules imported alone in a fresh process. All 15 succeeded and loaded from this tree.
- **`redrive.held_by_hand`:** a human reason returned the hold, and a later clear returned None.
- **`remerge_breaker_green`, `land_lost_pending`, `lost_candidates`, `regate(task_id=...)`, `_finish_launch_failed`:** run on planted events with the graph and merge calls stubbed. Four of these cases gave wrong results (L2-1, L2-2, L2-3).
- **`models.receipt` / `own_turn_models`:**
  - A subagent on another model that wrote more gave `ok: True`.
  - One own turn on another model gave `ok: False`.
  - An empty envelope gave `served: None`.
- **`returns.received_touches` / `_with_default_touches`:** good entries were accepted. A space, backticks, a trailing period, `none-such/` and a bare string were refused. The merged Touches lines were as documented.
- **`gate_plan.ended_reds` / `main_red`:** two reds, a pass, then a red gave `{r1: p, r2: p}` ended and `r3` live.
- **`dispatch_gate.resolve_ended_issues`, `resolve_at_landing`, `_ended_by`:** a dead graph driver was reported on stderr and returned `[]`. Scoped evidence returned `[]`.
- **`configured_ontology_dir`, `get_shared_ontology_sources`, `missing_shared_ontology_dir`, `check_glossary`, `_resolve_vocabulary_paths`:** run in a real git repository. The first three were also run from a linked worktree, where a sibling source resolved beside the primary. A missing folder gave a warning, and the ingest reader announced its fallback.
- **`event_ref.cut_over_plan` / `cut_over(back=True)`:** refused in words for a missing or incomplete block, but raised a traceback for `dispatch: yes` (L2-4).

**Reviewed by reading only:**
- The Neo4j success path of `resolve_ended_issues`, and `run_scheduled`.
- The three merged finishes, `judge_return`, `regate`'s mid-check hold test, `regate_main_red` and `merge_redriven`.
- `paper_glossary`, and the message change in `gate main`.

The reading-only items need a database, a gate or a full dispatcher fixture. `paper_glossary` does not; I did not run it.

## Conditions the diff removed or changed

| Old guard | What it guarded | What guards it now |
|---|---|---|
| Receipt judged from the envelope alone | A substituted model is not counted as done | `seldon/models.py:727-732`; the envelope is still required |
| `main_red` loop | When main is closed | `seldon/core/gate_plan.py:517-536`, same transitions |
| `if HEADER_TOUCHES in headers: return` | A written Touches is kept | `seldon/core/returns.py:160` and `:1057`; the section's own line is still kept |
| Inline `Exclusive: no` test | An exclusive return names no write set | `seldon/core/returns.py:146`, `:160` |
| No-source and no-vocabulary tests | No path is built from an empty config | `seldon/config.py:331` |
| `is_absolute` / join to project | Which folder a source names | `seldon/paths.py:197-208` |
| `load_dispatch_config` in `cut_over` | No cut-over without a lease and branch | `seldon/core/event_ref.py:554-562` |
| `state != "blocked"` tests | Only blocked work is taken up | All kept, with a hold test added beside them |

No guard was lost outright. The new hold guard is incomplete (L2-1, L2-3).

## Lens 1: Scope and invariants

- **AD-038 ADDENDUM 27 section 3, a hold is lifted only by a hand:** enforced at `seldon/core/redrive.py:260` and `:389`, and at `seldon/commands/dispatch_worktree.py:1128`, `:5036`, `:5159`, `:5196`, `:5239` and `:5309`. It is violated in the cases in L2-1 and L2-3.
- **AD-035-R6 as amended:** enforced at `seldon/models.py:727`.
- **AD-034-R39 as amended, an Issue closes when its red ends:** enforced at `seldon/commands/dispatch_gate.py:692` and `seldon/commands/dispatch_worktree.py:3664`, `:3742` and `:3913`.
- **AD-017-R1 and R2:** enforced at `seldon/paths.py:197-208`, `seldon/config.py:345`, `seldon/commands/paper.py:695` and `seldon/commands/ontology.py:215`.
- **AD-036-R16 as amended:** enforced at `seldon/core/returns.py:1057`.
- **AD-040-R5 as amended:** enforced at `seldon/core/event_ref.py:554`, except for L2-4.

## Lens 2: Correctness

**ID: L2-1**
- **Severity:** major
- **Location:** `seldon/commands/dispatch_worktree.py:5036` and `:1128`
- **Evidence:** Both functions read the event store once, before a loop whose body can run a merge gate. I planted tasks `a` and `b` and set a human hold on `b` during `a`'s merge:
  ```
  1 breaker: merged ['a', 'b'] | held b at end: operator: hold
  2 lost: landed ['a', 'b'] | held b: operator: hold
  ```
  `regate` (`:5196`, `:5239`) and `regate_main_red` re-read the store; these two do not. `_reopen` (`:1067`) compares only the state, which is still `blocked`.
- **Why it matters:** A gate can take minutes to hours. A person who holds the second task in that time sees it merged to main anyway, which is the fault this change set out to end.
- **Fix:** Make `_reopen` the one place that decides. Have it read `held_by_hand` from the current store immediately before the transition and return False, saying so, when a hold exists that the caller did not pass as accepted. Explicit `regate` passes the hold it saw.

**ID: L2-2**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:1128`, called from `seldon/commands/dispatch.py:2217`
- **Evidence:** `lost_candidates` drops held tasks for the explicit command too, so `seldon dispatch regate <id>` falls through to `regate`:
  ```
  3 candidates for explicit regate: ['a']
    refused: b is not a regate candidate: it must be blocked, its last finish stop_gate_unpassed, ...
  ```
  `regate`'s docstring (`:5177`) says an explicit task id "always runs, also over a hold a person set".
- **Why it matters:** This is a regression. A person can no longer land a dead supervisor's green branch that they held, and the refusal never mentions the hold.
- **Fix:** Apply the hold filter in `lost_candidates` only when `pending_only` is true. The explicit command then lands the named task over the hold.

**ID: L2-3**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:2369-2370`
- **Evidence:**
  ```python
  if S._state_of(driver, database, task_id) == "blocked":
      R.redrive(project_dir, driver, database, domain_config, task_id, actor=S.ACTOR, session_id=session_id)
  ```
  `_block` does nothing when the task is no longer `in_progress` (`seldon/commands/dispatch.py:4658`), so `blocked` here can be a person's block. With the state stubbed to `blocked` and a human hold planted, the call was made: `[('b', 'dispatcher')]`.
- **Why it matters:** A hold set while a launch is failing is cleared and the task is relaunched. The `held_by_hand` docstring (`seldon/core/redrive.py:243`) claims every unasked path reads it. The window is short. The line predates this diff, but the claim is new.
- **Fix:** Skip the redrive when `held_by_hand` returns a reason.

**ID: L2-4**
- **Severity:** minor
- **Location:** `seldon/core/event_ref.py:554-564`
- **Evidence:**
  ```
  'dispatch: yes\n' TypeError argument of type 'bool' is not iterable
  '- a\n' AttributeError 'list' object has no attribute 'get'
  ```
- **Why it matters:** AD-040 ADDENDUM 03 section 4 says a block that is present but does not load is refused with a reason. These cases still give the traceback the change was meant to remove. Nothing is moved.
- **Fix:** In `load_dispatch_config` (`seldon/core/dispatch.py:1444`), raise `DispatchConfigError` when the file or the block is not a mapping. Every caller then benefits.

**ID: L2-5**
- **Severity:** minor
- **Location:** `seldon/config.py:331`, `seldon/commands/verify.py:1221`, `seldon/commands/ontology.py:210`
- **Evidence:** With `shared_ontology: {source: ../sib/ontology}` and no `vocabularies`, `verify` says "No shared_ontology configured and no local glossary.md found". The ingest reader uses `DEFAULT_VOCABULARIES` for the same kind of config.
- **Why it matters:** The commands now agree on the folder but not on the files in it, and `verify`'s message is untrue. It also hides a missing source folder. This predates the diff, but it is the same class of fault as AD-017-R1.
- **Fix:** Apply `DEFAULT_VOCABULARIES` in `get_shared_ontology_sources` when a source is named without vocabularies, and use that function in the ingest reader. `paper_glossary`'s footer (`seldon/commands/paper.py:766`) indexes `shared["vocabularies"]` and must use the same list.

## Lens 3: Security and egress

No findings in the changed code. It adds no network call and no secret handling. `received_touches` refuses absolute paths, `..` and whitespace. The Cypher in `resolve_ended_issues` is parameterised.

## Lens 4: Tests

**ID: L4-1**
- **Severity:** major
- **Location:** `tests/test_a_hold_a_person_set_is_lifted_by_no_pass.py`
- **Evidence:** The breaker and lost-supervisor tests plant one task and set the hold before the call. The only test that sets a hold during the work covers `regate`. The lost-supervisor test asserts that a held task is absent with `pending_only=False`, which is the behaviour in L2-2.
- **Why it matters:** The file's name says no pass lifts a hold, but two paths do so with two tasks. One assertion locks in the L2-2 regression.
- **Fix:** Add a two-task case for each loop with the hold set during the first merge, an explicit `dispatch regate` of a held lost task, and a `launch_failed` finish over a hold. Change the `pending_only=False` assertion.

**ID: L4-2**
- **Severity:** note
- **Location:** `tests/test_an_ontology_path_means_one_place.py`
- **Evidence:** A search of the glossary, paper and ontology-path tests found no assertion on the new "Source:" footer (`seldon/commands/paper.py:766`).
- **Why it matters:** AD-017 ADDENDUM 01 section 5 promises that a relative source puts no machine path in a paper.
- **Fix:** Assert the footer text in the existing worktree test.

## Lens 5: Provenance and evidence

No findings in the changed code. Issue notes name the ending event, the commit and the time. The receipt lists side models. The lock's new evidence file, `refresh_2026-12-28.json`, exists.

## Lens 6: Adopter readiness

**ID: L6-1**
- **Severity:** note
- **Location:** `README.md:118`
- **Evidence:** "Every mutation is an event appended to a tracked JSONL log (`seldon_events.jsonl`)". This repository's own `seldon.yaml` sets `placement: common_dir`, so its store is not a tracked file.
- **Why it matters:** A reader who looks for the log in this clone will not find it. AD-040 ADDENDUM 03 now makes the split permanent: tracked without a dispatcher, movable with one.
- **Fix:** State both placements in that bullet and name `seldon events cut-over`.

## Lens 7: Brittleness

**ID: L7-1**
- **Severity:** major (the root cause of L2-1 and L2-3)
- **Location:** `seldon/core/redrive.py:238`, `seldon/commands/dispatch_worktree.py:1067`
- **Evidence:** The hold test is copied to eight call sites, each with its own moment of reading. The state change itself checks only the state.
- **Why it matters:** This is check-then-act on stale data. Each new merge path must remember the test, and three cases already get it wrong.
- **Fix:** Use compare-and-set at the single write. The dispatcher's unasked moves out of `blocked` go through one function that checks both state and hold just before the write, ideally under the store lock. The call-site tests then become early exits only.

## Lens 8: Configuration keys

- `returns.received_touches`, the one key this change adds, is read at `seldon/core/returns.py:114` and used at `:1057`. It is documented in `docs/conventions/dispatched_session_protocol.md:124`.
- `shared_ontology.source` and `shared_ontology.vocabularies` are read, with the disagreement in L2-5.
- I did not audit keys the diff does not touch.

**ID: L8-1**
- **Severity:** note
- **Location:** `seldon/config.py:316`
- **Evidence:** `get_shared_ontology_source` has no caller outside `tests/test_an_ontology_path_means_one_place.py`.
- **Why it matters:** It is dead code that was given a new signature and new tests.
- **Fix:** Delete it and its assertions.

## Synthesis

**Executive summary**
1. The diff makes six behaviour changes: holds, `main_red` Issues, model receipts, return write sets, ontology paths and the cut-over refusal.
2. No existing guard was removed without a replacement.
3. The hold guard is the weak part: two pass loops still merge a task a person holds.
4. The cause is a store read once before a loop that can run long gates.
5. A failed launch can also clear a hold, in a short window.
6. Explicit `dispatch regate` now refuses a held lost-supervisor task and gives the wrong reason.
7. The receipt, closure pairing, Touches and path changes behaved as documented in the cases I ran.
8. The cut-over still gives a traceback for a `dispatch:` value that is not a mapping.
9. `verify` and ingest still disagree when `vocabularies` is absent.
10. The Neo4j success path of Issue closing was reviewed by reading only.

**Fix first**
1. L2-1 with L7-1: check the hold inside `_reopen`.
2. L2-2: let the explicit command land a held lost task.
3. L2-3: do not redrive a held task after a failed launch.

**What the suite should add**
- Two-task loops with a hold set during the first merge.
- Explicit regate of a held lost task.
- A launch failure over a hold.
- `dispatch: yes` and a list-shaped `seldon.yaml` for the cut-over.
- A source without vocabularies, read by all three commands.
- The glossary footer.

**Verdict:** For the changed code, the repository mostly does what its design notes claim. Model receipts, closure pairing, return write sets and ontology paths each have a clear enforcing line and matched their rulings in the cases I ran. The exception is the claim that every pass path respects a person's hold. That is false in two reproduced loops and one failure path, and the result can be unwanted work on main. Move that check to the point of the write before relying on holds. This review does not test the README's wider guarantees.
