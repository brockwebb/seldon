# RESULT: SEL-085, REVIEW-005 F-03 and F-04 linked to AD-034-R44; the second REMEDIATED_BY edge traced to seldon and removed

**Task:** `cc_tasks/2026-12-01_SEL-085_review005_f03_and_f04_are_linked_to_ad034_r44_and_the_second_remediated_by_edge_is_traced.md`.
**Branch:** `worktree-foamy-sprouting-map`, base `69a5c031`. Not merged or completed here: the dispatcher merges on green
and completes.
**Addenda:** none exist (`*SEL-085*ADDENDUM*.md` and `*sel_085*ADDENDUM*.md` matched nothing).

Recall used: seldon:AD-034-R44

AD-034-R44's ruling text decided the F-05 question below. The SEL-077 trace form (full task UUIDs, `fixed`,
`REMEDIATED_BY`, `VERIFIED_BY`) was already on the seven Issues and needed no change. The other hits (REVIEW-005's,
SEL-082's and SEL-004's RESULTs, AD-034-R43) were read for context and did not change the approach.

**Spend:** this session only; no model or network calls from code; tokens recorded by `seldon dispatch part-complete --part A`.

## The links made (step 2)

| Finding | Issue | Link | Store line |
|---|---|---|---|
| F-03 | `40e4d874-fb04-4a60-ba71-043203ad68e5` | `CHANGES seldon:AD-034-R44` (node `3de7b7e4`) | 17000 |
| F-04 | `b15c0484-7718-45f2-ac03-1b9e69f3a47d` | `CHANGES seldon:AD-034-R44` | 17001 |

Both acceptance checks pass: `seldon issue show <id> | grep -q 'seldon:AD-034-R44'` for each. The `CHANGES
seldon:AD-034-R43` links SEL-081 made stay: R44 amends R43 and does not replace it.

**F-05 (`17ef680f`) is not linked to R44.** R44's ruling text governs three things: the store's one path, a bounded
wait for its lock, and no appending process started inside the merge window. F-05 is a different problem. A
long-lived process that started before SEL-078 appends without the lock, and nothing tells the operator. R44 does not
rule on that. ADDENDUM 20 covers it in §1.3 (evidence) and §4 ("What this does not change"), where it describes the
`seldon go` notice. That notice reads R44's holder record, but the ruling does not make it a requirement. F-05 keeps
its `CHANGES seldon:AD-034-R43`, the rule that "every append takes this lock", which F-05 says holds only after a
restart.

## The duplicate edges (step 3)

**Count:** 7. Each of F-03 to F-09 held `REMEDIATED_BY` SEL-081 (`7ddfd29e`) twice. No Issue had any other trace
edge twice.

**Writers, from `seldon_events.jsonl`:**

| Issue | First edge (line) | Second edge (line) |
|---|---|---|
| F-03 `40e4d874` | 16492 | 16771 |
| F-04 `b15c0484` | 16494 | 16778 |
| F-05 `17ef680f` | 16496 | 16783 |
| F-06 `700caca3` | 16498 | 16755 |
| F-07 `80898845` | 16500 | 16759 |
| F-08 `5ff4c1e4` | 16502 | 16763 |
| F-09 `c437c223` | 16504 | 16767 |

- **First edges:** actor `cc`, session `fe0d9d2a`. That session is the REVIEW-005 session (its `session_identity`
  is line 16455, dispatched for task `49375119`). It wrote them between 07:15:26 and 07:15:32Z, when its `issues` run
  created each Issue already queued to SEL-081.
- **Second edges:** actor `cc`, session `d16f64e3`, the SEL-081 session. They were written between 11:54:08 and
  11:54:31Z by `seldon issue update <id> --disposition fixed --remediated-by 7ddfd29e-… --verified-by …`.

So seldon wrote both edges, not factory. `seldon.core.review_findings.plan_trace_writes`, the code under `issue
update` and `issue create`, planned a `link_created` for every reference it was given without checking whether the
Issue already had that edge. Nothing is filed to factory.

**The fix** (commit `d0536988`):

- `plan_trace_writes` reads the Issue's outgoing edges first. It plans no link the Issue already has, and no link
  already planned in the same call. A skipped link prints as `<REL> <ref> (already present)`. A test reference given
  twice now creates one Script, not two.
- New `seldon issue dedupe-links <issue id>...` command. For every trace edge (`REMEDIATED_BY`, `VERIFIED_BY`,
  `CHANGES`) an Issue holds more than once, it plans a `link_removed` and then one `link_created`, through
  `commit_writes`. It checks every id before the first write. An Issue with no repeated edge writes nothing.
  - The store's projection and replay (`graph.remove_link`, `sync._apply_event`) delete every copy of a removed edge,
    so this order leaves exactly one edge, both live and on replay.
  - The store keeps the history of the duplicate. No line was edited.
- `seldon.core.artifacts.plan_remove_link` is the new planned form of the `link_removed` event. `remove_link` now uses
  it, with the same event and the same projection.

**Prior art:** W3C PROV-O, as the task names it (one assertion per relation; a duplicate adds nothing and doubles a
count). The repair is AD-001's event-sourced correction: a compensating event, not a rewrite of the log.

**Removed through the governed command:** `seldon issue dedupe-links` on all seven Issues printed
`REMEDIATED_BY 7ddfd29e-… 2 -> 1` for each. Store lines 17002 to 17015 hold the seven `link_removed` and
`link_created` pairs. A second run printed `no repeated edge` for all seven. `seldon issue show 40e4d874…` now lists
`REMEDIATED_BY` SEL-081 once. None of the seven is among `seldon issue orphans`' 12.

## Tests

`tests/test_sel085_trace_links_idempotent.py`, 6 tests, `-k sel085`. All 6 were red on base `69a5c031`
(`docs/evidence/sel085/red_on_base.txt`) and are green after the fix:

- `update` given links the Issue already has adds no edge and no event, and says `already present`;
- one task named twice in one `update` gives one edge and one event;
- a test named twice in one `create` gives one Script and one edge;
- `dedupe-links` collapses a doubled edge to one, appends `link_removed` then `link_created`, and a `full_replay` of
  the store gives the same single edge;
- `dedupe-links` on an Issue with no repeated edge writes nothing;
- `dedupe-links` refuses an unknown id and writes nothing.

SEL-021's tests, `tests/test_sel021_review_findings.py`, still pass (38 together with SEL-085's).

**Full suite** (`-n 6`, run on commit `d0536988`, 2026-12-01): 4,307 passed and 8 skipped in 25 min 21 s, EXIT 0, on
the first run.

## Commits

- `d0536988`: the fix, the tests and the red evidence.
- This RESULT's commit: the RESULT and the store lines 17000 to 17015.
