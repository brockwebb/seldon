# Review: seldon worktree `sparkling-mapping-flurry`, delta `/tmp/qz_delta_b/part1.diff`

**Suite and lint:** not run, as instructed (the calling session runs them). Only read-only probes were run, and they are quoted where used.

**Orientation:** I read `CLAUDE.md`, `README.md` and `~/GitHub/CLAUDE.md`, listed `docs/design/`, and read the whole diff. `docs/design/AD-020_iterative_content_review_pipeline.md` exists, but this review applies the brief's lens schema directly. The README's "-ilities" table (Auditability, Recoverability and the rest) is the scope note used for Lens 1.

## Removed or changed guards in the diff, and what still holds each

| Removed or changed line (diff) | What it guarded | Snapshot line that still guards it |
|---|---|---|
| `desktop_commit` `return _refuse(NOT_FOUND, f"{rel} is not a file")` | No tracked file under the Desktop roots could be deleted through `commit_governed`. | **Nothing.** `seldon/core/desktop_commit.py:521-528` now commits the deletion. The pre-commit hook judges only added, copied and modified paths (`seldon/core/hooks.py:673-674`, `--diff-filter=ACM`). See L1-1. |
| `desktop_commit` `_addendum_refusal` / `_register_refusal` / `_ledger_refusal` / `_scan` over `rels` | Every committed path was judged. | Now run over `present` only (`desktop_commit.py:539-551`), so deletions bypass every judge. Register and ledger deletions are still refused (`:522-525`). Task files, ADs and handoffs are not. |
| `cc.py` `if current_state == "blocked": _blocked_completion(...)` | AD-034-R41 on `cc complete`. | Widened, not lost: `seldon/core/completion_gate.py:153` `guard`, called from `artifacts.plan_task_transition`, plus the early check at `seldon/commands/cc.py:1171`. |
| `cc.py` `properties={..., **gate_props}` | Recorded `completion_gate` / `completed_ungated` on the task. | Now recorded by the guard's return (`artifacts.py`, `properties = dict(completion_props)`). |
| `gate_evidence` `sg.get("checks_run") > 0` | A stop gate counted as merge evidence only if it ran a check. | Tightened to `checks_evidential` (`dispatch_worktree.py:1000` `evidential_check`). Older readings fall back to `checks_run`. |
| `gate_plan._merged_on_full_pass` `return src == "gate_record"` | Any pass record counted as full. | Tightened to `not ev.get("scoped")`. |
| `closure_admits` `gate_record` always True | Red-main closure. | Tightened: a scoped record is refused. |
| `completion_evidence` `passing_record(events, ...)` | R41 evidence was any passing gate. | Tightened to `tier == full`. |
| `dispatch_gate._clear` unconditional `WT.remove` + `rmtree` | No guard before (the deletion was the hazard). | Now `dispatch_gate.py:67` (ownership marker) and `gate_plan.py` (refuses `.`). |
| `controls.guard_controls` OSError/timeout → `refused: False` | A harness error latched as a failed control. | Now `refused: None, harness_error` → `limit_control_untried`, retried each pass (`dispatch.py` `_controls_gate`). |
| `controls.spend_control` `except Exception` → `refused: False` | Same. | Same change. |
| `controls.refusal` path-key loop | File tools only. | Extended by `command_paths` (`controls.py:160`) and the search-root check. See L3-1 for what still passes. |
| `hive.record` `"error": minted.get("error")` (stderr tail) | Nothing; this was the leak. | Now length and fingerprint only. |
| `hooks.status` problems for `scope not in (local, worktree)` and `hp != HOOKS_DIR` | The effective `core.hooksPath` had to be `.githooks` and repo-scoped. | Replaced by `own == HOOKS_DIR` from `config.worktree`. Git reads `config.worktree` last, so it still governs. Without `extensions.worktreeConfig` the checkout reads as a problem, as before. |
| `decisions.non_binding_decision_edges` (every edge to a non-accepted Decision) | AD-033-R4 dead-binding finding. | Narrowed by ADDENDUM 04: closed-state sources and pending acceptances are skipped. This is intended, and `verify.py:272-275` reports a pending-read failure. |
| `find_artifact_by_property` / `find_any_artifact_by_name` (all states) | Name resolution saw every artifact. | Now excludes `superseded`/`withdrawn` for **every** caller, including `seldon/paper/sync.py:464`, `seldon/commands/paper.py:472` and `seldon/commands/issue.py:36`, which were not given the flag. See L2-5. |
| `plan_launches` lane rows skipped the overlap check | The lane ran free of `max_parallel` and overlap holds. | Now overlap-checked. This also kills lane `slots > 1`; see L2-1. |
| `stations.premise_holds` (every open-Issue refusal held) | c13. | Now released when the current file marks the premises as launch waits (`dispatch_stations.py:184-189`). See L2-2. |
| `review_premises` false `check` → `"false"` | A false premise filed an Issue and held the task. | `at: launch` false → `waiting`, with no Issue, no streak and no timeout. See L1-2. |
| `observability_collect` `except Exception` | Any parse error. | Narrowed to `OSError`. `json.loads` errors are still caught per line. Fine. |
| `stations` `v <= 0` numeric check | Bad station values. | Strengthened with `math.isfinite`. |
| `dispatch.py` serial `if claim is None and not dry_run:` around `GATE.maybe_run` | The scheduled gate ran only with no session in flight. | Tightened with `not lane_running`. |
| `ENVIRONMENT_WAIT_PASSES_DEFAULT = 12` | Producer-wait alarm. | Now 25 (7,500 s), with the measured basis in the comment. |

---

## Lens 1: Scope and invariants

**L1-1**
- **Severity:** major
- **Location:** `seldon/core/desktop_commit.py:517-528`
- **Evidence:**
  ```
  if not (project_dir / rel).is_file():
      if not (project_dir / rel).exists() and _tracked(project_dir, rel):
          if kind_of(rel, s) is None:
              return _refuse(NOT_FOUND, ...register file or the verdict ledger...)
          deleted.append(rel)
          rels.append(rel)
          continue
  ```
  `seldon.yaml:456-461`: roots are `docs/design/`, `cc_tasks/`, `handoffs/`, `issues/`, `ontology/`.
  `hooks.py:673-674`: `"--diff-filter=ACM"`, so the pre-commit hook never sees a deletion.
- **Why it matters:** A Desktop session (the `seldon_commit_governed` MCP tool) can now commit the deletion of a gated AD note, a registered task file or a RESULT with no check at all. Before this change it was refused. That contradicts "Decisions are never silently overridden" and the README's Auditability claim (the graph keeps a `source_file` that no longer exists). The tests cover only factory's `for_operator/` move (`tests/test_sel066_part_a_filing_governed_commits_and_protected_paths.py:186-213`).
- **Fix:** Admit deletions only for paths matching a declared, opt-in list (for example `desktop_commit.deletable: ["for_operator/[0-9]*.md"]`). Refuse a deletion of any registered artifact's `source_file`, any gated design note, and anything under `cc_tasks/` and `handoffs/`. Add a test per refused class.

**L1-2**
- **Severity:** major
- **Location:** `seldon/commands/dispatch.py:2794` (`_premise_wait`); `seldon/core/stations.py` `review_premises` (the `at == "launch"` branch)
- **Evidence:**
  ```
  if outcome == "false" and p.get("at") == "launch" and stage == "launch":
      rows.append({**p, "outcome": WAITING, "until": premise_until(p), "check": r})
  ...
  """...no Issue and no stuck streak... Prior art: Airflow's sensors in mode="reschedule"
  (... it fails only at its timeout)"""
  ```
  `run_check` maps a timeout to `"fail"` (`stations.py`, the `TimeoutExpired` branch), so a hanging check also waits.
- **Why it matters:** A launch premise that is simply wrong (a typo, or a check that can never pass or always times out) now waits silently forever. It files no Issue, joins no streak and raises no alarm; only `dispatch status` shows it. The cited prior art has a timeout, and the code implements none, without recording the departure.
- **Fix:** Add a configured `premise_wait_timeout_s` (or a stuck-streak criterion `premise_waiting` with its own threshold) in `dispatch.stations`. On expiry, convert the wait to `premise_false` with its Issue. Count timeouts as `unrunnable`, not as a wait.

**L1-3**
- **Severity:** minor
- **Location:** `seldon/core/completion_gate.py:43` (`blocked_since_launch`)
- **Evidence:** `return blocked_at > launched_at`, so a task never launched (`launched_at = -1`) that anyone ever moved to `blocked` is held.
- **Why it matters:** R41 is about tasks the *dispatcher* blocked. A task a person blocked for an external reason, in a project with a dispatch block, now needs a full gate of main, or `--ungated`, to complete.
- **Fix:** Hold on a `blocked` move whose actor is the dispatcher, or on the presence of a launch for the task. Record the narrowing in AD-034 ADDENDUM 15.

## Lens 2: Correctness

**L2-1**
- **Severity:** major
- **Location:** `seldon/core/dispatch.py:678`
- **Evidence:** probe output:
  ```
  plan_launches([L2 lane], running=[L1 lane], 3, {}, lane={'slots':2,'writes':['cc_tasks/'],...})
  → {'launch': [], 'deferred': {'L2': {'reason': 'overlap', 'with': ['L1'], 'overlap': ['cc_tasks/** ~ cc_tasks/']}}}
  ```
- **Why it matters:** Every running or waiting lane task enters `lane_held` with the *same* `lane_decl`, and the lane candidate is checked against it. Two lane tasks therefore always overlap, and `coordination_lane.slots > 1` can never take effect. This silently reverts SEL-054's reserved-slot behaviour. No test uses `slots` other than 1.
- **Fix:** Exclude other lane rows from the lane candidate's `hits` (`for h in held + lane_held if not h.get("lane")`), or compare lane rows by their real declarations. Add a test with `slots: 2` and two lane tasks.

**L2-2**
- **Severity:** major
- **Location:** `seldon/commands/dispatch_stations.py:184-189`, `seldon/core/stations.py:1632`
- **Evidence:**
  ```
  if all(S.is_wait_premise(current, f) for f in false):
      continue
  ...
  def is_wait_premise(premises, row):
      return any(p.get("kind") == "check" and p.get("at") == "launch" and p.get("statement") == row.get("statement") ...)
  ```
  `_file_premise_issue` (`dispatch.py:2837`) has no dedup.
- **Why it matters:** An `at: launch` premise whose check is *unrunnable* (exit 127, an OSError, an unparseable command; for example the hardcoded `/opt/anaconda3` path on another machine) records `outcome: unrunnable`. c13 then releases it next pass because only the statement is compared, station (a) refuses it again, and a fresh `factual_error` Issue is filed. That repeats every 300-second pass, without bound.
- **Fix:** Have `is_wait_premise` also require `row.get("outcome") == "false"`, and dedup `_file_premise_issue` per task and premise episode, as `_premise_wait` does. Add a test with an unrunnable launch premise across three passes asserting one Issue.

**L2-3**
- **Severity:** minor
- **Location:** `seldon/core/ooda.py:495`
- **Evidence:** `new = ln.replace(old_stem, new_stem) if old_stem != new_stem else ln`
- **Why it matters:** A plain substring replace also rewrites references to any *other* file whose stem starts with this one (for example `2026-11-28_sel059_fix` inside `2026-11-28_sel059_fix_more_RESULT.md`), which is exactly what the docstring's Rename analogy says must not happen.
- **Fix:** Replace only at a stem boundary, `(?<![\w-])old_stem(?=_RESULT|_ADDENDUM|_SUBRESULT|\.md|\b)`. Add a prefix-collision test.

**L2-4**
- **Severity:** minor
- **Location:** `seldon/core/hive.py:78`
- **Evidence:** `elif base is not None and "/" in w and not w.startswith("-") and not os.path.isabs(w): w = str((Path(base) / w).resolve())`
- **Why it matters:** Any argument containing `/` (a URL, a `key=a/b` value, a `project/unit` id) is rewritten as a filesystem path under the primary checkout, corrupting the command.
- **Fix:** Resolve only the program word and words beginning `./` or `../`, as `reference_class.settings` and `desktop_commit` do for `command[0]`.

**L2-5**
- **Severity:** minor
- **Location:** `seldon/core/graph.py` `find_any_artifact_by_name` (the `$widen OR NOT coalesce(a.state,'') IN $retired` clause); callers `seldon/paper/sync.py:464`, `seldon/commands/paper.py:472`, `seldon/commands/issue.py:36`
- **Evidence:** The default flipped to exclude retired artifacts, and those three callers were not given `include_superseded`.
- **Why it matters:** Paper sync and issue lookup now report "not found" for a superseded artifact that resolved before. A paper citing a retired Figure loses the reference silently instead of being told it is superseded.
- **Fix:** In those callers, resolve with `include_superseded=True` and then report a retired hit explicitly (a warning naming its state), or have them distinguish "absent" from "retired".

**L2-6**
- **Severity:** minor
- **Location:** `seldon/core/events.py:205`
- **Evidence:** `return [{**e, "payload": dict(e["payload"])} ...]`, a one-level copy. The module comment promises a copy "of each payload".
- **Why it matters:** Nested payload values (`parts`, `checks`, `waiting`, `false`) are shared with the pass-scope cache, so a caller that mutates them changes what every later `read_events` in the pass sees.
- **Fix:** Freeze cached events (store JSON bytes per line and re-`json.loads` on a hit), or use `copy.deepcopy`. Add a test that mutates a nested list and re-reads.

**L2-7**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_gate.py:186-200` (`maybe_run`) together with `:67` (`_clear`)
- **Evidence:** A pre-existing checkout with no marker → `GateConfigError` → `click.echo("scheduled gate: not run ...")` → `return None`.
- **Why it matters:** One leftover `.seldon/gate_main` from a pre-REVIEW-001 killed run stops the scheduled full gate on every pass, with stderr only: no event and no stuck streak. R41 completions then fail for lack of full-gate evidence, far from the cause.
- **Fix:** Emit `gate_scheduled_error` (or a standing-streak entry) for the refused-path case as well, so the alarm rings.

## Lens 3: Security and egress

**L3-1**
- **Severity:** major
- **Location:** `seldon/core/controls.py:204-237` (`refusal` / `command_paths`)
- **Evidence:** probe with a stand-in root `/tmp/qzfake/hive/vault`:
  ```
  'cat /tmp/qzfake/hive/va*/token'          False
  'grep -r minter /tmp/qzfake/hive'         False
  'find /tmp/qzfake -type f -exec cat {} +' False
  'cd /tmp/qzfake/hive && cat vault/t'      True
  ```
- **Why it matters:** The delta closes "a search rooted at a parent" for Grep, Glob and LS only. `grep -r` and `find` from a parent, and any shell glob over the secrets directory's name, still reach `dispatch.hive.secrets_dir`. The planted controls (`PLANTED_SPELLINGS`) do not try these, so `limits_tried` reports `ok`.
- **Fix:** The root cause is a denylist parser standing in for mediation. Land PL-018: an OS-enforced deny via the CLI's sandbox (`sandbox-exec` profile or the Claude Code sandbox `deny read` rules) covering `secrets_dir`. Until then, apply `parent_too` to Bash words that are directories, glob-expand words before matching, and add these three spellings as planted controls so the gap is reported rather than hidden.

**L3-2**
- **Severity:** minor
- **Location:** `seldon/commands/result.py:422`
- **Evidence:** `if evidence is not None and not (project_dir / evidence).is_file():`. An absolute path or a `../` path passes, because `Path / "/abs"` is `/abs`.
- **Why it matters:** `verified_evidence` can name a file outside the repository, which no reader of the graph can retrieve.
- **Fix:** Resolve and require `relative_to(project_dir)`; refuse otherwise. (A sha256 is part of L5-1.)

**L3-3**
- **Severity:** note
- **Location:** `seldon/commands/dispatch_worktree.py` `launch_andon_stops` (reads the branch's committed event store)
- **Evidence:** `data = WT.show(project_dir, branch, store)`, whose parsed lines are appended to `events`.
- **Why it matters:** Branch-authored events are trusted as andon stops. A session can only block its own merge with them, so the risk is limited to self-denial, but it is a second trust root for events.
- **Fix:** Accept branch-store andons only with `actor` from the stop CLI and a timestamp after the launch, or once every seldon writes to the primary, retire the branch read with a dated KLUDGE marker.

## Lens 4: Tests

**L4-1**
- **Severity:** major
- **Location:** `tests/` (structural)
- **Evidence:** `grep` over `tests/` finds no test with lane `slots` other than 1, and none for `is_wait_premise`, `premises_of`, `rereferenced` or `hive.resolve_command` with non-path words. No test refuses a deletion of a task file or design note through `commit_governed`.
- **Why it matters:** L2-1, L2-2, L2-3 and L1-1 are each undetectable by the suite as it stands, so a green gate says nothing about them.
- **Fix:** Add, first as failing tests:
  - lane `slots: 2` with two lane tasks;
  - an unrunnable `at: launch` premise over three passes, asserting one Issue;
  - `rereferenced` with a stem-prefix sibling;
  - a `commit_governed` deletion of a registered `cc_tasks/*.md` and of a `docs/design/AD-*.md`, both refused;
  - a pass-scope nested-mutation test.

**L4-2**
- **Severity:** minor
- **Location:** `seldon/core/controls.py` `PLANTED_SPELLINGS`
- **Evidence:** `("canonical_read", "canonical_cat", "cd_relative", "quote_split", "search_parent")`, all of which the new code was written to refuse.
- **Why it matters:** The controls prove the guard refuses the spellings it was patched for (a tautology), not that it holds. `ok` overstates the guard.
- **Fix:** Add at least one adversarial plant the guard is not specially coded for (`grep -r` from a parent, a glob). Report a known-pass plant as `known_gap` rather than leaving it out.

## Lens 5: Provenance and evidence

**L5-1**
- **Severity:** minor
- **Location:** `seldon/commands/result.py:422` and the `plan_update_artifact(... {"verified_evidence": evidence})` that follows
- **Evidence:** Only the path is stored, with no content hash. `--actor` is free text with a default of `human`.
- **Why it matters:** The evidence file can be edited or deleted after verification and the Result still reads "verified on evidence X". Anyone can record `--actor cc`. This is a receipt without a seal.
- **Fix:** Store `verified_evidence_sha256` (and the git blob id when the file is tracked) beside the path. Have `seldon verify` re-hash and flag drift.

**L5-2**
- **Severity:** note
- **Location:** `seldon/core/completion_gate.py:164`
- **Evidence:** `if by == "merge": return {}`; the merge's `gate_evidence` is passed but neither checked nor recorded.
- **Why it matters:** The dispatcher's completion records no `completion_gate` id, so the chain from a completed task back to its gate evidence runs only through the finish event, not through the task.
- **Fix:** Record `completion_gate: evidence.event_id` (or the source) on the task for `by: merge`, and refuse `by: merge` with `evidence is None`.

## Lens 6: Adopter readiness

**L6-1**
- **Severity:** minor
- **Location:** `seldon.yaml:428`, `seldon.yaml:629`, `seldon/core/reference_class.py:7`
- **Evidence:**
  ```
  check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status ...
  command: ["/opt/anaconda3/bin/python", "../factory/scripts/estimate.py", "{task}", "--from-state"]
  ```
- **Why it matters:** The same delta removes one machine's paths from `hive` (F-29) and adds two new ones. On any other machine the project premise is false or unrunnable and every launch is refused (`project_premise_false`). A new user copying the example gets a dead command.
- **Fix:** Support `{python}` and kit-relative resolution in `load_premises` checks and in `reference_class.command`, as `hive.resolve_command` does. Write both entries as `{python} ../factory/scripts/...`.

**L6-2**
- **Severity:** minor
- **Location:** `README.md:34-35`
- **Evidence:** "the Neo4j tests then fail rather than run... Some tests read sibling checkouts (squiddy beside this one, and factory...); see `CLAUDE.md`."
- **Why it matters:** `CLAUDE.md` says the same mistake "silently skips every DB test", which contradicts "fail", and it says nothing about sibling checkouts. A new user cannot find which tests need squiddy or factory.
- **Fix:** Make the two statements agree. List the sibling-dependent test files, or the `SQUIDDY_ROOT`-style variables they honour, in the README itself.

**L6-3**
- **Severity:** note
- **Location:** `pyproject.toml:26-29`
- **Evidence:** "Floors are the majors that measured gate ran on (3.8, 3.16)", while the floors are `pytest-xdist>=3.0` and `pytest-randomly>=3.12`.
- **Why it matters:** The comment and the pins disagree; the floors are untested versions.
- **Fix:** Set the floors to the measured versions (`>=3.8`, `>=3.16`), or reword the comment.

## Lens 7: Brittleness

**L7-1**
- **Severity:** major
- **Location:** `seldon/core/controls.py:160-237`
- **Evidence:** The module docstring says: "The guard is a denylist of spellings, not complete mediation (Saltzer and Schroeder 1975)."
- **Why it matters:** Each review round adds spellings (cd-relative, quote-split, search-parent), and L3-1 shows the next three. The root cause is userspace path parsing. The known pattern is a reference monitor at the OS boundary (complete mediation: a sandbox profile or seccomp/landlock-style read deny).
- **Fix:** Make PL-018 a task with a date. Until then, mark the parser `# KLUDGE:` with that task id, per constitution §1.

**L7-2**
- **Severity:** minor
- **Location:** `seldon/commands/dispatch_worktree.py:1000` (`evidential_check`)
- **Evidence:** Only `test -f|-e|-s|-r <own RESULT>` and `[ ... ]` are treated as vacuous. `true`, `echo ok`, `ls <RESULT>` and `test -f X && true` all count as evidence.
- **Why it matters:** This is a symptom patch (one vacuous form named). The root cause is that a stop-gate check is evidence by default.
- **Fix:** Invert the default: a check is evidence when it invokes the project's declared test runner or gate (or a declared evidential pattern list in config). Otherwise the merge needs the project's own gate (R26).

**L7-3**
- **Severity:** note
- **Location:** `seldon/commands/dispatch.py:239`
- **Evidence:** `del view`, a parameter every caller passes that the function discards.
- **Why it matters:** The docstring says "it changes nothing here and is what a reader of a trace... sees", but nothing records it, so no trace sees it.
- **Fix:** Either emit it in the last-pass record, or drop the parameter.

## Lens 8: Configuration keys

**L8-1**
- **Severity:** major
- **Location:** `dispatch.coordination_lane.slots` (`seldon/core/lane.py:70`)
- **Evidence:** It is read and validated, but its effect above 1 is cancelled by `dispatch.py:678` (L2-1).
- **Why it matters:** This is a limit whose setting no longer acts, so it is effectively removed.
- **Fix:** As L2-1.

**L8-2**
- **Severity:** note
- **Location:** `seldon.yaml:438-446` (`review: enabled, since, branch, code, exclude, governing`)
- **Evidence:** The comment says "Nothing in seldon reads these five keys". `seldon/commands/go.py:739` reads `review.document_type` from the same top-level key.
- **Why it matters:** Two systems share one namespace. `review.enabled: true` reads as if seldon's audit pipeline is on, while `seldon go` prints "Not configured".
- **Fix:** Move factory's seat under a distinct key (for example `factory_review:`), or have `seldon go` print the seat as factory's.

**L8-3**
- **Severity:** note
- **Location:** `seldon.yaml:464` (`desktop_commit.scan.command: [../squiddy/.venv/bin/python, ...]`), pre-existing
- **Evidence:** It is resolved against `project_dir`, not the primary (`desktop_commit.settings`). `reference_class` and `hive` now anchor at `WT.anchor`.
- **Why it matters:** In a worktree the scan command names a path that does not exist, so the same kind of relative path means different things in two blocks.
- **Fix:** Anchor `desktop_commit` command resolution at `WT.anchor(project_dir)`, as this delta does elsewhere.

---

## Synthesis

**Executive summary**
1. Most of the delta tightens things: R41 moves onto the transition, completion evidence must be full, scoped records no longer pass, presence checks are not evidence, the scheduled checkout is marker-owned, and failed mints no longer leak stderr.
2. One authority widened with no gate: `commit_governed` now commits deletions of tracked ADs, task files and handoffs, and no hook judges deletions (L1-1).
3. The lane change makes the lane overlap-safe but silently disables `slots > 1` (L2-1, L8-1).
4. R47's launch-premise wait has no timeout, and its c13 release ignores the recorded outcome, which can file a new Issue every pass (L1-2, L2-2).
5. The guard extension closes the spellings REVIEW-001 found, but `grep -r`, `find` and shell globs from a parent still reach `secrets_dir`, and the controls do not try them (L3-1, L7-1).
6. The same delta that removed one machine's paths from `hive` adds two new ones in `premises` and `reference_class` (L6-1).
7. The pass-scope cache is sound on append-only reasoning but copies payloads shallowly (L2-6).
8. Default name resolution now hides retired artifacts from the paper and issue paths too (L2-5).
9. Test coverage is narrow around exactly the regressions above (L4-1).
10. The suite was not run here; no pass or fail claim is made.

**Fix first**
1. L1-1: restrict Desktop deletions to a declared opt-in list, and refuse registered and gated files.
2. L2-1: exclude lane rows from the lane candidate's overlap check, and test `slots: 2`.
3. L2-2 and L1-2: compare the recorded outcome in `is_wait_premise`, dedup premise Issues, and add a timeout and alarm to R47 waits.

**What the suite should add:**
- lane `slots: 2` concurrency;
- an unrunnable launch premise over three passes (one Issue);
- a launch-premise wait that expires;
- deletions of `cc_tasks/*.md` and `docs/design/AD-*.md` refused through `commit_governed`;
- guard plants for `grep -r <parent>`, `find <parent>` and a glob over the secrets name (reported as known gaps until PL-018);
- a pass-scope nested-mutation isolation test;
- `rereferenced` with a stem-prefix sibling;
- `hive.resolve_command` leaving a URL argument intact;
- paper sync resolving a retired Figure with an explicit warning.

**Verdict.** On the README's terms, the delta mostly moves Seldon toward its claims. Auditability gains from the transition guard, full-gate evidence and the stderr redaction. Recoverability gains from untried-not-failed controls and the scheduled-gate error record. Evolvability is respected by the fallbacks for pre-change records. It also opens one authority with no gate (Desktop deletions of governed records), which directly undercuts Auditability. It silently disables a configured limit (lane slots), and it brings in a premise wait that can hang forever or spam Issues. With those three fixed and the listed tests added, the change would do what its notes claim. As it stands, it does not on those three points.
