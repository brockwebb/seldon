# SEL-085: REVIEW-005 F-03 and F-04 are linked to AD-034-R44 now that the merge has numbered it, and the second REMEDIATED_BY edge on F-03 is traced to its writer

**Status:** proposed
**Author:** factory coordinator, OODA-143 (dispatched session), 2026-12-01. Source: SEL-081's RESULT, "For the operator" (two link commands left for after the merge). The operator is not a relay (factory F-008; F-028 item 3), so the coordinator files them as work.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Governing:** AD-034-R44 (`docs/design/AD-034_ADDENDUM_20_the_event_store_has_one_path_and_every_wait_for_its_lock_is_bounded.md`), numbered as `docs/decisions/register/00468_seldon-ad-034-r44_accept.yaml`; SEL-077's Issue trace form (disposition `fixed`, one `REMEDIATED_BY`, `VERIFIED_BY` a test).
**Prior art:** W3C PROV-O (one generating activity per entity; a duplicate assertion adds nothing and misleads a count).
**Spend:** est. 300k tokens. Basis: SEL-082's size for a two-item trace fix with one test.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon_events.jsonl, seldon/, tests/
**Parts:** A 1.

Glob and read every sibling `*SEL-085*ADDENDUM*.md` and `*sel_085*ADDENDUM*.md`.

## Part A: the links and the duplicate edge

1. Read `cc_tasks/2026-12-01_sel_081_the_store_lock_is_one_lock_with_a_bounded_wait_a_desktop_task_RESULT.md` ("Decisions" and "For the operator") and AD-034 ADDENDUM 20.
2. Run, in this checkout, the two commands SEL-081 left:
   `seldon issue update 40e4d874-fb04-4a60-ba71-043203ad68e5 --changes seldon:AD-034-R44` and
   `seldon issue update b15c0484-7718-45f2-ac03-1b9e69f3a47d --changes seldon:AD-034-R44`.
   If AD-034-R44's text also governs F-05 (`17ef680f-bcfa-4d83-a352-9f9def84830d`), link it too and say why in the RESULT; if not, say so.
3. `seldon issue show 40e4d874-fb04-4a60-ba71-043203ad68e5` on 2026-12-01 listed `REMEDIATED_BY` SEL-081 twice. Count the duplicate `REMEDIATED_BY` edges on all seven REVIEW-005 F-03 to F-09 Issues, and find from `seldon_events.jsonl` which actor and command wrote each second edge.
   - If seldon's `issue update --remediated-by` (or the code under it) adds an edge already present, make it idempotent, with a test that fails first (`-k sel085`), and remove the duplicates through a governed command, not by editing the store.
   - If the second edge came from factory's review sync (factory FAC-147 fixed one such path in factory's `linked_to`), file it to factory as a filing (`**Kind:** filing`, `seldon cc file --project /Users/brock/GitHub/factory`) naming the Issues and event lines, and remove nothing here.
4. Write the RESULT with the links made, the duplicate count and its writer.

Acceptance:
- `check: sh -c "seldon issue show 40e4d874-fb04-4a60-ba71-043203ad68e5 | grep -q 'seldon:AD-034-R44'"` passes.
- `check: sh -c "seldon issue show b15c0484-7718-45f2-ac03-1b9e69f3a47d | grep -q 'seldon:AD-034-R44'"` passes.

**This task may not:** change AD-034-R43 or R44's text, edit `seldon_events.jsonl` by hand, or write to another repository except by a filing.
