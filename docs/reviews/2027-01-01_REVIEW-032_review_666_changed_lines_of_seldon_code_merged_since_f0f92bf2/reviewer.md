# Review of the span in `/tmp/seldon_span_m32/change.diff`

Snapshot: HEAD `9fe8f32d`, working tree clean before and after.

## What was run, and what was not

**Not run:** pytest, ruff and make, because the brief gives those to another session. The findings on tests come from reading. Nothing used Neo4j, the network or a dispatcher command.

**Difference between diff and snapshot:** the diff sets `models/models.lock.yaml` to 2026-12-31. HEAD is one commit later and holds 2027-01-01. Its evidence file exists and carries the same `resolved_on` and `resolved_at`.

**Not exercised end to end:** `_pass`, `pass_parallel`, `_finish_unmerged` and the real merge round. They need a graph, so I read them or ran them with stand-ins.

Everything below ran through `review_run.py` in `/tmp/seldon_span_m32/w1`. Each case shows only itself.

| Module | Called on made-up input | Result |
|---|---|---|
| All 11 changed modules | Imported alone, each in a fresh process | All import, from this worktree |
| `gate_plan` | `own_reds`, `plan`, `r42_due` (and through it `_answers`, `_main_reds`, `reds_answered`) | Another branch's pass leaves the red standing. A **dirty** own pass clears it (L2-1). A landed repair makes the block due. A closure with no usable commit is ignored (L2-2). |
| `gate_budget` | `apply` with `own_red` | The file is marked `own_red` |
| `completion_gate` | `ruled_short`, `scoped_gate_red`, `only_the_scoped_gate_failed`, `merged_finish` | Classified as documented; the refusal text is wrong (L2-3) |
| `stations` | `rows_fingerprint`, `changed_nothing`, `stop_gate` in a scratch repository | Two clean rounds with different output give `no_progress`, `by: unchanged_tree`. Dirty, clean, clean ends at the third round. |
| `decisions` | `create`, `amend`, `transition`, `next_id` over real worktrees of two repositories | Same-repository refusals work in the amend-then-close order I tried; two gaps (L1-1, L1-2) |
| `core.dispatch` | `held_remedy` on three reasons | The refused model is named for the two intended outcomes only |
| `commands.dispatch` | `_before_the_queue` with its steps stubbed | Serial and parallel order are the same, with the shared commit after the reconcile |
| `commands.dispatch_worktree` | `settle_left_parts`, `regate`, `regate_main_red` with graph and git stubbed | An open named carrier keeps the block. A gate-only red with no checks goes to the merge round, where `gate_evidence` is `None`. |
| `init`, `ontology`, `config` | `seldon init` twice and the ontology driver, no password, dead address | No password is invented. Init cannot be finished afterwards (L6-1). |

## What each removed or changed guard protected, and what guards it now

| Removed or changed | It guarded | Now guarded by |
|---|---|---|
| Serial and parallel pre-queue steps | Order of sweep, redrive, reconcile, OODA | `seldon/commands/dispatch.py:2832`, called at `dispatch.py:2933` and from `dispatch_worktree.py` (`after_reconcile` at `:337`). The no-claim and not-dry-run tests stay at both callers. |
| `lands` edges always counted for a Part | A carrier could be added later | `dispatch_worktree.py:3994`, only when the named carrier is absent or ended undone |
| Regate passes only on `res["passed"]` | No merge with no check run | `dispatch_worktree.py:5571` lets one case through. `:2324` then finds no kept checks, so the round must gate. |
| `r42_due` returned "not due" as soon as `main_red` was set | No re-gate while main's closure holds | `gate_plan.py:1017`, **but not for a closure skipped at `:979`** (L2-2) |
| `not isinstance(ev, dict)` meant skip | Nothing: an unreadable file freed the id | `decisions.py:1238` now refuses. **`decisions.py:1248` still skips** (L1-1). |
| `new=True/False` in `_refuse_taken` | Duplicate id; second status change | `decisions.py:1293`, `:1404`, `:1449` |
| `amend` wrote with no lock | Nothing | `decisions.py:1490`, under `_ids_held` |
| `"password"` fallback in init and ontology | Nothing useful; it sent a wrong login | The resolver in `seldon/config.py`; `ontology.py` refuses first |
| Equal output fingerprint only | A session is let go only on no progress | `stations.py:2493-2494`: that, or same rows, same commit and clean both times |
| `is_file()` test on last-failed files | No plan names a missing file | `gate_plan.py:547-548` |

## Lens 1: Scope and invariants

- **ID:** L1-1
- **Severity:** minor
- **Location:** `seldon/core/decisions.py:1248`
- **Evidence:**
  ```
  return [(other, p, ev) for p in other.pending_files() if isinstance(ev := _load_quiet(p), dict)]

  deprecate R-1 in b, readable -> refused: proj:R-1 is amended in .../proj-a
  deprecate R-1 in b, a's amending record UNREADABLE -> WRITTEN
  ```
- **Why it matters:** AD-033-R18 says "a file that is listed and cannot be read refuses the write". A pending new record that amends the target carries its own id in its file name, so `_events_under` never looks at it. When its YAML is broken, the closing goes through, which is the order R18 exists to stop.
- **Fix:** In `_amended_elsewhere.pending`, raise the `RegisterError` that `_events_under` raises when a pending file is not a mapping. Share one loader between the two.

- **ID:** L1-2
- **Severity:** minor
- **Location:** `seldon/core/decisions.py:1251`
- **Evidence:**
  ```
  for other in reg.in_checkouts():      # reg = the closed record's own repository

  cons:R-2 in cons worktree amends proj:R-1   -> WRITTEN
  deprecate proj:R-1 in proj worktree         -> WRITTEN
  another cons record amending proj:R-1 now   -> refused (already has `deprecate`)
  ```
- **Why it matters:** R18 says a new record naming another in `amends` counts "in both directions". Across repositories only one direction holds. `seldon.yaml` declares `decisions.repositories` (squiddy, arnold) for records that name each other's.
- **Fix:** Have the closing also read pending records in the checkouts of each repository in `Settings.repositories`. A repository that does not list its consumers still cannot see them, so state that limit in R18.

Other changed invariants have an enforcing line:
- AD-034-R11: `stations.py:2494`
- AD-034-R26: `completion_gate.py:349`, through `gate_evidence`
- AD-034-R10: `dispatch_worktree.py:5571`
- AD-037-R39: `dispatch_worktree.py:3994`

## Lens 2: Correctness

- **ID:** L2-1
- **Severity:** major
- **Location:** `seldon/core/gate_plan.py:539`
- **Evidence:**
  ```
  elif left and GB.ran_tests(p):
      left = set() if p.get("tier") == TIER_FULL else left - set(p.get("tests") or [])

  red                  -> tests [test_mod.py, test_red.py]  own_red [test_red.py]
  red, then dirty pass -> tests [test_mod.py]               (no own_red, no last_failed)
  ```
- **Why it matters:** A gate on a tree with uncommitted files clears the branch's red. A session can fix a file without committing, pass the gate, be refused for the dirt, and discard the fix. Its next clean gate then passes without the red file, and that pass is merge evidence. R34 already says a dirty run is never merge evidence. ADDENDUM 72 section 5 predicts no such gate unless it is named in `owed`.
- **Fix:** In `own_reds`, let a run answer a red only when `not p.get("dirty")`. Apply this to the passing branch and to the `files_passed` subtraction at `:537`. A dirty red should still open one.

- **ID:** L2-2
- **Severity:** minor
- **Location:** `seldon/core/gate_plan.py:979`, used at `:1016-1018` and `:1108`
- **Evidence:**
  ```
  if at is None or not commit or not is_ancestor(commit, main):
      continue

  closure on main          -> due False, waiting
  closure, commit None     -> due True, "main is recorded red on no other"
  closure, commit off main -> due True, same words
  ```
- **Why it matters:** Before this change, any standing closure stopped the re-gate. Now a closure whose commit is missing or no longer on main is skipped and read as "main is not red". The branch's only re-gate can be spent while the closure still applies. This needs a record without a commit or a rewritten main, so it should be rare.
- **Fix:** In `reds_answered`, return `{}` when `main_red(events)` is set and its commit is absent or not an ancestor of `main`.

- **ID:** L2-3
- **Severity:** minor
- **Location:** `seldon/core/completion_gate.py:453-455`
- **Evidence:**
  ```
  merged_finish: (None, '... on `kept_regate` evidence (regate `rg`), and its Stop gate had
  deferred the gate to the merge round, so that evidence is short of the gate that was due (SEL-132 ...)')
  ```
  The planted Stop gate had deferred nothing. It ran the scoped gate and was red.
- **Why it matters:** `ruled_short` has a new cause and its caller still states the old one. The rule also applies to merges recorded before SEL-392, so a held `return_unfiled` task of that kind is refused with a false reason.
- **Fix:** Make `ruled_short` return the cause (`deferred_full`, `deferred`, `scoped_gate_red`) or `None`, and print that cause in `merged_finish`.

## Lens 3: Security and egress

No finding. The span removes two invented-password fallbacks (`init.py:276`, `ontology.py:125`) and adds no network call, dependency or shell string. With no password, both paths ended before a login in the case I ran.

## Lens 4: Tests

- **ID:** L4-1
- **Severity:** minor
- **Location:** `tests/test_a_gate_runs_the_file_its_own_branch_was_last_red_on.py`; `tests/test_sel373_an_amendment_and_a_closing_between_checkouts.py:183`; `tests/test_a_block_on_mains_red_is_regated_when_the_red_files_pass.py`
- **Evidence:** No test in the first file is about a dirty pass. The unreadable-file test in the second covers a taken id, not an amending record. The third tests a *landing* off main, but no *closure* off main or without a commit.
- **Why it matters:** These are the three cases that fail above (L2-1, L1-1, L2-2). The files read as complete for their rulings and are not.
- **Fix:** Add one failing test for each case before its fix.

- **ID:** L4-2
- **Severity:** minor
- **Location:** `tests/test_no_login_is_tried_without_a_password.py:125-129`
- **Evidence:** `assert done.exit_code == 0`, then `assert (tmp_path / "seldon.yaml").is_file()`. The test never sets a password and tries again.
- **Why it matters:** It records the half-finished state as the wanted result and never asks whether the user can get out of it (L6-1).
- **Fix:** Extend it: set the password, run init again, and assert that the database step runs.

## Lens 5: Provenance and evidence

- **ID:** L5-1
- **Severity:** note
- **Location:** `seldon/commands/dispatch_worktree.py:5728`
- **Evidence:**
  ```
  finish = {**fin, GP.R42_FINISH_KEY: {k: record[k] for k in ("answers", "green", "repairs") if k in record}}

  record answered: {'tests/x.py': 'land'}   finish key: {'answers': 'blk', 'green': None}
  ```
- **Why it matters:** A merge made under Amendment 71.1 records `green: None` and no reason. The reason is found only by joining back to the `dispatch_main_red_regated` record.
- **Fix:** Add `"answered"` to that tuple.

- **ID:** L5-2
- **Severity:** note
- **Location:** `seldon/commands/dispatch_worktree.py:5571-5577` and `:5606`
- **Evidence:** `outcome: pass`, `checks: []`, `reason: None`, and the line `its 0 check(s) pass in wt; merging b`
- **Why it matters:** The record of a regate that checked nothing looks like a pass. The merge is still safe, because the round gates it, but a reader of the record cannot tell.
- **Fix:** Record a reason such as `left_to_the_merge_gate` and print it in place of the count.

- **ID:** L5-3
- **Severity:** note
- **Location:** `seldon/commands/gate.py:98-100`
- **Evidence:** With `always.own_red` set and the other two lists empty, `_print_plan` printed `test tests/test_r.py` and no reason for it.
- **Why it matters:** `seldon gate plan` is where a session asks why a file runs.
- **Fix:** Include `always.get("own_red")` in the condition and the line.

## Lens 6: Adopter readiness

- **ID:** L6-1
- **Severity:** major (the trap predates the span; the span rewrote this path and its message)
- **Location:** `seldon/commands/init.py:234`, `:276`, `:335`; `seldon/commands/project.py:95-99`
- **Evidence:**
  ```
  init exit 0
    Warning: Neo4j setup failed: no Neo4j password is set ... set NEO4J_PASSWORD or NEO4J_PASS
    in the environment or in the project's .env
  again exit 1          seldon.yaml already exists. Aborting.
  again --force exit 1  seldon.yaml already exists. Aborting.
  ```
  By reading: `seldon project new` records this init as `changed`, and on a second run reports `init ok, seldon.yaml present`.
- **Why it matters:** A new project has no `.env`; init writes the template itself. A first user with no exported password therefore always lands here. They follow the message, and neither command then creates the database, its indexes or the template's tasks. The only other `CREATE DATABASE` statements are for the ontology master and the replay check.
- **Fix:** Make the database step re-runnable: when `seldon.yaml` exists and its database has not been set up, init does step 6 alone. Exit non-zero when that step failed, and have `project new` report it as `refused`.

- **ID:** L6-2
- **Severity:** note
- **Location:** `README.md` (Install)
- **Evidence:** Install ends at running the test suite. `seldon init` does not appear in the README, and `seldon project new` appears only under "Consumers".
- **Why it matters:** The first ten minutes have no working command for a project of the reader's own.
- **Fix:** Add a three-line first project after Install: credentials, `seldon init`, `seldon go`.

## Lens 7: Brittleness

- **ID:** L7-1
- **Severity:** note
- **Location:** `seldon/core/dispatch.py:3131`, `:3169`
- **Evidence:** `_REFUSED_MODEL = re.compile(rf"(stop_gate_unpassed|session_failed): {models.UNAVAILABLE}: the vendor refused (\S+)")`
- **Why it matters:** This adds another remedy chosen by matching the block's prose. The root cause is that a block stores one sentence, so each new cause needs another pattern. The tests pin writer to reader, which limits drift but does not remove the cause.
- **Fix:** Store `outcome`, `cause` and `subject` as fields beside `block_reason`, and choose the remedy from them. This is the RFC 7807 shape that `held_remedy`'s own docstring cites.

- **ID:** L7-2
- **Severity:** note
- **Location:** `seldon/commands/dispatch_stations.py:737`, `seldon/commands/dispatch.py:3384`
- **Evidence:** Both docstrings still say a session is let go after two rounds "with the same output". `docs/conventions/dispatched_session_protocol.md:99` has the new rule.
- **Why it matters:** Two descriptions of one rule now disagree.
- **Fix:** Point both docstrings at `stations.stop_gate`.

`_before_the_queue` removes a real root cause: two hand-kept copies of one sequence.

## Lens 8: Configuration keys

No finding. The span adds no configuration key. I looked for all 397 key names from `seldon.yaml`, `models/models.lock.yaml` and `models/registry.yaml` as words in `seldon/**/*.py`. Those absent look like data, not settings: model ids, role names, paths and test file names. A name match does not prove the value is used.

## Synthesis

**Executive summary**
1. No blocker; two major findings, one of which predates the span.
2. A gate on a dirty tree clears a branch's own red, so a later clean gate can pass without the red file (L2-1).
3. `seldon init` without a password leaves a project that neither `init` nor `project new` can finish (L6-1).
4. An unreadable pending amendment does not stop a closing, against R18's own words (L1-1).
5. R18's "both directions" does not hold across repositories (L1-2).
6. A closure with no usable commit no longer stops the one re-gate (L2-2).
7. `merged_finish` gives a false reason for the new SEL-392 case (L2-3).
8. The regate with no checks is safe: it yields no evidence, so the merge round must gate.
9. The serial and parallel passes now share one sequence, and the order is kept.
10. The invented Neo4j password is gone from both remaining places in the package.

**Fix first:** L2-1, then L6-1, then L1-1.

**What the suite should add**
- A dirty own pass after a red.
- An unreadable pending record that amends the record being closed.
- A cross-repository amendment followed by a closing.
- A standing closure whose commit is missing or off main.
- The refusal text of `merged_finish` for a red scoped gate.
- Init without a password, then again with one.

**Verdict.** For the changed code, the repository mostly does what its notes claim. The merge path still fails safe: in the cases I ran, a kept branch that was red on its scoped gate got no evidence from its checks and had to be gated again. Three rulings are stated more strongly than the code holds them: AD-034-R31 as amended by 72.1 (dirty passes), AD-033-R18 (unreadable and cross-repository records) and AD-034-R42 as amended by 71.1 (a closure it cannot place). Each needs a small fix at a named line. The README's promise that state is "always consistent" is weakest at the start, where a first `init` can exit 0 with no graph behind it and no supported way to complete it. This verdict rests on reading and small made-up cases, not on the suite or a live graph.
