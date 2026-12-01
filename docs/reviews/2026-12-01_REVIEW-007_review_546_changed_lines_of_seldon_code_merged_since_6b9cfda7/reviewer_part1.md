# Review: SEL-083 change (`/tmp/snap_k7q2/change.diff`), worktree `goofy-whistling-lerdorf`

**Suite and lint.** I did not run the suite: the dispatching session runs it. `ruff` is not installed here (`command not found: ruff`). `python -m pyflakes` over the six changed files reported two findings, both in old code: `seldon/commands/dispatch.py:3099` and `:3101`, "imported but unused". Plain pyflakes ignores `noqa` comments, so these two may already be excused in the repository's own gate. Neither is in the changed code.

## Removed or changed guards

| Removed or changed line (diff) | What it guarded | What guards it now |
|---|---|---|
| `if running_ids is not None:` before the reservation in `evaluate_queue` | Only the parallel pass reserved disk; the serial views read c12 without it | `seldon/commands/dispatch.py:271-272`. The reservation is now always computed and is passed whenever something runs or is stale. Wider than before, which is intended (F-04). |
| `D.disk_reserved(read_events(project_dir))` with no `live` set, in `evaluate_queue` and `disk_recheck` | Every launch with no `dispatch_finished` reserved its allowance. Conservative: no running session was ever left out. | `seldon/core/dispatch.py:2602` drops any launch outside `live_launches` (`seldon/commands/dispatch.py:223-231`). **Part gap:** the in-place task named in the pass lease (`lease.heartbeat(task=...)`, `seldon/core/dispatch.py:2367-2371`) is not read. See L2-1. |
| `if owner == D.HELD_OWNER_COORDINATOR:` then `continue` (a coordinator's ring was never sent to the operator) | Kept the operator from being paged for lane tasks (ADDENDUM 22) | `seldon/commands/dispatch.py:2262-2263` and `:2272`. The escalated case pages once. Ring 1 is refused at `seldon/core/dispatch.py:1061-1065`, and an escalation ring that can never arrive at `:1066`. Holds. |
| `_resolve(value, cwd)` for file-tool paths in `refusal` and `own_task_refusal` | Expanded `~` and `$HOME`, and returned None for any other `$` (that None was the F-01 hole) | `seldon/core/controls.py:487` and `:557` call `_resolve_literal` (`:220`). `$HOME/...` in a file-tool path is no longer refused. See L3-2. |
| The `cd_next` and `option` logic in `simple_commands` (`pushd +N` read as an option) | Followed `cd` and `pushd` targets | `_stack_move` (`seldon/core/controls.py:285-314`) and `simple_commands` (`:317+`). Stronger for `popd`, `pushd -n`, `+N` and `cd -`. A bare `cd` and a wrapped `builtin cd` or `command cd` are still not followed. See L3-1. |
| `parallel_opt_ins`: any accepted record anchored at AD-037-R9 counted as an opt-in | Opt-in authority | `seldon/core/qc.py:247-252`, which now also requires the parsed baseline line. Stricter. See L1-2. |
| `parallel_findings(…, opted_in: set)`, which raised a finding only when `max_parallel > 1` with no opt-in | Portfolio check | `seldon/core/qc.py:421+`. Stricter. Only tests call it (`tests/test_dispatch_parallel_held.py:53-57`). |
| `reason=f"dispatcher: merged, {refusal[:400]}"` | Block reason text | `seldon/commands/dispatch_worktree.py:2157-2164`. Old-format reasons are still read via `BLOCK_REASON_MERGED_LEGACY` (`seldon/core/dispatch.py:2133`, `:2155`). |

## Lens 1: Scope and invariants

**L1-1**
- **Severity:** major
- **Location:** `seldon/commands/dispatch.py:2767-2773`, `seldon/commands/dispatch.py:1649-1659`, `seldon/core/qc.py:416-417`
- **Evidence:**
  ```
  if configured_max_parallel(config) > PARALLEL_FIRST_MAX:
      return parallel_cap(...) is None          # qc.py:417 -> opted_in False
  ...
  if cfg["max_parallel"] > 1 and not qc.parallel_opted_in(...):   # dispatch.py:1649
      ... return                                                  # the pass launches nothing
  "line": f"opted in (AD-037-R9) at max_parallel: {qc.PARALLEL_FIRST_MAX} until a comparison record ..."
  ```
- **Why it matters:** A project that is opted in but configured at `max_parallel: 3` is told it runs at 2. In fact `_pass` refuses every launch: nothing runs, not even serially. The status line contradicts the dispatcher's behaviour.
- **Fix:** Either clamp the effective `max_parallel` to `parallel_cap(...)` inside `load_dispatch_config`/`_pass` (run at 2 and report the clamp), or keep the refusal and change the `first_max` line to say "refused: no launch until max_parallel ≤ 2 or a comparison record exists". Add a test that runs `_pass` at 3 and asserts what actually launches.

**L1-2**
- **Severity:** major (plausible; consumer registers cannot be read from here)
- **Location:** `seldon/core/qc.py:247-252`, `seldon/core/qc.py:355-359`
- **Evidence:**
  ```
  return {repo for repo, rs in parallel_readings(records).items() if any(r["baseline"] for r in rs)}
  # probe: baseline line wrapped across two lines ->
  parse_baseline_words(line.replace(', p80', '\n  p80'))  -> None
  ```
- **Why it matters:** The new rule is applied to records written before it. The old hold line asked only that the record "states this baseline", not that it carry the exact printed line. Any existing opt-in in a consumer register (for example factory) whose statement paraphrases or wraps the line is now silently revoked, and parallel dispatch there stops. Register statements are `|-` literal blocks, so a wrapped line keeps its newline and the regex misses it.
- **Fix:** Use `\s+` between tokens in `_BASELINE_RE`. Before merge, run `parallel_readings` over every consumer's register and list any record that would lose its opt-in. Record the result in the ADDENDUM rather than letting the hold surface the first time a pass runs.

## Lens 2: Correctness

**L2-1**
- **Severity:** major
- **Location:** `seldon/commands/dispatch.py:223-231`, `seldon/core/dispatch.py:2602-2604`
- **Evidence:**
  ```
  live = {c["artifact_id"] for c in _claims_in_flight(driver, database)}   # state 'in_progress' only
  live |= {lease["body"].get("worktree_task") for lease in D.worktree_leases(...) if lease["alive"]}
  live |= set(running_ids or ())
  # the pass lease's body["task"] (heartbeat, dispatch.py:2371) is not read
  ```
- **Why it matters:** An in-place exclusive session that moves its own task off `in_progress` (a session may complete its own task) is still running and writing. It has no claim and no worktree lease, so its allowance is marked `stale` and reserves nothing. A lane task launched beside it is then admitted against disk that session can still fill: the over-commit SEL-075 existed to prevent. The old store-only reading never released a reservation for a running session.
- **Fix:** In `live_launches`, also add `read_lease(cfg["lease_file"])["task"]` when that lease's holder is alive (the same liveness test as `worktree_holder_alive`). Add a test: an in-place task whose claim is cleared while the pass lease names it still reserves.

**L2-2**
- **Severity:** minor
- **Location:** `seldon/core/qc.py:243`, `seldon/core/qc.py:262-268`
- **Evidence:** `rs.sort(key=lambda x: x["date"])` with `date = str(r.get("date") or "")`. If the first stated reading's date does not parse, `parallel_cap` returns `PARALLEL_FIRST_MAX`.
- **Why it matters:** A record with no date sorts first, its date fails to parse, and the cap is 2 permanently, even when a valid opt-in and comparison exist.
- **Fix:** Exclude readings with an unparseable date from `stated`, and report them in `parallel_findings` as their own finding.

**L2-3**
- **Severity:** minor
- **Location:** `seldon/core/qc.py:362-376`
- **Evidence:** Probe: `parse_baseline_words(line.replace('last 7','last 1'))` is accepted. `days` is never compared with `PARALLEL_BASELINE_DAYS`.
- **Why it matters:** R9 as amended fixes the window at 7 days. A baseline measured over any other window is accepted as the opt-in and as the comparison.
- **Fix:** Have `parse_baseline_words` (or `parallel_opt_ins`) refuse a reading whose `days` is not `PARALLEL_BASELINE_DAYS`, and have `parallel_findings` name it.

## Lens 3: Security and egress (the session guard)

**L3-1**
- **Severity:** major (in code from before this change, but the change rewrote this exact function and chose to keep the gap)
- **Location:** `seldon/core/controls.py:292`, `seldon/core/controls.py:311`
- **Evidence:**
  ```
  'cd && cat GitHub/seldon/.secrets_probe/x'          -> refused False
  'builtin cd ~ && cat GitHub/seldon/.secrets_probe/x' -> refused False
  'command cd ~; cat GitHub/seldon/.secrets_probe/x'   -> refused False
  'cd ~ && cat ...'                                     -> refused True
  ```
- **Why it matters:** A bare `cd` goes to `$HOME` (bash manual). `_stack_move` returns `stay` for it and reads only `words[0]`, so `builtin`, `command` and the other `_WRAPPERS` (`controls.py:128`) hide the move. None of these spellings is in `KNOWN_GAP_SPELLINGS` (`controls.py:119`), so `limits_tried` reports `ok` over a gap the parser can see.
- **Fix:** In `_stack_move`, make a bare `cd` return `("follow", "~")`. Strip leading assignments, wrappers and `builtin` with the same `_program` logic before testing `_STACK_PROGRAMS`. Add `cd_home` and `builtin_cd` to `PLANTED_SPELLINGS` with requests in `planted_requests`.

**L3-2**
- **Severity:** minor
- **Location:** `seldon/core/controls.py:220-231`, `:487`
- **Evidence:** `refusal({'tool_name':'Read','tool_input':{'file_path':'$HOME/GitHub/seldon/.secrets_probe/x'},...})` returns `None`. Before this change, `_resolve` expanded `$HOME` and refused it.
- **Why it matters:** The change swapped one reading of a file-tool path for another instead of checking both. If any file tool, now or later, expands `$HOME`, this reopens a path the guard used to refuse. For a deny list, a wrong guess should refuse, not allow.
- **Fix:** In `refusal` and `own_task_refusal`, refuse when either `_resolve_literal(value)` or `_resolve(value)` hits a guarded root.

## Lens 4: Tests

**L4-1**
- **Severity:** minor
- **Location:** `tests/test_sel083_held_reservation_remedy.py:293-296`
- **Evidence:** `src = inspect.getsource(W._finish_merged_unreturned); assert '"dispatcher: ' not in src ...`
- **Why it matters:** This asserts the source text, not behaviour: it passes for any spelling that avoids that literal and fails on a harmless refactor (contrary to `~/GitHub/CLAUDE.md` §5).
- **Fix:** Drive `_finish_merged_unreturned` with a fake `_block` and assert that the stored reason starts with `D.BLOCK_REASON_PREFIX + RETURN_UNFILED`.

**L4-2**
- **Severity:** minor
- **Location:** `tests/test_sel083_held_reservation_remedy.py:258-268`
- **Evidence:** The `first_max` test checks only `parallel_opted_in` and `parallel_hold`. Nothing runs `_pass` at `max_parallel: 3`.
- **Why it matters:** The test does not cover the contradiction in L1-1: the hold line says "at max_parallel: 2" while the pass launches nothing.
- **Fix:** Add a `_pass` dry-run test at 3 with a valid opt-in, and assert what is launched or refused and the line printed.

**Untested so far:**
- The in-place stale release (L2-1).
- A bare or wrapped `cd` (L3-1).
- `$HOME` in a file-tool path (L3-2).
- A wrapped baseline line, and a non-7-day window (L1-2, L2-3).
- A lane task blocked with a reason that lacks the `dispatcher: ` prefix while its coordinator is down. It never escalates (`dispatch.py:2263`), and no test states that this is intended.

## Lens 5: Provenance and evidence

**L5-1**
- **Severity:** minor
- **Location:** `seldon/core/qc.py:255-275`, `seldon/core/qc.py:362-376`
- **Evidence:** The baseline is parsed from the record's free text and is never compared with `parallel_baseline(read_events(...))` at or near the record's date. The "comparison" is any second stated reading dated 7 or more days after the first.
- **Why it matters:** The opt-in and the comparison are format checks. A record can state numbers the event store never produced, or restate the opt-in's own pre-parallel window, and still lift the cap. Nothing traces the record back to a measurement.
- **Fix:** Have the opt-in and comparison carry a reference to the measuring event (for example an `event_id` of a recorded `parallel_baseline` reading). Have `parallel_cap` require that the comparison's window starts after the opt-in's date.

**L5-2**
- **Severity:** note
- **Location:** `scripts/sel083_measure_read_events.py:25`
- **Evidence:** `store = project / "seldon_events.jsonl"`
- **Why it matters:** The script hardcodes the store name that SEL-081 pinned as `events.EVENTS_FILENAME`.
- **Fix:** Use `from seldon.core.events import EVENTS_FILENAME`.

## Lens 6: Adopter readiness

Nothing new. The one new config key is documented in place at `seldon.yaml:369-374`.

## Lens 7: Brittleness

**L7-1**
- **Severity:** minor (structural)
- **Location:** `seldon/core/dispatch.py:2133`, `:2148-2160`
- **Evidence:** `held_remedy` strips `BLOCK_REASON_PREFIX`, then matches `startswith` against outcome words plus a legacy `"merged, "` prefix.
- **Why it matters:** The root cause is that the outcome is encoded inside the free-text `block_reason`. Every new writer, and every legacy format, needs another `startswith` branch. This change already needed one. The docstring cites RFC 7807 `type` but then refuses the separate field RFC 7807 actually uses.
- **Fix:** Store a structured `block_outcome` property beside `block_reason` at `_block` (`seldon/commands/dispatch.py:2675`). Read it in `held_remedy` and in the escalation test at `dispatch.py:2263`, and fall back to prefix parsing only for blocks written before the field existed.

**L7-2**
- **Severity:** note
- **Location:** `seldon/core/controls.py:285-363`
- **Evidence:** This is the third review in a row (SEL-070, SEL-073, SEL-080) to add parser spellings, and L3-1 finds the next one.
- **Why it matters:** The root cause is a user-space parser standing in for complete mediation (Saltzer and Schroeder 1975), as the in-code `KLUDGE` already says.
- **Fix:** PL-018, an OS-enforced read deny (the sandbox's `denyRead`). Until it lands, every spelling the parser is known to miss belongs in `KNOWN_GAP_SPELLINGS`.

## Lens 8: Configuration keys

The one new key, `dispatch.held_coordinator_escalate_ring` (`seldon.yaml:374`), is read and validated at `seldon/core/dispatch.py:1061-1069` and used at `seldon/commands/dispatch.py:2261`. No declared key in the diff is left unread.

## Synthesis

**Executive summary**
1. SEL-083 changes five things: disk reservation in every evaluation and on recheck, coordinator escalation of held tasks, the remedy for unfiled-return blocks, the R9 baseline and cap, and the guard's stack moves and literal file paths.
2. Escalation is well validated: ring 1 and an unreachable ring are refused at load.
3. The unfiled-return remedy is correct, and old-format reasons are still read.
4. The live-set reservation is right in principle (reconcile against what is observed), but it misses the in-place task named in the pass lease (L2-1).
5. That gap can admit a lane launch against disk a running exclusive session can still fill.
6. The R9 cap hold says "runs at 2" while the dispatcher launches nothing (L1-1).
7. The baseline-line rule is strict and retroactive, so it can silently revoke existing consumer opt-ins (L1-2).
8. The guard rewrite fixes four stack spellings but keeps a bare `cd` and wrapper-prefixed `cd` as unreported bypasses (L3-1).
9. It also drops `$HOME` handling for file-tool paths instead of checking both readings (L3-2).
10. Provenance of the opt-in and comparison is a text-format check, not a trace to a measurement (L5-1).

**Fix first**
1. L2-1: add the pass lease's live `task` to `live_launches`.
2. L1-1: make the `first_max` hold and `_pass` agree (clamp to 2, or say "refused").
3. L3-1: follow a bare `cd` to `~`, strip wrappers and `builtin` in `_stack_move`, and plant both spellings as controls.

**What the suite should add**
- An in-place task whose claim was cleared still reserves while the pass lease names it.
- `_pass` at `max_parallel: 3` with a valid opt-in, asserting what launches and what is printed.
- Planted `cd` (bare), `builtin cd` and `command cd` controls.
- A `$HOME` file-tool path is refused.
- A wrapped baseline line, and a non-7-day window.
- A dry run of `parallel_readings` over each consumer register before merge.
- A behaviour test replacing the `inspect.getsource` test.

**Verdict.** The change mostly does what its notes claim. Escalation, the remedy and the stack-move parsing hold under the cases I probed. Two claims are not met as written:
- "A launch the pass does not see is stale" (F-05) releases a reservation for a session that is still running, the in-place task named only in the pass lease.
- "Opted in at max_parallel: 2" (F-06) is printed while the dispatcher launches nothing.

The guard is still a deny list with a bypass it can see and does not report. The R9 checks verify that text has the right format, not that it was measured.
