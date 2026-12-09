# RESULT: SEL-197, a return never takes a prefix the consumer's coordination lane matches

**Date:** 2026-12-09. **Task:**
`cc_tasks/2026-12-09_SEL-197_a_return_never_takes_a_prefix_the_consumer_s_coordination_lane_matches.md` (no addenda).
**Answers:** filing `ccb65b31`
(`cc_tasks/2026-12-05_filing_from_factory_a_return_takes_the_majority_prefix_which_in_factory_is_the_coordination_lanes_ooda.md`).
**Decision:** **AD-036-R58**, in `docs/design/AD-036_ADDENDUM_28_a_return_never_takes_a_prefix_the_consumers_coordination_lane_matches.md`.
Its register record is `docs/decisions/register/pending/00001_94ed6ae8495147ce_seldon-ad-036-r58_accept.yaml`
(accepted, `decided_by: cc:a829a0d7`). It is pending here and is numbered at the merge.
**Evidence:** `docs/evidence/return_prefix_lane/` (`vote.txt`, `runs.txt`).

## What changed

`seldon/core/returns.py`:
- `_consumer_prefix` still counts the prefixes of the consumer's numbered tasks (AD-036-R18).
- It now drops every prefix whose `<PREFIX>-1` the consumer's `dispatch.coordination_lane.name_pattern` matches.
  The match uses `lane.is_lane`, the dispatcher's own test of a lane task's graph name.
- It returns the most common prefix that is left, with ties broken by name as before.
- If every prefix is in the lane, the return is refused with a `ReturnError` that names `--prefix`.
- An explicit `--prefix` still wins.

The new `_consumer_lane` reads the consumer's `seldon.yaml` with `load_project_config`, as seldon already does, and
validates it with `lane.load_lane`:
- If there is no `dispatch` block or no lane, there is no lane, and the vote is the same as before.
- If the lane is malformed, the return is refused. It is not read as having no lane.

## The vote for factory, before and after

This is the live graph `seldon-factory`, read-only, 2026-12-09 (`vote.txt`):

| prefix | numbered tasks | in the lane `^OODA-\d+` |
|---|---:|---|
| FAC | 348 | no |
| OODA | 341 | yes |
| DIAG | 20 | no |
| REVIEW | 17 | no |

- **Before:** `FAC` today.
- **After:** `FAC`.

**The live graph does not show the filing's cause today.** The graph counts 348 `FAC` against 341 `OODA`. The filing
counted files (310 `OODA` against 294 `FAC` on 2026-12-05), and the graph holds RESULTs, addenda and description-only
holders differently. The lead between the two prefixes moves with every check-in:
- OODA-306 and six other returns took `OODA` when OODA led.
- Each new check-in adds an `OODA` holder, so OODA would lead again.

After this change the answer does not depend on the counts. `OODA` can never be the default.

## Test runs (`runs.txt`)

- `tests/test_return_prefix_skips_coordination_lane.py`, red on the base: **3 failed, 2 passed**.
  - The three failures are the lane-majority case, the every-prefix-in-the-lane case and the malformed-lane case.
  - The two that pass are the no-lane case and the explicit-`--prefix` case. They keep today's answer by design.
- The same file on the branch: **5 passed**.
- `tests/test_sel065_seven_filings.py` on the branch: **32 passed** (73.7 s).
- Also run, because they reach `returns.py` through returns: `tests/test_sel074_four_filings.py` and
  `tests/test_sel082_return_closure_provenance_and_lazy_group_reads.py`, **21 passed**.

The whole suite was not run, as the task directed.

## Departures from the task, with grounds

- **A malformed lane is refused, not read as no lane.** Step 3 says "a missing or unreadable pattern means no lane,
  never a silent default."
  - A *missing* lane means no lane, as written.
  - A *malformed* one raises `ReturnError`:
    - the consumer's dispatcher refuses the same block (`load_dispatch_config` → `load_lane`);
    - reading it as absent would put the vote back on the very prefix this rule skips;
    - `~/GitHub/CLAUDE.md` §4 says to fail loud.
  - The test `test_a_malformed_lane_is_refused_not_read_as_no_lane` pins this.
- **Files outside `Touches`.** Step 3 requires an AD-036 revision in the register, so two more paths were written:
  - `docs/design/AD-036_ADDENDUM_28_…md`;
  - `docs/decisions/register/pending/…r58_accept.yaml`.

  The decision register's records need a source note's own lines (AD-033-R3).

## For factory

**Nothing to build:** seldon now never numbers a return into factory's `OODA-` lane, and factory's configuration is read as it stands.

- **What changes:** a `seldon cc return` into factory with no `--prefix` now takes the most common prefix that
  `dispatch.coordination_lane.name_pattern` (`^OODA-\d+`) does not match. That is `FAC` today.
- **The refusal that goes away:** a build-work return numbered `OODA-` and refused `lane_wrote_outside` at its merge,
  as OODA-306 was (factory FAC-282 and FAC-307 landed such work by hand). It cannot happen now.
- **Nothing for factory to declare or edit.** The rule reads the lane factory already declares.
- **When factory's lane block is malformed:** the return is refused with the lane error and `--prefix`. Factory's own
  dispatcher refuses that block too.

Recall used: seldon:AD-036-R18, seldon:AD-038-R41

- **AD-036-R18:** the new rule keeps R18's reading of the consumer's naming from its graph and adds only the
  exclusion. ADDENDUM 28 says "reads, does not amend".
- **AD-038-R41:** the lane's `writes` is why a return numbered into the lane cannot merge. That is the rule's stated
  reason.
