# Review of the span in `/tmp/seldon_span_r8/change.diff` (snapshot `062e2b8e`)

**What was run.** No suite and no lint, as instructed. I ran two throwaway read-only scripts and one shell line, all with harmless inputs. They probed the guard's pure functions, the block-reason text, and which `seldon.yaml` keys code names. Findings say "probed" where they rest on that; everything else is by reading. The scripts sat in `/tmp/seldon_span_r8/` and were removed. The worktree is clean.

**Scope.** All eight lenses were applied to the changed code. Outside the change I read only README, the `CLAUDE.md` files, `seldon.yaml` and the addenda the change cites. I did not read AD-020 or audit unchanged modules.

## Deletion audit: what each removed or changed guard protected

| Removed or changed | What it guarded | What guards it now |
|---|---|---|
| `merged_finish`: refusal of any evidence short of a passing full gate | A held task completing on a narrow gate | Relaxed on purpose (Amendment 59.1). In its place: `completion_gate.py:361` (record passed), `:422` (ruled short), `:425` (gate ok), `:347` (blocked again), `:436` (return filed). Gaps: L1-1, L1-2 |
| `deferred_full_tier`, `deferred_plan`, `stop_gate_record` in `dispatch_worktree.py` | Merging on evidence short of a deferred gate | Moved. One definition at `completion_gate.py:335`, read at `dispatch_worktree.py:2209` |
| `if not evidence:` in the merge round | Reuse of evidence across attempts | Tightened at `dispatch_worktree.py:2957`: a newer re-gate replaces older evidence |
| `if gate.get("record")` around `full_record` | A stale record surviving a re-gate | Tightened at `dispatch_worktree.py:2911` |
| pytest exit 5 passing for any derived `-m` or `-k` command | An empty test file read as "nothing to run" | Tightened at `gate_plan.py:1791` and `:1853` |
| `load_guard(None)` returning no paths | Nothing (it was permissive) | Tightened: `controls.py:268` and `:300` always add the default list |
| `min(...)` with no default in `_command_reach` | Refused by crashing on `d*/../x` | `controls.py:883` judges the shortened path. The symlink gap is stated in the code |
| `cut_over` requiring a tracked store | Cutting over a file with no history | `event_ref.py:604` still refuses a file that is neither tracked nor ignored |
| `git rm --cached` and the union line, now conditional | Tracked-store housekeeping | `event_ref.py:637` and `:692`. Gap: L2-3 |
| `work_on_main`: state must be `in_progress` | Closing a filing before its work is on main | `returns.py:1025` pairs `blocked` with a last finish of `return_unfiled` only |
| Mean cost for an untimed test file | Budget overrun by unknown files | `gate_budget.py:335`: median, or the configured default |
| `CT.try_limits` called directly | Limits tried for real | `dispatch.py:4970` through the port. Only the test scaffold installs the stand-in |

No removed lock, allow-list or authority test was left without a successor.

## Lens 1: scope and invariants

**L1-1**
- Severity: minor
- Location: `seldon/core/completion_gate.py:446`
- Evidence:
```python
if payload.get("outcome") != RT.RETURN_UNFILED \
        or GP.full_pass_evidence(_dict(payload.get("merge")).get("gate_evidence")):
    return None
```
- Why it matters: Amendment 59.1 (`docs/design/AD-034_ADDENDUM_59_a_merged_task_completes_when_its_return_is_filed.md:59`) says a held task passes when "the task's return is filed", with no exception. The code skips that question for a merge on a full gate. `seldon cc complete` asks separately (`seldon/commands/cc.py:1227`), but the docstring says `seldon task close` and `task update` do not. Such a task can therefore complete with its consumer never answered. Section 5 of the addendum admits this case, so the ruling and its own notes disagree.
- Fix: drop the `full_pass_evidence` clause so the return is asked of every `return_unfiled` finish. Add a full-gate case to `test_the_guard_asks_for_the_return_on_every_way_to_completed`.

**L1-2**
- Severity: minor
- Location: `seldon/core/completion_gate.py:361`
- Evidence: `_record_refusal` branches on `gate_run`, `stop_gate` and `regate`, then returns `None`. `evidence_kind` can also return `gate_recorded` and `ledger_commit`.
- Why it matters: Amendment 59.1 requires that "the record that evidence names is in the store and passed". A `gate_recorded` event is in the store, yet it is never looked up, so a finish naming a missing one is accepted. The docstring excuses only the ledger line.
- Fix: add a `gate_recorded` branch that finds the event by id and refuses when it is absent or holds no passing line. Amend the ruling's text to except `ledger_commit`.

**L1-3**
- Severity: minor
- Location: `seldon/core/event_ref.py:519`
- Evidence: `_store_ignored` is called only by the cut-over code (`:533`, `:603`, `:690`). The other new check, `kept_events.py:150`, acts only on a worktree's store. A search of every `check-ignore` call found none that reports an ignored store on the primary.
- Why it matters: README line 118 promises "a tracked JSONL log", and line 60 a "complete history". A project whose `.gitignore` matches the store has one unpushed copy on one disk. This change carries lines around that state but never tells the operator about it.
- Fix: have `seldon verify` report `event_store_ignored` when placement is `working_tree` and `_store_ignored` is true, naming `seldon events cut-over` as the remedy.

## Lens 2: correctness

**L2-1**
- Severity: major
- Location: `seldon/commands/dispatch_worktree.py:3936`, with `:3857` and `seldon/core/artifacts.py:927`
- Evidence:
```python
return f"{D.BLOCK_REASON_PREFIX}{RT.RETURN_UNFILED} (merged): {detail[:400]}"   # 3857
if refusal != row["reason"]:                                                    # 3936
properties={BLOCK_REASON_PROPERTY: block_reason.strip()}                        # artifacts.py:927
```
Probed with the real refusal wording and a 36-character event id:
```
short (stop_gate evidence)   437 'is recorded for the tree '  REWRITTEN EVERY PASS
short (merge_gate evidence)  437 'is recorded for the tree '  REWRITTEN EVERY PASS
```
- Why it matters: the text is cut at 400 characters and compared unstripped with a stored value that was stripped. When the cut falls after a space, the two never match. Every pass (`poll_interval_s: 300`) then appends another `artifact_updated` event to the permanent log. Amendment 59.1 says "once per change". The `stop_gate` case is the shape the change's own test models (SEL-112).
- Fix: end `unfiled_block_reason` with `detail[:400].rstrip()`, so the function returns exactly what is stored.

**L2-2**
- Severity: minor
- Location: `seldon/commands/dispatch_worktree.py:3924`
- Evidence:
```python
owed = RT.completion_refusal(project_dir, config, task_path, task_id)
if owed:
    refusal = unfiled_block_reason(owed)
```
`completion_refusal` turns the `ValueError` from `cross_project.project_root` (no `seldon.yaml` found) into a refusal string.
- Why it matters: ADDENDUM 59 section 5 and the docstring say a consumer that cannot be read changes nothing. That holds for a connection error. A consumer checkout that is missing or moved overwrites the true block reason with `answers_unresolved: ...`.
- Fix: raise a distinct exception for "consumer not readable" in `returns._resolve_one`. Let `complete_returned` handle it on its existing error path.

**L2-3**
- Severity: note
- Location: `seldon/core/event_ref.py:690`
- Evidence: `_back` calls `_store_ignored` after the cut-over removed the file from HEAD and the index. That function's "HEAD holds no version" test is then always true, so only the ignore rule decides.
- Why it matters: a store that was force-added despite an ignore rule cuts over as tracked but comes back untracked, with no union line. `seldon events cut-over --help` still says `--back` "commits the ref's blob" (`seldon/commands/events.py:483`). The commit message and dry run do disclose it.
- Fix: decide from history (`git log -1 HEAD -- <rel>`), and use `git add -f` when the file was tracked before. Correct the help text for the ignored case.

**L2-4**
- Severity: note
- Location: `seldon/core/gate_budget.py:308`
- Evidence: `scoped_run_costs` walks every event until `left` is empty. Its sibling stops after `WHOLE_RUNS_READ = 10` (`:291`).
- Why it matters: a file that never gets a timing, such as one whose tests are always deselected, keeps `left` non-empty. Every plan then re-reads the order files of every past scoped gate that chose it. I did not measure the cost.
- Fix: bound the number of scoped gates read with a named constant, as the sibling does.

## Lens 3: security and egress

**L3-1**
- Severity: minor
- Location: `seldon/core/controls.py:1478` and `:794`
- Evidence, probed through `signal_refusal`:
```
REFUSED bash -c -- 'pkill -f foo'
passes  bash -c -x 'pkill -f foo'
passes  bash -c -e -- 'pkill -f foo'
passes  sh -c -o pipefail 'killall node'
passes  perl -MPOSIX -e 'setsid; exec @ARGV' -- pkill -f foo
```
With `echo` in place of the signal, `bash -c -x`, `bash -c -e --` and the `perl ... --` form each ran the command.
- Why it matters: the fix handles only a literal `--` directly after `-c`. Shells accept any options there, and perl drops a `--` before its arguments. These are the two places SEL-327 set out to close, and the limits in ADDENDUM 33 section 5 and ADDENDUM 35 section 4 do not list them. This guard exists because a stray `pkill` ended Neo4j.
- Fix: after `-c`, skip every option word (with the value of `-o` or `-O`) and one `--` before taking the script. After `START_LINE`, skip one `--`. Add all four spellings to the SEL-327 test table.

No new network call, secret in code or dependency appears in the change. There is no Dockerfile in the diff.

## Lens 4: tests

**L4-1**
- Severity: minor
- Location: `tests/test_a_merged_task_completes_when_its_return_is_filed.py:195`
- Evidence: the ruled-short test calls `h.act()` once. The "not written again" assertion (`:190`) exists only for the unfiled-return refusal.
- Why it matters: a second call is what would expose L2-1, on the shape this test already builds.
- Fix: call `h.act()` twice and assert the event count is unchanged. Add a unit test that `unfiled_block_reason(x) == unfiled_block_reason(x).strip()` for a cut that lands on a space.

**L4-2**
- Severity: minor
- Location: `tests/test_a_merged_task_completes_when_its_return_is_filed.py:225`
- Evidence: "an unreadable consumer changes nothing" is planted only as a `ConnectionError` from `find_return`.
- Why it matters: the test's name claims more than it proves. The missing-checkout case takes the other path and does change the reason (L2-2).
- Fix: parametrize it with the consumer directory renamed away.

## Lens 5: provenance and evidence

No separate finding. L1-2 is the gap in the evidence chain. The new gate records do name their interpreter, failed-file reading and carried event ids.

## Lens 6: adopter readiness

**L6-1**
- Severity: minor (predates this change)
- Location: `README.md:18` (Install) and `README.md:132`
- Evidence: Install ends with the test suite and "`seldon go` lists every command". `seldon project new` appears only in a status bullet, and `seldon init` not at all.
- Why it matters: a new user can install and test Seldon but is shown no first project, artifact or expected output.
- Fix: add a short "First project" section: `seldon project new <path>`, one artifact command, `seldon go`, and what each prints.

**L6-2**
- Severity: note
- Location: `seldon/core/guard_defaults.yaml:10`
- Evidence: `- ~/.config/factory`, described as "Factory's short-term API keys", ships as a default in every project.
- Why it matters: it names one operator's private project in a tool README line 9 calls domain-agnostic. The entry can only refuse, so it is harmless elsewhere.
- Fix: keep shared defaults generic, and read operator-specific folders from a per-user file that can only add to the list.

## Lens 7: brittleness

**L7-1**
- Severity: note
- Location: `seldon/core/controls.py:1370` (`_signal_reach`) and `:770`
- Evidence: SEL-302, SEL-317, SEL-322 and SEL-327 each add spellings to a text reader of shell. L3-1 shows the latest addition was incomplete at once.
- Why it matters: the root cause is that every session runs as the operator's own user. The code already says a denylist parser of shell "cannot converge" and names an OS-enforced deny as the fix (PL-018).
- Fix: stop adding spellings after L3-1. File the separate-user or sandbox-profile work as the task that closes this class, and keep the parser only as a helpful message.

**L7-2**
- Severity: note
- Location: `seldon/commands/dispatch_worktree.py:3571`, `:4803` and `:4922`
- Evidence: the finish, the merged sweep and the stale sweep each gained a step for an ignored store. For a tree with no kept record, `:4922` prints no remedy.
- Why it matters: these steps treat the symptom of per-worktree stores. AD-040's `common_dir` placement removes the cause.
- Fix: finish the cut-over for projects with ignored stores, using L1-3 to find them. Then retire the carry steps. Until then, name a remedy for the orphan case.

## Lens 8: configuration keys

No unread key found. I checked every key name in `seldon.yaml` for a mention in `seldon/*.py`. The only names absent were test-file paths under `source_readers` and `must_run`, which are data. The new `failed_field` is read at `seldon/core/gate_record.py:288`, and `guard_defaults.yaml` at `controls.py:268`. This was a name search, so it cannot prove that each key has its intended effect.

## Synthesis

### Executive summary

1. No blocker. One major finding, eight minor, five notes.
2. The span mostly tightens guards, and each removed condition has a named successor.
3. The major fault: a held task's block reason can be rewritten on every pass, growing the permanent log without end.
4. Its cause is a one-line mismatch between a truncated string and its stripped copy.
5. The new completion rule is looser than its ruling in two places: returns on full-gate merges, and `gate_recorded` evidence.
6. A missing consumer checkout overwrites the true block reason, against the stated design.
7. The signal guard still passes `bash -c -x '...'` and the recommended start line followed by `--`.
8. An event store that git ignores is now handled at three sites but reported to nobody.
9. The merge round's evidence handling is correct on reading, and its tests exercise real second attempts.
10. New tests are substantive; two stop one step short of the fault beside them.

### Fix first

1. **L2-1:** strip the truncated block reason, with the repeat-pass test from L4-1.
2. **L3-1:** read options after `-c`, and `--` after the start line.
3. **L1-1 with L1-2:** make the completion guard match Amendment 59.1, or amend the ruling.

### What the suite should add

- A second pass over every refusal `complete_returned` can write, asserting no new event.
- A consumer whose checkout is missing, not only one whose graph is down.
- `task close` on a full-gate merge whose return is unfiled.
- A finish naming a `gate_recorded` event the store lacks.
- The four shell spellings in L3-1.
- `cut-over` then `--back` on a store that is both tracked and matched by an ignore rule.

### Verdict

Within this span, the repository largely does what its scope note claims. Merges name the gate of the tip they land, red runs name their failing files, and a merged session's events are no longer deleted with its worktree. Two claims fall short. "Complete history" is not enforced for a project whose store git ignores, and Amendment 59.1's conditions are not all checked by the code that cites it. The signal guard is useful but is not a boundary, as its own comments concede. The one fault that needs prompt repair is the repeating block-reason write, which is a one-line fix.
