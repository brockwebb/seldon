# RESULT: SEL-236, a task that names the seldon change it needs is launched only on a release that holds it, and a live node with no creating event is adopted into the store by command

Part A: a task can now name the seldon change it depends on, `**Needs seldon:** <commit or task id>`. Criterion c20
(`release_lacks_change`) holds it, with the ref, the release and why, until a pass whose session release contains the
change. No pass ever changes release (AD-037 ADDENDUM 17, AD-037-R37). Part B: `seldon artifact adopt` appends the
creating event of a live node the store never created, then the node's live edges. With it, factory's replay-check
went from 20 items to 0, and seldon's from 9 to 2. The 2 left are replay-only twins, which this command does not
address.

Recall used: seldon:2026-12-10_SEL-228_seldon_s_graph_reproduces_from_its_event_store_the_106_items_replay_ch_RESULT, seldon:2026-12-03_SEL-114_a_dispatcher_process_runs_one_promoted_release_of_seldon_from_start_to_finish_and_a_finished_task_whose_supervisor_died_is_landed_by_the_next_pass_RESULT

How the recalls changed the approach. SEL-228's cause 2 (replay applies line order and drops a line naming a node
not yet created) and its candidate 3 are Part B's design: creations first, then links, all at the store's end.
SEL-114's R26 ruled out re-pinning a session to a release other than its pass's. Part A holds the task instead.

## Part A: a task that needs a seldon change runs on a release that holds it

- **Choice: (b), as a refusal at candidacy, never a re-pin.** The full reasoning is in
  `docs/design/AD-037_ADDENDUM_17_a_task_names_the_seldon_change_it_needs_and_its_pass_runs_a_release_that_holds_it.md`
  (ADDENDUM 17 was free). The ruling is **AD-037-R37**, because R35 and R36 are taken. Its pending register record is
  `docs/decisions/register/pending/00001_37a24921517ff1f1_seldon-ad-037-r37_accept.yaml`. The merge numbers it, and
  REGISTER.md is projected then.
- **Header:** `**Needs seldon:** <ref>[, <ref>...]`. A ref is a commit (7 to 40 hex digits) or a seldon task id. A task
  id resolves to the `merge.commit` of the newest `dispatch_finished` in seldon's store whose outcome is `merged` or
  `breaker_tripped_merged` and whose task file is `<date>_<id>_...`. A parenthesis after a ref is prose.
- **Where:** `release_holds_change` runs in `evaluate_queue`, after SEL-213's c19. That is the one stage both passes,
  the lane's look and both status views run (AD-038-R46). The session release comes from `REL.launch_release`: the
  pass's own release, else what the session's `seldon` would resolve to (a consumer's link or `current`), else the live
  checkout's HEAD. Containment is `git merge-base --is-ancestor` in seldon's checkout. When `current` already holds the
  change, the message also says how this repository gets there: its next pass, its trial (R34), or
  `python -m seldon release promote <sha> --repository <name>`.
- **Why the pass is not moved (R26):** a session re-pinned away from its pass's release would run one commit while
  its Stop-gate hooks (`hook_argv`, the pass's release) run another. A pinned repository's link is not moved for a
  task either: its trial (R34) is the gate.
- A held task counts toward the stuck streak like any refusal, so a hold that lasts rings `dispatch_stuck`.
- Red then green: `docs/evidence/release_holds_its_change/red_run_before_fix.txt` (20 failed on HEAD's code); 21
  passed on this branch.

## Part B: a live node with no creating event is adopted by command

- `seldon artifact adopt <id>... --reason TEXT [--project DIR] [--dry-run]`. For each node it appends one
  `artifact_created` (its id, type, live state and every live property, Neo4j temporals as ISO strings), then one
  `link_created` per live edge between it and another artifact, in both directions, in one append. Nothing is
  projected, because the graph already holds these. Each line carries `adopted: true` and `adoption_reason`.
- It refuses the whole call, appending nothing, for: an id not in the live graph; a node the store already creates
  (withdrawn lines do not count); an inherited type; a node with no readable type; a value the store cannot hold; and
  an edge whose other end has no creating event and is not adopted in the same call. A node adopted earlier is
  reported `already adopted` and skipped, so a second run appends nothing.
- Runs (evidence in `docs/evidence/adopt_live_node/`, `summary.md` lists every command):

| repository | replay-check items before | lines appended | after | left |
|---|---|---|---|---|
| seldon | 9 | 7 (2 DesignNotes, 5 `INFORMS`) | 2 | replay-only twins `b90ebeef`, `c8e02c9f` |
| factory | 20 | 20 (FAC-100, FAC-92R, 18 edges) | 0 (`OK — 26328 events replayed`) | none |

  The second run appended 0 lines in each repository. The task says "seldon's own 7 items": those 7 are cleared. The
  2 left are the other direction (the store creates nodes the graph lacks), and they need SEL-228's candidate 4, a
  withdraw-lines command.
- Red then green: `docs/evidence/adopt_live_node/red_run_before_fix.txt` (an ImportError on HEAD's code); 11 passed on
  this branch.

## Where the code is, against Touches

- `seldon/core/adopt_node.py` (new) holds Part B's logic, not `seldon/core/adopt.py`. `core/adopt.py` is
  `seldon dispatch adopt`'s kit adoption, a different thing, and the module names would have collided.
- `seldon/core/dispatch.py` (not in Touches): `REFUSAL_REASONS` and `first_refusal_reason` gain
  `release_lacks_change`. Every criterion's reason lives there.
- `seldon/commands/dispatch_worktree.py` was not changed: the launch path needs nothing beyond the row's `eligible`.
- `docs/decisions/REGISTER.md` is changed by the merge's numbering of the pending record, not by hand.

## Acceptance

- `python -m pytest tests/test_a_task_runs_on_a_release_that_holds_its_change.py -q`: 21 passed.
- `python -m pytest tests/test_adopt_writes_the_creating_event_for_a_live_node.py -q`: 11 passed.
- `test -f docs/evidence/adopt_live_node/factory_after.txt`: present.
- Neighbouring tests run: `test_sel114_release_pin`, the SEL-213 hold, c7 reasons, SEL-062/071/130/008, parallel held
  (132 passed); `test_sel067_artifact_cli_defects` and `test_replay_check` (65 passed). The full suite was not run
  here; the merge gate selects it.

## Not done, and follow-ups

1. Registration does not refuse a malformed `**Needs seldon:**`. The pass holds the task with the grammar in its
   message (ADDENDUM 17 section 6.1). The next step is to add it to `dispatch.static_checks`.
2. SEL-228's candidate 4 (withdraw named store lines) clears seldon's last 2 items.
3. An adopted node with no `authority` or `created_by` gets the adoption event's values on replay (seldon's two
   DesignNotes: `cc`, `accepted`). replay-check does not compare them. It is documented in the module.

## For factory

This answers filing `a12f8f81` (OODA-369) and FAC-389's 20 items.

The header line a factory task writes, in its header block (base file, since headers are never read from an
addendum):

    **Needs seldon:** SEL-212 (the tracked .DS_Store step of `seldon project new`)

A commit works the same way (`**Needs seldon:** e25389926d47`). Name a seldon task id only when seldon's dispatcher
merged that task. For a change merged by hand, name its commit. While factory's pass runs a release that lacks the
change, the task is held on c20 (`release_lacks_change`), and `seldon dispatch status` says which release and how
factory's link gets there.

Is FAC-370 ADDENDUM 01's form (the session checks `RELEASE.json` itself) still needed? Not for a task that carries
the header and is evaluated by a pass whose release holds SEL-236's merge. Only such a pass reads the header; a pass on
an older release ignores it and launches as before. Until `python -m seldon release status` shows factory's link at or
after SEL-236's merge, a task that depends on a seldon change keeps the session-side check as well. FAC-370 itself
already ran that way and completed (`bc20e417`).

FAC-389's 20 items: **0 left.** `seldon artifact adopt afaa1f95-0a87-490c-8796-3263f1706cf5
d6289696-4f0a-4517-8845-f98d5d4708bf --project <factory>` appended 20 lines to factory's store: 2 `artifact_created`
carrying each task's live id, state `completed` and properties, then the 16 `CONSTRAINED_BY` lines, the `PRECEDES`
from FAC-102 and the `SUPERSEDED_BY` from FAC-92. After that, factory's replay-check reads "26328 events replayed;
2615 artifacts / 8493 relationships reproduced exactly", exit 0 (`docs/evidence/adopt_live_node/factory_after.txt`).
Nothing was written to factory's graph or its tracked files, and no store line was removed.
