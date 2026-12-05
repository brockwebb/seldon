# Review: change_one.diff (19 files under `seldon/`, SEL-130 to SEL-137)

**Suite and lint.** I did not run the suite, as the brief instructed; the dispatching session runs it. `python -m pyflakes` over the 19 changed files reports three messages: `seldon/commands/cc.py:1044` and `seldon/commands/dispatch.py:3676`, `:3678`. All three are F401 on lines that already carry `# noqa: E402,F401`, and none is in the diff. `ruff` is not installed. The import probes passed for `completion_gate`, `optimistic`, `edge_writes`, `filing_look` and `stations`, so the new imports of `stations` from those modules are not circular.

**Orientation.** I read `CLAUDE.md`, `~/GitHub/CLAUDE.md`, `docs/design/AD-036_ADDENDUM_25_the_gate_acts_where_a_note_is_written.md` (R43 to R47) and `docs/design/AD-029_ADDENDUM_plan_items.md` (R1).

## Removed or changed guards, and what guards each now

| Diff line (old) | What it guarded | What guards it in the snapshot |
|---|---|---|
| `core/dispatch.py` `c["c14"] = {"unverified":…, "ok": False}` | Stopped the launch of a task whose governing note had no passing verdict. It also failed closed when the gate could not be evaluated. | **Nothing guards the launch.** This is intended by R44. Registration still refuses a gate it cannot evaluate (`seldon/commands/cc.py:1554`). The commit hook still guards a non-draft commit (R43). The gap this leaves is L1-1. |
| `first_refusal_reason` branch for `governing_unverified` | The reason a task was held. | Gone along with c14. The reason name stays in the alarm list at `seldon/core/dispatch.py:950`. |
| `_refusal_lines` lines for `governing_unverified` | Display only. | Replaced by the "listed (not a hold)" line at `seldon/commands/dispatch.py:975`. |
| `governing_unverified` docstring: "fails closed" | A launch when the verdict is unknown. | Nothing. It now returns one row that holds nothing (`seldon/core/dispatch.py:3391`). |
| `verdict_work.load_settings` `enabled` default `True` | The dispatcher filed verdict work by itself and escalated to a person. | Now opt-in only (`seldon/core/verdict_work.py:52`). By default the escalation never rings. Intended by R45. |
| `_c14_notes` check of `c14.ok` | Which notes get verdict work. | Now the presence of `row["governing_unverified"]` (`seldon/core/verdict_work.py:148`). |
| `_read_egress` `except OSError` around opening the log | A missing reading recorded as a row. | Widened to `except Exception` (`seldon/commands/dispatch.py:3122`). The failure is still recorded, but no code reads that record (L3-1). |
| `_file_return_at_merge` `except RT.ReturnError` | Narrowed the case where a filed return still left the task `return_unfiled`. | Widened to `except Exception` (`seldon/commands/dispatch_worktree.py:2935`). A failure to read the return itself is still refused by the outer handler. |
| `sweep`: `outcome == "merged"` | A worktree was removed only after a clean merge. | Now any landed outcome (`finish_landed`). Still guarded by `_live_trees` (`:3488`) and `_why_it_stays` (`:3500`). Untracked files of a blocked `parts_not_in_merge` tree are now discarded (named in the record). The rule that keeps a redriven task's tree when it holds untracked files (`TERMINAL_KEPT_STATES` in `sweep_stale_kept`) no longer reaches these trees (L2-6). |
| `sweep_stale_kept`: `outcome == "merged"` | Which trees the stale sweep may remove, including deleting their branches. | Narrower than before: landed trees are excluded (`:3564`). This is more conservative. |
| `optimistic.LANDED_OUTCOMES` | A kept branch holding its paths against other rounds. | Now includes `parts_not_in_merge` (`seldon/core/optimistic.py:88`). Correct, because that branch is on main. |
| `edge_writes.measured_writes` outcome check | Which finishes are measured from their fast-forward. | `finish_landed` (`seldon/core/edge_writes.py:101`). |
| `completion_gate.MERGED_FINISH_OUTCOMES` literal | Which merges R41 accepts as completed. | Same two-member set, now derived (`seldon/core/completion_gate.py:54`). Still a hand-written subset. |
| `pass_parallel` `if not reviewed: … return` | Launching a row that failed premise review. | `_review_and_replan` returns only rows reviewed `"ok"`. The early return is now at `seldon/commands/dispatch_worktree.py:369`. Otherwise the "nothing launched" branch returns at about `:397`. Still guarded. |
| `find_return` `len(hits) > 1` problem | Two return files for one task. | Still guarded for live files (`seldon/core/returns.py:373`). Superseded files are excluded first. |
| `stop_gate` `if dirt:` failure row | A dirty session tree. | Still guarded, now split: `unnamed` (`seldon/core/stations.py:1824`) plus per-check rows. Judged on the last reading. |
| `numbering.graph_holders` description used only for tasks with no file | Number holders. | Widened: a file whose name carries no token now holds by its description (`seldon/core/numbering.py:138`). Nothing removed. |
| `gate_evidence` | Merge evidence. | Tightened (SEL-132). Nothing removed. |

---

## Lens 1: Scope and invariants

- **ID:** L1-1
- **Severity:** major
- **Location:** `seldon/commands/cc.py:1527-1531`, `seldon/core/dispatch.py:3316-3318`, `seldon/core/governing_commit.py:111`
- **Evidence:** `# task; since SEL-130 (AD-036-R44) nothing holds the task, and the note is listed until it passes (R45).` and `out["governing_unverified"] = unverified` (no criterion).
- **Why it matters:** R43 says nothing loosens what a new design note must carry, and its stated reason is that "the gate acts where a design is made". But registration with `--allow-untracked` still commits a new note that FAILs as a `draft:`, and the task registered with it now launches at once. That task implements the unverified design. R44's reason ("a citing task designs nothing under the note") holds for tasks that merely cite a committed note. It does not hold for the task that brings in its own new note. So a design and its implementation can both reach main with no look ever passing. The operator's warning, "don't swing the pendulum too far back", is exactly this.
- **Fix:** Bring back a hold that is narrow to this case. Hold the task whose own registration committed a draft note (the `pending` notes recorded on its `artifact_created`) until that note passes. Keep R44 for every other citing task. Record this as an amendment to R44 that names the case.

- **ID:** L1-2
- **Severity:** minor
- **Location:** `seldon/core/filing_look.py:234-252`, `seldon/commands/cc.py:1817-1821`
- **Evidence:** The look runs after the artifact is created and the task file is committed. `unanswered` reads `says_why` only from the base file, `source_file`.
- **Why it matters:** R47 asks the filer to add a `**Prior art:**` line after seeing hits. The hits are printed only once the spec is already committed. A dispatched session may not edit the spec region (AD-038-R48), and an addendum's line is never read. So a task listed in the backlog can only leave the list by closing.
- **Fix:** Pick one remedy. Either run the look before anything is created (beside recall), or have `unanswered` also read the task's registered addenda for the line.

- **ID:** L1-3
- **Severity:** minor
- **Location:** `seldon/core/prior_art.py:2600-2603`
- **Evidence:** `if not member and rel in base: continue` / `row = judge_path(s, rel, have) if member else judge(...)`
- **Why it matters:** Two definitions of "unverified" now disagree. On this repository, `gate_status` over all notes reports 0 failures, while `unverified_notes` reports 12 families. Eight of those have their base in the R4 baseline; they are listed through addenda the baseline never named, because addenda were exempt when it was cut. `seldon go` will show this backlog every session.
- **Fix:** Decide in one place whether a grandfathered base's addenda are judged. Make `gate_status` and `unverified_notes` share one predicate, and add a test that both return the same set.

## Lens 2: Correctness

- **ID:** L2-1
- **Severity:** major
- **Location:** `seldon/core/filing.py:311-321`
- **Evidence:** `MATCH (t:Artifact:ResearchTask) WHERE t.source_file IS NOT NULL AND t.source_file <> $own AND NOT coalesce(t.state,'') IN $free`. Holders are not filtered on `task_kind`.
- **Why it matters:** The comment at `seldon/commands/cc.py:1594` says "A filing names no plan item of its own (its headers are not read, AD-036-R17)". But a filing whose header quotes `**Plan:** factory:…#W3` is still read as the holder of that item. It then refuses the real task filed to answer it with `plan_item_taken`, and the filing can only be closed by that answer.
- **Fix:** Exclude `coalesce(t.task_kind,'task') = 'filing'` from the holder query. Add a test with a filing that carries a `**Plan:**` line.

- **ID:** L2-2
- **Severity:** minor
- **Location:** `seldon/core/filing_look.py:53`
- **Evidence:** `_WHY_RE = …r"[^*]*:\*\*\s*\S"`. A probe of `says_why('**Prior art:**\nnext')` returns `True`. `**Prior artifacts:**` also matches.
- **Why it matters:** An empty `**Prior art:**` line followed by any text counts as saying why, so the R47 listing can be cleared without a reason. The docstring promises a "non-empty … line".
- **Fix:** Use `[ \t]*\S` instead of `\s*\S`, and anchor the label (`Prior art(?:\s*\([^)]*\))?:`).

- **ID:** L2-3
- **Severity:** minor
- **Location:** `seldon/commands/cc.py:1817-1821`, `seldon/core/filing_look.py:215`
- **Evidence:** The calls `look_mod.look(...)` and `look_mod.record(...)` are not guarded. `graphs_to_search` calls `pa.library_plan`, which raises `PriorArtError` when two graphs share a name. `record` calls `append_event`, which can time out on the store lock.
- **Why it matters:** R47 says the look refuses nothing. Here an exception raised after the artifact exists, but before `_commit_registration_lines`, leaves a graph node with uncommitted store lines. The dispatcher then refuses every task on c7. The cadence path also unlinks the file, which leaves an orphaned node.
- **Fix:** Wrap the look and its record in a handler that renders `Library: the look failed (…)` and records the error in the payload. Move the `library_plan` validation before artifact creation, next to `look_mod.settings`.

- **ID:** L2-4
- **Severity:** minor
- **Location:** `seldon/commands/dispatch.py:1064`, `:2457-2467`; `seldon/core/dispatch.py:2388`
- **Evidence:** `_record_outcome(..., "lease_held", ...)` is written by a process that does not hold the lease. `write_last_pass` uses a fixed `path.with_suffix(".tmp")`. The `unless_recorded_since` check is `prior >= since: return`.
- **Why it matters:** Before this change, only the lease holder wrote the last-pass record. Now refused, stopped and lease-held passes write it too, with an unlocked read-modify-write and a shared temporary file. A manual or MCP `dispatch once` during a pass can do three things:
  - lose the holder's evaluation fields;
  - make one writer's `os.replace` fail with `FileNotFoundError`;
  - trip the holder's `unless_recorded_since`, so its `own_code_merged` or `database_unavailable` outcome is dropped.
- **Fix:** Keep the record single-writer. Store a non-holder's outcome in a separate field keyed by pid, or take the filing or lease lock around the read-modify-write. Use `tempfile.mkstemp` in the same directory for the temporary file. Compare `unless_recorded_since` against an outcome this pid wrote (record the pid with the outcome).

- **ID:** L2-5
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:373`, `seldon/commands/dispatch.py:2082`
- **Evidence:** Both passes print `nothing launched: every … has a false premise`, even when `outcome == premise_waiting`.
- **Why it matters:** The log line contradicts the record's `outcome` field. A reader of the log looks for an Issue that does not exist.
- **Fix:** Build the line from `_premise_outcome(refusals)`.

- **ID:** L2-6
- **Severity:** note
- **Location:** `seldon/commands/dispatch_worktree.py:3484-3510`
- **Evidence:** A `parts_not_in_merge` finish now enters the merged sweep. `_why_it_stays` does not consider untracked files.
- **Why it matters:** Such a task is blocked and will be redriven. The stale sweep's rule "In a redriven task's tree an untracked file keeps the tree" no longer applies to it. Any untracked work toward the missing Part is removed. It is named in `discarded_untracked`, so it is recorded, but it is deleted.
- **Fix:** In `sweep`, keep a `parts_not_in_merge` tree that holds untracked files, as the stale sweep does for redriven tasks.

- **ID:** L2-7
- **Severity:** note
- **Location:** `seldon/core/filing_look.py:283-285`, and the worker iterating `tool.libs`
- **Evidence:** The worker searches every `plan["search"]` graph. The parent computes `names` with unserved graphs filtered out. `rows[0]["receipt"]["row_id"]` is read without a guard, although `prior_art.py:955` guards the same access.
- **Why it matters:** The dropped-graph accounting covers a different set than the set searched. One row without a receipt crashes the worker, which loses every graph after it.
- **Fix:** Pass `names` to the worker (`Libraries(s, graphs=names)`). Guard the receipt access as line 955 does.

## Lens 3: Security and egress

- **ID:** L3-1
- **Severity:** minor
- **Location:** `seldon/commands/dispatch.py:3122-3128`
- **Evidence:** `except Exception as exc:` → `_emit(… EVENT_NETWORK_READ_FAILED …)`. Grepping `seldon/`, the event is written and appears in `sync.py`'s audit list, and nothing else reads it. `network_outside_header` has no reader either.
- **Why it matters:** The widened catch turns any defect in the egress reader, including programming errors, into a row that no status view, alarm or merge check ever shows. The egress audit can stop working with no sign.
- **Fix:** Surface `network_read_failed` and `network_outside_header` counts in `seldon dispatch status` and `seldon go`, as the held alarm does. Narrow the catch to the error classes the docstring names (`StoreLockTimeout`, `OSError`, `json.JSONDecodeError`) and let anything else raise after the exit is returned.

- **ID:** L3-2
- **Severity:** note
- **Location:** `seldon/core/filing.py:321-324`
- **Evidence:** `p = Path(project_dir) / f`, with `f` taken from the graph's `source_file` without validation.
- **Why it matters:** An absolute path or a `..` in `source_file` makes registration read the first 4,000 characters of a file outside the project. Only the item key and the path are echoed, so the exposure is low.
- **Fix:** Resolve the path and require it to lie inside `project_dir`; skip it otherwise.

## Lens 4: Tests

- **ID:** L4-1
- **Severity:** minor
- **Location:** `tests/test_sel132_deferred_full_tier_is_not_merge_evidence.py:41`, `tests/test_sel041_gate_plan.py:335`
- **Evidence:** `"deferred": "merge_round"}   # as dispatch_stations._stop_gate_plan records it`
- **Why it matters:** The tests build the producer's record by hand, so the producer (`dispatch_stations.py:465,467`) and the consumer (`DEFERRED_TO_MERGE_ROUND`) are never tested together (see L7-1).
- **Fix:** Add a test that calls `_stop_gate_plan` on a full-tier plan and asserts `deferred_full_tier({"gate": out})`.

- **ID:** L4-2
- **Severity:** minor
- **Location:** `tests/test_plan_item_filed_once.py`, `tests/test_sel130_…py`, `tests/test_premise_wait_releases_parallel_slot.py`
- **Evidence:** These cases have no test:
  - a filing as a plan holder (L2-1);
  - an empty `**Prior art:**` line (L2-2);
  - `look` or `record` raising inside registration (L2-3);
  - a second process writing the last-pass record during a pass (L2-4);
  - `unverified_notes` agreeing with `gate_status` (L1-3).
- **Why it matters:** Each of these defects passes the current suite.
- **Fix:** Add one test per item, each failing first.

## Lens 5: Provenance and evidence

- **ID:** L5-1
- **Severity:** minor
- **Location:** `seldon/core/filing_look.py:197`
- **Evidence:** `"hits": [{"graph": h["graph"], "row": h["row"]} for h in hits(res)]`. The worker prints `release` and `sha256` for each graph, and `payload` drops both.
- **Why it matters:** A `filing_look_listed` hit cannot be traced to the release that served it. AD-036-R1 receipts name the release and its sha256, so a later look at the same row cannot be compared.
- **Fix:** Carry `release` and `sha256` for each answered graph in `graphs_answered` and in each hit.

## Lens 6: Adopter readiness

- **ID:** L6-1
- **Severity:** note
- **Location:** `seldon/core/filing_look.py:63-64` (`load_settings`: "Absent means on")
- **Evidence:** `TIMEOUT_S_DEFAULT = 60`. The look also runs inside dispatcher passes: Desktop reconcile, cadence instances, and verdict-work filings.
- **Why it matters:** Any project with a `prior_art:` block and a served graph gets up to 60 seconds more on every registration. That includes registrations under the pass lease and filing lock (`filings.lock_wait_s: 120`). Cadence instances re-list the same hits every period. No README or config note warns about any of this.
- **Fix:** Document `prior_art.filing_look` in `seldon.yaml` with its cost. Skip the look for registrations made by the dispatcher (`actor == dispatcher`), or bound it lower there.

## Lens 7: Brittleness

- **ID:** L7-1
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_stations.py:465`, `:467`; `seldon/commands/dispatch_worktree.py:1763`
- **Evidence:** The literals `"deferred": "merge_round"` sit beside `DEFERRED_TO_MERGE_ROUND = "merge_round"`.
- **Why it matters:** If one copy changes, `deferred_full_tier` returns False. The merge then accepts scoped evidence for a plan that required a full gate. This fails open, which is the SEL-135 four-copies pattern again.
- **Fix:** Move the constant next to `gate_plan.TIER_FULL` and import it at both sites.

- **ID:** L7-2
- **Severity:** minor
- **Location:** `seldon/commands/go.py:696`
- **Evidence:** `_OPEN_TASK_STATES = ("proposed", "accepted", "in_progress", "blocked")` is the fourth copy, after `returns.py:62`, `prune.py:72` and `session.py:27`.
- **Why it matters:** This is the root cause SEL-135 just removed for `LANDED_OUTCOMES`: copies kept in step by hand.
- **Fix:** Define one canonical constant (for example in `seldon.core.task_lifecycle` or AD-028's module) and import it everywhere.

- **ID:** L7-3
- **Severity:** note
- **Location:** `seldon/commands/dispatch.py:1019,1031,1064,1106,1116,1120,2056,2068,2076,2083,2094`; `seldon/commands/dispatch_worktree.py:439,458,471,482,492`
- **Evidence:** Sixteen hand-placed `_record_outcome` calls, one at each exit.
- **Why it matters:** A future early return that lacks a call leaves the previous pass's outcome looking like this pass's.
- **Fix:** Use a single exit: `_pass` and `pass_parallel` return an outcome value, and `dispatch_once` records it in a `finally`. This is the structured-result or context-manager pattern.

- **ID:** L7-4
- **Severity:** note
- **Location:** `seldon/core/dispatch.py:3316`
- **Evidence:** `governing_unverified` still runs the family gate (ledger read, baseline, hashes) for every task on every pass.
- **Why it matters:** The cost is now paid only to feed the status view.
- **Fix:** Compute it in `dispatch status` and the verdict-work path only.

## Lens 8: Configuration keys

- **ID:** L8-1
- **Severity:** minor
- **Location:** `seldon.yaml:157-159`
- **Evidence:** `# AD-036-R4: design notes under this directory need a passing verdict to be committed or to govern a registered task.`
- **Why it matters:** The comment on the declared `gate:` block states a hold that R44 removed. A reader of the config believes `gate.*` still bounds launches.
- **Fix:** Reword it to describe R43 and R44.

- **ID:** L8-2
- **Severity:** note
- **Location:** `seldon/core/dispatch.py:1226`, `:3330`; `seldon/core/governing_commit.py:274-278`; `seldon/core/prior_art.py:2461`
- **Evidence:** `Optional with defaults (on)` (it is now off by default); `fail closed, like c14` (c14 no longer exists); `the rows the dispatcher's c14 refuses on`.
- **Why it matters:** These comments name a default and a criterion that no longer exist.
- **Fix:** Update all four.

I found no key declared in the configuration that the changed code no longer reads. The new keys (`filings.plan_header_*`, `prior_art.filing_look.*`) are validated before anything is created.

---

## Synthesis

**Executive summary**
1. SEL-130 removes c14 as R44 rules. Nothing guards a launch on an unverified note, and that is the intent.
2. One unintended loss: the task whose own registration commits a FAIL draft note now launches at once (L1-1).
3. The look at filing (R47) works, but its line can be cleared vacuously (L2-2).
4. Its hits arrive only after the spec is committed (L1-2).
5. It can still abort a half-made registration (L2-3).
6. The plan-item check (SEL-133) reads filings as holders, against its own comment (L2-1).
7. Every landed-outcome site now reads one definition (SEL-135); the deferral literal is the next duplicate to fold (L7-1).
8. The SEL-132 full-gate deferral is correct; its producer and consumer are joined only by a string and are not tested together.
9. The SEL-137 outcome field adds writers to a file only the lease holder used to write, without a lock (L2-4).
10. The SEL-134 dirt attribution and the SEL-135 total egress reader are sound, but egress failures still reach no reader (L3-1).

**Fix first**
1. L1-1: hold the task whose registration committed a failing draft note, and nothing else.
2. L2-1: exclude filings from plan-item holders.
3. L2-3 together with L2-2: guard the look inside registration, and tighten `_WHY_RE`.

**What the suite should add.** A filing as a plan holder. An empty `**Prior art:**` line. `library_plan` raising during registration. A concurrent `dispatch once` during a pass, asserting that the holder's outcome survives. `_stop_gate_plan` output fed into `deferred_full_tier`. `unverified_notes` agreeing with `gate_status`. A test that a task registered with its own failing draft note is held.

**Verdict.** The change does what AD-036 ADDENDUM 25 says it does: c14 is gone, notes are listed instead, verdict work is opt-in, and the library is looked at during filing. The decision record cites its prior art and the code follows its letter. It falls short of R43's own claim that "nothing here loosens what a new design note must carry". A new design that enters through registration as a failing draft is now never verified before its implementation lands, so the "look before you design" control is advisory exactly where it was meant to bite. The rest is sound; the defects are edge cases (filing holders, vacuous lines, unguarded look, last-pass races, a duplicated literal), each with a narrow fix.
