# Review: change `/tmp/wk_d6a91/change.diff` (SEL-074, SEL-075, SEL-079 snapshot)

<!-- The reviewer subagent's final report, kept verbatim by REVIEW-006 (agent afcb196be1b375abc, 130,704 tokens,
31 tool calls, 4 min 10 s). The dispatching session's verification of each finding is in review.md. -->

I did not run the suite or lint, as the dispatching session instructed. I spawned no subagents and ran the lenses one after another. The review covers the ten files the diff touches and the code they call. To check one claim I ran a single read-only Python snippet (L4-1).

## Removed or changed guards, and what still guards each

| Removed or changed line (diff) | What it guarded | What guards it now |
|---|---|---|
| `returns.resolve_answers`: `--answers … differs from the task file's own **Answers:** …; the file's header stands` (diff lines 805-808) | AD-036-R18: an `--answers` value could not add to or override the task's own header | **Nothing.** Values are now added (`seldon/core/returns.py:199`). The only limit left is "one consumer" at `seldon/core/returns.py:202`. See L1-1. |
| `cc return --answers` help: "A header naming another filing is refused, not overridden" (diff line 323) | The same rule, as documented | Nothing. The help now says values add. |
| `parse_answers`: "is not one qualified ref" (diff lines 515-519) | One filing per task | Each list item is still checked against the grammar (`seldon/core/dispatch.py:380-384`). "One filing" became "one consumer" (`seldon/core/returns.py:202`). |
| `write_return`, existing-return branch: `if answered.local and …` (diff line 903) | Only a filing in this graph is closed by this repository | Still guarded: `if not a.local: continue` at `seldon/core/returns.py:741`. The branch now closes every local filing, including ones added on a re-run. See L1-1 and L5-1. |
| `write_return`, written branch: `if answered.local and found and not found.problems` (diff line 930) | The same | Still guarded at `seldon/core/returns.py:741`. |
| `close_filing`: `state in terminal_states(...)` widened with `state == "completed"` (`seldon/core/returns.py:515`) | Stops a closed filing being walked again | Narrowed correctly. A completed filing is no longer re-walked. |
| `_held`: notifier ran for every ring (diff lines 381-383) | The operator is paged for every held task | **Nothing for lane tasks.** They get only an event plus stderr (`seldon/commands/dispatch.py:2238-2240`). No code reads `owner`. See L1-2. |
| `disk_state`: `"ok": free >= need` (diff line 647) | c12, free space against need | Kept for serial callers (`seldon/core/dispatch.py:2600-2602`). Stricter in parallel (`:2605`). The lane look gets no reservation (L2-1). |
| `pass_parallel` recheck: `D.disk_state(…, worktree=True)` (diff line 428) | c12 between launches in one pass | Stricter: `disk_recheck` (`seldon/commands/dispatch_worktree.py:430`, `:406-414`). |
| `load_dispatch_config` normalised the caller's dict in place | (A defect, not a guard) | `copy.deepcopy` at `seldon/core/dispatch.py:969`. |
| `cli.py`: 33 eager imports | A broken import in any command failed `seldon` at start, so it was found at once | `tests/test_sel079_lazy_cli.py:73` (`test_every_command_still_resolves_by_its_name`) resolves every name. |
| `go.registered_commands` walked `cmd.commands` | The command listing | `list_commands`/`get_command` (`seldon/commands/go.py:85-87`). Another reader was not migrated (L4-1). |
| `collect_tokens`: `proj_by_claude_key` exact-match map | Which project a transcript's tokens are charged to | `project_of` (`scripts/observability_collect.py:420-439`). |

---

## Lens 1: Scope and invariants

- **ID:** L1-1
- **Severity:** major
- **Location:** `seldon/core/returns.py:196-199`, `seldon/core/returns.py:633-639`
- **Evidence:**
  ```python
  for v in ([values] if isinstance(values, str) else list(values or [])):
      given = parse_answers(v)
      ...
      refs += [r for r in given["refs"] if r not in refs]
  ...
  if not existing.problems and not dry_run:
      out["filings_closed"] = _close_each(project_dir, config, every, existing.rel_path, actor, say)
  ```
- **Why it matters:** The R18 refusal of an `--answers` value that differs from the header is gone, and nothing checks the added value against the task's work. On a task whose return already exists, `seldon cc return <task> --answers <repo>:<any local filing with the same consumer>` walks that filing to `completed`. A typo in the ref closes an unrelated filing, and its answer is never written anywhere. The test at `tests/test_sel074_four_filings.py:229-252` treats exactly this path as the feature.
- **Fix:** On the existing-return path, refuse a value the return does not already name. Require the answering task's header to name the extra filing, or rewrite and re-register the return so it names it. Either way, a filing closes only by a return document that names it. Add the red test: a re-run with an unrelated filing as `--answers` must refuse and leave that filing `proposed`.

- **ID:** L1-2
- **Severity:** major
- **Location:** `seldon/commands/dispatch.py:2231-2240`
- **Evidence:**
  ```python
  owner = D.HELD_OWNER_COORDINATOR if LN.is_lane(row.get("name"), lane) else D.HELD_OWNER_PERSON
  ...
  if owner == D.HELD_OWNER_COORDINATOR:
      click.echo(f"HELD (the coordinator's, not notified): ...", err=True)
      continue
  ```
  `grep -rn HELD_OWNER\|"owner"` in `seldon/` finds only the writer. No code reads `owner` or `dispatch_held`.
- **Why it matters:** The comment at `:2227-2230` says the ring is "the recorded event, which the coordinator reads". No reader exists in this repository. If the coordinator is down or stuck, a blocked lane task rings forever and pages nobody. The page was removed without an escalation path.
- **Fix:** Escalate. Page the person once a coordinator-owned hold has gone a set number of rings, or a set time, with no change. Make that threshold a `dispatch:` config key. Name the coordinator's reader in the code, or drop the claim from the comment.

- **ID:** L1-3
- **Severity:** minor
- **Location:** `seldon/core/qc.py:240`, `seldon/commands/dispatch.py:2725-2738`
- **Evidence:** `PARALLEL_FIRST_MAX = 2` is used only inside a status message string. `parallel_findings` (`seldon/core/qc.py:332-345`) accepts any `max_parallel` once a project has opted in.
- **Why it matters:** As amended, R9 says the opt-in record "states this baseline and sets `max_parallel: 2`", and that the first window at 2 is compared with it. Nothing checks that the record states a baseline, nothing caps the first opt-in at 2, and nothing ever makes the comparison. The invariant exists only in prose.
- **Fix:** Have `parallel_findings` (or `verify`) refuse `max_parallel > PARALLEL_FIRST_MAX` until a comparison record exists. Have it check that the opt-in record carries the `parallel_baseline` fields.

## Lens 2: Correctness

- **ID:** L2-1
- **Severity:** major
- **Location:** `seldon/commands/dispatch_lane.py:101-102`, `seldon/commands/dispatch.py:251-253`
- **Evidence:**
  ```python
  _band, rows = S.evaluate_queue(project_dir, cfg, driver, database, tree, None, lease_body,
                                 lane_running=lane_running, tasks=tasks)
  ```
  The reservation is added only `if running_ids is not None:`.
- **Why it matters:** The lane look launches from its own tick, alongside running worktree, in-place and lane sessions, but it passes no `running_ids`. Its c12 therefore ignores every running allowance. This is the "two sessions spend the same free space" case SEL-075 set out to close, and the comment at `:252` says lane tasks are counted.
- **Fix:** Decide the reservation inside `evaluate_queue` from whether any launch is running (`disk_reserved(...)["by_task"]` non-empty), not from whether `running_ids` was passed. Or pass it explicitly from `dispatch_lane`. Test the lane look against a running launch.

- **ID:** L2-2
- **Severity:** minor
- **Location:** `seldon/core/dispatch.py:2525-2558`
- **Evidence:** A launch counts as running while its newest `dispatch_launched` has no later `dispatch_finished`. Nothing ties this to the liveness set the pass already holds (`running`, from claims and leases, `seldon/commands/dispatch_worktree.py:282-306`).
- **Why it matters:** Any path that ends a launch without writing `dispatch_finished` leaks its allowance into every later pass, and nothing expires it. Examples: an operator walking the task by hand, the dispatcher killed between `EVENT_LAUNCHED` (`:661`) and the lease write, or events re-appended by a kept-branch merge (see the memory note on discarded-branch merges). Two sources of truth for "running" can diverge.
- **Fix:** Reserve only for tasks that are both in the event-derived set and in the live set the pass computed (claim in flight or live lease). Report the rest as `stale_reservation` instead of reserving them.

- **ID:** L2-3
- **Severity:** nit
- **Location:** `seldon/commands/dispatch_worktree.py:2168`, `seldon/core/reconcile.py:442`
- **Evidence:** `reason=f"dispatcher: merged, {refusal[:400]}"` hardcodes the prefix that `BLOCK_REASON_PREFIX` now names. `held_remedy` has no `merged, return_unfiled` branch, so this block gets the generic remedy.
- **Fix:** Use `D.BLOCK_REASON_PREFIX` there, and add a `return_unfiled` remedy (`seldon cc return …`, then `seldon cc complete …`).

## Lens 3: Security and egress

Nothing found in the changed code. No new network calls, secrets or inputs from outside. The `cwd` read from a transcript (`scripts/observability_collect.py:407-417`) is used only for path containment.

## Lens 4: Tests

- **ID:** L4-1
- **Severity:** major
- **Location:** `tests/test_sel073_part_b.py:244`
- **Evidence:**
  ```python
  assert names <= set(cli.commands), sorted(names - set(cli.commands))
  ```
  Run read-only against this snapshot: at a fresh import `main.commands == []`, and the README names `['commit-governed', 'dispatch', 'go', 'hooks', 'project', 'rebuild']`, so all six are reported missing.
- **Why it matters:** Under `LazyGroup`, `.commands` holds only the commands loaded so far. This test passes only when earlier tests in the same xdist worker happen to have loaded those six commands. It fails in isolation and flakes under pytest-randomly. It was not migrated with `go.py`.
- **Fix:** Use `set(cli.list_commands(click.Context(cli)))`.

- **ID:** L4-2
- **Severity:** minor
- **Location:** `tests/test_sel075_parallel_ruling.py:72-105`
- **Evidence:** The tests cover `evaluate_queue` with and without `running_ids`, and `disk_recheck`. No test drives the lane look (`dispatch_lane`) and no test checks a stale launch with no finish.
- **Why it matters:** They pass while L2-1 and L2-2 are both present.
- **Fix:** Add a lane-look c12 test against a running reservation, and a test for a launched-but-not-live reservation.

- **ID:** L4-3
- **Severity:** minor
- **Location:** `tests/test_sel074_four_filings.py:229-252`
- **Evidence:** The test asserts that `--answers <other filing>` on a re-run closes that filing.
- **Why it matters:** No negative test exists for an `--answers` the task never answered (L1-1).
- **Fix:** Add the refusal test described in L1-1.

## Lens 5: Provenance and evidence

- **ID:** L5-1
- **Severity:** major
- **Location:** `seldon/core/returns.py:497-519`, `seldon/core/returns.py:737-750`
- **Evidence:** `close_filing(project_dir, config, answered, rel_path, actor)` never uses `rel_path`. `walk_to_completed(... actor=actor, session_id=None)` records no link to the return. On the existing-return path, the return named is one written before the extra filing was added, and its text does not mention that filing (`render(..., also=every[1:])` runs only on first write).
- **Why it matters:** A filing walked to `completed` this way has no recorded receipt tying it to the document that answered it. The only link is a stdout line, and on the re-run path the named return does not mention the filing. The unused parameter was already there; SEL-074 makes it the main path for added filings.
- **Fix:** Record the return on the closure: a `closed_by_return` property or event payload with the return's consumer path and commit. On the re-run path, refuse unless that return names the filing (L1-1).

- **ID:** L5-2
- **Severity:** minor
- **Location:** `seldon/commands/cc.py:1608`
- **Evidence:** `returns_mod.PROPERTY: ", ".join(a.qualified for a in answered_all)`
- **Why it matters:** `answers_external` becomes a comma-joined string, while its sibling `waits_on_external` is a list (`seldon/core/cross_project.py:320`). Filings added later by `--answers` are never recorded on the task. No code reads the property.
- **Fix:** Store a list. Have `_close_each` append each filing it closes to the answering task's property, so the graph says what the task answered.

## Lens 6: Adopter readiness

Nothing new. The change affects no install path, README or first command, beyond `seldon --help` now importing every module the first time it lists them.

## Lens 7: Brittleness

- **ID:** L7-1
- **Severity:** minor
- **Location:** `seldon/core/dispatch.py:2111-2114`
- **Evidence:** `r = r.removeprefix(BLOCK_REASON_PREFIX)`, then `r.startswith("merge_blocked")`, and so on.
- **Why it matters:** The remedy is chosen by parsing free-text reasons. The defect fixed here (the prefix stopped every match) will recur with the next writer that formats differently; `dispatch_worktree.py:2168` and `reconcile.py:442` already do.
- **Fix:** Store the outcome as a structured block-reason code (a `block_outcome` property beside `block_reason`) and switch on it. Keep the free text for display only.

- **ID:** L7-2
- **Severity:** minor
- **Location:** `seldon/core/dispatch.py:2525`, `seldon/commands/dispatch.py:253`, `seldon/commands/dispatch.py:2725`, `seldon/commands/dispatch_worktree.py:413`
- **Evidence:** Each pass, recheck and status view now runs `read_events(project_dir)` and parses the whole store again. Per the SEL-044 memory note, parsing the store costs about 2 s.
- **Why it matters:** This adds parse cost several times per pass, and the store only grows.
- **Fix:** Read the events once per pass and pass them down, or fold a running-launch index as the store is written.

## Lens 8: Configuration keys

The change declares no new keys. `PARALLEL_BASELINE_DAYS` and `PARALLEL_FIRST_MAX` are named constants with stated grounds. L1-3 notes that `PARALLEL_FIRST_MAX` limits nothing. No orphaned keys found.

---

## Synthesis

**Executive summary**
1. The SEL-079 lazy CLI is Click's documented pattern and is correct. One test still reads `main.commands` and now fails at a fresh import (L4-1, confirmed).
2. SEL-074 multi-filing answers dropped the R18 refusal and made `--answers` additive with no check against what the task answered.
3. As a result, a re-run of `seldon cc return` can close any local filing that shares the consumer (L1-1).
4. That closure records no link to a return that names it, because `close_filing` ignores `rel_path` (L5-1).
5. Lane-task held rings no longer page anyone. The stated replacement reader does not exist, and nothing escalates (L1-2).
6. The SEL-075 disk reservation is applied in the parallel pass and recheck, but not in the lane look, which launches beside running sessions (L2-1).
7. The reservation is derived from the event store alone, so a launch that never finishes reserves its allowance forever (L2-2).
8. Amended R9's "first opt-in sets max_parallel 2 and states a baseline" is message text, not a check (L1-3).
9. The `deepcopy` in `load_dispatch_config`, the `completed` short-circuit, and the cwd-based token attribution are sound.
10. No new config keys, no egress changes.

**Fix first**
1. L1-1 together with L5-1: refuse `--answers` filings the return does not name, and record the return on every filing it closes.
2. L2-1: apply the c12 reservation in the lane look.
3. L4-1: migrate `tests/test_sel073_part_b.py:244` to `list_commands`.

**What the suite should add**
- A negative `--answers` test on a re-run (unrelated filing must stay `proposed`).
- A lane-look c12 test with a running reservation.
- A reservation test for a launched-but-not-live task.
- An escalation test for a coordinator-owned hold.
- A check that no test reads `main.commands` directly. A grep-style guard test would do.

**Verdict:** Within its scope the change mostly does what the governing notes claim. The lazy CLI, the copy-on-load fix, the remedy prefix and the worktree token attribution are correct, and each is backed by a cited pattern. Two of its claims are not fully true in the code. First, "a filing closes with its return": a filing can now close by a return that never names it, chosen by a free-form `--answers` argument, with no receipt. Second, "no two sessions share the same free space": the lane look still admits launches against unreserved free space. The held-alarm change also removes a page without the escalation path SRE practice pairs with routing to an automated owner. Fix L1-1/L5-1 and L2-1 before treating SEL-074 and SEL-075 as done.
