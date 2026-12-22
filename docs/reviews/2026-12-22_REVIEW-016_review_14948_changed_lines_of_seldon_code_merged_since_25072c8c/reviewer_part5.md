# Multi-lens review: part_5.diff against the `quiet-toasting-pixel` snapshot

**Basis**
- I read all of `/tmp/seldon_dec_span/part_5.diff` except a few whole-file headers, plus the snapshot code behind each finding, `CLAUDE.md` and `README.md`.
- From the design notes I read only the text of AD-036-R62 and R63 (AD-036 ADDENDUM 30). I did not read AD-020 or the other notes end to end, so Lens 1 checks invariants as the code, README and those two rulings state them.
- I did not run the suite or lint, as instructed.
- "Probe" means a small script run on temp directories. Those scripts were temporary, sat outside the repository and are deleted. `git status` is clean.

## Removed or changed guards

| Guard in the old code | What it guarded | Where it stands now |
|---|---|---|
| `event_ref._check_ready`: any dirty path refuses | The cut-over commits only its own change | Narrowed. `seldon/core/event_ref.py:409` exempts exactly ` M` or `M ` on the store path, forward direction only. `_forward` reads those bytes under the store lock. A failed `git status` now also refuses. |
| `go._HANDOFF_DATE_PREFIX_RE` and the mtime key | Which handoff counts as newest | Moved to `seldon/core/handoff.py:103` and `:281`. The dotfile and `is_file` filters are at `:333`. |
| `prior_art._REQUIRED` contained `library` | The graph block must exist | `graphs_block` in `seldon/core/prior_art.py` refuses neither or both. |
| `--graph` only with `--library` | Arm and flag must match | Same check against `GRAPHS_ARM`. The old flag is refused by name. |
| `release.prune` protects `current` and `previous` | Never delete a release in use | Extended with `pinned_releases` at `seldon/release.py:385`. |
| `release.resolve`: `SELDON_RELEASE`, then `current` | Which code a process runs | A consumer link now sits between them. Its failure path is L2-1. |
| `parallel_opted_in` compared the directory name | Only a named repository opts in to parallel dispatch | `seldon/core/qc.py:478` uses the primary checkout's name. This deliberately widens it: a linked worktree now counts as its repository. |
| `parse_used`: a value naming no listed hit is refused | An honest `Recall used:` line | Still refused, unless it names a pushed lesson. |
| Artifact `--actor` defaulted to `human` | Attribution | `resolve_cli_actor`. An explicit flag still wins. |
| `go` printed every row, the whole handoff and CLAUDE.md | Completeness of the brief | Bounded, with a pointer to the rest. One pointer is wrong (L2-2). |

I found no guard removed with nothing in its place.

## Lens 1: Scope and invariants

**L1-1**
- Severity: minor
- Location: `seldon/core/prior_art.py:2417`
- Evidence:
```python
ext = by_sub["External"]
if ext and all(r.kind == "web" for r in ext):
    problems.append("External carries only web receipts; at least one graph receipt is "
                    "required, even one that found nothing (AD-036-R1)")
```
- Why it matters: The message states that External needs a graph receipt. The code only refuses an all-web section, so an internal receipt under `### External` satisfies it. The condition predates this change. The new `- saved receipt: <id>` line makes the misplacement easy to miss, because the note no longer shows which arm the id came from.
- Fix: Require `any(r.kind == GRAPH_KIND for r in ext)` after `resolve_saved`. Refuse an `internal` receipt in External, as a `web` receipt in Internal is already refused. Check committed notes against the stricter rule first.

Other invariants checked:
- **Append-only store:** adoption writes through `append_events` only.
- **Saved receipts are re-run, not trusted:** `resolve_saved` runs before the verify arms.
- **Saved store merges by union:** `append_only_paths` in `seldon/core/hooks.py`.
- **Reproducibility** ("Same input slice produces same output", README): I found nothing in the changed files that enforces it.

## Lens 2: Correctness

**L2-1**
- Severity: major
- Location: `seldon/release.py:430`, `:560`, `:564`, `:309`; `seldon/commands/release.py:189`
- Evidence: Probe with a consumer pinned to a release whose directory was then deleted. `current` was healthy.
```
resolve          ReleaseError ... which is not a release
pin              ReleaseError ... which is not a release
rollback         ReleaseError ... which is not a release
pinned_releases  ReleaseError ... which is not a release
```
- Why it matters: One dangling consumer link has three effects, and only a manual unlink clears it.
  - `repin()` catches the error and runs the consumer on the live, unpromoted checkout, although `current` is good. It reports "current is unreadable", which is false.
  - `pin_consumer` and `rollback_consumer` read the broken link first, so neither command can repair it.
  - `pin_newcomers` raises for that consumer, so every later promotion is held at "(pin consumers)", for seldon and all followers.
- Fix:
  - In `resolve`, catch `ReleaseError` from `_consumer_for`, set `note` to name the consumer link, and fall through to `current`.
  - In `pin_consumer`, treat an unreadable old link as `was = None` and overwrite it.
  - In `pin_newcomers`, record the broken link for that repository and continue.
  - Keep `pinned_releases` raising, since it protects deletion.

**L2-2**
- Severity: minor
- Location: `seldon/commands/go.py:180`, used at `:1527` and `:1701`
- Evidence: Probe with a named older handoff that gets cut, and a newer one on disk.
```
**Handoff cut at 299 of 40,000 characters ...** The rest: read `.../2026-01-01_a.md`
or `seldon go --listing handoff` (MCP: `seldon_go(listing="handoff")`).
listing handoff -> new
```
- Why it matters: `seldon go <handoff>` is the resume form `seldon handoff` emits. The command offered for "the rest" prints a different document with no warning. The MCP tool has no handoff parameter, so its pointer can never return the named file.
- Fix: When a handoff was named, print `seldon go --listing handoff <path>` and omit the MCP form, or add a `handoff_path` argument to `seldon_go`.

**L2-3**
- Severity: minor
- Location: `seldon/commands/go.py:227`; crash at `seldon/commands/go.py:475`
- Evidence: `listing_bounds` records "seldon.yaml unreadable" to be "said in the brief (never raised: `seldon go` must render)". Probe with malformed YAML:
```
go.py:1522 assemble_go_context -> go.py:475 _get_r9_notice
-> config.py:65 load_project_config -> ParserError
```
- Why it matters: `_get_r9_notice` catches only `FileNotFoundError` and `ValueError`, so the command ends in a traceback and the new message is never seen. The new `_get_handoff_recall_section` (`:842`) and `_get_register_notice` (`:865`) have the same gap.
- Fix: Load the config once in `assemble_go_context`, turn any load error into one printed problem, and pass the result to the sections.

**L2-4**
- Severity: minor
- Location: `seldon/commands/go.py:1679`
- Evidence: Probe with `go: {ceiling_chars: 5, listing_bounds: {nokey: 3}}`.
```
text form:  problem shown True,  "Brief size" shown True
json form:  problem shown False, "Brief size" shown False
```
- Why it matters: The JSON form applies the bounds but drops both the configuration errors and the over-ceiling notice. It also carries no prior-art backlog section.
- Fix: Add `bounds_problems`, `brief_size` and `prior_art_backlog` keys to `assemble_go_context_as_dict`.

**L2-5**
- Severity: minor
- Location: `seldon/core/adopt.py:120` and `:165`
- Evidence: Probe with `dispatch: {gate_command: null}` and the answer `pytest -q`.
```
questions asked: [..., 'gate_command']
'gate_command' in plan: False    no_gate: False
```
- Why it matters: The question is asked when no usable gate exists, but the answer is kept only when the key is absent. An operator's gate command is silently discarded, and finishes stay blocked `ungated`.
- Fix: Use one predicate for both. If the key is present but empty, replace its value or raise `AdoptError` naming the line to edit.

**L2-6**
- Severity: minor
- Location: `seldon/core/qc.py:790` and `:799`
- Evidence: Probe of `write_points_block`, which returned True both times.
```
qc:                                 qc: {}
  spend_points:  # basis            qc:
    a: 1                              spend_points:
  z: 1                                  a: 2
  spend_points:
    a: 2
```
- Why it matters: A trailing comment on the key, or an inline `qc:` mapping, produces a duplicate key. The read-back check passes because PyYAML keeps the last one. With `qc: {z: 1}` every other `qc` setting would stop being read.
- Fix: Match `spend_points:` with an optional comment and refuse a non-block `qc:`. After writing, compare the whole parsed document with the old one except for this key. Write through a temporary file and `os.replace`.

**L2-7**
- Severity: minor
- Location: `seldon/commands/qc.py:291`; `seldon/core/qc.py:722`
- Evidence: `math.log(kill_multiple)`. Probe with `-1`: `ValueError: math domain error`.
- Why it matters: `--kill-multiple 0` or a negative value gives a traceback, while the two neighbouring options are validated.
- Fix: Refuse a non-positive or non-finite value beside the existing check at `seldon/commands/qc.py:289`.

**L2-8**
- Severity: note
- Location: `seldon/core/adopt_node.py:149`
- Evidence: `if key in seen: continue`. Probe with two live `INFORMS` edges between the same nodes, `v: 1` and `v: 2`: one `link_created` with `v: 1`, and no refusal.
- Why it matters: The command exists for nodes written by raw Cypher, which is where parallel edges can occur. The second edge's properties are dropped without a word.
- Fix: When a repeated key has different properties, add a refusal naming both edges.

**L2-9**
- Severity: note
- Location: `seldon/core/adopt_node.py:190` and `:196`
- Evidence: `read_events` runs, then the graph read, then `append_events`. Only the append takes the store lock.
- Why it matters: Two concurrent adoptions of one node can both see no creating event and both append one. The docstring promises only that a second run is a no-op.
- Fix: Re-read the creating events under the store lock immediately before appending, and refuse if any adopted id now has one.

## Lens 3: Security and egress

**L3-1**
- Severity: minor
- Location: `seldon/core/decisions.py:816-818`, reached from the new `seldon decision lesson`
- Evidence: Probe of `lesson_record` followed by `checked_source`.
```
source '../outside.txt'       -> accepted, text 'secret line', sha256 computed
source '/private/.../outside.txt' -> accepted, same text
```
- Why it matters: The refusal says "is not a file of this repository", but nothing checks that. A lesson can quote any readable file, including `.env`, into a tracked record. An absolute or outside path also cannot be re-checked from another clone. I tested the two functions, not the full register write.
- Fix: In `checked_source`, resolve the path and require it to be relative to the home repository root. Refuse files git ignores. That covers every record kind, not lessons alone.

No new network call appears in the changed code. `recall.context_command` runs through `shlex.split` with no shell, and its output shape is checked.

## Lens 4: Tests

**L4-1**
- Severity: minor
- Location: `tests/test_sel161_a_release_is_promoted_after_the_consumers_gate.py`
- Evidence: The tests cover pinning, trial, roll-back, retention and unreadable configuration. The only `ReleaseError` assertions there are about `rollout_at_utc` (`:269`, `:273`).
- Why it matters: No test in that file breaks a consumer link, which is why L2-1 stands.
- Fix: Add the case described under "What the suite should add".

**L4-2**
- Severity: minor
- Location: `tests/test_sel231_receipts_saved.py:176`
- Evidence: `assert rn[0].as_dict()["reader"] == "factory coordinator FCT-21"`
- Why it matters: The tests prove that a good reader name is recorded. None pastes the tool's own printed template, so L5-1 passes unseen.
- Fix: Take the line from `saved_lines(...)`, put it in a note unedited, and assert that verification fails.

## Lens 5: Provenance and evidence

**L5-1**
- Severity: major
- Location: `seldon/commands/prior_art.py:189`; `seldon/core/prior_art.py:141`, `:1806`, `:2104`
- Evidence: The search prints a complete line that includes the row count:
```
- read-none receipt: saved <id> | graph library | reader <who read them> | rows all 2
```
  Probe with that line pasted unedited:
```
kind graph, status '' (no error), reader '<who read them>', empty True, rows ['r#1','r#2']
```
- Why it matters: R63's receipt attests that someone read the rows and found none on topic. The unedited template resolves cleanly and counts as an empty search, so a "no prior art" sentence may stand beside rows that were returned. Only the ordinary re-run of the receipt remains, and that says nothing about reading. The ledger then names `<who read them>` as the reader.
- Fix: Refuse a reader containing `<` or `>` in `_parse_reference`. Print `rows all <n>` without the count, so the author must supply it. R63 allows the count form, so requiring listed row ids would need an amendment.

**L5-2**
- Severity: note
- Location: `seldon/core/prior_art.py:2389`
- Evidence: The comment says saved references resolve "after corrections, so an erratum's carried receipt is too". `_CORRECTION_RE` (`:164`) admits only `graph|library|internal|web`. Probe: an erratum carrying `saved receipt:` is malformed.
- Why it matters: The comment describes a capability that does not exist. An author following it gets a failed family.
- Fix: Correct the comment, or extend the grammar by a ruling.

## Lens 6: Adopter readiness

**L6-1**
- Severity: minor
- Location: `README.md`, "Install"
- Evidence: Install goes from `pip install -e ".[dev]"` to the full test suite, then a table of sibling checkouts, then "`seldon go` lists every command."
- Why it matters: A new user's first command is a suite that needs Neo4j credentials and, for some tests, other private repositories. No example creates a project or an artifact. `seldon project new` appears only under "Consumers".
- Fix: Add a short "First project" block before the suite: `seldon init`, one `seldon artifact create`, then `seldon go`, with expected output.

**L6-2**
- Severity: note
- Location: `seldon.yaml:1063`
- Evidence: `context_command: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/context_manager.py launch`
- Why it matters: A tracked file carries one machine's interpreter and home directory. On any other machine every launch records a start failure. The launch itself continues.
- Fix: Allow a path relative to the project, or an environment variable, as `recall.audit.repositories_from` already uses a relative path.

## Lens 7: Brittleness

**L7-1**
- Severity: minor
- Location: `seldon/commands/go.py:224`, `:823`, `:842`, `:865`, `:923`, `:969`
- Evidence: Each section loads `seldon.yaml` again and catches its own subset of errors. `listing_bounds` was written to catch everything, and the brief still fails in a neighbouring section.
- Why it matters: The root cause is that "must render" is promised by each section and owned by none.
- Fix: Use one boundary: load once, then render each section through a wrapper that turns an exception into a one-line notice naming the section. This is the bulkhead pattern.

**L7-2**
- Severity: minor
- Location: `seldon/core/qc.py:782`; `insert_into_block` in `seldon/core/adopt.py`
- Evidence: There are two separate line-and-regex YAML editors with different rules for comments and inline mappings.
- Why it matters: L2-6 is a result of this. Each editor finds its own edge cases.
- Fix: Use one shared editor that checks the whole parsed document before and after. A round-trip YAML library is the known pattern, if the dependency is justified.

## Lens 8: Configuration keys

I compared every key name in `seldon.yaml` and `models/registry.yaml` with the text of the tracked code. This is a name match, so a common word can hide an unread key. The unmatched names were test paths under `dispatch.gate`, plus role and model names in the registry, which are data. I found no setting that is declared and unread. The keys this change adds or uses (`go.*`, `recall.context_command`, `recall.context_timeout_s`, `max_previous_hits`, `usage_limit_trial_every_s`) all have readers.

**L8-1**
- Severity: minor
- Location: `seldon/commands/go.py:245`
- Evidence: Unknown keys are reported only under `go.listing_bounds`. Probe with `go: {bogus: 1}`: nothing is said.
- Why it matters: A misspelled `ceiling_chars` or `handoff_chars` is ignored and the default is used without a word, although the same function reports a misspelled listing key.
- Fix: Report any key of `go:` that is not `listing_bounds` or one of `sizes`.

**L8-2**
- Severity: note
- Location: `seldon.yaml:1122`
- Evidence: The `go:` block declares `listing_bounds`, `ceiling_chars` and `handoff_chars`. `claude_md_chars` is read by code but not declared.
- Why it matters: The limit that cuts the project CLAUDE.md cannot be found where its siblings are.
- Fix: Declare `claude_md_chars: 30000` with its basis.

## Synthesis

**Executive summary**
1. No blocker. Two major findings, twelve minor, five notes.
2. Every guard the diff changed still has an enforcing line, or was narrowed on purpose.
3. One dangling consumer link sends that consumer to unpromoted code and holds every later promotion.
4. The pin and roll-back commands cannot repair that link.
5. The read-none receipt accepts the tool's own unedited template as proof that rows were read.
6. `seldon go` points to the wrong document when a named handoff is cut.
7. `seldon go` still crashes on malformed YAML, although new code says it will not.
8. The JSON brief hides configuration errors that the text brief shows.
9. Dispatch adoption can discard the gate command it just asked for.
10. A lesson can quote a file outside the repository, against its own error message.

**Fix first**
1. L2-1: fall back to `current` on a broken consumer link, and let `pin_consumer` replace it.
2. L5-1: refuse a placeholder reader and stop printing the row count.
3. L3-1: confine record sources to the home repository.

**What the suite should add**
- A dangling consumer link: `resolve` returns `current` with a note, `pin_consumer` repairs it, and another repository's promotion proceeds.
- The printed read-none template, pasted unedited, fails verification.
- An internal saved receipt alone under `### External` fails.
- `seldon go` renders with a malformed `seldon.yaml`, in text and JSON.
- The pointer printed for a cut, named handoff returns that handoff.
- `write_points_block` on a commented key and on an inline `qc:` leaves no duplicate key.
- `adopt` with an empty `gate_command` keeps the answer.
- `decision lesson --source ../x` and an absolute path are refused.

**Verdict**

For the files in this diff, the repository largely does what it claims. Store changes are appended rather than edited, saved receipts are content-addressed and re-run, and the cut-over exemption is narrow. The claims fail at two edges. Release pinning promises that a consumer runs a known release, yet one bad link silently puts it on unpromoted code and stops promotion for everyone. The prior-art gate promises evidence that rows were read, yet it accepts a line the tool wrote itself. README's reproducibility guarantee has no enforcement that I found in this code. I did not run the suite, so this verdict rests on reading and small probes.
