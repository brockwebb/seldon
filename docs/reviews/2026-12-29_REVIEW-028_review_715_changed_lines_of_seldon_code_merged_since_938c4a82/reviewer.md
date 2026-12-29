# Review of the span 938c4a82..a94027c4 (715 changed lines of seldon code)

**What limits this review**
- I ran no test suite and no lint, as instructed.
- I used no database, network, dispatcher command or subagent.
- I read the first five lines of `factory/scripts/review_run.py`, which is outside the allowed reading. Nothing here rests on it.

## What was run

Everything below ran through `review_run.py`. A case that works shows only that case.

| Module | Call | Result |
|---|---|---|
| All 16 changed `seldon.*` modules | Imported alone, each in a fresh process | All import |
| `governed/emit.py` | `doc_id_for` on 300- and 301-character names and on a short one | 208 characters, two different ids; the short id is unchanged |
| `core/decisions.py` | `next_id`, `create`, `transition`, `amend`, `pending_dir` over a real repository with two worktrees | A taken id is refused and the next one named. Gaps in L1-1 and L2-4 |
| `commands/decision.py` | `decision next R-`, `decision next R-4` | `R-5`; refused in words |
| `core/dispatch.py` | `plan_launches` with and without `register_pending`; `load_dispatch_config` on `True`, `[]`, `None`, `{}` | Launches together / held apart; all four refused in words |
| `core/reconcile.py` | `classify`, `reconcile` on a numbering that was never committed | One commit, clean tree |
| `core/removed_tests.py` | `unsaid` on 10 made-up branches | Gaps in L2-1, L2-3 and L7-1 |
| `core/stations.py` | `stop_gate(unsaid=...)` twice | Told once, then let go; verdict `pass` both times |
| `models.py`, `commands/dispatch.py` | `probe_env`, `_model_receipt`, `_launch_cmd`, `_gate_reading` | As documented. Gap in L2-2 |
| `core/redrive.py` | `unless_held` with no `over`, the same text, and other text | Held, lifted, held |
| `config.py`, `commands/ontology.py`, `commands/paper.py` | A source with no `vocabularies` | All three name the default file |
| `commands/dispatch_worktree.py` | `commit_register` outside a git repository | Returns `git_add_failed` |

These were reviewed by reading only, because they need Neo4j, a live session or a task record:
- `walk_to_completed(guard=)`, `redrive`, `lift_satisfied_waits` and `complete_returned`
- `_merge` and `_finish_unmerged`
- `_tests_unsaid` and `_emit`
- `operator_catch_record`

## What each removed or changed condition guarded

| Removed or changed | It guarded | What guards it now |
|---|---|---|
| `touches_overlap` counted every shared path | Two register-writing tasks running at once | For ids and status changes, `seldon/core/decisions.py:1202-1226`. **For an amendment beside a closing, nothing** (L1-1) |
| `redrive`: guard only when `stop is None` | A person's hold against a dispatcher redrive | Stricter now: always guarded, `seldon/core/redrive.py:343`; only the judged reason is lifted, `:651` |
| `lift_satisfied_waits` let `RedriveRefused` escape | Nothing; one refusal ended the loop | Caught per task and printed, `seldon/core/redrive.py`, just after `:651` |
| `classify`: every deletion or staged rename unreconciled | Silent loss of a register record | `_numbered_twin` in `seldon/core/reconcile.py` (recomputed provisional id and record hash) |
| `classify`: every tracked register file refused | In-place edits | `seldon/core/reconcile.py:410`; only a newly staged file (`"A "`) is admitted |
| `commit_register` failed at once on a held index | Nothing; it left the deletions behind | Bounded wait, `filings.index_lock_wait_s` |
| Lesson and catch ids counted from this checkout | Unique ids in one checkout | `next_id` over all checkouts, and refusal at the write |
| `get_shared_ontology_sources`: no `vocabularies` gave `[]` | Skipping an unset vocabulary | Nothing, on purpose: the default file is named |
| Two early returns in `_unrecorded_parts` | Not judging an unfinished or stopped session | `_says_it_is_done`, `seldon/commands/dispatch_stations.py` |

## Lens 1: Scope and invariants

Where each new ruling is enforced:
- **AD-034-R80:** `seldon/core/dispatch.py:702-713`. It is switched off at one lane inside `plan_launches`.
- **AD-033-R17:** `seldon/core/decisions.py:1202-1226`, under the lock at `:1194-1195`.
- **AD-035 Amendment 05.1, no fallback:** `seldon/models.py:615` and `probe_env` (`:914`).
- **AD-035 Amendment 05.1, naming the refused model:** `seldon/commands/dispatch_worktree.py:4153`, only in part (L2-2).

The README's general guarantees were not re-audited beyond the changed lines.

- **ID:** L1-1
- **Severity:** major
- **Location:** `seldon/core/decisions.py:1224`, `:1317`, `:1373`
- **Evidence:** `amend` neither takes the ids lock nor calls `_refuse_taken`. `_refuse_taken` skips amendments, and `create` checks its `amends` targets only in its own checkout. Run with two worktrees:
  ```
  dep-then-amend: a deprecates R-1, b amends R-1 -> both written
    merged: verify [] status deprecated amendments ['New duty.']
  amend-then-dep: both written
    merged: verify [] status deprecated amendments ['New duty.']
  b: new record that amends R-1, closed in a -> written
  same checkout: amend after deprecate
    -> RegisterError: amend target proj:R-1 is deprecated, not active
  ```
- **Why it matters:** One checkout refuses this, but two side by side accept it. The merged register verifies clean while a new duty hangs on a dead record. Until this span the planner wait that R80 removed kept such tasks apart. R17 excuses only two amendments of one record, not an amendment beside a closing.
- **Fix:**
  - Run `amend` under `_ids_held`, and refuse when another checkout holds a closing event for the target that this one lacks.
  - Make `transition` and the supersede targets refuse an unseen amendment, or have `_verify_pending` report an amendment of a closed record at the merge.
  - Apply the same check to `amends[].target` in `create`.

## Lens 2: Correctness

- **ID:** L2-1
- **Severity:** major
- **Location:** `seldon/core/removed_tests.py:148-157`
- **Evidence:** A removed test is dropped from the list if any added test is 0.7 alike or has the same name. One added test can excuse any number of removals.
  ```
  8 removed (admin, users, keys, billing, audit, export, purge, roles: each asserts 403),
  1 similar added (health: asserts 200)              -> []
  control: 2 removed, none added                      -> both named
  TestA::test_empty removed, unrelated TestB::test_empty added -> []
  ```
- **Why it matters:** Short, similar tests are common, and `[]` is documented as "there are none". The finish then records that nothing was removed when up to eight tests were. The module's "What it does not see" list (`:11`) does not mention this.
- **Fix:** Match one to one. Pair each removed test with at most one added test, by same name and alike body first, then best ratio, and use up the added test. Report the rest. A same-name match in another file or class should also need an alike body. Add the 8-to-1 case as a test.

- **ID:** L2-2
- **Severity:** major
- **Location:** `seldon/commands/dispatch_worktree.py:4153`; `seldon/core/finish_rule.py:167`; `seldon/commands/dispatch.py:3343-3344`
- **Evidence:** The refused model is named only when the outcome is `session_failed`. `_gate_reading` counts a Part declared by any launch of the task, but gate records of this launch only. Run with a refused stream (`model_not_found`, 404):
  ```
  no Part declared before             -> session_failed      named in block: True
  Part declared by an earlier launch  -> stop_gate_unpassed  named in block: False
    gate: passed False, 'Parts declared and no stop gate ran'
  ```
- **Why it matters:** Amendment 05.1 says the block, the kept record and the notification shall name the model when a session ends on that refusal. A relaunched task with an earlier Part is instead blamed on its Stop gate, so the operator looks in the wrong place.
- **Fix:** Give the refusal its own branch in `finish_rule.classify_finish`, before the Stop-gate test, from a `model_refused` fact. At minimum, drop the `outcome == FR.SESSION_FAILED` condition and build the label from the receipt. Add a test with a Part from an earlier launch.

- **ID:** L2-3
- **Severity:** minor
- **Location:** `seldon/core/removed_tests.py:153-157`
- **Evidence:** Skips are compared only when the test's id is unchanged.
  ```
  rename + @pytest.mark.skip                 -> []
  move to another file + @pytest.mark.skip   -> []
  pytestmark: list = [pytest.mark.skip]      -> []
  __test__ = False on the class              -> []
  ```
- **Why it matters:** A test that is moved and switched off in one branch is reported as neither removed nor skipped. The limits list names none of these.
- **Fix:** When a removed test is paired with an added one, compare their skip words and report `skipped`. Read `ast.AnnAssign` for `pytestmark`. Handle `__test__ = False` or list it as a limit.

- **ID:** L2-4
- **Severity:** minor
- **Location:** `seldon/core/decisions.py:1250`, `:394-399`; `seldon/commands/decision.py:339`
- **Evidence:** `next_id` lists every open worktree's design notes and then reads each one. `_load_quiet` catches only `yaml.YAMLError`. The dispatcher removes worktrees, and `Register.number` unlinks pending files, without the ids lock. With a note removed between the listing and the read (simulated):
  ```
  next_id(U(b), 'R-') -> FileNotFoundError: .../wt-a/docs/design/2026-09-01_DN-001_first.md
  ```
- **Why it matters:** `decision next`, `lesson` or a refusal message can end in a traceback because an unrelated task finished. The CLI handles only `RegisterError`. Nothing wrong is written.
- **Fix:** Catch `FileNotFoundError` at both reads. If the checkout is gone, skip it; if it still exists, list it again.

## Lens 3: Security and egress

No finding. The span adds no network call and no secret. `--permission-prompts none` only denies calls that would have asked. New git calls pass argument lists, and refs come from the dispatcher's own records. The refused model's name reaches the notifier as a message argument, not as command text.

## Lens 4: Tests

- **ID:** L4-1
- **Severity:** minor
- **Location:** `tests/test_a_finish_names_the_tests_a_branch_removed.py`; `tests/test_two_tasks_that_each_add_a_decision_record_run_side_by_side.py`; `tests/test_a_launch_names_the_four_settings.py`
- **Evidence:**
  - Every rename case pairs one removed test with one added test. None has several removals and one similar addition.
  - `test_two_branches_may_amend_one_record` covers two amendments and `test_two_branches_do_not_each_close_one_record` covers two closings. None crosses the two.
  - `test_a_finish_names_the_model_the_vendor_refused` uses a task with no earlier Part.
- **Why it matters:** Each suite passes beside the hole it appears to cover (L2-1, L1-1, L2-2).
- **Fix:** Add those three cases, each failing first.

## Lens 5: Provenance and evidence

No separate finding. `merged_onto` closes a real gap: a landed branch can now be compared with the main it was put onto, and it is updated when the round rebases again. A failed comparison is recorded as None with its reason. L2-1 is the exception, where an empty list overstates what was checked.

## Lens 6: Adopter readiness

No finding in the changed lines. A `dispatch:` block that is no mapping, and a `shared_ontology` with no `vocabularies`, now behave clearly. The README's install section was read, not followed.

## Lens 7: Brittleness

- **ID:** L7-1
- **Severity:** minor
- **Location:** `seldon/core/removed_tests.py:108-112`, `:156`
- **Evidence:** Every removed test is compared with every added one by `difflib`, with `autojunk=False` and no bound.
  ```
  10 x 10 tests of 40 lines:  2.33 s
  20 x 20:                    8.18 s
  40 x 40:                   29.2 s
  ```
- **Why it matters:** It runs in the Stop hook and again inside `_emit`, which a merged finish calls under the pass lease. Other finishes wait at most `merge_lock_timeout_s` (default 600 s, `seldon/core/dispatch.py:1800`). The module records one merge that removed 241 tests. At the measured 18 ms a pair, 241 against 140 dissimilar tests would pass 600 s. That is an extrapolation, not a run.
- **Fix:** Match exact bodies by hash first. Then compare only the leftovers under a stated pair or time budget, and raise `NotCompared` when it is passed. Compute the finish's reading before the lease is taken.

- **ID:** L7-2
- **Severity:** note
- **Location:** `seldon/core/decisions.py:1195`
- **Evidence:** `fcntl.flock(fh, fcntl.LOCK_EX)` has no time limit. The older register lock at `:727` has none either, but this one spans every checkout of the repository.
- **Why it matters:** One stopped writer now blocks decision writes in every worktree, with no message. AD-034 ADDENDUM 20 bounds every wait for the event store's lock.
- **Fix:** Use a bounded, non-blocking retry that raises `RegisterError` naming the lock file.

- **ID:** L7-3
- **Severity:** note
- **Location:** `seldon/core/decisions.py:432-451`
- **Evidence:** `_checkouts` returns an "is it the primary" flag per tree. Its two callers (`:582`, `:1191`) both discard it.
- **Why it matters:** It suggests a distinction the code does not make.
- **Fix:** Return the paths alone.

## Lens 8: Configuration keys

The span declares no new key in any YAML or TOML file. `filings.index_lock_wait_s` is now also read by `commit_register`. `register_pending` is computed, not a setting.

- **ID:** L8-1
- **Severity:** note (the behaviour predates this span; the span moved it into one function)
- **Location:** `seldon/config.py`, `shared_ontology_vocabularies`
- **Evidence:** `vocabularies: v.md`, a string rather than a list, returns `['v', '.', 'm', 'd']`.
- **Why it matters:** A common YAML slip gives four meaningless paths instead of a refusal.
- **Fix:** Refuse a value that is not a list of strings, naming the key.

## Synthesis

**Executive summary**
1. No blocker was found. There are three major findings, five minor and three notes.
2. All 16 changed `seldon.*` modules import alone, and `governed/emit.py` runs.
3. The id race that R80 opened is closed: a second checkout is refused an id already taken.
4. The same change lets one branch amend a decision while another closes it, and the merged register verifies clean.
5. The removed-tests sensor can answer "none" when many tests went, because one similar new test excuses them all.
6. It also misses a test that is moved or renamed and skipped in the same branch.
7. Its comparison is quadratic, has no limit, and runs under the pass lease.
8. A refused model is not named when an earlier launch had declared a Part.
9. The redrive guards are stricter than before, and a person's newer hold now stands.
10. The reconciler's new deletion path is narrow and checks content before it commits.

**Fix first**
1. L1-1: refuse an amendment beside an unseen closing, in both directions.
2. L2-1: match removed and added tests one to one.
3. L2-2: name the refused model whatever the Stop gate says.

**What the suite should add**
- Several similar tests removed with one added, and a same-named test with an unrelated body.
- A test moved or renamed and skipped in one branch.
- An amendment in one worktree and a closing in another, in both orders, through the merge.
- A refused relaunch of a task with an earlier Part.
- A worktree removed while `next_id` reads it.
- A bound on the comparison's cost.

**Verdict:** The changed code mostly does what its design notes claim. R80's planner rule, R17's id refusal, the model-fallback switch and the reconciler's handling of numbered records all behaved as written in the cases run. Three claims are wider than the code. Removing the planner wait left one kind of conflicting register write unguarded. The removed-tests list can be empty when tests were removed. The refused model is not always named. None of the three corrupts the register chain or merges ungated work, but each yields a clean-looking record of something that went wrong. This verdict covers the changed lines and the code they touch, not the whole repository.
