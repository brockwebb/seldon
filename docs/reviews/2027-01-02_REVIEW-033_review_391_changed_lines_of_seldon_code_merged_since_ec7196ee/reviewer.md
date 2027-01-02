# Review: change of 2027-01-01 to 01-02 (gate reds, register closings, evidence wording, resumable `init`)

## What was run

Everything ran through `review_run.py`, which gives no network, no database and an empty environment. The test suite and lint were not run, as instructed.

- **Snapshot against diff.** Seven of the eight changed files hash to the diff's "after" blob. `models/models.lock.yaml` does not: the snapshot holds the next daily recheck (`b3c8d220`, 2027-01-02).
- **Not in the diff.** The snapshot also holds `4a61726f` (SEL-400), which changes `seldon/commands/go.py` and `seldon/core/handoff.py`. I did not review it.
- **Imports.** All six changed modules import alone in a fresh process.

| Ran | Came back |
|---|---|
| `own_reds`: a red, then a pass of that file | dirty pass: still red. Clean pass: cleared. |
| `main_reds`: a red scheduled run with no commit, or a commit not on main | `{None: [run]}` in both cases. With a commit on main, the file is named. |
| `r42_due` and `main_reds`: a later full pass on a **dirty** tree | `due: True`, "main is green"; `main_reds` is `{}` (L2-3) |
| `short_of` / `ruled_short`: red, timed-out, deferred and requested gates, and none | each cause has its own words; the two agree |
| `_amended_elsewhere` on a real git repository with two worktrees | finds the amendment, ignores an unrelated record, and refuses conflict markers, an empty file and a list. Non-UTF-8 bytes raise `UnicodeDecodeError` (L2-5). |
| `init_command` and `finish_database`, graph and ontology sync replaced by stand-ins | Neo4j down, then up: seeded once, then refused. Four other cases went wrong (L1-1, L2-1, L2-2, L2-4). |
| `project_new` | imported only; its step order was read, not run |
| `_print_plan` | read only |

A case that works shows only that case. The stand-in graph shows control flow, not Neo4j's own behaviour.

## What the removed or changed lines guarded

| Line removed or changed | What it guarded | Now |
|---|---|---|
| `init`: `if config_path.exists(): … Aborting` | never re-initialise a project | moved earlier, `init.py:319-333`; only the database step can run |
| `init`: `_database_has_artifacts(...) and not force` | never attach to another project's graph (AD-026) | kept for a first init (`init.py:154-156`). **On the new resume path nothing refuses with that reason (L1-1).** |
| `init`: `config_path.unlink()` on collision | a clean retry | kept, `init.py:432-437`; not done on the resume path |
| `init`: sync point written before seeding | nothing | now written last, as the completion mark, `init.py:164-169` |
| `init`: one ledger write per task | nothing; a cut left half the tasks | one write, `init.py:62-64` |
| `project new`: `seldon.yaml` present means `ok` | nothing | `project.py:94-105` |
| `completion_gate`: the boolean `ruled_short` | short evidence is refused | same conditions in `short_of`, `completion_gate.py:349-369` |
| `decisions`: unreadable pending records skipped | nothing; it failed open | refused, `decisions.py:1227-1237`, `1255` |
| `gate_plan`: any pass clears an own red | nothing | `not p.get("dirty")`, `gate_plan.py:539`, `542` |
| `gate_plan`: an unplaceable closure passed over | nothing; it failed open | kept under `None`, `gate_plan.py:987-988` |

## Lens 1: scope and invariants

**Enforced:**
- Evidence short of the gate that was due is refused: `completion_gate.py:467-469`, `dispatch_worktree.py:2310`.
- A closing is refused while another checkout holds an amendment: `decisions.py:1305`.
- A dirty gate does not clear a branch's own red: `gate_plan.py:539`, `542`.

### L1-1
- **Severity:** major
- **Location:** `seldon/commands/init.py:209-210`, `216-217`, `321-324`; `seldon/commands/project.py:96`
- **Evidence:** another project's graph already has the name, and the first `init` ran while Neo4j was down.
```
first init : exit 0, "The database was not set up. ... run this again ...: seldon init three"
second init: exit 1, "seldon.yaml already exists. Aborting."
                     "Neo4j database 'seldon-three' was set up before."
finish_database -> status='present'        this project's log: 0 artifacts
the same collision with Neo4j up: "Error: ... already contains artifacts", seldon.yaml removed
```
- **Why it matters:** AD-026 (line 49) says `init` fails loudly when the target holds artifacts, to close the "silent-attach gap". Here the user follows the printed instruction and is told the other project's graph is their own. `project new` prints `ok  seldon.yaml present`. Later writes go into that graph, and once this project's log has an event, `seldon rebuild` deletes the other project's nodes (`sync.py:285-336`). The old code also missed this on a second run, but it did not recommend the second run or claim the database was this project's.
- **Fix:** in `finish_database`, compare the graph with this project's event log. If the graph holds artifact ids the log lacks, return a new `collision` status. `init` and `project new` then refuse with the existing collision message.

## Lens 2: correctness

### L2-1
- **Severity:** minor
- **Location:** `seldon/commands/init.py:104-106`, `126-127`; `seldon/core/artifacts.py:140-143`
- **Evidence:** the connection was cut after 2 of the 5 `paper` tasks were projected.
```
first init : "The database was not set up. ... run this again"
log 5   graph {'art': 2, 'sync': False}
second init: exit 1, "... 'seldon-two' was set up before."
graph afterwards: {'art': 2, 'sync': False}
```
- **Why it matters:** `_set_up_database` says it is "Safe to run again after any failure". Each projection is its own statement, so a cut between them leaves artifacts and no sync point, which `_database_is_set_up` reads as finished. The graph lacks tasks, the ontology is never synced, and nothing names `seldon rebuild`.
- **Fix:** treat "artifacts but no sync point, and every graph id is in this log" as unfinished, and complete it with `full_replay`. It is the same comparison as L1-1.

### L2-2
- **Severity:** minor
- **Location:** `seldon/commands/init.py:161-162`, `180-184`
- **Evidence:** the cut came before the first projection, or the database of a project in use was lost.
```
second init: exit 0, "ready; no task was seeded ... Run `seldon rebuild` to put them in the graph."
log 5   graph {'art': 0, 'sync': True}
```
- **Why it matters:** the sync point, documented as meaning "the step is complete", is written over an empty graph. By `init.py:104-106` every later run then reads "set up before", so the advice to rebuild appears once. `project new` counts that run as `changed`, not `refused`.
- **Fix:** when `in_use and not held`, call `full_replay` here. The graph holds no artifacts, so the replay deletes none.

### L2-3
- **Severity:** minor (not added by this change; the same fault as the one it fixes)
- **Location:** `seldon/core/gate_plan.py:868-878`, `940`, `494-501`
- **Evidence:** `_green_reading` tests tier, outcome and commit, never `dirty`.
```
r42_due, later full pass with dirty=True -> True, "main is green: gate_run full ..."
main_reds after the same pass            -> {}
last_full_pass                           -> returns the dirty run
```
- **Why it matters:** a session that has not yet committed has main's commit as its HEAD. Its full pass with an uncommitted repair therefore reads as proof that main is green. That spends a blocked branch's single R42 re-gate, and it also postpones the scheduled run (`gate_plan.py:750`). R34 and Amendment 72.2 say a dirty gate answers nothing, but only `own_reds` applies it. A merge still needs its own gate.
- **Fix:** refuse `p.get("dirty")` in `_green_reading` and `last_full_pass`.

### L2-4
- **Severity:** minor
- **Location:** `seldon/commands/init.py:317-333`; `seldon/commands/project.py:94-95`
- **Evidence:**
```
init three --force (Neo4j down), then init three --force (up): exit 1, "was set up before"
init five --template paper (down), then init other --template blank: exit 0, "template 'paper', 5 bootstrap tasks seeded"
```
- **Why it matters:** the arguments on the second run are dropped without a word. A forced attach that Neo4j interrupted cannot be finished by the command the warning prints, and that warning also omits `--force` (`init.py:449-450`).
- **Fix:** pass `force` through `finish_database`, include it in the printed command, and refuse a name, template or `--database` that differs from `seldon.yaml`.

### L2-5
- **Severity:** note
- **Location:** `seldon/core/decisions.py:394-399`, `1233-1236`, `1262`
- **Evidence:** a pending file with non-UTF-8 bytes gives `UnicodeDecodeError`, not `RegisterError`. A record whose `amends` is a mapping instead of a list gives `None`, so the closing goes ahead.
- **Why it matters:** the first still refuses, but as a traceback that names no file. The second fails open. Both need a file the command did not write.
- **Fix:** in `_event_or_refuse`, catch `UnicodeDecodeError` and refuse an `amends` that is not a list.

## Lens 3: security and egress

No finding in the changed lines. They add no network destination and print no credential. The project name is quoted with `shlex.quote` (`init.py:450`). The database name goes into Cypher inside backticks, as before (`init.py:149`).

## Lens 4: tests

### L4-1
- **Severity:** major
- **Location:** `tests/test_a_first_init_with_no_graph_can_be_finished.py:113-119`
- **Evidence:**
```python
"""Another project's graph under this name, or one from before the sync point was written."""
...
assert again.exit_code == 1 and "already exists. Aborting." in again.output, again.output
```
- **Why it matters:** the test names the collision, then accepts the message for "already yours". It holds L1-1 in place.
- **Fix:** split it. A graph with ids foreign to the log must give the collision message from both `init` and `project new`. A graph whose ids are in the log must give "set up before".

### L4-2
- **Severity:** minor
- **Location:** `tests/test_a_first_init_with_no_graph_can_be_finished.py:146-155`
- **Evidence:** `m.setattr(I, "_apply_template", cut_off)` replaces the whole seeding.
- **Why it matters:** the cut lands before the ledger write. The states after it, where L2-1 and L2-2 occur, are not tested.
- **Fix:** cut inside `graph.create_artifact`, before the first task and after the second.

### L4-3
- **Severity:** minor
- **Location:** `tests/test_a_reading_that_cannot_be_trusted_settles_nothing.py:52-58`, `77-92`
- **Evidence:** the dirty-tree cases drive only `own_reds`. In the test files that name `r42_due`, `_green_reading`, `main_reds` or `last_full_pass`, a search for `dirty` finds nothing.
- **Why it matters:** L2-3 is untested.
- **Fix:** add a dirty full pass to the R42 cases and assert that the block waits.

## Lens 5: provenance and evidence

### L5-1
- **Severity:** minor
- **Location:** `docs/design/AD-036_ADDENDUM_38_a_receipt_reaches_a_graph_by_its_former_name.md:17`; `seldon.yaml:158`
- **Evidence:** the note says "squiddy will rename its graph `library` to `ai-ml-literature`". The configuration now says `ai-knowledge-base-literature`. The new name appears nowhere in `docs/design` or `docs/decisions`.
- **Why it matters:** the governing note gives a name that will never exist, and nothing in the design record says why it changed.
- **Fix:** an erratum to ADDENDUM 38 naming the present name and the commit that changed it.

### L5-2
- **Severity:** note
- **Location:** `docs/design/AD-026_init_templates.md` ("Negative / migration"); `seldon/commands/init.py:213-214`
- **Evidence:** AD-026 calls `project.template` "informational, not load-bearing". `finish_database` now chooses the tasks to seed from it.
- **Why it matters:** someone editing that field on the note's word changes what is seeded.
- **Fix:** amend AD-026 with the resume path and the field's new role.

## Lens 6: adopter readiness

### L6-1
- **Severity:** minor (not added by this change)
- **Location:** `README.md:15-49`, `132`
- **Evidence:** the Install section goes from `pip install` to the test suite. `seldon project new` appears only at line 132, in a status list with no command line, and nothing says what to do when Neo4j was down at the first run.
- **Why it matters:** a new user has no first command to run, and the recovery this change built is documented only in `--help` and the warning.
- **Fix:** add a short "First project" section with the exact `seldon project new <path>` line, its expected output, and "if the init step is refused, fix Neo4j and run it again".

## Lens 7: brittleness

### L7-1
- **Severity:** minor
- **Location:** `seldon/commands/init.py:93-110`, `154-162`
- **Evidence:** ownership and completeness are inferred from "a sync point or any artifact", "any artifact", and "any `artifact_created` in the log".
- **Why it matters:** this is the root of L1-1, L2-1 and L2-2. None of the three signals says whose graph it is, and the graph is a projection that can be compared with its log.
- **Fix:** store the project's identity in `_SeldonMeta` when the database is created, and reconcile the graph from the log. The pattern is an ownership marker plus an idempotent projection rebuild.

### L7-2
- **Severity:** minor
- **Location:** `seldon/core/gate_plan.py:494-501`, `539`, `542`, `868-878`, `2307`; `seldon/core/completion_gate.py:405`
- **Evidence:** "a dirty gate is no evidence" is written separately at each reader that has it, and two readers lack it.
- **Why it matters:** this change added the rule at one reader after a review found it missing there. L2-3 is the next one.
- **Fix:** one predicate, such as `is_clean_pass(payload)`, used by every reader that takes a gate as proof.

### L7-3
- **Severity:** minor (by reading only; the order is older than this change)
- **Location:** `seldon/commands/project.py:101-105`, `207-216`
- **Evidence:** a `refused` init step is appended and the run goes on to load the plist and set `dispatch.enabled: true`. `refused` is read only at the end.
- **Why it matters:** the command now knows the database is missing and still switches on the dispatcher. The docstring (line 64) speaks only of "the steps before it".
- **Fix:** skip the plist and enable steps when any earlier step is `refused`, and say so in their lines.

## Lens 8: configuration keys

No finding. I listed every key in `seldon.yaml` and searched the package for each name. The only ones absent are map entries read by iteration: repository names, test files, task classes and the `former_names` row. This shows that a name appears in code, not that its value is used correctly.

## Synthesis

1. The four gate and register fixes do what they say in the cases I ran.
2. `short_of` keeps the conditions of `ruled_short` and gives each cause its own words.
3. The weak part is the resumable `init`.
4. Its main case works: Neo4j down, then up, seeds exactly once.
5. It takes any graph with artifacts to be this project's own, so a name collision is reported as "set up before".
6. A test names that collision and accepts the wrong message.
7. A cut during projection leaves a partial or empty graph that later runs call finished.
8. Arguments on the second run, `--force` included, are dropped silently.
9. The dirty-tree rule was added to one reader; two others still accept a dirty full pass as proof.
10. AD-036 ADDENDUM 38 and AD-026 no longer match the configuration and code.

**Fix first**
1. L1-1 with L4-1: tell this project's graph from another's, and refuse the collision.
2. L2-1 with L2-2: finish an interrupted projection from the log.
3. L2-3 with L7-2: one clean-pass predicate for every reader.

**What the suite should add**
- A collision found on the second run, for both `init` and `project new`.
- A cut inside the projection, before the first task and after the second.
- A second run with `--force`, and one with a different name or template.
- A dirty full pass against `r42_due`, `main_reds` and `last_full_pass`.
- A pending record with bad bytes, and one with a malformed `amends`.
- `project new --dispatch --enable` with a refused init step.

**Verdict.** On the changed code, the repository mostly does what its README claims. Evidence is judged more strictly than before, and unreadable register records now stop a closing. The exception is Recoverability, stated as "Graph state is always consistent" after a crash at any point. An `init` cut during projection leaves a graph that disagrees with its log, and the command offered as the recovery reports it as set up. The same path weakens AD-026's promise that `init` never silently attaches to another project's graph. Both come from inferring ownership and completeness instead of checking the graph against the log, and one comparison would fix both.
