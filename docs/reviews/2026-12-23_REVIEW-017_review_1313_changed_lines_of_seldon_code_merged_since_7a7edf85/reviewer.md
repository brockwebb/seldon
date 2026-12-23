# REVIEW-017: adversarial multi-lens review of the seldon change span

**Scope and method.**
- I read all 2,621 lines of `/tmp/seldon_dec_span2/change.diff`, then the changed code in the snapshot, `CLAUDE.md`, `README.md`, `seldon.yaml`, and the AD-034, AD-037 and AD-038 addenda the findings rest on.
- I did not open AD-020 or read every design note.
- The eight lenses ran in turn, in one session, as instructed.

**Suite and lint.**
- The test suite was not run; the calling session runs it.
- `python -m pyflakes seldon` exits 1 with three "imported but unused" messages: `seldon/commands/cc.py:1083`, `seldon/commands/dispatch.py:4611` and `:4613`. I did not check whether the pyflakes test exempts them.
- Findings marked "probed" were reproduced with read-only Python calls. Scratch files under `/tmp` were removed.

## What the removed or changed guards protected

| Removed or changed | What it guarded | What guards it now |
|---|---|---|
| `_breaker_and_stale` ran the re-merge, regate, R42 re-gate and lost landing before the queue was evaluated | Launch decisions were made after those gates | **Nothing.** They now run after evaluation (`dispatch.py:2643-2651`), and rows are not re-read before the claim. See L2-1 |
| `under_lock=True` and `run_record=False` in the pass's own merges | No declared record command under the filing lock | Order: `_release_filing` at `dispatch.py:2642` and in `pass_parallel` comes before every merge |
| `_end_dead_holder` blocked a landable task that was waiting on a record | A landing that could not finish left a blocked, visible task | The task stays `in_progress` and is retried each pass; a repeated failure only prints. See L7-1 |
| Second graph read of the claim after the reap | A dead claim was not taken as live | `live[0]` from `reap_dead_inplace`, `dispatch.py:2595-2599` |
| Usage-limit trial claimed at the gate | One trial per interval on the machine | `_usage_limit_claimed` before each launch: `dispatch.py:2744`, `:2806`, `dispatch_lane.py:119`, and `pass_parallel` |
| `machine_stop_path` returned None on `UsageLimitError` | Dispatch went on when the registry was bad | Deliberately reversed at `dispatch.py:1370`; it now also stops the repair. See L2-2 |
| `network_refusal` admitted every unlisted tool | Nothing | `LOCAL_TOOLS`, `controls.py:919`. Too wide for two tools. See L3-1 |
| `consumer_release` raised in `pin_newcomers`, `resolve`, pin and rollback | A broken link stopped promotion | A record plus fallback to `current`, `release.py:255-261`. See L7-2 |
| Kept-branch text wrote a `lands` edge | Finished work was launched first without a header | Only the `**Lands:**` header does; `undeclared_landings` prints how to declare it |
| `if not text or text.startswith("#")` skipped a line | Comments select no tests | `code_lines` in `gate_reach.py`; `#` lines inside strings now count as code |
| `isinstance` skips in `read_register` | One bad row did not lose the rest | `_classes` refuses the whole register, which is recorded as unreadable |
| `missing_file_reading` ran on any non-pass | A wrong-tree check was not a failure | `read_missing_files`, `stations.py:1811`; a timed-out check now stays a failure |

## Lens 1. Scope and invariants

| Invariant | Enforced by |
|---|---|
| No gate runs under the filing lock (AD-034-R18, Amendment 46.1) | Call order only: `dispatch.py:2642-2651` and the same point in `pass_parallel` |
| One usage-limit trial per interval (AD-038-R56) | `usage_limit.hold(claim=True)` under the record's lock |
| Every pass obeys the machine stop file (AD-038-R57) | `dispatch.py:1355` and `:1370`, read once at pass start |
| An unreadable configuration does not stop promotion (AD-037-R32) | Enforced for the `dispatch:` block; **broken for the model registry** (L2-2) |
| The claim is a compare-and-set (`dispatch.py:2843`) | **Nothing** (L2-1) |
| The Network header is held at the tool gate (AD-038-R44) | `controls.network_refusal`, **with the gaps in L3-1** |

**ID: L1-1**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch.py:1355`
- **Evidence:** `present_stop` is called at pass start (`:1355`) and in the configuration-unreadable branch (`:1588`). No launch path calls it. Between `:1355` and `_launch_inplace`, the pass may run a regate, an R42 gate and a scheduled gate. `gate_timeout_s` is 7200.
- **Why it matters:** A stop file placed during those gates does not stop the launch that follows. The staleness predates this change, but these are the hours in which an operator would use the switch.
- **Fix:** Re-read `present_stop` and `machine_stop_unread` immediately before each claim, in the same function as L2-1's fix.

## Lens 2. Correctness

**ID: L2-1**
- **Severity:** major
- **Location:** `seldon/commands/dispatch.py:2843`, `:4108`; `seldon/core/artifacts.py:664`; `seldon/core/graph.py:50`; `seldon/commands/dispatch_worktree.py:4549`
- **Evidence:**
```python
# dispatch.py:2843
# THE CLAIM, and it is the compare-and-set: a transition that fails launches nothing.
# _claim: the state comes from the row evaluated earlier
state = row["state"]
transition_task(..., current_state=state, new_state=target, ...)
# graph.change_state: no comparison
"MATCH (a:Artifact {artifact_id: $id}) SET a.state = $state"
```
`plan_task_transition` validates the `current_state` it is given against the state machine. It never compares it with the graph. The pass now evaluates rows, releases the filing lock, and may then run several gates before it claims.
- **Why it matters:**
  - A task blocked, withdrawn or superseded while a gate runs is written back to `in_progress` and launched.
  - The launch also uses the old row's network allowlist (`chosen["criteria"]["c5"]`), so an amended header is ignored.
  - `regate` has the same fault. It reads every candidate's state once, runs each one's checks and merge in turn, then writes `blocked -> in_progress` without a re-read. That can merge withdrawn work.
  - The scheduled gate already sat in this window. SEL-273 and SEL-276 moved every pass-made merge into it, with the lock open to filers.
- **Fix:** Make the transition a real compare-and-set: read the state in `plan_task_transition` and refuse a mismatch with `current_state`, atomically with the append. After the last gate and before the premise review, evaluate the queue again, as `_build_beside_lane` already does. In `regate`, re-read `_state_of` just before the transition, as `remerge_breaker_green` does.

**ID: L2-2**
- **Severity:** major
- **Location:** `seldon/commands/dispatch.py:1370`, `:1590`; `seldon/core/usage_limit.py:201`
- **Evidence:**
```python
unread = D.machine_stop_unread()
if unread:
    ...
    return          # before the lease, so before _release_step
```
`record_path` calls `models.load_registry`, which validates the whole registry to obtain one key, `refresh.holds_dir`. A release reads the registry from the live checkout (`models.models_home`), so old code reads new data. Probed with one added effort value:
```
UsageLimitError: ... models.claude-fable-5-1 effort values ['ultra'] are not CLI levels ('low', 'medium', 'high', 'xhigh', 'max')
```
- **Why it matters:** Merging a registry value together with the code that accepts it makes the running release refuse every pass, on every dispatcher that uses this registry. Seldon's own pass returns before the step that would promote the fix, so the condition cannot clear without a hand. This is the failure AD-037-R32 was written to end, and `_config_unreadable` now refuses its release step for the same reason.
- **Fix:** Read `refresh.holds_dir` alone for the stop path, with a reader that ignores the rest of the registry. If that key itself cannot be read, still run the release step under the lease in seldon's own checkout, and refuse everything else. Add a replay of old code with a newer registry.

**ID: L2-3**
- **Severity:** major
- **Location:** `seldon/core/gate_reach.py:652`
- **Evidence:**
```python
listed = table.lists.get(path.rpartition("/")[0]) if det["whole"] else None
```
Only the direct parent is asked. `Table.readers` (`:265`) asks every ancestor. Probed with a test that lists `pkg`:
```
pkg/b.py      tests {'tests/test_tree.py'}  by ['names', 'source_listing']
pkg/new/c.py  tests set()                   by ['names']
```
- **Why it matters:** A module added in a new subpackage selects none of the tests that walk the tree with `rglob`. The table cannot hold a listing of a directory that did not exist when it was recorded. The pyflakes test this feature was built to select is missed, and the plan stays scoped.
- **Fix:** For an added or deleted file, take the union of `table.lists` over every ancestor directory, as `Table.readers` does.

**ID: L2-4**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:315`, `:754`; `seldon/commands/dispatch.py:2940`
- **Evidence:** `reap_dead_inplace` is called only from the serial `_pass` (`dispatch.py:2583`, `:2595`). `pass_parallel` takes `inplace_claim = inplace[0] if inplace else None` with no liveness test, yet it launches exclusive tasks through `_launch_inplace`, which writes `inplace_session.json`.
- **Why it matters:** Above one lane, a dead in-place holder is the claim in flight for ever: no sweep, no reconcile, and its session is never ended. This is the squiddy fault SEL-211 fixed on the serial path. It is latent while `max_parallel` is 1.
- **Fix:** Call `reap_dead_inplace(..., later=landings)` in `pass_parallel` before `inplace_claim` is read.

**ID: L2-5**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch.py:3942` (`_run`, the `on_spawn` call); `seldon/commands/dispatch_worktree.py:719`
- **Evidence:**
```python
proc = subprocess.Popen(cmd, ...)
if on_spawn is not None:
    on_spawn(proc)          # record_inplace_session: mkdir, ps, write_text
```
- **Why it matters:** An `OSError` here, such as a full disk, raises out of `_run` with the session already running in its own process group. No complete record names it, so the next pass cannot end it. The recorder meant to prevent an uninspected session can create one. The write is also not atomic, so a torn file reads as "cannot be read".
- **Fix:** If `on_spawn` raises, reap the new process group and re-raise. Write the file through a temporary name and `os.replace`.

## Lens 3. Security and egress

**ID: L3-1**
- **Severity:** major
- **Location:** `seldon/core/controls.py:918`, `:919`, `:996`, `:1159`
- **Evidence:** Probed under `Network: none`; None means admitted:
```
Monitor {'ws': {'url': 'wss://evil.example/s'}}          None
Monitor {'command': 'curl https://evil.example'}         None
Agent   {'isolation': 'remote', 'prompt': 'x'}           None
```
`egress_outside`, given one Monitor call and one Bash call with the same `curl`, returns only the Bash call, because `:1159` skips any block whose name is not `Bash`. The comment at `:918` says the opposite: "Bash and Monitor run commands, whose hosts Part B's egress reader records after the fact."
- **Why it matters:**
  - The Monitor tool in this session's CLI takes a `ws.url` and opens a WebSocket to it. The Agent tool takes `isolation: "remote"`, described as launching in a cloud environment.
  - Both reach past the machine under a `none` header, with no refusal and no record.
  - Monitor's command form is also unrecorded, so it is a silent substitute for Bash.
- **Fix:**
  - Decide on the tool's input as well as its name.
  - For Monitor, check `ws.url`'s host against the allowlist as WebFetch's is, and read `command` in `egress_outside`.
  - Refuse Agent and Task when `isolation` is anything but absent or `worktree`. Check whether Workflow can pass the same option.
  - Add each form to `_NETWORK_PLANTS`.

Other checks: `_process_started` and the git calls use argument lists, not a shell. There is no Dockerfile. The new `coverage` floor is a development dependency only.

## Lens 4. Tests

**ID: L4-1**
- **Severity:** major
- **Location:** `tests/test_no_gate_runs_under_the_filing_lock.py:209-292`
- **Evidence:** The six tests cover the lock being free, a dead claim, a failed landing and the redrive order. None changes a task's state while the gate runs. A search for `withdrawn`, `superseded` or `claim_failed` in this file, the SEL-273 file and the two dispatch test files finds no such case.
- **Why it matters:** The suite proves a filer can now write during the gate. It does not prove the pass respects what was written, which is L2-1.
- **Fix:** Have the stub gate withdraw one eligible task and one later regate candidate, then assert that neither is claimed or merged.

**ID: L4-2**
- **Severity:** minor
- **Location:** `tests/test_review016_the_operators_word_and_a_lost_holders_session.py:59`
- **Evidence:** The test breaks the registry and asserts that nothing launches. It passes because the pass returns early. It does not ask whether seldon's own pass can still promote a release.
- **Why it matters:** The test fixes in place the behaviour that causes L2-2.
- **Fix:** Add a case in seldon's own checkout where `current` cannot read the registry, the newest commit can, and one pass promotes it.

**ID: L4-3**
- **Severity:** minor
- **Location:** `tests/test_sel274_a_gate_counts_only_what_ran.py:322`; `seldon/core/controls.py:1035`
- **Evidence:** The listing test adds `pkg/fresh.py`, in a directory the table already holds. The new network plants use an invented tool name and a plain Bash call.
- **Why it matters:** Each test covers the easy form and leaves L2-3 and L3-1 green.
- **Fix:** Add a file in a new subdirectory, a Monitor `ws` plant and an Agent remote plant.

## Lens 5. Provenance and evidence

**ID: L5-1**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:775` (`_end_dead_holder`), `:964` (`_emit_supervisor_lost`)
- **Evidence:** `killed = _terminate_orphaned_session(body)` is written only to the blocked finish. When a landing is deferred, the first call may deliver the signal, its result is dropped, and the second call signals again. `supervisor_lost` carries no `orphaned_session_terminated` field.
- **Why it matters:** The log can say no session was ended when one was. If the second reading blocks the task, its finish records `false`.
- **Fix:** Carry `killed` into the deferred call, skip the second signal, and add the field to `supervisor_lost`.

**ID: L5-2**
- **Severity:** note
- **Location:** `seldon/commands/dispatch.py:2806`
- **Evidence:** `_build_beside_lane` returns None on a lost trial without `_record_and_push`. The serial and parallel passes call it at the same point because "the premise review may have written records".
- **Why it matters:** Those records stay uncommitted until the next pass reconciles.
- **Fix:** Call `_record_and_push` before that return.

The covered scheduled run is sound: `run_record` stores the deciding ledger line's commit in `coverage.recorded`, and its own step kind keeps it from counting as a test run.

## Lens 6. Adopter readiness

**ID: L6-1**
- **Severity:** minor
- **Location:** `README.md:15-49`
- **Evidence:** Install goes from `pip install` to credentials to the whole suite, then "`seldon go` lists every command." `seldon init` never appears, and `seldon project new` appears only under Current State, with no example.
- **Why it matters:** A new user's first action is a long, Neo4j-dependent test run. They see no project created, no artifact written and no expected output.
- **Fix:** Add a short "First project" block after Install: `seldon init` in a scratch directory, one artifact or task command, `seldon go`, and the expected lines.

**ID: L6-2**
- **Severity:** minor
- **Location:** `seldon.yaml:1064`
- **Evidence:** `context_command: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/context_manager.py launch`
- **Why it matters:** The same file says "no one machine's paths" for `hive` and `premises` and uses `{python}` and `../factory` there. On another machine this command fails at every launch. By its own comment the launch goes on without the section, so the loss is easy to miss.
- **Fix:** Write it as `{python} ../factory/scripts/context_manager.py launch` and resolve it with `hive.resolve_command`.

## Lens 7. Brittleness

**ID: L7-1**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch.py:128` (`_land_kept_work`), `:165` (`_main_red_regate`)
- **Evidence:**
```python
except Exception as exc:
    wrote = True
    click.echo(f"{step}: NOT done: {type(exc).__name__}: {exc}", err=True)
```
- **Why it matters:** A landing that fails every pass leaves its task `in_progress`, appends a `supervisor_lost` record per pass and reaches no alarm. The same change gave the scheduled gate a streak for exactly this fault (`dispatch_gate._refused_streak`). The root cause is that each bulkhead handles repetition by itself. The known pattern is a bulkhead paired with a failure threshold.
- **Fix:** One helper that runs a pass step, catches, and calls `_standing_streak` with the step name and exception type. Use it for every "Reported, not raised" step.

**ID: L7-2**
- **Severity:** minor
- **Location:** `seldon/commands/release.py:255-261`
- **Evidence:** A broken consumer link is recorded and skipped, and that repository then runs `current`. No notification is sent, and the record repeats at each promotion.
- **Why it matters:** A gated consumer silently loses AD-037-R34's protection, its own gate before a move, and takes every seldon merge until someone reads `release status`.
- **Fix:** Notify once per broken link, keyed on the repository and the link's target.

**ID: L7-3**
- **Severity:** note
- **Location:** `seldon/core/controls.py:919`; `seldon/core/usage_limit.py:201`; `seldon/commands/dispatch.py:4108`
- **Evidence:** This change answers REVIEW-016 item by item, and three fixes stop one step short: the tool list checks names but not inputs, the stop check rests on whole-registry validation, and the gates moved without a real claim check.
- **Why it matters:** The shared root cause is a decision made on a proxy (a name, a whole file, an old row) and not on the fact itself. The patterns are complete mediation, a minimal read of the needed field, and optimistic concurrency with a version check.
- **Fix:** L3-1, L2-2 and L2-1 as written. No further per-incident gates.

## Lens 8. Configuration keys

I listed the top two levels of `seldon.yaml` and searched the code for about twenty of the less obvious keys. I did not trace every nested key.

**ID: L8-1**
- **Severity:** note
- **Location:** `seldon.yaml:669-676`
- **Evidence:** `review.enabled`, `since`, `branch`, `code`, `exclude` and `governing` sit in seldon's configuration. The comment above them says "Nothing in seldon reads these five keys"; factory's `review_due.py` reads them. The block has six keys.
- **Why it matters:** A misspelled key here would be caught by nothing in this repository. The reader is documented, so this is not a removed check.
- **Fix:** Correct the count, and have factory's reader refuse unknown keys.

No key added or changed in this span is unread. The span adds no `seldon.yaml` key.

## Synthesis

**Executive summary**
1. The change closes most of REVIEW-016's findings at the lines they named, and no removed guard was dropped by accident except the evaluation order.
2. Moving every pass-made merge out of the filing lock is right, but the queue is now evaluated before those gates and claimed after them.
3. The claim is called a compare-and-set and compares nothing, so a task withdrawn during a gate can be launched or merged.
4. The new refusal on an unreadable model registry also blocks the release step that would repair it.
5. That refusal depends on validating the whole registry to find one path, and it reaches every dispatcher reading that registry.
6. The network gate's new allowlist admits a WebSocket Monitor and a remote Agent under `Network: none`.
7. The egress reader does not read Monitor commands, although the comment says it does.
8. Test selection misses tree-walking tests when a file is added in a new subdirectory.
9. The new tests are real and carry planted controls, but they cover the reported form of each fault and not its neighbours.
10. The README still gives a new user no first working example.

**Fix first**
1. **L2-1:** compare the state at the transition, and re-evaluate the queue after the gates.
2. **L2-2:** read `holds_dir` alone, and keep the release step reachable.
3. **L3-1:** check Monitor and Agent inputs, and read Monitor commands in the egress reader.

**What the suite should add**
- A gate stub that withdraws an eligible task and a later regate candidate while it runs.
- A replay of an older release against a registry only the newer one accepts, ending in a promotion.
- Network plants for Monitor `ws`, Monitor `command` and Agent `isolation: "remote"`.
- A reach selection for a file added in a new nested directory.
- A parallel pass that meets a dead in-place holder.
- An `on_spawn` that raises, asserting that no session survives.

**Verdict.** The repository largely does what its README claims for auditability: the changed paths write events, and refusals carry reasons. It falls short on two of the guarantees it states. "Graph state is always consistent" does not hold while a transition can overwrite a state it never read, and this change widens the time in which that can happen from the scheduled gate to every gate a pass runs. "No single failure corrupts the collective" is weakened by a stop check that lets one unfamiliar registry value halt every dispatcher that reads it, including the pass that would repair it. Both have small, well-understood fixes. I would not treat this span as finished until L2-1, L2-2 and L3-1 are closed.
