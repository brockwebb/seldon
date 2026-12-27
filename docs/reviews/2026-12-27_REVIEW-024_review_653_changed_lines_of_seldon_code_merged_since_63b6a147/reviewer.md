# Independent review: change span in `seldon/`, 13 modules

**Suite and lint.** I ran no tests, as instructed. `ruff` is not installed in that interpreter. `python -m pyflakes seldon` printed "imported but unused" messages. The first ten lines were in `cc.py`, `dispatch.py` and `dispatch_worktree.py`, and all of them look like deliberate re-exports. I did not check them against the test's own filter.

## What was run, and what came back

Everything went through `review_run.py`, using made-up data in `/tmp/seldon_span_r9/w1`.

| Module | Call | Result |
|---|---|---|
| all 13 changed modules | each imported alone in a fresh process | all import |
| `seldon/release.py` | `lacking`, `holds` on a throwaway repository | A RESULT-only tip is held by its package release. The earlier release lacks it. With `live=True`, plain ancestry applies. |
| `commands/dispatch.py` | `release_holds_change`, `_stuck_refusals` | `merged` works. `return_unfiled` and `parts_not_in_merge` fail (L2-1). |
| `commands/release.py` | `_arrived`, and `release_ahead` through c20 | False "has held" after a hand rollback (L2-2) |
| `core/event_ref.py`, `commands/events.py` | `_back_ignored`, `cut_over_plan(back=True)`, `cut-over --back --dry-run` | Correct in the plain case, wrong when a later commit quotes the subject (L2-3) |
| `core/completion_gate.py` | `_record_refusal` on `gate_recorded` | The newest line for the commit decides. A missing or failing line is refused. |
| `core/controls.py` | `_first_operand`, `_reads_its_script`, `_signal_reach` | The new option forms are read. Two stdin forms are missed (L3-1). |
| `core/cross_project.py`, `core/returns.py` | `project_root`, `completion_refusal` with and without `raise_unreadable`, `consumer_refusal`, `judge_return` | As documented, except `Kind: filing` (L1-1) |
| `commands/cc.py`, `core/dispatch.py` | `registration_static_failures`, `registration_static_refusal` (which call `static_checks`) | A bad `dispatch:` block gives `dispatch_config_unreadable` |
| `core/stations.py` | `answers_section_reading` with no Answers header | `skip` |
| `commands/dispatch_worktree.py` | `unfiled_block_reason` with a cut ending in a space | Already stripped |

**Stubs.** `judge_return` ran with the graph driver, number allocator, prefix, producer state and reply reading replaced by stand-ins.

**Reviewed by reading only, because they need Neo4j or a live pass:**
- `write_return` past the draft
- `complete_returned`
- `stop_gate`
- `_stuck`
- the real `_back`

## Removed or changed guards

| What the old line guarded | What guards it now |
|---|---|
| `holds`: ancestry of the needed commit itself | `seldon/release.py:500-529`: ancestry of its newest package commit; plain ancestry when live or when there is none |
| `write_return`: `section_refusal` before writing | `seldon/core/returns.py:1072-1075`, through `judge_return` |
| `write_return`: name too long, empty `Nothing to build` | Both now in `judge_return` (`returns.py:933`), still before any write |
| `write_return`: `path.exists()`, filing lock, unlink on refusal | Unchanged, after the draft |
| `registration_static_refusal`: early return on unreadable config or band | `seldon/commands/cc.py:903` and `:913`; still refused |
| `_resolve_one`: `except ValueError` around the consumer's root | Narrowed to `ProjectUnreadable`, the only error `project_root` raises itself (`cross_project.py:165`) |
| `_back`: `_store_ignored` decided whether to commit | `event_ref.py:700` `_back_ignored`; weaker in one case (L2-3) |
| `_back`: `git add` without `-f` refused ignored paths | Nothing refuses now, by design; `paths` holds only the named files |
| `_stuck_refusals`: every c20 hold counted toward the alarm | Counted only when `waits_for` is empty; this hides a real fault (L2-1) |
| `_signal_reach`: skipped one `--` after `-c` | `controls.py:1366` `_first_operand` |
| `_reads_its_script`: any non-option word is a script file | `controls.py:1387`, first operand only |
| Stop gate: every failed row cut to 300 characters | Kept for all rows but `answers`, which is carried whole on purpose |

## Lens 1: scope and invariants

**ID:** L1-1
- **Severity:** minor (the gap predates the change; the new gate claims to close it)
- **Location:** `seldon/core/returns.py:144`, `seldon/core/dispatch.py:2269`
- **Evidence:** `OWNED_HEADERS = ("Status", "Author", HEADER_RETURNS, HEADER_ANSWERS)` leaves out `Kind`. For a filing, `static_checks` returns early and reads only the Kind and Reply headers. Run through `judge_return`:
```
'**Touches:** nothing in `graphs/`; ...'                    -> refused concurrency_undeclared
'**Kind:** filing\n**Touches:** nothing in `graphs/`; ...'  -> accepted
```
- **Why it matters:** The Stop gate passes this section. By reading, registration then refuses it for lacking `Filed by` (`seldon/commands/cc.py`, `unaddressed_refusal`), which is the late refusal AD-036 ADDENDUM 35 set out to end. If the section also sets `Filed by`, the return registers as a filing and is never launched.
- **Fix:** Add `HEADER_KIND` to `OWNED_HEADERS`, and add it to the "may not set" list at `docs/conventions/dispatched_session_protocol.md:120`.

The other amended rulings have enforcing code:
- AD-037-R37 (21.1): `seldon/release.py:517-518`
- AD-037-R37 (22.1): `seldon/commands/dispatch.py:407` and `:507`
- AD-036-R16 (35.1): `seldon/core/returns.py:619` and `:1072`
- AD-034-R41: `seldon/core/completion_gate.py:441`

## Lens 2: correctness

**ID:** L2-1
- **Severity:** major
- **Location:** `seldon/commands/dispatch.py:354`, used at `:386`; silenced at `:424`
- **Evidence:** `_MERGED_OUTCOMES = ("merged", "breaker_tripped_merged")`. The declared single definition is `LANDED_OUTCOMES = ("merged", "return_unfiled", "parts_not_in_merge")` (`seldon/core/stations.py:1864`). Run with the needed change merged and the session's release holding it:
```
finish return_unfiled, task blocked:
   ok False | waits_for ['SEL-212 to merge (blocked)'] | stuck-counted False
   why: seldon's record holds no merge of SEL-212; it is not merged yet, ...
finish return_unfiled, task completed:
   ok False | waits_for None | stuck-counted True
finish parts_not_in_merge, task blocked:
   ok False | waits_for ['SEL-212 to merge (blocked)'] | stuck-counted False
```
- **Why it matters:** A seldon task that merged but owes a return is read as never merged. The consumer's task is held although its release has the change. The outcome list is old, but this change adds the "waiting" state, so the hold no longer alarms while the seldon task stays blocked. After `complete_returned` finishes the task, no `merged` finish is ever written, so the hold cannot clear by itself.
- **Fix:** In `merge_event_of`, test `stations.finish_landed(p)` and delete `_MERGED_OUTCOMES`. `breaker_tripped_merged` is a notification outcome, and the finish event itself says `merged` (`dispatch_worktree.py:3633` and `:3644`). If `parts_not_in_merge` should not count, exclude it by name with the reason, and do not describe the task as unmerged.

**ID:** L2-2
- **Severity:** minor
- **Location:** `seldon/commands/release.py:386`, message at `:415`
- **Evidence:** Any promotion or rollback event after the merge counts as arrival without a containment test. I ran a hand rollback of `current` to a release older than the change, with a consumer pinned to an older one still:
```
waits_for ["this repository's release trial (AD-037-R34): `current` has held 9c0513dd3dc9 since 2026-12-26T14:00:00Z (SEL-212)"]
_arrived with merge record: 2026-12-26 14:00:00 | named by commit: (None, [])
```
- **Why it matters:** `current` never held that commit, so the operator is told something false. The same history gives two answers depending on whether the header names a task or a commit. The hold does count again after the next trial, so it is bounded.
- **Fix:** Apply the "after the merge means it arrived" shortcut only to `EVENT_RELEASE_PROMOTED` events that are not `by: command`. Test every other event with `REL.holds`.

**ID:** L2-3
- **Severity:** minor
- **Location:** `seldon/core/event_ref.py:535`
- **Evidence:** `git log -1 --fixed-strings --grep=<subject>` matches the phrase anywhere in any later message. I used a store tracked despite an ignore rule, then cut over:
```
later commit quotes the subject: False -> _back_ignored: False
later commit quotes the subject: True  -> _back_ignored: True
   plan: copy the ref's blob to seldon_events.jsonl, which git ignores: the file is put back and not committed
```
- **Why it matters:** One later commit that quotes the subject makes `--back` leave a formerly tracked store out of the commit. That is the fault this function was added to fix. The ref still holds the data.
- **Fix:** Identify the cut-over commit by its effect. Walk the matches and take the newest whose own subject line starts with `CUT_OVER_SUBJECT` and whose diff sets `event_store.placement: common_dir`. A commit trailer written by `_forward` would serve future cut-overs.

## Lens 3: security and egress

**ID:** L3-1
- **Severity:** minor (existed before; SEL-332 rewrote this function and kept it)
- **Location:** `seldon/core/controls.py:1378`
- **Evidence:** Long options are assumed to take no value, so their value is read as the script file and stdin is not examined:
```
bash <<< 'pkill node'                        -> refused
bash --rcfile /dev/null <<< 'pkill node'     -> None
zsh --emulate sh <<< 'pkill node'            -> None
echo 'echo ran-from-stdin' | bash --rcfile /dev/null   -> ran-from-stdin
echo 'echo ran-from-stdin' | zsh --emulate sh          -> ran-from-stdin
```
- **Why it matters:** Both shells do run what they read, so a machine-wide `pkill` passes the signal guard in this form.
- **Fix:** Add a small table of long options that take a value (`--rcfile` and `--init-file` for bash, `--emulate` for zsh) and skip the next word for them in `_first_operand`.

The change adds no network call, secret, dependency or deploy file. The consumer's checks run on a temporary copy, and in my run nothing appeared in the consumer's `cc_tasks/`.

## Lens 4: tests

**ID:** L4-1
- **Severity:** major
- **Location:** `tests/test_a_task_held_for_a_release_is_waiting.py:103-111`, `tests/test_a_task_runs_on_a_release_that_holds_its_change.py:231`
- **Evidence:** The fixture's `merge()` writes only `outcome="merged"`. A search of `tests/test_a_task_*` for `return_unfiled` and `parts_not_in_merge` found nothing.
- **Why it matters:** The open-task test proves that a blocked, unmerged task is a wait. It cannot tell that from a blocked, merged one, so L2-1 passes.
- **Fix:** Parametrize the "release holds the merge" test over every member of `stations.LANDED_OUTCOMES`.

**ID:** L4-2
- **Severity:** minor
- **Location:** `tests/test_an_answering_session_hears_what_its_consumer_would_refuse.py` (`REFUSED`), `tests/test_sel331_a_held_tasks_reason_and_evidence.py:185`, `tests/test_sel332_the_signal_guard_reads_past_options.py`
- **Evidence:** `REFUSED` has no `Kind` or `After` row. The cut-over tests have no later commit that quotes the subject. The guard tests have no long option with a value.
- **Why it matters:** L1-1, L2-3 and L3-1 are each one row away from being caught.
- **Fix:** Add those rows.

## Lens 5: provenance and evidence

No new defect. `_record_refusal` now looks up the `gate_recorded` event a merge names, where before it accepted it unread. The stuck alarm now carries c20's refs, release and message. L2-1 also breaks this chain: a recorded merge is reported as "seldon's record holds no merge".

## Lens 6: adopter readiness

**ID:** L6-1
- **Severity:** note (not from this change)
- **Location:** `README.md:154`
- **Evidence:** The README calls `docs/design/seldon_architectural_decisions.md` "the full AD registry". The highest-numbered AD heading I found there is AD-028 (line 494). Later decisions, up to AD-040, exist only as separate files in `docs/design/`.
- **Why it matters:** The dispatcher, returns and release rules this change amends (AD-034, AD-036, AD-037) are not in the document a new reader is sent to.
- **Fix:** Point the README at `docs/design/` and say the registry file stops at AD-028.

**ID:** L6-2
- **Severity:** note (not from this change)
- **Location:** `README.md:15-49`
- **Evidence:** Install goes from `pip install` to the full test suite, then "`seldon go` lists every command".
- **Why it matters:** There is no small working example, such as creating a project and one artifact.
- **Fix:** Add a short example with its expected output, starting from `seldon project new`.

## Lens 7: brittleness

**ID:** L7-1
- **Severity:** minor
- **Location:** `seldon/commands/dispatch.py:354`, against `seldon/core/stations.py:1858-1864`
- **Evidence:** The comment on `LANDED_OUTCOMES` says it is "the one definition" and that four hand-kept copies had already drifted once. `_MERGED_OUTCOMES` is another copy, and it has drifted the same way.
- **Why it matters:** The root cause is a duplicated definition of a state, not a missing case. The known pattern is a single source of truth with derived subsets.
- **Fix:** Import it as in L2-1, and add a test that no other module in `seldon/` declares a tuple of landed outcomes. `completion_gate.MERGED_FINISH_OUTCOMES` is derived from the source and is fine.

**ID:** L7-2
- **Severity:** note
- **Location:** `seldon/core/controls.py:1366`
- **Evidence:** SEL-302, SEL-317, SEL-327 and SEL-332 each added shell spellings to this guard, and L3-1 is one more.
- **Why it matters:** Predicting what a shell will run from its text is an open-ended deny-list.
- **Fix:** Treat an interpreter invocation the parser does not fully recognise as unknown, and refuse it when the line names a signaller. The function already does this for lines that do not parse.

## Lens 8: configuration keys

The diff adds no configuration key. I searched `seldon/` for every key name in `seldon.yaml`. The 18 with no literal match are test-file paths and directory names used as map entries, not settings. This was a name search, so it does not prove that each named key has an effect. Keys in `seldon/domain/*.yaml` with no match are schema vocabulary.

## Synthesis

**Executive summary**
1. No blocker. There are two majors: one defect, and the test gap that hides it.
2. A merged seldon task whose finish says `return_unfiled` or `parts_not_in_merge` is read as not merged.
3. Tasks that need it are held on a release that already has the change, and this change makes that hold silent.
4. The cause is a private copy of a list the code calls "the one definition".
5. The new release-containment rule was correct in each case I ran.
6. The Stop gate now judges the rendered return, but a section that sets `Kind: filing` skips almost every check.
7. A hand rollback of `current` can be reported as `current` holding a change it lacks.
8. `events cut-over --back` can misjudge a tracked store when a later commit quotes the cut-over subject.
9. The signal guard reads the new option forms, but misses stdin scripts behind long options that take a value.
10. Most removed guards have a named successor. The weakened ones are the c20 alarm (L2-1) and the cut-over test (L2-3).

**Fix first**
1. L2-1 with L4-1: use `stations.finish_landed` in `merge_event_of`, and test every landed outcome.
2. L1-1: make `Kind` a header the return's writer owns.
3. L2-3: identify the cut-over commit by its subject line and effect, not by a phrase search.

**What the suite should add**
- Every landed outcome through `release_holds_change`.
- A `Kind` row in the refused-header table.
- A hand rollback after a merge, for both forms of the header.
- A later commit that quotes the cut-over subject.
- `--rcfile` and `--emulate` with a script on stdin.
- A check that landed outcomes are declared in one place only.

**Verdict.** The change mostly does what its amended rulings say. The containment rule, the evidence lookup and the unreadable-consumer distinction behaved as documented in the cases I ran. Two claims are not fully met. AD-037-R37 as amended says a hold is a wait only while the event that ends it is still ahead, but for a merge that owed a return that event has already passed and the hold is silent. AD-036-R16 as amended says the Stop gate judges the return as its consumer will register it, but a `Kind: filing` section gets past it. The database, dispatcher and live Stop-hook paths were read and not run, so this verdict covers them by reading only.
