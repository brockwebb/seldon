# Review of the seldon change up to f0f92bf2

**Scope.** I read all of `change.diff` and the changed regions of the snapshot. Line numbers are those of f0f92bf2. As instructed, I did not run the suite, lint, a database, the network or a dispatcher command. I ran the lenses in turn myself. I did not read the whole package.

## What I ran

Every command went through `review_run.py`, using two scripts in the work folder.

- **Imports.** All 16 changed modules imported alone, each in a fresh process.
- **`config`.** With no password set, `bolt://` and `neo4j://` both raised `ServiceUnavailable` naming `NEO4J_PASSWORD or NEO4J_PASS`. The refusal came from the resolver, before any connection.
- **`worktree.spelled`.** Carried bytes came back as `\xe9` and `\xff`, dictionary keys included. A lone surrogate, a tuple and other values were handled.
- **`cadence`, `load_dispatch_config`.**
  - A rule with keys `1` and `zz` gave `CadenceConfigError`, not `TypeError`.
  - A list as `seldon.yaml` gave `DispatchConfigError`.
  - The new cadence re-raise was only read, because my case stopped earlier on a missing `enabled`.
- **Lease stretches.**
  - Marks were set and cleared, and a phase change cleared them.
  - `_holds` let the four quiet stretches through, pinned or not.
  - It held `release` for an unpinned consumer, and an unknown or absent stretch for both.
  - It still held a quiet stretch whose task writes the consumer by path.
- **`parts_left`, `c2_criterion`, `left_block_reason`, `held_remedy`.** Results matched their docstrings.
- **`settle_left_parts`.** Run with a fake graph and patched writes. One case was right and two were wrong (L2-1).
- **`removed_tests.compare`.** On a made-up git repository it reported two removed tests, an annotated `pytestmark` on a renamed test, and a class with `__test__ = False`.
- **`recall.repositories`, `listed_repositories`.** Duplicates by name and by place were dropped, and malformed lists were refused.
- **`session_loads`.** `launch_settings` left out a named plugin that is switched off. For `compare`, see L5-1.
- **`gate_budget._must_run`.** With the real `seldon.yaml`, the new entry was kept for `seldon/config.py` and `seldon/core/recall.py`, and not for `docs/x.md`.
- **`own_processes`.**
  - `ps` is refused in the sandbox, so I used a made-up process table.
  - Runs, helpers and the shell call were divided correctly.
  - A failed write emptied the list, and the next reader reported it unread.
  - `group_of_supervisor` matched only the right session.
- **`_finish_unmerged`.** The refused model appeared after the outcome in both the block and the kept reason. The call then stopped at `KeyError: 'worktree'`, because my made-up finish lacked that field.

**Read only:**
- real signalling (`_end_supervisors_group`, `_terminate_orphaned_session`, `stop-own`)
- the Cypher in `_tasks`
- `_carrying_task` and `part-left`
- `auto_redrive` and `merge_redriven`
- `_touch_hits`
- `gate_plan.record_payload`

## Guards removed or changed

| What the old line guarded | What guards it now |
|---|---|
| Every `pass` stretch except `release` held a consumer | Narrowed to four named stretches, `stations.py:2791`, `2821`. Unknown stretches, other phases and writes by path still hold. |
| A successor waits for every unfinished predecessor (c2) | Relaxed only for `carried_here`, `core/dispatch.py:4155`. It is set only for a blocked task with a left-on-purpose reason, `commands/dispatch.py:196`. |
| A group with a dead leader was signalled as the supervisor's | Stricter: a member must carry the supervisor's mark, `dispatch_worktree.py:1184-1190`. |
| `or "password"` in `get_neo4j_driver` | Replaced by a refusal, `config.py:103`, `137-139`. Two other drivers kept it (L3-1). |
| `stop-own PID` accepted any process of the session | Stricter: helpers and ancestors are refused, `commands/dispatch.py:4584-4593`. |
| `p not in sent` stopped a second signal | Now by process key, `own_processes.py:415`. |
| A test with the same name anywhere counted as moved | One-to-one pairing by body, `removed_tests.py:121`. |
| `source or name` fallback in the plugin comparison | Removed; an absent field raises, `session_loads.py:108` (L5-1). |
| The model was named only under `session_failed` | Widened to every outcome, `dispatch_worktree.py:4376-4387`. |
| File history was read for every task code | Limited to this repository and its declared siblings, `recall.py:858`. |
| A cadence error had its own type | Re-raised as `DispatchConfigError`, `core/dispatch.py:1528`. |

I found no removed guard with nothing in its place.

## Findings

### Lens 1: scope and invariants

- **ID:** L1-1
- **Severity:** major
- **Location:** `seldon/commands/dispatch_worktree.py:346-349`; compare `seldon/commands/dispatch.py:2912-2914`
- **Evidence:**
```
# serial _pass
_complete_returned(...)
_settle_left(...)
done = _reconcile(...)
# pass_parallel
S._auto_redrive(...)
S._complete_returned(...)
# AD-038-R1: the serial pass's reconcile ...
done = S._reconcile(...)
```
`_settle_left` has one call site, in the serial pass. `seldon.yaml:590` sets `max_parallel: 2`, and `_pass` returns `pass_parallel` for any value above 1, including when it is held to one lane. I confirmed the absence by inspecting the loaded source; I did not run a parallel pass.
- **Why it matters:** AD-037-R39 says "on each pass" the dispatcher ends such a block. In seldon itself it never does.
  - **Input:** a merged task has Part B left with `--carried-by X`, and X completes. The task stays blocked, while `held_remedy` says "nothing to do ... the next pass then ends this one" (`core/dispatch.py:3161`).
  - **Deadlock:** the carrier's `lands` edge is written only in `settle_left_parts`. If X also comes after the blocked task and has no `**Lands:**` edge of its own, c2 holds X, and each waits on the other. That is the deadlock this change was written to remove.
- **Fix:** call `S._settle_left(...)` in `pass_parallel` after `_complete_returned` and before `_reconcile`. Add a `max_parallel: 2` test through `dispatch once`.

Other invariants I checked are enforced:
- A left Part is never counted complete (`stations.py:1935`; the finish still reads `missing`).
- A person's hold is kept (`held_by_hand` and the `unless_held` guard in `settle_left_parts`).
- A pass's stretch ends on a phase change (`mark_phase`).

### Lens 2: correctness

- **ID:** L2-1
- **Severity:** major
- **Location:** `seldon/commands/dispatch_worktree.py:3998-4013`
- **Evidence:**
```
mine = [named[m]] if named[m] else []
mine += [i for i in edges if i not in named.values()]
...
if all(r["done"] for r in readings):
```
Run with Part B carried by X (state `accepted`), Part C owed, and Y linked by `**Lands:**` and completed:
```
ended tttttttt: what it left undone on purpose is done:
Part B by Y (yyyyyyyy); Part C by Y (yyyyyyyy) (AD-037-R39)
```
- **Why it matters:** the blocked task is superseded while X, the task named for Part B, is still open. The permanent reason states that Y did Part B, which nothing shows. The same happens when both Parts are owed and Y does only one (also run). The `lands` edge names no Part, so any linked task counts for all of them.
- **Fix:** count a linked task for a Part only when that Part has no live named carrier. For several owed Parts, record which Part a landing covers, on the edge or in the header. Until it is stated, keep the block and say which Part is unassigned.

### Lens 3: security and egress

- **ID:** L3-1
- **Severity:** minor (already fixed after the snapshot)
- **Location:** `seldon/commands/init.py:275`; `seldon/commands/ontology.py:117`
- **Evidence:**
```
password = os.getenv("NEO4J_PASSWORD") or os.getenv("NEO4J_PASS") or "password"
```
- **Why it matters:** the change stops made-up logins in `get_neo4j_driver`, because three wrong ones lock Neo4j for every process on the machine. At the snapshot, `seldon init` and `seldon ontology` with no password set still sent one. Read only.
- **Fix:** commit a8b0c6b3, already on this branch, removes both. Confirm it landed. A test that only `config.py` calls `GraphDatabase.driver` would keep it so.

The change adds no new network call. Command lines and environments stay out of the process list that is written.

### Lens 4: tests

- **ID:** L4-1
- **Severity:** major
- **Location:** `tests/test_a_part_left_on_purpose_is_told_from_one_forgotten.py:94`, `:112`
- **Evidence:** the end-to-end test runs `dispatch once` on the default serial project. The other settle tests call `W.settle_left_parts` directly. The file never sets `max_parallel`, and no test gives a task two left Parts with different carriers.
- **Why it matters:** the file appears to prove that "the pass" ends the block. It proves it only for the serial pass, which seldon does not run. L1-1 and L2-1 both pass it.
- **Fix:** parametrize the end-to-end test over `[{}, {"max_parallel": 2}]`, as `tests/test_a_finish_names_the_tests_a_branch_removed.py:256` does. Add the two failing cases from L2-1.

### Lens 5: provenance and evidence

- **ID:** L5-1
- **Severity:** minor
- **Location:** `seldon/core/session_loads.py:119-130`
- **Evidence:** with both keys declared, as in `seldon.yaml:639` and `:647`, I ran a start record holding an undeclared plugin `z@m` and one server row without `source`:
```
ValueError the session's start record has a row without `mcp_servers[].source`
```
- **Why it matters:** the plugin half was readable and had found an undeclared plugin, and that result is discarded. The finish records only an error about servers. I did not see a real CLI record with such a row.
- **Fix:** read the two halves separately, and record each one's result or its own error.

L2-1 also writes a false statement into the event store as the reason a task ended.

### Lens 6: adopter readiness

No separate finding. The missing-password message now names the variables to set. At the snapshot `seldon init`, a new user's first command, did not benefit from it (L3-1).

### Lens 7: brittleness

- **ID:** L7-1
- **Severity:** major
- **Location:** `seldon/commands/dispatch.py:2897-2919`; `seldon/commands/dispatch_worktree.py:335-352`
- **Evidence:** the housekeeping steps are written out by hand in both passes. The comment at the parallel pass's automatic redrive records an earlier case: "SEL-155 found the parallel pass ran none (since FRICTION-001 only `_pass` called it)". `evaluate_queue` and `pass_alarms` were each made shared after the same kind of drift.
- **Why it matters:** L1-1 is the same fault again. Adding the missing call fixes this instance only, and the next step added to one pass can be lost the same way.
- **Fix:** one shared function for the steps from sweep to reconcile, called by both passes, with the parallel-only step (`_commit_shared`) passed in. This is the pipes-and-filters form `evaluate_queue` already cites.

### Lens 8: configuration keys

No finding for the keys this change adds:
- `recall.repositories` (`seldon.yaml:1053`) is read at `recall.py:399` and validated at `recall.py:218`.
- The new `must_run` entry (`seldon.yaml:444`) is read by `gate_budget._must_run`, and its glob matched when run.

I did not audit keys the change does not touch.

## Synthesis

**Executive summary**

1. The change is mostly a set of repairs that make earlier behaviour stricter or its records clearer.
2. The one new mechanism, Parts left undone on purpose, has two major defects.
3. Its settling step is missing from the parallel pass, so it does not work in seldon's own repository.
4. It can also end a block while the task named for a Part is still open.
5. The tests cover neither case, because they run the serial pass with a single left Part.
6. The missing step repeats a known fault: two passes with hand-copied steps.
7. The quiet lease stretches behaved as their ruling says, and unknown stretches still hold.
8. The process-ownership changes are stricter than before; I tested them only on a made-up process table.
9. The no-password refusal works, but at the snapshot two commands bypassed it; a later commit removes that.
10. No removed guard was left without a replacement.

**Fix first**

1. L1-1: call the settling step in the parallel pass.
2. L2-1: stop a linked task from counting for a Part that names another carrier.
3. L7-1: share the housekeeping steps between the two passes.

**What the suite should add**

- The left-Part path through `dispatch once` at `max_parallel: 2`.
- Two left Parts with different carriers, one of them still open.
- Two owed Parts and a landing task that does only one.
- A check that both passes run the same housekeeping steps.
- A start record where only one of its two lists is readable.

**Verdict.** For the code in this change, the repository mostly does what its notes claim. The exception is AD-037-R39, which promises that on each pass the dispatcher settles a block for Parts left on purpose. At this snapshot that is false for any project running more than one lane, seldon included. Where the step does run, it can record that a Part was done by a task that was never shown to do it. That second fault also touches the README's auditability guarantee, because the false reason goes into the append-only log. I judged only the changed code and what it touches, not every guarantee in the README.
