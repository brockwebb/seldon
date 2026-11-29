# RESULT: SEL-065, seven open filings about the dispatcher's launches, merges and stations, answered

**Task:** `cc_tasks/2026-11-29_SEL-065_seven_open_filings_about_the_dispatchers_launches_merges_and_stations_are_answered.md`
(`f7334e26`). **Branch:** `worktree-melodic-cooking-quilt`. Not merged and not completed: the dispatcher does both.
**Addenda to the task:** none found (glob `*seven_open_filings_about_the_dispatchers*ADDENDUM*.md`, 2026-11-29).
Recall used: none

## What was done

| Filing | Answer | Where |
|---|---|---|
| factory `009d7ff2` (a date premise holds its task forever) | Built. A launch premise that does not hold yet is a wait: `premise_waiting`, once per episode, no Issue, no stuck streak, run again every pass, and the task launches on the first pass where it holds. `dispatch status` shows `waiting : <task> until 2026-12-05`. c13 releases a task held by an Issue filed before the ruling for such a premise (SEL-061's `0e13405d`). | AD-038 ADDENDUM 18, amends AD-038-R27 |
| factory `294f6326` item 1 (a return launches before its answer merges) | Built. A return written while its answering task is not `completed` or `verified` also carries `<producer>:<id8>` in `**After:**`. | AD-036 ADDENDUM 18, AD-036-R35 |
| factory `294f6326` item 2 (a session that pulled the andon was merged and completed) | Built. The cause was that `seldon dispatch stop` wrote to the worktree's own store, and the finish read only the primary's. Now `stop` (and `huddle`) write to the primary's store from a worktree. The finish reads andon stops from both the primary's store and the branch's committed store, and blocks the task `session_stopped` with the stop's reason, so `redrive` can run it. | AD-037 ADDENDUM 07, AD-037-R25 |
| factory `b251a249` (`## Part A` alone is not found; the Stop gate passes zero checks) | Built. A Part name alone on its heading line is a Part heading. Registration refuses `parts_section_missing` when a declared Part has no section and the file has checks no Part section owns. The Stop gate fails on the same condition and names the checks. | AD-037 ADDENDUM 07, AD-037-R24 |
| factory `bd6d853d` (`.nan`, `.inf` pass the positive-number check) | Built. `math.isfinite` is checked first, with the same `StationsConfigError`. No ruling needed. | `stations.load_stations_config` |
| factory `5cf5bdaf` items 2 and 3 (nothing says a station holds parallel dispatch) | Built. `dispatch status` prints `parallel : held by the station(s) not live: worktree (...)`. Once every station is live it says an opt-in record written now takes effect. The pass's `parallel_not_opted_in` refusal carries `held_by` and `stations_not_live`. | `commands/dispatch.parallel_hold` |
| factory `5cf5bdaf` item 1 (what makes the worktree station live) | Filed, not run. The comment's reason (the worktree's store) no longer holds: AD-038-R4 and now R25 send session records to the primary. What is missing is that the parallel supervisor `_supervise` passes no `inspector`, `inspect_every_s` or `on_reap` to `_run`, as the serial worktree launch does. | SEL-068 (`0862d1d4`), After SEL-065 |
| factory `29aca810` item 1 (strays found while the session can act) | Already answered by AD-038-R37 (SEL-052, merged 2026-11-27T03:35Z). All seven `uncommitted_changes` events FAC-61 counted (the last at 2026-11-26T22:55Z) predate it. Nothing new built. | AD-038-R37 |
| factory `29aca810` item 2 (the session's own task file, refused at the tool) | Built. The PreToolUse gate refuses an `Edit`, `Write` or `MultiEdit` that would change the spec region `spec_modified` hashes. A Findings append below the spec, the RESULT and every other file go through. Addenda are not guarded: the merge does not refuse changes to them, so guarding them would be a rule no decision holds. | AD-038 ADDENDUM 18, AD-038-R48 |
| factory `29aca810` item 3 (a red re-gate that is main's) | Ruling, no code. A `regate_red` whose merge recorded `main_red` is redriven once a later scheduled run is green, and never a second time. | AD-034 ADDENDUM 16, AD-034-R42 |
| factory `12dc162d` (protected paths in every lane) | Ruling, no code. `dispatch.protected_paths` uses git `wildmatch` patterns and is refused at the merge as `protected_path_written`. | AD-038 ADDENDUM 18, AD-038-R49 |

The two rulings left unbuilt (R42 and R49) follow the task's rule: a fix that needs a decision none held gets an
addendum and a record, and is not built here. Each names the red test its follow-up task starts from.

### Decisions taken on the grounding (L4), for the operator to override

1. **Which premises wait.** Every `| at: launch` premise whose check runs and fails waits, not only dated ones. The
   author marked it as meant to hold later. A premise with no `at:` is still a factual check with its Issue, and an
   unrunnable launch premise is still a defect. No ceiling was built. A wait stays visible in `status` with its date.
2. **The Part refusal is narrow.** Across six repositories, 54 of 456 November task files with a valid Parts header
   have a declared Part with no section. 11 of them have the bare heading. Most of the other 43 name their Parts in
   prose and have no check (`/tmp/sel065/parts_scan.py`). So the refusal fires only on checks no section owns, not on
   every missing section.
3. **The andon, not every stop.** R25 reads `kind: andon` stops only. Station `line` stops already fail the Stop gate
   through their checks, and their branches keep the `stop_gate_unpassed` regate path.
4. **The tool guard reads the spec region, not the whole file**, because the merge allows a findings append.

### Evidence

- **Red first.** The 32 new tests (`tests/test_sel065_seven_filings.py`) were run on a `git archive HEAD` copy of the
  base tree (`/tmp/sel065/base`, `537bb2e`): 31 failed and 1 passed. The one that passed guards the heading forms
  that already worked. On the branch: 32 passed.
- **Two assertions moved.** `tests/test_sel040_addendum_files_and_launch_premises.py` asserted R27's old reading (a
  false launch premise is `premise_false`). It now asserts R47's (`premise_waiting`). That suite passes (18 passed).
- **Neighbouring suites** (sel040, sel042, sel052 returns and stop-gate dirt, sel054, sel058, friction001/002,
  disp001r, parallel_held, premises, sel013r, station001): 151 passed before the sel040 change, 2 failed (the two
  above).
- **Register:** seven pending records (AD-038-R48, R49, AD-037-R24, R25, AD-036-R35, AD-034-R42, and the amendment
  of AD-038-R27); `seldon decision check`: `register: clean`. The dispatcher numbers them at the merge.
- **The gate:** `seldon gate run` (full tier: seven code paths unmatched by slices) on tree `670191b4`, record `8b3ab882`: 3,850 passed, 8 skipped, 4 failed in 4,127 s. (1, 2) `test_dispatch_serial_transcript.py`, both params: the launch record gained an empty `"waiting": []`. Fixed in `15a3991` (the key is written only when a premise waits), and it now passes. (3) `test_friction001_mcp_head.py::test_the_mutating_tool_runs_the_checkouts_current_code` passes when re-run (load). (4) `test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid` (`main_kept_moving` after 3 attempts) also fails alone on the base tree `537bb2e` (1 failed, 79 s), so it is on main and not this branch's. SEL-049 and SEL-060 recorded it as load-sensitive, and it is now red alone too. The three re-run files plus the new suite: 38 passed, 1 failed (4). The full gate was not re-run after `15a3991`, which changes one dict key. The merge round runs its own gate, and (4) will be red there too unless main fixes it

### Not done or not verified

- **Issue `0e13405d` is still open.** The fix stops it holding SEL-061, but only once this branch is on main.
  Resolving it now would let main's current code file a new Issue on its next pass. Session start keeps printing it
  CRITICAL until it is resolved. After SEL-065 merges, run this in a shell in the seldon primary checkout:
  `seldon issue update 0e13405d-9dcb-40ae-988a-7cefd1ebcfc2 --state resolved --resolution-notes "AD-038-R47 (SEL-065, factory 009d7ff2): the premise is a wait, not a factual error; c13 no longer holds SEL-061"`
- **The `parts_section_missing` refusal applies only where the Parts gate applies** (`qc.parts_baseline`), the same
  place as `parts_undeclared`. A project without a baseline is caught by the Stop gate, not at registration.
- **The tool guard does not read Bash writes** (`sed -i` on the task file). This is the guard's denylist limit, and
  PL-018 holds the OS-enforced form.
- **Rule numbers.** SEL-066 and SEL-067 are open in this repository and may also take AD-038 rule numbers. If one of
  them merges first with R47 to R49, the merge's numbering of records keeps the register's ids distinct, but the
  addendum's labels would need an erratum.
- **Spend:** 316k tokens (input, cache writes and output) at the RESULT, read by `stations.session_tokens` from this session's dispatch log, against the 1.0M estimate; 33.1M cache reads are not counted.

## Returns filed

One return to factory: `factory/cc_tasks/2026-11-29_FAC-93_seven_open_filings_about_the_dispatcher_s_launches_merges_and_stations.md`
(task `ee4020a0`). It was filed with `seldon cc return <this task> --answers seldon:<filing stem>` once per filing.
The first call wrote and registered it, and each later call closed its filing against it. All seven filings
(`009d7ff2`, `294f6326`, `b251a249`, `bd6d853d`, `5cf5bdaf`, `29aca810`, `12dc162d`) read `completed` in seldon's
graph. The return's `After:` is `2026-11-29_FAC-92_..., seldon:f7334e26`, which is AD-036-R35 working on its own
return.

## For the consumer

Seven filings from factory are answered. Each is closed by the return below, and the table above says what answered
each.

### For factory

**Spend:** est. 0.2M agent tokens. Basis: reading what landed and two config checks, no code in factory.
**Network:** none

SEL-065 answered seven factory filings: `009d7ff2`, `294f6326`, `b251a249`, `bd6d853d`, `5cf5bdaf`, `29aca810` and
`12dc162d`. This return waits on SEL-065 itself (`seldon:f7334e26`, AD-036-R35), so it launches only once that work is
on seldon's main.

0. Check that SEL-065 is merged: `seldon/core/stations.py` on seldon's main has `REFUSED_PREMISE_WAITING`. If it does
   not, stop and write the RESULT saying so.
1. **009d7ff2:** a `| at: launch` premise that does not hold yet now waits (`premise_waiting`, no Issue), and
   `seldon dispatch status` shows `until <date>`. factory's queue needs no change. Note in the coordinator's lessons
   that a dated wait no longer files an Issue. Issue `0e13405d` in seldon's graph is seldon's to resolve (a recipe is
   in SEL-065's RESULT).
2. **294f6326:** (1) A return filed while its answering task is open now waits on that task, so stop adding
   `seldon task wait-on` by hand. (2) An andon from a worktree session reaches the primary, and that task is blocked
   `session_stopped`, never merged.
3. **b251a249:** `## Part A` alone is now a Part heading. A declared Part with checks no section owns is refused at
   registration (`parts_section_missing`) where the Parts gate applies. factory's CLAUDE.md line asking drafts to
   confirm `section_found: True` can stay or go; registration now catches the case.
4. **bd6d853d:** `load_stations_config` refuses `.nan` and `.inf`, so FAC-82 F-08's reader is covered by it.
5. **5cf5bdaf:** `seldon dispatch status` names the station holding parallel dispatch (`worktree`). SEL-068 makes it
   live. When the line says an opt-in record would take effect, the opt-in record is factory's to measure and write
   (AD-037-R9's demand condition).
6. **29aca810:** item 1 was AD-038-R37, already live since 2026-11-27. Item 2 is built (AD-038-R48). Item 3 is ruled
   (AD-034-R42) and not built. Keep its `filing` disposition in `scripts/lessons.yaml`, citing AD-034 ADDENDUM 16.
7. **12dc162d:** ruled (AD-038-R49, `dispatch.protected_paths`) and not built. FAC-71's tick-side guard stays
   factory's only protection until a seldon task builds it. Keep DN-004 ADDENDUM 03 "What it does not close" open.

Write the RESULT with what was checked and what was changed in factory.
