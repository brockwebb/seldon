# AD-036 ADDENDUM 28: a return never takes a prefix the consumer's coordination lane matches

**Date:** 2026-12-09. **Status:** Accepted. Decided by SEL-197
(`cc_tasks/2026-12-09_SEL-197_a_return_never_takes_a_prefix_the_consumer_s_coordination_lane_matches.md`), answering
factory filing `ccb65b31`
(`cc_tasks/2026-12-05_filing_from_factory_a_return_takes_the_majority_prefix_which_in_factory_is_the_coordination_lanes_ooda.md`).
**Adds:** AD-036-R58. **Reads, does not amend:** AD-036-R18 (a return carries the consumer's naming, read from the
consumer's graph), AD-038-R40 and AD-038-R41 (the coordination lane, and `lane_wrote_outside` for a lane branch that
changes a path outside the lane's `writes`).
**Code:** `seldon/core/returns.py` (`_consumer_lane`, `_consumer_prefix`).
**Tests:** `tests/test_return_prefix_skips_coordination_lane.py`.
**Evidence:** `docs/evidence/return_prefix_lane/` (`vote.txt`, factory's live vote; `runs.txt`).

## 1. Why

`seldon cc return` with no `--prefix` numbers a return into the consumer by the prefix most of the consumer's numbered
tasks carry (AD-036-R18). In factory the check-in tasks (`OODA-`) are a coordination lane, `^OODA-\d+`, whose branches
may change only `cc_tasks/**` and `for_operator/` items. Every check-in adds an `OODA-` task, so `OODA` comes to lead
the vote, and a return numbered `OODA-` is a lane task. A return is build work: OODA-306's return did all its work (a
987 s graph build) and was refused `lane_wrote_outside` at the merge. Factory landed it by hand (FAC-282). The same
refusal was seen 7 times (OODA-030, OODA-039, OODA-049, OODA-051, OODA-306, OODA-318, OODA-325).

## 2. Prior art

The lane is a class named once in configuration (AD-038-R40, after Slurm's QOS and Kubernetes' PriorityClass). A
class reserved for one kind of work is not a default for another kind. The fix keeps R18's reading of the consumer's
own naming and excludes the reserved class from it. The filing's "What would fix it" offered two routes: exclude the
lane from the vote, or have the consumer declare a return prefix. This note takes the first, because it needs no
factory change and keeps working when a consumer adds a lane.

## 3. Ruling

- **AD-036-R58. A return numbered without `--prefix` takes the prefix most of the consumer's numbered tasks carry among those its `dispatch.coordination_lane.name_pattern` does not match, a prefix being in the lane when the pattern matches `<PREFIX>-1`; when every prefix is in the lane the return is refused and names `--prefix`; a consumer with no lane keeps R18's majority; a malformed lane is refused, never read as no lane.**
  Why: a return is build work, and a lane branch may change only the lane's `writes` (AD-038-R41), so a return
  numbered into the lane cannot merge. The lane is loaded as the consumer's dispatcher loads it (`lane.load_lane`). A
  malformed lane is refused because its dispatcher refuses the same block, and reading it as absent would put the vote
  back on the prefix this rule skips.
