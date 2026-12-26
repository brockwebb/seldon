# Independent review: seldon, span r7

I ran the lenses in turn, with no subagents. As instructed, I ran no tests or lint, so there is no suite outcome to report. I called a few pure functions (`_signal_reach`, `evidence_stands`, `_none_collected_passes`, `can_deselect`) directly on sample inputs, from throwaway scripts outside the repository. I read the governing addenda only where the diff touched them, and did not re-audit unchanged code.

## Guards removed or changed, and what holds now

| Guard before | What it protected | What guards it in the snapshot |
|---|---|---|
| pytest exit 5 on a chosen-files step was red | A merge on a gate that ran no test | **Nothing when the gate command carries `-m` or `-k`** (`seldon/core/gate_plan.py:1788`), see L1-1. Otherwise unchanged. |
| `max_parallel > 1` needed `gate_command` | A re-gate with nothing to run | `seldon/core/dispatch.py:1817`: a full tier is required. |
| Any rebase conflict blocked | The dispatcher resolving someone's work | `seldon/commands/dispatch_worktree.py:3151` and `:3154`: only the ledger may conflict, and only if appended to. `:2912` forces a full re-gate. |
| The round's own gate always stood under R39 | (Too permissive) | Stricter: `dispatch_worktree.py:2976` and `:3089`. |
| Post-merge tree removal ran under the pass lease | A pass and a finish removing the same tree | Claim taken at `dispatch_worktree.py:3738`, honoured at `:4550` and `:4672`. |
| `git checkout` restored a failed commit | A dirty primary | `seldon/core/worktree.py:402`, called at `dispatch_gate.py:313, 317, 441, 445` and `dispatch_worktree.py:4420, 4423`. |
| A dirty or moved ledger was one final refusal | Overwriting someone's lines | Split in two: `dispatch_gate.py:423` (moved, final) and `:430` (dirty, retried). |
| A dead main run's leftovers were always signalled | A gate left running | `dispatch_main_run.py:209` signals only while holding the checkout lock. |
| A discarded parent's registered task was withdrawn even if main held its file | Unwanted tasks staying open | Narrowed to files main lacks. The new branch leaves no record, see L5-1. |
| Overlap checks in `plan_launches` | Two writers on one file | `core/dispatch.py:722`; exclusive holders still handled at `:819` and `:842`. |
| A shell with any non-option argument was not read as running its here-document | False refusals | `seldon/core/controls.py:1279`, used at `:1396`. |

## Lens 1: Scope and invariants

- **ID:** L1-1
- **Severity:** major
- **Location:** `seldon/core/gate_plan.py:1788`
- **Evidence:**
  ```python
  nothing = kind == "tests" and code == 5 and none_collected_passes and not timed_out
  if nothing or (kind == "markers" and code == 5):
      code = 0
  done.append({... **({"none_collected": True} if nothing else {})})
  ```
  A search of `seldon/` finds `none_collected` written here and read nowhere. The result has `ok: True`, so it becomes `merge_gate` evidence at `dispatch_worktree.py:3010`. The docstring of `gate_evidence` (`dispatch_worktree.py:2232-2235`) states the opposite rule: a check that ran nothing "verified nothing, so it is not evidence: fail-safe defaults".
- **Why it matters:** In a project whose gate command has `-m 'not live'`, a code change whose chosen test files are all deselected merges with zero tests run. The step cannot tell "all deselected" from "the file is now empty", so a branch that guts its only selected test file also passes. `can_deselect` checks that the option is present, not that it caused the exit 5.
- **Fix:** Pass exit 5 only when pytest reports deselected tests and no selected file collected zero items. When no step ran a test, return a distinct result that `_r26_evidence` does not accept, so the round falls back to the full tier or records main's run as owed.

`one_at_a_time` (AD-034-R75) is enforced at `core/dispatch.py:722` and wired at `dispatch_worktree.py:628`. It reads declared Touches only, which the ruling states.

## Lens 2: Correctness

- **ID:** L2-1
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:2967` and `:2976`
- **Evidence:**
  ```python
  if not evidence:
      evidence = gate_evidence(finish, gate if regated else None, ...)
  ...
  if not evidence_stands(evidence, red):
      evidence = None
  ```
  `evidence` survives from attempt 1. If main goes red, attempt 2 may re-gate on overlap under the closure. The passing re-gate is never read, because `evidence` is still attempt 1's. That old evidence fails, and a second gate runs at `:2988`. I confirmed the two inputs: attempt-1 evidence gives `False`, the attempt-2 re-gate gives `True`.
- **Why it matters:** The same tree is gated twice while finished work waits. SEL-315 introduced this: `closure_admits` used to accept any gate of the round's own. When main is not red, the same line leaves `gate_evidence` naming a gate of the older tree. That second part predates this change.
- **Fix:** When this attempt re-gated and passed, rebuild `evidence` from that gate before the closure check.

- **ID:** L2-2
- **Severity:** minor
- **Location:** `seldon/core/gate_plan.py:777`, with `seldon/commands/dispatch_worktree.py:3091`
- **Evidence:**
  ```python
  if (block is None or p.get("outcome") != "merge_blocked" or merge.get("reason") != "regate_red"
  ```
  The new block reason `main_red_before_fast_forward` is defined and written, but nothing in `seldon/` reads it. `regate_main_red` also selects only `regate_red`.
- **Why it matters:** A task blocked purely because main went red stays parked for a person. One whose gate failed on main's red is retried by code once main is green. Same cause, opposite handling.
- **Fix:** Extend AD-034-R42 to this reason: record `base` in the block, and accept it in `r42_due` and `regate_main_red` without requiring a `red_class`.

- **ID:** L2-3
- **Severity:** minor (from reading, not reproduced)
- **Location:** `seldon/core/dispatch.py:2835`, called from `seldon/commands/dispatch_worktree.py:3766`
- **Evidence:**
  ```python
  if lease_is_held(project_dir, cfg):
      return {"committed": False, "reason": "lease_held"}
  ...
  return commit_paths(Path(project_dir), [store], message)
  ```
  The finish asks for the next pass at `dispatch_worktree.py:1393`, then runs its removals and this commit.
- **Why it matters:** The lease can be taken between the check and the commit. With an in-tree store, that commit moves main under a holder, and a merge caught there loses an attempt to `ff_refused`. The helper is older, but this caller now runs just after requesting a pass.
- **Fix:** Make a non-blocking try for the pass lease around the commit, and skip the commit if it is held.

- **ID:** L2-4
- **Severity:** note
- **Location:** `seldon/commands/dispatch_worktree.py:2679`
- **Evidence:** The docstring says a gate stands "when it selected nothing". `closure_admits` accepts only reasons starting with `declared_none`; a `reach_none` gate returned `False` in my check.
- **Why it matters:** The behaviour is the safe one, but the text would mislead the next editor.
- **Fix:** Say "when every path was declared `tests: none`".

## Lens 3: Security and egress

- **ID:** L3-1
- **Severity:** minor
- **Location:** `seldon/core/controls.py:1392` and `:746`
- **Evidence:** Output of `_signal_reach`:
  ```
  allowed  bash -c -- 'pkill -f pytest'
  allowed  sudo -nu root pkill -f pytest
  REFUSED  sudo -n -u root pkill -f pytest
  allowed  perl -MPOSIX -e 'setsid; exec @ARGV' sh -c 'pkill -f pytest' ...
  ```
- **Why it matters:** The first two are spellings of forms the reader claims to handle, and AD-038 ADDENDUM 35 section 4 does not list them as gaps. The third is the start line the guard itself recommends in `_signal_reason`, so the recommended form hides its payload.
- **Fix:** Skip a `--` after `-c`. Read a value option at the end of a short-option cluster. Read the arguments after the recommended `perl ... exec @ARGV` prefix as a command.

The diff adds no network call, secret handling or dependency.

## Lens 4: Tests

- **ID:** L4-1
- **Severity:** minor
- **Location:** `tests/test_sel318_a_failed_commit_leaves_the_primary_clean.py:62` and `:86`
- **Evidence:** `test_f06_...` asserts that a gate which ran nothing is `OUTCOME_PASS`. The empty-file case is tested only for commands without a derived `-m`, so no test covers an emptied test file under `-m`.
- **Why it matters:** The suite fixes L1-1 as intended behaviour and leaves its worst case untested.
- **Fix:** Add an empty chosen file under `-m 'not live'` and require a non-pass. Add a merge-level test that a round with no test run does not merge on that gate alone.

- **ID:** L4-2
- **Severity:** minor
- **Location:** `tests/test_sel315_a_red_main_stops_the_merge_under_way.py:128-190`
- **Evidence:** In every merge scenario, only main's event records arrive during the gate. None also changes one of the branch's files on main between attempts.
- **Why it matters:** The path in L2-1, a new red plus an overlap re-gate, is not exercised.
- **Fix:** Add that case and assert exactly two gates, with `gate_evidence` naming the second.

## Lens 5: Provenance and evidence

- **ID:** L5-1
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:4358`
- **Evidence:**
  ```python
  if unwanted and row["on_main"] and not row["why"]:
      click.echo(f"reconcile: task {tid[:8]}, ... is left open: main holds {rel}, and "
                 f"{', '.join(row['paths'] + row['differ'])} was not brought")
      continue
  ```
  Nothing is added to `landed`, `withdrawn` or `not_landed`. If this is the only row, no `kept_registrations` record is written. The docstring at `:4334` says "the one record always says what was done". Also, `on_main` is true for an untracked file in the primary (`core/kept_events.py:436`), so the line can say main holds a file that git does not.
- **Why it matters:** Files deliberately left behind are named only in a log line.
- **Fix:** Append the row to `not_landed` with a named reason such as `parent_discarded`, and distinguish "in HEAD" from "in the working tree".

- **ID:** L5-2
- **Severity:** note
- **Location:** `seldon/commands/dispatch_worktree.py:2890-2895`
- **Evidence:** The rebase that drops the branch's ledger lines completes before `gate_record_lines_superseded` is written.
- **Why it matters:** A supervisor killed in between leaves the lines only in unreachable commits, and AD-034-R78 promises them whole in an event.
- **Fix:** Record the lines before the second rebase, with a field saying the rebase is pending.

## Lens 6: Adopter readiness

- **ID:** L6-1
- **Severity:** note
- **Location:** `README.md:129-131`
- **Evidence:** The parallel-dispatch paragraph names the opt-in record. It mentions neither `dispatch.one_at_a_time` nor the full-tier requirement for a second lane.
- **Why it matters:** An adopter meets the full-tier rule through `seldon dispatch status` or a loader refusal, and may never learn the key exists.
- **Fix:** Add one sentence naming both, with links to AD-034-R75 and R77.

## Lens 7: Brittleness

- **ID:** L7-1
- **Severity:** note
- **Location:** `seldon/core/controls.py:1286`
- **Evidence:** This span adds wrapper tables, `env -S`, `find -exec`, zsh flags, here-strings and printer tracking to a text reader of shell commands. ADDENDUM 35 says "A list of spellings is never complete" and names a separate user as what would end it.
- **Why it matters:** The root cause is that sessions share a uid with Neo4j and the operator's programs. Each new spelling costs another parser rule.
- **Fix:** Decide the open separate-user question (least privilege, enforced by the kernel's `kill(2)` permission check). Until then, treat the reader as accident prevention and stop extending it per incident.

## Lens 8: Configuration keys

The one key this diff adds, `dispatch.one_at_a_time` (`seldon.yaml:578`), is validated at `core/dispatch.py:1823` and read at `dispatch_worktree.py:628`. I did not audit keys the diff leaves alone.

- **ID:** L8-1
- **Severity:** note
- **Location:** `seldon/config.py:100`
- **Evidence:** `NEO4J_LIVENESS_CHECK_IDLE_S = 10.0`, justified by the shortest Neo4j start in this machine's log (10.8 s).
- **Why it matters:** The value depends on the host, and `~/GitHub/CLAUDE.md` section 2 puts timeouts in configuration. A host that restarts Neo4j faster loses the protection with no setting to change.
- **Fix:** Read it from the `neo4j` block of `seldon.yaml`, with 10.0 as the documented default.

## Synthesis

**Executive summary**

1. No blockers; one major finding, seven minor, six notes.
2. The major: a gate that ran no test now counts as merge evidence in projects whose gate command uses `-m` or `-k`.
3. That contradicts the evidence rule written in the merge code itself, and its `none_collected` marker is never read.
4. The new closure check before the fast-forward closes a real gap, but can gate the same tree twice.
5. Work blocked only by main's red is not retried when main recovers.
6. Tree removal outside the lease is properly claimed; the commit that follows it has a small check-then-act race.
7. Restoring files by bytes instead of `git checkout` is sound on the paths I traced.
8. The planner's `one_at_a_time` rule matches its ruling and is wired to the live configuration.
9. The signal guard still misses two spellings its own notes do not list.
10. One reconcile branch leaves its decision in a log line only.

**Fix first**

1. L1-1: do not accept a gate that ran no test as merge evidence.
2. L2-2: let R42 retry `main_red_before_fast_forward`.
3. L2-1: use the newest passing re-gate as the round's evidence.

**What the suite should add**

- An emptied test file under `-m`, and a merge round whose gate ran nothing (L4-1).
- A new red on main together with an overlap re-gate (L4-2).
- A task blocked `main_red_before_fast_forward`, then main going green.
- `bash -c --`, `sudo -nu` and the recommended `perl` start line as guard cases.
- A discarded parent whose task file main already holds, asserting an event is written.

**Verdict**

For the code this span touches, the repository largely does what its notes claim: rulings R75, R77 and R78 each have an enforcing line, and most replaced guards have a named successor. The exception is the central promise that nothing merges without evidence that a gate passed. L1-1 weakens it for any project that deselects tests in its gate command. By the README, seldon's own gate is not described as using `-m`, so consumers are the likelier place for it to bite; I did not check their configurations. This verdict rests on reading and a few direct function calls, not on a suite run.
