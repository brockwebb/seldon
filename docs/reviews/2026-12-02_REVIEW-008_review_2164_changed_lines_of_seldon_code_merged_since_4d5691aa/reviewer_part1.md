# Review: change `/tmp/wk_b8x3/change.diff` against snapshot `sharded-yawning-bumblebee`

**Scope and limits.** I read the whole diff (3,157 lines, 50 files) and then the snapshot code it touches. As instructed I did not run the suite or spawn subagents. ruff is not installed. `python -m pyflakes seldon scripts/sel084 scripts/sel088 scripts/sel089` reports 3 messages, at `seldon/commands/cc.py:1016`, `seldon/commands/dispatch.py:3233` and `seldon/commands/dispatch.py:3235`. All three carry `# noqa: E402,F401`. The scripts are clean.

**The diff does not match HEAD for one file.** In the diff, `seldon/core/verdict_work.py` has 345 lines. On disk it has 350, because commit `6f69cef9` (SEL-095, `judge_path`) landed after the diff was cut. I reviewed the code on disk.

## Removed or changed guard lines, and what guards them now

| Removed or changed line (diff) | What it guarded | What guards it in the snapshot |
|---|---|---|
| `events.py`: `fcntl.flock(fd, fcntl.LOCK_EX)` | Mutual exclusion on the store, with an unbounded wait | `_acquire` (`seldon/core/events.py`, the `LOCK_EX \| LOCK_NB` poll). Exclusion is kept. Waiting now gives up after `lock_wait_s` (default 300 s, unmeasured). On timeout the fd is closed (`events.py:304-306`). |
| `config.py`: `return yaml.safe_load(f)` | Nothing (no validation) | `event_store_refusal` (`events.py:153`). The new guard misses `event_store: null`; see L2-5. |
| `qc.py` `parallel_cap`: `except ValueError: return PARALLEL_FIRST_MAX` | An undated first reading still counted as an opt-in at cap 2 | `_counts` and `READING_UNDATED` in `parallel_readings`. Stricter: an undated reading now opts nothing in. |
| `qc.py` `parallel_findings`: the inline no-baseline finding | Naming a record with no baseline | `_reading_finding`, which covers all three problems |
| `controls.py` `_stack_move`: `if program not in _STACK_PROGRAMS: return None` | Only a first-word `cd`/`pushd`/`popd` moves the reading | `_stack_command` (`controls.py:311-340`). A bare `cd` changed from "stay" to "follow `~`" (`controls.py:361-362`). That opens the gap in L3-1. |
| `reconcile.py`: `register_committed_tasks(..., "desktop")` | Actor identity on Desktop registrations, and through it the foreign-line filter in `_commit_registration_lines` | The actor is now `dispatcher`. The filter at `cc.py:741-743` now accepts any concurrent `dispatcher` line as the registration's own. Nothing replaces the old exclusion; see L5-1. |
| `artifacts.py` `remove_link`: `append_event` then a separate projection session | Log written before the graph (AD-001) | `commit_writes` (`artifacts.py:104-107`). Same order. |
| `go.py`, `issue.py`, `result.py`, and others: removed imports and f-strings | Nothing (lint only) | n/a |

---

## Lens 1: Scope and invariants

**L1-1**
- Severity: major (plausible; I could not read the consumer repositories)
- Location: `seldon/core/verdict_work.py:243`; resolution at `seldon/core/prior_art.py:2434-2438`
- Evidence: the filed task's line is `"**Governing:** AD-036 (R1: ... R4: ... R38: this filing)"`. `governing_notes` resolves every bare id with `(project_dir / s.design_dir).glob(f"*{ident}_*.md")`, which looks only in **this** project's design directory.
- Why it matters: the dispatcher files verdict work in every gated project. The invariant "c14 cannot hold the work that clears c14" (`verdict_work.py:217`) is proven only for seldon, where AD-036 is in the baseline (`tests/test_sel088...:86-96`). In a consumer that has its own unverified `*AD-036_*.md`, the verdict task is itself held by c14. It then sits in `proposed`, which `plan` counts as open forever (L2-2), so it never escalates.
- Fix: write the Governing reference as a qualified cross-repo reference (`seldon:AD-036`), and make `governing_notes` skip qualified ids that point at another repository. Add a test that renders the task into a temporary consumer whose own `AD-036_x.md` is unverified, and asserts `registration_holds == []`.

## Lens 2: Correctness

**L2-1**
- Severity: major
- Location: `seldon/core/verdict_work.py:124-145` (grouping), `:176-187` (`plan`), `:252` (Touches)
- Evidence: `by_note.setdefault(u["note"], [])` groups by member note. Since SEL-095, each member is judged by its family's verdict (`pa.judge_path`, `:138`). Each held member of one family therefore gets its own `file` entry, its own token and its own task. The rendered `**Touches:** {note}, ...` lists only that member, while step 5 tells the agent to write a new addendum to the family.
- Why it matters: two held addenda of one family produce two paid tasks (0.55M tokens each) doing the same family's work. Their declared Touches do not overlap, so parallel dispatch can run them together, and each new addendum changes the family's bytes for the other.
- Fix: key held notes, filings, refusals and exhaustion by family base (`row["family"] or note`) with the family's sha256. Render one task per family, with the family glob (`docs/design/<ID>_*`) in Touches.

**L2-2**
- Severity: minor
- Location: `seldon/core/verdict_work.py:178`, `ENDED_STATES` at `:49`
- Evidence: `running = [f for f in mine if states.get(f.get("task_id")) not in ENDED_STATES | {None}]`
- Why it matters: a verdict task stuck in `proposed` or `blocked` (held, refused by static checks, waiting) counts as open indefinitely. The retry budget never runs out and the `prior_art_work_exhausted` escalation never fires. That escalation is the one path to a person.
- Fix: a filed task that has not launched within a configured interval (or that is itself held) counts as an ended attempt, or escalates directly. Read the interval from `dispatch.verdict_work`.

**L2-3**
- Severity: minor
- Location: `seldon/core/verdict_work.py:332-338`; broad catch in `seldon/commands/dispatch.py` `_verdict_work`
- Evidence: `got = file(content, name)` commits and registers the task. Only after that does `emit(EVENT_FILED, ...)` write the record `plan` dedupes on. If `emit` raises (for example the new `StoreLockTimeout`), `_verdict_work` prints the error and returns. The next pass finds no `EVENT_FILED` and files the work again.
- Why it matters: the per-note bound depends on a second, non-atomic write.
- Fix: record the note and sha on the filed task's own `artifact_created` (a property such as `verdict_work_for`), and have `plan` read filings from the graph. One write, one source of truth (the outbox/idempotency-key pattern).

**L2-4**
- Severity: minor
- Location: `seldon/commands/cc.py:1579-1591`, `:1605`
- Evidence: the comment says "after every refusal, so nothing is recorded for a registration that then refuses". But `gc.verify_missing` calls `pa.record_verdict` before `raise ValueError(f"{refusal} File: {rel_path}")` at `:1591` and before the `gc.commit` refusal at `:1605`.
- Why it matters: a refused registration leaves uncommitted verdict lines. `commit_leftovers` on the next pass sweeps them, so the impact is low, but the stated invariant is false.
- Fix: either move `verify_missing` after `gc.commit` succeeds, or correct the comment and rely on `commit_leftovers` explicitly.

**L2-5**
- Severity: minor
- Location: `seldon/core/events.py:158`; readers at `seldon/core/returns.py:627`, `seldon/commands/cc.py:733`, `seldon/core/dispatch.py:2077`, `seldon/commands/dispatch.py:391`, `seldon/core/prior_art.py:1672`
- Evidence: with `event_store:` set to null, `event_store_refusal(c)` returns `None`, and then `(c or {}).get('event_store', {}).get('path')` raises `AttributeError: 'NoneType' object has no attribute 'get'`. I reproduced this with a temporary yaml.
- Why it matters: the load-time validator was added to refuse malformed blocks. It passes the one form that crashes every reader.
- Fix: in `event_store_refusal`, treat a present key with a null value as "must be a mapping". The real fix is L7-2 (a single accessor).

**L2-6**
- Severity: note
- Location: `seldon/commands/cc.py:1585`, `seldon/core/governing_commit.py` `verify_missing`
- Evidence: registration now runs `pa.verify_note` synchronously. `scripts/sel089/verify_all.yaml:20` records a single verify taking more than 10 minutes.
- Why it matters: registration is called from MCP `seldon_cc_register` and from the reconciler inside a dispatcher pass. A long verify blocks the pass, or times out the MCP child.
- Fix: bound the verify with a configured timeout at registration. If it times out, leave the hold and the verdict-work path in place.

## Lens 3: Security and egress

**L3-1**
- Severity: major
- Location: `seldon/core/controls.py:361-362` and `:424` (`_resolve` expands `~` with the hook's own HOME)
- Evidence, from `simple_commands(cmd, Path('/var'))`:
  ```
  'HOME=/tmp/p; cd && cat g/x'           -> (['cat','g/x'], '/Users/brock')
  'export HOME=/tmp/p && cd && cat g/x'  -> (['cat','g/x'], '/Users/brock')
  'HOME=/tmp/p cd && cat g/x'            -> (['cat','g/x'], '/private/tmp/p')
  ```
- Why it matters: SEL-087 says the guard now follows a bare `cd` to `$HOME`. It does so only when HOME is assigned on the `cd` command itself. When HOME is assigned or exported in an earlier command on the same line, the guard reads the hook's home while the shell goes elsewhere. `HOME=<guarded parent>; cd && cat <name>/<file>` gets past the guard. This spelling is neither a planted control nor a declared known gap.
- Fix: in `simple_commands`, track assignments and exports of `HOME` (and `CDPATH`) on earlier commands of the line. A bare `cd` after one becomes `("unknown",)`. Add the spelling as a planted control, or list it in `KNOWN_GAP_SPELLINGS`. The class fix remains PL-018 (OS-enforced deny).

**L3-2**
- Severity: minor (plausible)
- Location: `seldon/core/events.py:203-207`
- Evidence: `return Path(tempfile.gettempdir()) / HOLDER_DIR_NAME / ...`
- Why it matters: the merge round (a launchd agent) writes the holder record, and an interactive session reads it. Unless launchd sets `TMPDIR` for the agent, the agent resolves `/tmp` while the shell resolves `/var/folders/.../T`. The waiter then reports "no holder is recorded", which is wrong in exactly the case the feature exists for. Nothing in `seldon/` sets `TMPDIR`.
- Fix: put holder records at a fixed per-user path that does not depend on the environment, for example `confstr("CS_DARWIN_USER_TEMP_DIR")` or a path under `~/Library/Caches/seldon`, or configure it.

**L3-3**
- Severity: note
- Location: `seldon/commands/go.py:680`
- Evidence: the briefing prints ``launchctl kickstart -k gui/$(id -u)/{label}``, which "stops the pass and the session it runs".
- Why it matters: agents read `seldon go`. This is a pasteable command that kills a running session, offered with no confirmation step.
- Fix: say what it destroys and mark it as an operator-only step, not an agent remedy.

## Lens 4: Tests

**L4-1**
- Severity: major
- Location: `tests/test_sel088_held_fail_gets_verdict_work.py:86-96`
- Evidence: `assert governing == ["docs/design/AD-036_prior_art_receipts_gate.md"]` runs only against seldon's own tree, where AD-036 is in the baseline.
- Why it matters: the invariant passes only because of seldon's baseline. It is untested for the consumers this code runs in (L1-1).
- Fix: add a consumer-fixture test.

**L4-2**
- Severity: major
- Location: `tests/test_sel087_part_a.py`
- Evidence: there is no case with HOME assigned or exported in an earlier command of the line.
- Why it matters: L3-1 passes the suite.
- Fix: parametrize with `HOME=x; cd`, `export HOME=x &&`, and `HOME=x CDPATH=y; cd name`.

**L4-3**
- Severity: minor
- Location: `tests/test_sel088...`
- Evidence: no test covers two held members of one family (L2-1), a verdict task stuck in `proposed` (L2-2), or `emit` failing after `file` succeeds (L2-3).
- Fix: three unit tests against `plan` and `act` with injected callables.

## Lens 5: Provenance and evidence

**L5-1**
- Severity: minor
- Location: `seldon/core/reconcile.py:558`, `seldon/commands/cc.py:1703-1704`, `:741-743`
- Evidence: registration now runs as actor `dispatcher`. `_commit_registration_lines` accepts every line whose actor is in `{actor, GOVERNED_ACTOR}`.
- Why it matters: lines a concurrent dispatcher process writes (lane supervisors, launches) now pass the foreign-line check. They get committed under "register: record of <file> ... written by its registration", which is false attribution.
- Fix: pass the registration's own event ids, or filter by `session_id` and event type, instead of by actor.

**L5-2**
- Severity: note
- Location: `seldon/core/review_findings.py:277-280`
- Evidence: `dedupe-links` removes every copy and then `plan_link` creates a new edge stamped with the dedupe actor and a new `created_at`.
- Why it matters: the graph edge loses who first asserted the link and when. Only the log keeps it.
- Fix: carry the earliest copy's properties into the recreated link.

**L5-3**
- Severity: note
- Location: `scripts/sel084/census.py:75-79`
- Evidence: `except json.JSONDecodeError: continue`. Undecodable store lines are dropped from a census that is cited as evidence, and the count of dropped lines is not reported.
- Fix: count the skipped lines and print them in the report.

## Lens 6: Adopter readiness

Nothing in this diff changes what a new user sees. `test_sel081_the_readme_names_every_dev_extra` pins the README's extras.

## Lens 7: Brittleness

**L7-1**
- Severity: major
- Location: `seldon/core/graph.py:86` (`CREATE (a)-[r:{rel_type} $props]->(b)`)
- Evidence: SEL-085 adds a check for links already present, but only in `plan_trace_writes` (`review_findings.py:205`, `:223`), plus a `dedupe-links` repair command.
- Why it matters: the root cause is a non-idempotent projection. Every other `plan_link` and `create_link` caller, and replay itself, still duplicate an edge whenever an assertion is repeated. The present-set check is also read-then-write, so two concurrent `issue update` runs still duplicate.
- Fix: project links with `MERGE` on `(from, rel, to)`, the idempotent-upsert pattern (PROV-O: one assertion per relation). Then retire the per-caller check.

**L7-2**
- Severity: minor
- Location: `seldon/core/events.py:120` with at least 9 readers (`hooks.py:545`, `dispatch.py:2077`, `returns.py:627`, `prior_art.py:1672`, `reconcile.py:235`, `cc.py:733`, `cc.py:1398`, `commands/dispatch.py:391`, `commands/dispatch.py:1667`)
- Evidence: the key is now pinned to `EVENTS_FILENAME`, but every reader still computes `.get("event_store", {}).get("path", "seldon_events.jsonl")` with a literal default.
- Why it matters: this is the drift REVIEW-005 F-03 was about, kept in place behind a load-time refusal. It is also the source of L2-5.
- Fix: one accessor, `events.store_path(project_dir)`, used by every reader. Then drop the config key or derive it from that accessor.

**L7-3**
- Severity: minor
- Location: `seldon/commands/go.py:638-646`
- Evidence: the check for stale code compares the lease's `acquired_at` against the `st_mtime` of the store modules in the process running `seldon go`.
- Why it matters: any checkout that touches the file triggers a false alarm. Running `go` from a worktree compares the wrong tree.
- Fix: write a digest of the code into the lease at acquire time (the same idea as the existing `enforcing_code_digest` in `controls.py`) and compare digests.

## Lens 8: Configuration keys

**L8-1**
- Severity: minor
- Location: `scripts/sel089/verify_all.yaml:16`
- Evidence: `model_call_ceiling: 0 # ... (recorded, not enforced)`. No code reads it (grep finds hits only in the yaml files, including `scripts/sel095/reverify.yaml:17`).
- Why it matters: Section 15.5 requires ceilings read from config. This one looks like a ceiling and is not.
- Fix: either enforce it (refuse to start if `verify_argv` could call a model) or delete the key.

All of `dispatch.verdict_work` (`enabled`, `max_filings_per_note`, `spend_tokens`, `prefix`) and `event_store.lock_wait_s` are read and validated.

---

## Synthesis

1. The change has six parts: a store-path pin with a bounded store lock (SEL-081), verdict recording at registration (SEL-084), dispatcher-filed verdict work (SEL-088), cd-wrapper handling in the guard (SEL-087), R9 reading validation (SEL-086), and idempotent trace links (SEL-082/085).
2. Most of it is careful and tested. The new failure modes are in SEL-088 and SEL-087.
3. Verdict work is keyed per member note while c14 judges per family, so one family's work is filed and run more than once, concurrently (L2-1).
4. The filed task's `Governing: AD-036` resolves locally, so in a consumer that has its own AD-036 it can be held by c14 (L1-1).
5. A held or stuck verdict task counts as open forever, so the escalation never fires (L2-2).
6. The guard reads a bare `cd` after an earlier `HOME=` or `export HOME=` against the wrong directory. This is a bypass that is neither planted nor declared as a gap (L3-1).
7. Link duplication is patched in one caller; the projection's `CREATE` is the root cause and remains (L7-1).
8. The store-path pin leaves nine readers with literal defaults, and accepts a null block that crashes them (L2-5, L7-2).
9. Moving the reconciler's actor to `dispatcher` weakened the foreign-line filter on registration commits (L5-1).
10. Every pyflakes message in the package is noqa'd; no suite result was recorded this session.

**Fix first:**
1. L2-1: key verdict work by family.
2. L3-1: treat a bare `cd` after a line-level HOME change as unknown.
3. L1-1 together with L2-2: qualify the Governing reference, and make a stuck verdict task count against the budget.

**What the suite should add:**
- A consumer-fixture test that the verdict task's Governing line holds nothing.
- Two held members of one family yield one filing.
- A `proposed` verdict task past an interval escalates.
- `emit` failing after `file` succeeds does not refile.
- HOME assigned or exported on an earlier command of the line.
- `event_store: null`.
- A replay of two identical `link_created` events yields one edge.

**Verdict.** Measured against the governing notes it cites, the change mostly does what it claims:
- The store lock is bounded and names its holder.
- Missing verdicts are produced at registration.
- R9 readings are validated.
- Return closures carry PROV-style provenance.

Two stated invariants do not hold in general:
- "c14 cannot hold the work that clears c14" holds only where AD-036 is in the local baseline, that is, in seldon itself.
- "A bare `cd` follows `$HOME`" holds only when HOME is assigned on the `cd` command itself.

The retry bound in verdict work rests on a per-member count, a separate event write and an open-state test that never times out. So it does not bound the work the way AD-036-R38 describes.
