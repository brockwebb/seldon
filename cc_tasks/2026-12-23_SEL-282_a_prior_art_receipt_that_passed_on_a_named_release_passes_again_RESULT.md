# RESULT: SEL-282, a prior-art receipt that passed on a named release passes again

**AD-034, AD-037 and AD-038 verify again.** All 20 failing receipts pass, no old addendum was edited, and a row no search
returned still fails.

Recall used: seldon:AD-036-R2, seldon:AD-036-R7, seldon:2026-12-01_SEL-082_ad034_addendum_19_gets_its_prior_art_verdict_from_held_work_so_sel081_which_it_governs_can_launch_RESULT, seldon:LESSON-004

**Failure class:** id_not_returned | seen before: first | cause: squiddy `b60a3829` (SQ-240, 2026-12-20) added `page` and `paragraph` to its default segment rule, which `search` reads when it runs and no release records, so an unchanged release returned other rows (record: docs/evidence/receipts_on_a_named_release/before.md) | change: removes the cause in seldon's check; the search itself is squiddy's, filed as fb2498b3 | sfv: unclassed

**Addenda read:** ADDENDUM 01 (this landing; none existed at the first launch). **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## What was found

- **The index did not change.** Its files date from 2026-11-11 and squiddy checks their hashes.
- **The rule for choosing rows did.** On a graph cut from the parse, squiddy fills each document's places with rows its segment rule
  admits. seldon-biblio names no rule, so it follows squiddy's default.
- **Shown by putting the old one back.** The squiddy commit before `b60a3829` returns every row the 20 receipts cite. None of the
  commits the task listed is the cause.
- **It was wider than 20.** 54 of 123 receipts on this graph were failing, 19 of them in AD-036.
- **Going back would not have worked.** 7 receipts written since the change fail under the old default.

## What changed

1. **A failing graph receipt is searched again under squiddy's earlier default,** on the same release. It passes only when that one
   search returned every row it cites. Its status is then `pass (earlier segment rule)`, naming the rule, and the search is logged.
2. **If squiddy's default changes again, the failure says so.** It names the unrecorded default and the list to extend
   (`KIT_BLOCK_KINDS`).
3. **A second fault, not in the task, is fixed.** A rebuilt older release was searched with no segment rule at all. 105 of the
   123 receipts would have failed as soon as seldon-biblio cut its next release.

**Ruling amended:** AD-036-R2, by `docs/design/AD-036_ADDENDUM_33_a_receipt_is_judged_under_the_segment_rule_its_search_ran_under.md`
(Amendment 33.1), with its record in `docs/decisions/register/pending/`. It is 33 because SEL-284 names 32.

**Filed to squiddy:** `fb2498b3`, that a release should record its segment rule. seldon's hand-kept list stands in until then.

## Evidence

| Check | Result |
|---|---|
| New test file before the fix (`red.txt`) | 12 failed, 3 passed |
| The same file after (`green.txt`) | 15 passed |
| `tests/test_prior_art.py` | 33 passed |
| Thirteen other test files on the prior-art arm and the decision register | all passed, 1 skipped (needs the live library, off by default) |
| `verify` AD-034, AD-037, AD-038, AD-036 (`after.md`) | all pass, 0 failing |
| All 128 receipts on this graph, served index and rebuilt | 0 failing on either |

One of the 12 red cases, the graph that names its own kinds, first failed on a mistake in the test's own setup. The full suite was
not run here; the merge gate selects its own tests. The families of AD-013, 031, 032, 033, 040 and 041 also held failing
receipts. Those receipts pass now, but the families were not re-verified whole.

## Does a failing verdict stop a launch or a registration today?

**No, neither.** Since SEL-130 (2026-12-03, AD-036-R44) registration reports the note as `UNVERIFIED` and goes on, and the
dispatcher lists it without holding the task. SEL-082 met the older rule, which did hold SEL-081; that is why SEL-280 launched under
AD-034 with a failing verdict. Registration refuses only when the gate cannot be evaluated at all. A commit that adds a new base
design note without a passing verdict is still refused, unless it is marked a draft (AD-036-R4, ADDENDUM 05).

## What it cannot tell

A receipt does not say which rule it ran under. One written today from the old default's rows would pass. Those rows were still
returned by a real search of that release.

## What to watch

An `id_not_returned` that names `KIT_BLOCK_KINDS` means squiddy's default moved again. A family that passes should keep exiting 0.

## Landed (ADDENDUM 01)

The first launch's merge gate went red on one test: the new test file needs squiddy and the README's table did not name it.

- **README line.** `test_a_receipt_that_passed_on_a_release_passes_on_it_again.py` is now in the row "squiddy installed in this
  environment", beside `test_pa002_release_resolve.py`. The row's third column is true of it: `require` fails without squiddy, and
  skips only when `SELDON_TESTS_ALLOW_NO_SQUIDDY=1`.
- **Departure from Touches.** `README.md` is not in the task's Touches; the addendum asks for it.
- **Conflicts: none.** The work was not on main (`git cherry` gave `+` for all ten commits). All ten were picked in order from
  `worktree-mossy-splashing-hippo`; the ledgers merged by themselves.
- **AD-036 ADDENDUM 33 keeps its number.** Nothing on main has taken it, so the note was not verified again.
- **Tests.** `tests/test_sel071_part_b.py`, the new test file and `tests/test_prior_art.py`: 58 passed, 0 failed.

**Failure class:** test:seldon:tests/test_sel071_part_b.py | seen before: 1 (seldon:SEL-282) | cause: a new test file that needs squiddy was not added to the README's table, and its session did not run the test that compares them (record: logs/dispatch/2026-12-23_SEL-282_a_prior_art_receipt_that_passed_on_a_named_release_passes_again.gate.log:112) | change: removes the cause | sfv: none (an omitted document line)
