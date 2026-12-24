# Independent review: change span in `/tmp/seldon_dec_span3/change.diff`

**Basis**
- I did not run the suite, as instructed; the calling session runs it.
- Lint: the repository documents no ruff target. `python -m pyflakes seldon` exited 1 with three "imported but unused" messages (`seldon/commands/cc.py:1085`, `seldon/commands/dispatch.py:4684`, `:4686`). All three lines carry `# noqa: F401`, which the repository's own test honours (`tests/test_sel081_store_lock_and_reconcile.py:16`).
- I ran the lenses in turn, with no subagents.
- Findings marked "probe" were reproduced with read-only scripts in temporary directories. The others come from reading the code.
- I did not read the full AD-020 definition, only its ADDENDUM 01. The one filename I tried for the main note was not there.

## What each removed or changed guard protected

| Removed or changed | What it guarded | What guards it now |
|---|---|---|
| `ACTOR` and `dispatch_group` moved out of `dispatch.py` | One actor name, one command group | `seldon/commands/dispatch_root.py:15`, `:19` |
| `_claim` wrote the state it was given | Nothing; stale state could win | `seldon/commands/dispatch.py:4156-4174`, partly (L2-3) |
| `_run` waited with no handler | An error in the holder left the session running | `seldon/commands/dispatch.py:4057`. The error now ends the session (L2-1) |
| `elif tool in LOCAL_TOOLS: return None` | Admitted by name alone | `_local_tool_reach` in `seldon/core/controls.py`, narrower than before (L3-1, L3-2) |
| Egress reader read `Bash` only | Record of off-header hosts | `COMMAND_TOOLS`, now Bash and Monitor |
| `load_registry` validated the whole file before the stop path was read | `holds_dir` is a non-empty string | `seldon/models.py:224`, the same test on that key |
| Any process without coverage.py refused the reach row | The table never under-selects silently | `seldon/core/gate_reach_hook/sitecustomize.py:281-329`. **Nothing guards a child started with `-E` or `-I`** (L2-4) |
| Immediate parent's listing only | Tests that list a directory | `seldon/core/gate_reach.py:628`, widened to the nearest recorded directory |
| Only `STALE_KEPT_STATES` trees were swept | A tree with no kept record was never touched | Terminal state, no untracked file, no commit ahead, no process in it (`_worked_in`) |
| `coverage_probe` caught `OSError` for an interpreter that cannot start | A clear error | The exit 126/127 branch in `coverage_probe`; the `OSError` branch is kept too |
| `_unit_env` inherited the outer recording's variables | Nothing; that was the defect | `MEASURE_ENV` is stripped, then each unit's own are set in `_run_unit` |
| Interruption needed transport evidence | A 401 never resumed a session | A 401 counts only with an earlier model turn and a sleep between the two |

## Lens 1: Scope and invariants

**L1-1**
- Severity: major
- Location: `seldon/commands/dispatch_worktree.py:4386`
- Evidence (probe, two temporary repositories, task `completed`, finish `holder_gone`):
```
dispatch_worktree_named written: True;  removed records: 2; tree on disk: False; scratch on disk: False
dispatch_worktree_named written: False; removed records: 0; tree on disk: True;  scratch on disk: True
```
  The supervisor holds that record in memory until its finish (`:285`, emitted at `:1445`). If the supervisor dies, the record is never written. `_end_dead_holder` writes a `dispatch_finished` that names the worktree (`:829`), but no `worktree_kept`.
- Why it matters: AD-034-R68 item 4 exists for launches that lost their supervisor. For every parallel or lane launch, that is the case it misses. The tree and its scratch folder stay forever. Nothing says so, because `:4201` skips silently on the claim that "the tree's sweep said why it stays".
- Fix: have `_end_dead_holder` call `_record_kept`, as the other unmerged finishes do. For trees already left behind, have `sweep_stale_kept` also read `worktree` and `branch` from any `dispatch_finished` that did not land.

**L1-2**
- Severity: minor
- Location: `seldon/commands/dispatch.py:881`
- Evidence: `for step, call in steps: try: wrote = bool(call()) or wrote`. `present_stop` is read at pass start (`:1371`) and at the claim (`:4165`), and not between these steps.
- Why it matters: SEL-276 lets each step run a gate for hours. A stop file placed during the first merge does not stop the next merge, the re-gate or the scheduled full gate. AD-038-R57's wording covers the start of a pass, so this is a gap in effect rather than a breach of the text.
- Fix: check for a stop before each step in `_land_kept_work`, `_main_red_regate`, `_record_pending` and `GATE.maybe_run`, through one shared function.

The README's guarantees on the event log are enforced by `commit_writes` (`seldon/core/artifacts.py:94`): one append, then the projection. I found no change in this span that weakens it.

## Lens 2: Correctness

**L2-1**
- Severity: major
- Location: `seldon/commands/dispatch.py:4057`
- Evidence: the error handler in `holder_inspector` makes an unguarded store write (`seldon/commands/dispatch_stations.py:151`):
```python
except Exception as exc:   # recorded, the wait goes on
    _emit(project_dir, EVENT_STATION_ERROR, {...})
```
  Probe, with the inspection and that write both raising a stand-in store-lock timeout:
```
the session (pid 97522) was ended with SIGTERM: the process that waited on it failed
raised out of _run: StoreLockTimeout
session finished its work: False | EXIT line: False
```
  The same unguarded write is at `seldon/commands/dispatch_worktree.py:132` and `seldon/commands/dispatch_lane.py:142`. In the serial pass, `name_worktree` also writes to the store from `on_init`.
- Why it matters: the store lock times out after 300 s by default (`seldon/core/events.py:379`), and SEL-135 already handles that timeout in `_read_egress`. Before this change the session survived such a failure, and its finished work could still be landed. Now a failed bookkeeping write kills a healthy paid session. The comments still say "the wait goes on" and "never reaches the holder's wait".
- Fix: make every inspection callback total, as `inspect_after_exit` already is: catch the failed record and say it on stderr. Do this once, in a wrapper `_run` applies to `inspector`. Keep `_end_unwaited` for errors the holder cannot continue from.

**L2-2**
- Severity: major
- Location: `seldon/commands/dispatch.py:2760`
- Evidence: the serial order is `_usage_limit_claimed` (`:2760`), `_record_outcome(... "launched")` (`:2764`), then `_claim` inside `_launch_inplace` (`:2860`). The parallel pass has the same order (`seldon/commands/dispatch_worktree.py:456`, `:461`, `:1150`).
- Why it matters: `_claim` can now refuse for a stop file or a changed state, after the machine's one usage-limit trial has been taken. Nothing launches, no session is bound to the trial, and every repository is held for up to another hour (`models/registry.yaml:283`, 3600 s). This is the fault SEL-273 fixed for the earlier gates. The last-pass record also says `launched` when nothing was.
- Fix: run `_claim_refusal` before `_usage_limit_claimed`. If the claim still fails, release the unbound trial. Write the `launched` outcome only after a successful claim.

**L2-3**
- Severity: minor
- Location: `seldon/commands/dispatch.py:4188`
- Evidence: `stale = _claim_refusal(...)` sits outside the `try` that turns a failed claim into `{"ok": False, ...}`. It queries Neo4j at `:4171`.
- Why it matters: a brief database fault used to end as a recorded `claim_failed`. At this new read it raises out of the pass. In a parallel pass the remaining chosen tasks are then not launched.
- Fix: move the call inside the existing `try`.

**L2-4**
- Severity: minor
- Location: `seldon/core/gate_reach_hook/sitecustomize.py:324`
- Evidence (probe: an interpreter without coverage.py starts a child that runs `pkg/mod.py`):
```
no flag {'no_coverage': True,  'no_coverage_ran': ['pkg/mod.py'], 'helpers': False, 'hook_errors': 0}
['-E']  {'no_coverage': False, 'no_coverage_ran': [],             'helpers': True,  'hook_errors': 0}
```
- Why it matters: `started` checks the child's environment but not its flags. With `-E` or `-I`, Python ignores `PYTHONPATH`, so the hook never loads. The old rule refused this row. The new one accepts it, and the merge gate can then skip a test that reaches the code.
- Fix: in `started`, also read the arguments from the audit event. Call `unknown(...)` when a Python child is given `-E`, `-I` or `-S`.

I checked the sign-in reading in `seldon/core/interruption.py` for its window, its exclusions and a kill beside a 401, and found no defect.

## Lens 3: Security and egress

**L3-1**
- Severity: major
- Location: `seldon/commands/dispatch_stations.py:794`
- Evidence: the repository states that the CLI "lets a call through on any non-zero exit but 2" (`:746`). `tool_gate_command` has no outer handler. Probe:
```
{'script': 'x', 'scriptPath': '~nosuchuser_zz/x.js'} RAISED RuntimeError Could not determine home directory.
```
  `expanduser` raises `RuntimeError`, which `except (OSError, ValueError)` at `seldon/core/controls.py:981` does not catch.
- Why it matters: any unexpected exception in the path guard or the network gate opens the gate and records nothing. This change added file reading on session-supplied input to that path. I did not test what the CLI then does with this particular call; the open failure mode is the finding.
- Fix: wrap the guard and network decisions in `tool_gate_command` so that any exception becomes `_deny(...)` naming the error. Also catch `RuntimeError` in `_workflow_scripts`. Make unreadable hook input a denial too; `_hook_input` now exits 1.

**L3-2**
- Severity: minor
- Location: `seldon/core/controls.py:977`
- Evidence (probe, `Network: none`):
```
nested workflow by name             admitted
nested workflow by path             admitted
comment before colon                admitted
escaped key                         admitted
local then method on next line      admitted
```
- Why it matters: a top-level saved workflow is refused because its text cannot be read, yet a script that runs one from inside is admitted. AD-038 ADDENDUM 31 section 4 states the by-name case as a limit. It does not mention the by-path case or the last three. That addendum says the current CLI build does not offer remote agents from a workflow, so exposure today is low.
- Fix: refuse a script that contains a `workflow(` call, unless it can be resolved and read. Add the remaining spellings to the planted controls as known gaps, as `KNOWN_GAP_SPELLINGS` does for the path guard. A text match cannot be complete, so the durable control is an enforced egress boundary around the session.

Scratch removal is sound on reading: it uses recorded paths only, refuses links and paths outside the home, and does not follow links inside.

## Lens 4: Tests

**L4-1**
- Severity: major
- Location: `tests/test_a_tasks_scratch_goes_when_its_task_ends.py:74`
- Evidence: the `_launch` helper always writes `dispatch_worktree_named` when it plants a tree. The supervisor uses `emit=False`, so a real parallel launch that lost its supervisor never has that record.
- Why it matters: the "no finish" tests pass on a record the parallel path does not produce. They hide L1-1.
- Fix: add a case that kills a real supervisor after `init`, runs a pass, ends the task and runs another pass. Assert that the tree and the scratch folder are gone.

**L4-2**
- Severity: minor
- Location: `tests/test_review017_what_changed_during_a_pass_is_read_before_it_acts.py:132`
- Evidence: `@pytest.mark.parametrize("where", ["on_spawn", "on_init"])`. The inspector, which is called on every poll, is never the failing callback.
- Why it matters: the path that runs for the whole session is the untested one, and it is where L2-1 lies.
- Fix: add a case where the inspection and its error record both fail, asserting that the session finishes. Add another for a holder error that cannot be continued from, asserting that the session ends.

No test names `_usage_limit_claimed`, so I found no direct cover for the claim order in L2-2.

## Lens 5: Provenance and evidence

**L5-1**
- Severity: minor
- Location: `seldon/commands/dispatch.py:4057`
- Evidence: `_end_unwaited` reports with `click.echo` only, then the exception is raised on. No event is written, and the session log gets no `EXIT=` line (probe under L2-1).
- Why it matters: the next pass records `holder_gone`. The store then says the holder died, not that the dispatcher killed the session or why. That breaks the README's claim that every action can be traced.
- Fix: try to write one event with the pid, the signal and the error, falling back to stderr. Append the reason to the session log.

**L5-2**
- Severity: note
- Location: `docs/design/AD-034_ADDENDUM_49_an_expired_sign_in_after_a_sleep_is_an_interruption.md`
- Evidence: "48 and AD-034-R68 are on SEL-283's branch, which has not merged." Both are in this snapshot.
- Why it matters: a decision record states something false about the current tree.
- Fix: add a dated erratum line.

## Lens 6: Adopter readiness

**L6-1**
- Severity: minor
- Location: `README.md:130`
- Evidence: the dispatcher paragraph does not say that each launch now creates a folder under `~/.seldon/tmp`. A search of the README, `CLAUDE.md`, `docs/conventions`, `docs/requirements` and `seldon.yaml` finds no mention of `SELDON_SCRATCH_HOME`. Only `docs/conventions/dispatched_session_protocol.md:75` names the folder.
- Why it matters: a blocked task keeps its folder until it ends, and this change was prompted by disks filling up. An operator has no documented way to find or move that space.
- Fix: add two sentences to the README: where the folders are, when they go, and the variable that moves them.

**L6-2**
- Severity: note
- Location: `README.md`
- Evidence: the Install section goes from `pip install` to the test suite. There is no first project, first command with expected output, or worked example.
- Why it matters: a new user's first ten minutes end at a long test run that needs Neo4j.
- Fix: add a short example that creates a project, adds one task and shows it with `seldon go`.

## Lens 7: Brittleness

**L7-1**
- Severity: major
- Location: `seldon/commands/dispatch.py:4171`
- Evidence: the docstring of `_claim_refusal` says "a change in the instant between them is still lost". The caller's comment at `:2859` calls the claim "the compare-and-set". The write is unconditional (`seldon/core/graph.py:62`):
```
MATCH (a:Artifact {artifact_id: $id}) SET a.state = $state
```
- Why it matters: F-01 and F-02 each got a re-read placed just before the write. Every other caller of `transition_task` still trusts the state it was handed. The next review will find the next caller.
- Root cause: state transitions have no concurrency control. The known pattern is an atomic compare-and-set, or optimistic concurrency with an expected version.
- Fix: in `commit_writes`, under the store lock and before the append, check that the graph still holds each transition's `from_state`. Raise a typed conflict if it does not. Then remove the two re-reads and correct the comment at `:2859`.

**L7-2**
- Severity: minor
- Location: `seldon/core/controls.py:977`
- Evidence: the network gate's list of names was short in SEL-136, SEL-274 and SEL-279, by the repository's own account (ADDENDUM 31). This change adds two regular expressions over script text.
- Why it matters: each fix covers the spelling last reported.
- Root cause: policy is enforced by reading what a call says, not where its traffic goes. The known pattern is an egress proxy or a network sandbox with a default-deny allowlist, keeping the tool gate for clear error messages.
- Fix: write a decision note evaluating the CLI's sandbox or a per-session proxy against the `Network` header. Stop extending the text rules until it is decided.

**L7-3**
- Severity: minor
- Location: `seldon/commands/dispatch_worktree.py:4389`
- Evidence: what a launch left behind is worked out from four event types plus leases, process groups and `lsof`. L1-1 is a combination that none of them covers.
- Root cause: a launch has no single lifecycle record. The known pattern is one owner record per resource, with a guaranteed terminal state written by whichever process ends it.
- Fix: make every finish, `_end_dead_holder` included, go through one function that writes the finish and the disposition of the tree together.

## Lens 8: Configuration keys

I listed every key in `seldon.yaml` and `models/registry.yaml` whose name appears in no Python file under `seldon/`. What remains are data entries looked up by value: test file names under `source_readers` and `must_run`, model roles, and model ids. I found no declared setting that nothing reads. This check is by name, so a key that shares a common word with other code could still be missed.

**L8-1**
- Severity: minor
- Location: `seldon/core/dispatch.py:964`
- Evidence: `SCRATCH_HOME_DEFAULT = "~/.seldon/tmp"` and `WORKING_DIRECTORIES_TIMEOUT_S = 30` (`:971`) are set in code. The first can be overridden only by an environment variable. `scratch_refusal` compares a recorded path with the home of the process doing the sweep.
- Why it matters: the governing standard (`~/GitHub/CLAUDE.md` section 2) puts paths and timeouts in configuration. If the launchd job and an operator's shell set the variable differently, folders recorded by one are refused by the other on every sweep.
- Fix: declare the scratch home beside `refresh.holds_dir` in `models/registry.yaml`, which every dispatcher on the machine reads. Keep the variable for tests.

## Synthesis

**Executive summary**
1. The span closes several real gaps: stale claims, orphaned sessions, unowned scratch folders and local tools that reach the network.
2. Six findings are major and none is a blocker.
3. The new session cleanup kills a healthy session when a routine inspection record cannot be written (L2-1).
4. The new claim check can waste the machine's hourly usage-limit trial and record a launch that did not happen (L2-2).
5. The orphan-tree sweep misses parallel and lane launches whose supervisor died, which is its main purpose (L1-1).
6. Its tests pass because they plant a record that path never writes (L4-1).
7. The tool gate opens on any unexpected exception, and this change added a way to raise one (L3-1).
8. State transitions still have no compare-and-set, so the two re-reads narrow the race without closing it (L7-1).
9. The relaxed coverage rule accepts a row the old rule refused, when a child is started with `-E` (L2-4).
10. I found no configuration key that nothing reads.

**Fix first**
1. L2-1: make inspection callbacks total, so a failed record cannot end a paid session.
2. L3-1: make the tool gate deny on any exception.
3. L1-1 with L4-1: record the kept tree when a supervisor dies, and test it with a real dead supervisor.

**What the suite should add**
- An inspector whose error record also fails, with the session finishing normally.
- A supervisor killed after `init`, through to removal of its tree and scratch folder.
- A claim refused while a usage-limit trial is due, asserting that the trial is still available and the outcome is not `launched`.
- A tool-gate run in which the guard raises, asserting a denial.
- Two writers racing on one task's state, asserting that one is refused.
- A child started with `-E` and `-I` under an interpreter without coverage.py.

**Verdict.** The repository largely does what its scope note claims: the event log is the source of truth, and the dispatcher launches, gates and merges with a record of each step. Two README guarantees are weaker than stated in this span. Recoverability holds for the graph, but a failed bookkeeping write can now end a session in progress, and a dead supervisor's tree is never reclaimed. Auditability fails where the dispatcher ends a session and writes no event saying so. The recurring cause is that shared rules (state transitions, finishes, gate failures) are enforced at individual call sites, so each review finds the next site.

**Probe files left in `/tmp`:** `/tmp/r18_probe_net.py`, `/tmp/r18_probe_sweep.py`, `/tmp/r18_probe_keys.py`, `/tmp/r18_probe_run.py`, `/tmp/r18_probe_bare.py`. Three of them also left temporary directories (`r18_probe_4papb47n`, `r18_run_ou0570h8`, `r18_bare_8sdwqi9v`) under `/Users/brock/.seldon/tmp/REVIEW-018-b41bd0eb/`. `git status` in the worktree is clean.
