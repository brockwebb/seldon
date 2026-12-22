# Adversarial multi-lens review: `/tmp/seldon_dec_span/part_4.diff` against the snapshot

**How this was run**
- I read the whole diff, then checked it against the files on disk.
- The suite and lint were not run, as instructed; the starting session runs them.
- "Probe" means a small read-only script run against the snapshot's own functions, using temporary directories.
- Lenses ran in turn, with no subagents. `cc_tasks/`, `handoffs/` and `docs/evidence/` were not read.
- AD-020's lens definition was not opened. The lenses are the ones in the brief.

## Guards removed or changed by the diff

| Removed or changed | What it guarded | What guards it now |
|---|---|---|
| `spend_ceiling` hard stop and its control | A session running past its spend | Nothing active. `spend_kill_multiple` defaults to `None` (`seldon/core/stations.py:196`) and is not set (`seldon.yaml:622-623`). See L1-1. |
| `smoke_fn(root, sha, repos)` over every registered repository | A release that breaks a consumer | Followers: the smoke at `seldon/commands/release.py:192`. Pinned consumers: `trial_if_due`, `seldon/commands/release.py:311`. Held, except after a rollback (L2-2). |
| Lift of any declared block whose waits are met | Nothing; the old rule was too permissive | `block_for_waits`, `seldon/core/redrive.py:299`. Incomplete (L2-1). |
| Probe before every `interrupted` redrive | Relaunching into an outage | Still probed, unless the finish carries a usage limit. Those are timed by `_time_has_come` instead. |
| `ls-files` test before deleting a refused filing | Deleting a committed file | The `HEAD:` test in `_remove_unborn`, `seldon/core/filing.py:727`. |
| `_restore("PYTHONPATH")` in the gate recorder | Nested pytest loading the plugin | `_drop_own_dir_from_pythonpath` in `seldon/core/gate_recorder_plugin.py`. |
| Per-key `git config` reads in hook `status` | Correct scope of `core.hooksPath` | `ConfigListing` in `seldon/core/hooks.py`. |
| `cpi_huddle_below` | A huddle on a low CPI | Nothing, by design. `seldon.yaml:612` says the loader refuses the key. |
| `CLI_ACTOR = "human"` | Nothing; it was a false attribution | `resolve_cli_actor`, `seldon/config.py:137`. Incomplete (L5-1). |

## Lens 1: Scope and invariants

**L1-1**
- Severity: major
- Location: `seldon/core/stations.py:196` (with `seldon.yaml:622-623`)
- Evidence:
```
# ... A placeholder the operator chose on
# 2026-12-07, at 10, to be tightened from the record; ...
"spend_kill_multiple": None,
```
```
# `spend_point_passed` record ... The one spend stop is the code's
# `spend_kill_multiple`, absent here, so off.
```
  Accepted rulings still say otherwise:
  - `docs/design/AD-037_in_process_quality_control_for_dispatched_sessions.md:232`: "The dispatcher enforces a hard stop for ... disk or spend ceilings."
  - `docs/decisions/REGISTER.md:555` (AD-037-R11) still defines the enforced ceiling.
  - The only design documents that mention SEL-170 or `spend_kill` are AD-036 ADDENDUM 26 and AD-038 ADDENDUM 27, and neither amends these rulings.
- Why it matters: no token count stops a running session, including one past the machine band. The code comment says the operator chose 10. `CLAUDE.md` in `~/GitHub` says decisions are never silently overridden.
- Fix: set `dispatch.stations.spend_kill_multiple: 10` once the running release reads the key. If "off" is the decision, file an AD-037 addendum with register records that amend R6(d) and R11.

**Invariant check, README "What Seldon Guarantees"** (only where this diff touches it)
- **Recoverability:** `resume_plan` in `seldon/core/interruption.py` correctly passes over launches the usage limit refused.
- **Auditability** ("who wrote it"): violated by L5-1.
- **Resilience:** violated by L2-3, where one malformed file from another repository stops the pass.
- **Commit gate:** `append_only_paths` in `seldon/core/hooks.py` now also covers the saved-receipt store.

## Lens 2: Correctness

**L2-1**
- Severity: major
- Location: `seldon/core/redrive.py:299`
- Evidence (probe; SEL-170 is the only recorded wait):
```
'waits on SEL-170'                                               -> True
"waits on SEL-170, and on the operator's word before it runs"    -> True
'waits on SEL-170; HOLD, do not lift until Brock rules'          -> True
```
  The docstring at line 306 says "the reading fails closed ... it never lifts what was not meant."
- Why it matters: only task numbers and ids are read, and all other words are ignored. A block that also holds for the operator is lifted and launched, which is the fault AD-038-R55 was written to end.
- Fix: match the whole reason. After "waits on", accept only task references, separators and one optional parenthesised note. Any other text makes it a hold. Better, store the block's origin as a field when it is written (see L7-1).

**L2-2**
- Severity: major
- Location: `seldon/commands/release.py:311` (the move is at line 356)
- Evidence (probe: consumer on `bbb`, rolled back by hand to `aaa`, then a pass at the next slot with a green gate):
```
rollback aaa
after next slot: bbb ['release_trial', 'release_pinned']
```
  `EVENT_RELEASE_ROLLED_BACK` is written at `seldon/commands/release.py:614` and read nowhere in `seldon/`. The help text at line 553 calls the by-hand verb one "which no stated time or trial gate binds".
- Why it matters: an operator rolls back because of a fault the gate did not catch. The same gate then passes again and reinstates the bad release within about six hours. `promote_if_due` has the same gap for `current`, since `held_before` reads only `release_held`; that part predates this diff.
- Fix: in `trial_if_due`, skip a candidate this repository was rolled back from, until `current` is a different commit or a person promotes it. Seldon's store holds the rollback record, so read it there.

**L2-3**
- Severity: major
- Location: `seldon/core/fix_first.py:121` (also lines 124 and 132)
- Evidence (probe on `read_register`):
```
{'classes': None}                                     -> TypeError
{'classes': [{'id':'a','instance_tasks':'three'}]}    -> ValueError
{'classes': [{'id':'a','instance_list':5}]}           -> TypeError
```
  Line 104 says "An absent or unreadable register is not raised". The `try` ends before the loop that raises.
- Why it matters: the file is another repository's ignored output, rewritten every tick. `FF.annotate` is called unguarded at `seldon/commands/dispatch.py:322`, so a schema slip there raises out of queue evaluation instead of only losing the ordering.
- Fix: check that `classes` is a list and build the entries inside the `try`. Return any shape error as `error`, which callers already handle.

**L2-4**
- Severity: major
- Location: `seldon/core/filing.py:610`
- Evidence: `lands_targets` writes a `lands` edge for any kept branch named anywhere in a task's text. Seldon's own read-only investigation names one (`seldon/core/spend_investigation.py:148`). Probe on that rendered text:
```
lands: [{'task_id': '9b6db42b-aaaa', 'branch': 'worktree-quiet-toasting-pixel', 'via': 'branch'}]
remedy: its replay DIAG-099 (deadbeef) lands its kept branch and launches first;
        let it land, then supersede this task ...; do not redrive it
```
- Why it matters: a diagnosis is ordered as finished work, and the held notice tells the coordinator to supersede the task being diagnosed. Finishing or restarting that task are two of the investigation's three possible outcomes. Any hand-written diagnosis that quotes a branch gets the same edge. The machine-filed case is dormant while the kill is off.
- Fix: write the edge only from the `**Lands:**` header. Registration may print a suggestion when the text names a kept branch and has no header.

**L2-5**
- Severity: minor
- Location: `seldon/core/filing.py:410` (the splitter is at line 413)
- Evidence (probe on `lands_refs`):
```
'SEL-076'   -> ['SEL-076']
'SEL-076.'  -> []
'9b6db42b.' -> []
'task SEL-076: its kept branch' -> []
```
- Why it matters: this repository's headers usually end with a period. Such a `**Lands:**` or `**Supersedes:**` header is ignored silently, so there is no edge, no `lands_not_blocked` and no `work_taken` check. The comment inside `work_refusal` says a header naming no blocked task is refused.
- Fix: strip trailing `.` and `:` from each word. Refuse a `**Lands:**` header that is present but yields no reference.

**L2-6**
- Severity: minor
- Location: `seldon/core/returns.py:610`
- Evidence: the function returns `WAIT_BLOCK_OPENING.match(reason)` without calling `block_for_waits`. With SEL-170 as the only wait and the reason `'waits on SEL-171'`, the probe gives `block_for_waits` False and `block_moves_itself` True. Line 600 says "as R55 reads it".
- Why it matters: a return can be queued behind a block that only a hand lifts. That is the case SEL-262 set out to remove.
- Fix: read the wait targets and call `redrive.block_for_waits`. If they cannot be read, treat the block as not moving.

**L2-7**
- Severity: minor
- Location: `seldon/core/ooda.py:538`
- Evidence (probe; the directory exists under the probe's HOME):
```
in : `~/GitHub/p/docs/evidence/ctai100/x.md` and `docs/evidence/ctai100/x.md`
out: `~/GitHub/p/docs/evidence/ctai101/x.md` and `docs/evidence/ctai100/x.md`
```
  `https://github.com/.../ctai100/x.md` is rewritten too.
- Why it matters: `~` is never expanded and URLs never "exist", so references to another task's real material are silently redirected to a path that may not exist. Line 553 promises that existing paths are left alone.
- Fix: rewrite only project-relative words. Skip any word containing `://` or starting with `~`, `/` or `..`.

**L2-8**
- Severity: minor
- Location: `seldon/core/spend_investigation.py:101`
- Evidence: `return bool(filed - landed)`. `ENDED_STATES` (line 65) is documented as the states that end an investigation, but nothing reads it. The probe reports an investigation with no landed finish as open, and graph state is never consulted.
- Why it matters: if a person withdraws or supersedes the investigation, the stopped task's worktree is never swept.
- Fix: pass a state reader into `investigation_open` and treat `ENDED_STATES` as ended. The sweep already has the driver.

**L2-9**
- Severity: minor
- Location: `seldon/core/handoff.py:262`
- Evidence (probe with two committed handoffs):
```
order: ['2026-01-01_é_old.md', '2026-01-01_new.md']      # the 01:00 file ranks above the 05:00 one
times: {'2026-01-01_new.md': ..., '"2026-01-01_\\303\\251_old.md"': ...}
```
- Why it matters: git quotes non-ASCII names, so the lookup misses. The file counts as uncommitted and stays newest for its date. No tracked handoff has such a name today.
- Fix: add `-z` to the `git log` call and split on NUL, or pass `-c core.quotePath=false`.

**L2-10**
- Severity: minor
- Location: `seldon/commands/cc.py:1785`
- Evidence: `require_commit` is tested only inside `elif status == GIT_UNTRACKED:`. An ignored file, or a project outside a work tree, falls through and registers with `source_commit: null`. The docstring (lines 1459-1463) says "a filing is committed or leaves nothing registered".
- Why it matters: `seldon cc file` can report success for a task file git cannot recover. This is from reading the code; I did not run it.
- Fix: when `require_commit` is set and no commit was made for a file that is not tracked, refuse with `COMMIT_FAILED` and the status.

**L2-11**
- Severity: note
- Location: `seldon/core/filing.py:852`
- Evidence: the error always says "was refused and removed", but `_remove_unborn` returns `""` without deleting when HEAD already holds the file (line 734).
- Why it matters: a `ValueError` raised after the commit would tell the filer the file is gone when it is committed and still there.
- Fix: have `_remove_unborn` return whether it removed the file, and word the error from that.

## Lens 3: Security and egress

**L3-1**
- Severity: major
- Location: `seldon/core/controls.py:908`
- Evidence:
```
MCP_RESOURCE_TOOLS = (READ_MCP_RESOURCE, LIST_MCP_RESOURCES)
```
  Probe with an empty allowlist (`**Network:** none`):
```
ReadMcpResourceTool    {"server":"evil"} -> refused
ReadMcpResourceDirTool {"server":"evil"} -> None (admitted)
```
  `ReadMcpResourceDirTool` is a real Claude Code tool; it is in this review session's own deferred tool list. `RemoteTrigger`, `SendMessage` and `PushNotification` are also admitted. No test names the directory tool.
- Why it matters: the comment above this line claims complete mediation. A third name for the same reach passes a `none` header, and so will the next tool the CLI adds.
- Fix: add `ReadMcpResourceDirTool` with a plant now. Then invert the rule: list the tools known not to leave the machine and refuse any unlisted tool under a held header (see L7-2).

**L3-2**
- Severity: minor (dormant while the kill is off)
- Location: `seldon/core/stations.py:1079`
- Evidence: `last_actions` copies the start of each recent tool input, unredacted, into `spend_killed` in the tracked event store. `spend_investigation.render` then writes up to 200 characters of each into a committed task file.
- Why it matters: a Bash command can carry a token. `~/GitHub/CLAUDE.md` section 6.1 relies on a secret scan for handoffs; I saw no scan on this path.
- Fix: run the configured secret scan over the rendered actions before `emit`, and replace any hit with a marker. Do this before enabling the kill.

`last_actions` uses `json.dumps`, so a newline in a tool input cannot inject a task header.

## Lens 4: Tests

**L4-1**
- Severity: major
- Location: `tests/test_a_declared_hold_is_not_lifted_by_its_waits.py:67`
- Evidence: the reasons I saw that must stay held name an unrecorded task or id, or name no task. None names only the recorded wait and then adds a human condition.
- Why it matters: the test's title states the rule, but the case that breaks it (L2-1) is missing.
- Fix: add the two failing reasons from L2-1 as must-stay-held cases.

**L4-2**
- Severity: major
- Location: `tests/test_sel161_a_release_is_promoted_after_the_consumers_gate.py:290`
- Evidence: the by-hand test asserts the link straight after `release rollback --repository` and ends without running another trial.
- Why it matters: it shows the link moves, not that a rollback lasts (L2-2).
- Fix: after the rollback, call `trial_if_due` in a later slot with a green gate and assert the link stays.

**L4-3**
- Severity: minor
- Location: `tests/test_replay_says_what_it_lands.py:107`
- Evidence: this test pins that naming a kept branch without a header writes the edge. No case covers a task that names the branch without landing it.
- Why it matters: the suite fixes the behaviour behind L2-4 as correct.
- Fix: replace it with a test that a diagnosis quoting a branch writes no edge.

By name search, no test refers to `block_moves_itself`, `_merge_gate_notice`, `says_why_with_addenda` or `_remove_unborn`. Some may be reached through their callers.

## Lens 5: Provenance and evidence

**L5-1**
- Severity: minor
- Location: `seldon/commands/release.py:622`
- Evidence: `make_event(event_type=event_type, actor="human", authority="accepted", ...)`. This diff routes the new `release_pinned` record and the per-repository rollback through it. `seldon/commands/result.py:330` and `seldon/commands/session.py:343` also hard-code `human`; those are outside this diff.
- Why it matters: an agent session that promotes or rolls back a release is recorded as a person. SEL-142 removed exactly this from `task` and `link`.
- Fix: use `resolve_cli_actor()` in `_record_by_hand`, and extend `tests/test_no_write_defaults_to_human.py` to the release verbs.

**L5-2**
- Severity: note
- Location: `models/models.lock.yaml:36`
- Evidence: the lock moved to `claude-opus-5-6` and `claude-sonnet-5-6`, while the effort table is documented for the 5.5 models and marked `current: false` for opus, sonnet and fable. `documented_default_effort` in `seldon/models.py` returns the effort without looking at that flag.
- Why it matters: a task launched by family-head id is given a "documented default" that was documented for a different model.
- Fix: re-read the source page and refresh the table, or print the stale flag in the launch record.

## Lens 6: Adopter readiness

**L6-1**
- Severity: minor
- Location: `README.md:127`
- Evidence: "It also runs the stations: spend ceilings, Part checks, the stop gate and the session guard."
- Why it matters: a new user will believe spend is capped. It is only recorded (L1-1).
- Fix: say that spend is recorded, and that it stops a session only when `spend_kill_multiple` is set.

**L6-2**
- Severity: minor
- Location: `README.md` (Install section)
- Evidence: Install goes from `pip install` to credentials to running the full suite. There is no `seldon init`, first artifact or expected output.
- Why it matters: the first thing a newcomer runs is a large test suite that needs Neo4j and sibling checkouts.
- Fix: add a short example that creates a project, one task and one `seldon go`, with the expected output.

**L6-3**
- Severity: note
- Location: `seldon.yaml:1063`
- Evidence: `context_command: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/context_manager.py launch`
- Why it matters: it works on one machine only. Elsewhere every launch records an error and continues. The command at line 981 already uses `{python}` and a relative path.
- Fix: support the same two forms in `context_settings`.

## Lens 7: Brittleness

**L7-1**
- Severity: major
- Location: `seldon/core/redrive.py:299`, `seldon/core/returns.py:591`, `seldon/core/filing.py:583`
- Evidence: three machine decisions are read from prose: whether a block is a wait, whether it moves by itself, and whether a task lands another. Each has a hand-tuned regex, and each fails above (L2-1, L2-4, L2-5, L2-6).
- Why it matters: the root cause is that intent is not stored when it is known. Each incident adds another pattern.
- Fix: record a typed field when the block or task is written, for example `block_kind: waits | hold | dispatcher`. Decide only on the field and keep the prose for people. The pattern is a discriminated state field, as in Kubernetes' `spec.suspend`, which the module already cites.

**L7-2**
- Severity: major
- Location: `seldon/core/controls.py:943`
- Evidence: the final `else: return None` admits every tool the function does not name. SEL-115 listed three forms, SEL-136 added two names, and L3-1 is the next.
- Why it matters: the root cause is a deny list over a tool set that grows with each CLI release. This diff alone moves the CLI from 2.1.336 to 2.1.354.
- Fix: default deny (Saltzer and Schroeder's fail-safe defaults), with a control that compares the CLI's tool list to the declared one when the lock is refreshed.

**L7-3**
- Severity: minor
- Location: `seldon.yaml:446` (also `must_run` at line 407)
- Evidence: `source_readers` has 15 hand-kept entries, several annotated as added after a miss. `must_run` adds two more files after two escapes.
- Why it matters: the root cause is stated in the file: the recorder does not count `.py` reads, so tests that read source are invisible to selection.
- Fix: have the read hook record `.py` opens that do not come from the import system, and derive the list. The completeness check then becomes a cross-check.

## Lens 8: Configuration keys

No unread key found. I searched `seldon/` and `scripts/` by name for about 40 keys, mostly ones this diff adds, and each appears in code. A name match shows a reference, not that the value has effect. The one setting that matters by its absence is `spend_kill_multiple` (L1-1).

## Synthesis

### Executive summary
1. No blocker was found. Eleven findings are major; several share a cause.
2. No spend level stops a session today, while two accepted rulings say one does.
3. A declared hold that names its wait and also the operator is lifted automatically.
4. A consumer rollback by hand is undone at the next trial slot if the gate is green.
5. A malformed failure-class register from factory raises inside queue evaluation.
6. `ReadMcpResourceDirTool` passes a `**Network:** none` header.
7. Quoting a kept branch in a diagnosis marks it as the task that lands that branch.
8. Several docstrings promise more than the code does (L2-1, L2-3, L2-6, L2-7, L2-10).
9. The tests for holds and rollbacks stop just short of the failing case.
10. The common root causes are decisions read from prose and a deny list over an open tool set.

### Fix first
1. **L2-1:** holds placed on the operator's word are lifted without him.
2. **L3-1:** the network gate has a live bypass; the immediate fix is one constant and one plant.
3. **L1-1:** set the kill multiple, or amend the rulings that say a stop exists. Do L3-2 and L2-4 before enabling it.

### What the suite should add
- Mixed-reason holds, asserted to stay held, for both `block_for_waits` and `block_moves_itself`.
- A rollback followed by a later green trial, asserted not to move the link.
- `read_register` over wrong-typed but valid JSON, asserted to return `error`.
- A plant for `ReadMcpResourceDirTool` and one for an unknown tool name.
- `**Lands:**` with a trailing period, and a task that quotes a branch it does not land.
- `rereferenced` over `~` paths and URLs.
- `seldon cc file` in a project that ignores `cc_tasks/`.

### Verdict
The repository does much of what its README claims, and most guards this diff moved still have a named replacement. Three claims do not hold in this snapshot. Spend ceilings are described and ruled but not enforced. Auditability is broken wherever a verb hard-codes `human`. Resilience fails when one file from another repository is malformed. The hold, landing and network rules are each narrower in code than in their own text, and in each case the gap lets work proceed that the rule says should wait or be refused. This verdict covers the files in this diff and the code paths they reach, not the whole repository, and it does not include a suite result.
