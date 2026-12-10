# RESULT: SEL-213, a failure class that recurs past its count holds a repository's ordinary build launches, and its fix, finished work and the lane still go

**Task:** `c07595a6`. **Decision:** AD-034 ADDENDUM 36
(`docs/design/AD-034_ADDENDUM_36_a_failure_class_that_recurs_holds_a_repositorys_ordinary_build_launches_and_lets_its_fix_through.md`).
**Evidence:** `docs/evidence/recurring_class_hold/`. **Commit:** `19d52802`.

Recall used: seldon:2026-12-06_SEL-162_a_fix_for_a_fault_that_has_recurred_launches_ahead_of_other_work_as_a_class_named_once_in_configuration_RESULT, seldon:2026-12-06_SEL-157_after_action_on_2026_12_01_to_12_06_what_went_wrong_in_what_order_what_fixed_it_and_how_a_fix_reaches_the_front_of_the_queue_RESULT

- SEL-162 gave the reader, the class the hold lets through, the replay's method (register read at a moment, the
  after-action's `lib.py`), and the trap its stubs met on `fifo`'s signature. So the hold is a filter after `fifo`,
  not a new `fifo` argument.
- SEL-157 gave the window, the baseline (0 machine stops against his 1) and the held prior art (A21, A22, A35).

## What was built

- **The rule** (`seldon/core/recurring_hold.py`), configured as `dispatch.recurring_class_hold: {count: 3, window_h: 6,
  scope: repository}` in `seldon.yaml`, with its reason in the file. A failure class is held when factory's register
  shows at least `count` distinct tasks with an instance inside the last `window_h` hours. Only this repository's
  instances count. Only instances after `cause.in_place` count, when the class has one.
- **While a class is held**, `evaluate_queue` sets c19 (not ok) on every ordinary candidate, after `fifo`. Both passes
  and every status view see it. These are not ordinary and still go, in the order SEL-162 and ADDENDUM 30 set: the
  coordination lane, finished work waiting to land, and the recurring-fix class.
- **The reader**: SEL-162's `fix_first.read_register` now also returns `classes`, each with its id, keys, instances
  (`repo`, `code`, `at`) and `cause.in_place`. Candidate groups are still skipped. `keys` and `judge` are unchanged:
  `test_sel162_a_recurring_faults_fix_launches_first.py` still passes 22 of 22. There is no second reader.
- **The end**, by code, whichever comes first:
  - `count_below`: the count inside the window falls below `count`;
  - `fix_merged`: the fix took effect, so the count after `cause.in_place` falls below `count`.

  A fix whose class keeps recurring is held again on the recurrences after it.
- **The record** is `dispatch_recurring_class_hold`. It is written once in each pass where the hold starts, changes
  its classes or held tasks, or ends. It carries the state, the classes with their counts, `count`, `window_h`,
  `scope`, the repository, the tasks held, and for an end, which rule ended it. It is never written once per pass
  while nothing changes, and never on a dry run.
- **Fail open.** Without the key, nothing is read and nothing changes. If the register is unreadable, nothing is
  held, and one `unreadable` record carries the error (it reuses `read_register`'s `error`, the same reading as
  `REGISTER_UNREADABLE`). One `readable` record follows when the register can be read again.
- **Lifts nothing.** The hold never touches the stop file. c19 is added to a row, never put in place of another
  criterion.
- **Other behaviour.** `first_refusal_reason` reports `recurring_class_hold`, last in its order, so a task another
  criterion holds is reported by that one. It is added to `REFUSAL_REASONS`. The stuck streak does not count a task
  that c19 alone holds, because the hold has its own record.
- **Config check at load.** The block is refused if `count` is below 2 or a bool, if `window_h` is not above 0, if the
  scope or a key is unknown, or if `recurring_fix_first` or its `register` is missing. Without the fix class the hold
  would stop the fix too.

## Step 1

`observed.md`:
- Today the pass reads only `{id, instance_tasks}` per class.
- c8 (the stop file) and `_launch_gates` hold every launch, the fix too.
- No holder stops a repository's ordinary builds while letting its fixes through.

## Step 2: tests, red first

`tests/test_a_recurring_class_holds_build_launches_but_not_its_fix.py` has 21 tests. They were red at first: collection
failed with `ImportError: cannot import name 'recurring_hold'` (`red.txt`). All 21 now pass. They cover the task's six
cases with a planted register and planted queues:
1. A class at `count` inside the window holds both ordinary builds. In the same pass, the fix, the finished branch and
   the lane task are eligible, and `plan_launches` launches all three.
2. Below the count, or outside the window, nothing is held. One task failing four times is one recurrence. A
   candidate group never holds. `repository` and `all` scopes are both tested.
3. The record is written once over three unchanged passes. A new held task makes one `changed` record. No record is
   written on a dry run.
4. The hold ends at `count_below` as the window moves, and at `fix_merged` once `in_place` is set. The record names
   which. A fix that did not hold is held again.
5. Without the key, the queue launches exactly as before and nothing is recorded. An unreadable register launches as
   before and is recorded once.
6. The stop file is unchanged. A c13 hold on the fix stays c13, and c19 is not added to it. A held task is not counted
   as stuck.

Neighbours were also run on this branch:
- the SEL-162 tests, `test_finished_work_lands_first`, `test_dispatch_concurrency`, `test_sel054_launch_path`, and the
  three `fifo`-stub files (`test_sel086_part_a`, `test_sel083_held_reservation_remedy`, `test_sel075_parallel_ruling`):
  156 passed;
- `test_dispatch`, `test_dispatch_parallel_held`, `test_sel113`, `test_sel088`, `test_sel100`, `test_sel204`,
  `test_sel014r_ooda_knowledge_source` and `test_sel052_held_alarm`: 180 passed.

The whole suite was not run in the session (constitution section 5).

## Step 3

The rule is recorded as AD-034 ADDENDUM 36. It was the lowest unused number at writing: SEL-220 claims 39, and 37 and
38 exist. The addendum carries its prior art (jidoka, A21; the andon, A22; the error-budget policy, A35; the circuit
breaker marked *requires verification*) and each parameter's reason.

Decisions the task left open, each with its reason in the addendum:
- **Scope is `repository`** (amendment 36.2). The replay with `all` held 35–40% of every repository's launches.
- **"A fix has merged" is `cause.in_place`** (amendment 36.3). `later_causes` carry no `in_place`, so they are not
  read.
- **Every fix-class member goes**, not only a fix for the held class (amendment 36.1). ADDENDUM 35 defines ordinary
  work as everything outside those tiers.

## Step 4: the window replayed (`replay.md`, `replay.out.txt`, `replay_grid.out.txt`)

At `count: 3`, `window_h: 6`, `scope: repository`:

| | seldon | factory | squiddy | critical-thinking-ai | all four |
|---|---|---|---|---|---|
| build launches | 63 | 141 | 37 | 43 | 284 |
| held | 6 (10%) | 23 (16%) | 0 | 0 | 29 (10%) |
| holds placed | 2 | 3 | 1 | 0 | **6** |
| recurrences after the threshold | 7 | 19 | 1 | 0 | **27** |
| on a task the hold would have held | 3 | 2 | 0 | 0 | **5** |

- **Stops placed: the machine 6, him 1.** The report's number before this was 0 against 1.
- **Recurrences after the threshold: 27.** At most 5 of them would have been prevented. That is an upper reading: a
  held task runs after the hold ends and may meet the class then.
- With scope `all`, the replay places 28 holds and holds 108 of 284 launches.

## Stop condition

The stop condition was checked against the distribution, not guessed. Over the grid (counts 3 to 10, windows 6 to
48 h), the settings that hold at most a fifth of every repository's build launches are every 6 h window, and counts 8
and 10 at 12 h. I set the values by one rule: of those, the setting that prevents the most recurrences. That is 3 in
6 h, which prevents 5. Counts 4, 5 and 6 at 6 h prevent 4, and counts 8 and 10 prevent 0. The widest share held at
3 in 6 h is factory's 16%.

## Live, at writing

Against the register as it stood on 2026-12-10 (about 04:30Z), the shipped rule holds seldon on
`kind:huddle:check_unrunnable`: 4 tasks in the last 6 h, no fix in place. Once this merges, seldon's ordinary builds
wait until that class's count in the window drops below 3. Fixes, finished work and the lane still go. The first
`dispatch_recurring_class_hold` record will say so. Nothing was changed for this: it is the rule doing what it says.

## Outside the Touches line

- `seldon/commands/dispatch.py` (`evaluate_queue`, `_recurring_hold`, `_recurring_hold_records`, `_stuck_refusals`),
  as ADDENDUM 01 section 01.1 expected.
- The new module `seldon/core/recurring_hold.py`.
- The addendum `docs/design/AD-034_ADDENDUM_36_...md`.
- `seldon/core/dispatch.py` was named, but as the config loader and `first_refusal_reason`, not the pass.

## Spend

The estimate was 0.8M tokens. `seldon dispatch part-complete --part A` reports the reading.

## For factory

Seldon now writes `dispatch_recurring_class_hold` to a repository's store whenever a hold starts, changes or ends,
or the register cannot be read. This happens in every repository that sets `dispatch.recurring_class_hold` (seldon
has; a consumer also needs `recurring_fix_first` with a `register`). Payload fields:
- `state`: one of `started`, `changed`, `ended`, `unreadable`, `readable`;
- `classes`: `[{id, keys, count, count_before_fix, in_place}]`;
- `count`, `window_h`, `scope`, `repository`;
- `tasks_held`: `[{task_id, name}]`;
- `ended`: `[{id, reason: count_below|fix_merged, count, in_place}]`;
- `error` (on `unreadable`) and `why`.

What the tick or pages should show:
1. **A hold in force**, from the newest record with `state` in started/changed: the repository, each held class with
   its count against `count` in `window_h`, how long it has held, and the tasks waiting. This is the andon board:
   the line is stopped, on what, and what goes (fixes, finished work, the lane).
2. **Is a fix for the held class queued?** The tick already reads the class's members. A hold with no fix queued for
   its class is the item to act on, because nothing will clear it but time.
3. **Weekly: stops by the machine against stops by him.** Count `started` records against `session_stop`/andon and
   stop-file events. Also count recurrences after the threshold: instances of a class while a hold on it was in force.
   These are proposal 3's two numbers.
4. **`unreadable` records.** The register is factory's. Seldon reads it from `../factory/state/failure_classes.json`,
   and while it cannot read it, no hold is placed.

Classes in the register carry no `in_place` on their `later_causes`. If factory dates a later fix's taking effect
there, the hold can end on it too (today only `cause.in_place` is read).
