# SEL-069: the reconciler commits a Desktop session's untracked governed write once it has been quiet, so one forgotten commit no longer stops every pass (AD-038-R50 built)

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-11-29. **Filed by:** the factory coordinator, OODA-067 (`factory/cc_tasks/2026-11-29_OODA-067_the_coordinators_check_in_found_8_changes_that_need_judgment.md`), carrying SEL-066's "What is left" item 1 ("R50 is not built. A follow-up seldon task builds it").
**Governing:** AD-038-R50 as ruled in `docs/design/AD-038_ADDENDUM_19_a_renumbered_task_carries_its_own_references_and_a_desktop_write_left_uncommitted_is_reconciled.md` §3; AD-038-R1 and R23 (the reconciled classes and the filing precedent); DESK-001 (`seldon/core/desktop_commit.py` `commit_governed`). No new decision: R50 is accepted and this builds it as stated.
**Follows:** seldon filing `b4951088` item 1 (the reconciler leaves a Desktop session's design note on c7), ruled in SEL-066 and closed against FAC-96; factory friction: six `stuck:dirty_tree` episodes of a governed write left uncommitted (hazbrief HB-91, HB-148, HB-230 among them; ADDENDUM 19 §1 item 2).
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary for the agent. Zero model calls in code.
**Spend:** est. 0.6M agent tokens. Basis: one new reconcile class reusing `commit_governed` unchanged, one config key, two red tests and an end-to-end pass test. SEL-066's reference class for seldon build tasks: median 245k actual, 80th percentile 416k; SEL-066 itself ran 255k for six fixes.
**Parts:** A 1.00.
**Network:** none
**Exclusive:** yes (seldon's dispatcher and reconciler code is shared by every project's dispatcher)
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch
- premise: R50 is ruled on main | check: grep -q "AD-038-R50" docs/design/AD-038_ADDENDUM_19_a_renumbered_task_carries_its_own_references_and_a_desktop_write_left_uncommitted_is_reconciled.md

Glob and read every sibling `*SEL-069*ADDENDUM*.md` before starting.

## What is known (read by OODA-067 from SEL-066's RESULT and ADDENDUM 19, 2026-11-29)

- R50's statement: the lease holder commits an untracked file under the project's `desktop_commit` allowlist whose
  modification time is older than a declared quiet period, one commit per file, through `commit_governed` with its
  refusals unchanged (the secret scan, the hooks, `draft:` for an unverified note); a refusal stays on c7 with its
  reason.
- The quiet period is configuration, `reconcile.desktop_quiet_s`, sized from the record: HB-230's three register
  records and its render landed within five minutes. Prior art named in ADDENDUM 19 §2: Watchman's `settle` and
  lsyncd's `delay`.
- A tracked file edited in place stays c7's. Only an untracked file is R50's.
- The reconciler is `seldon/core/reconcile.py`; R23's per-filing commit is the shape to copy. SEL-066 made c7 and
  `dispatch_stuck` name each path's reason (`unreconciled`); keep that.

## Part A: build R50, red test first

1. Write the red tests first, in `tests/test_sel069_r50_desktop_write_reconciled.py`, and run them against main's code, recording that they fail on missing behaviour:
   - HB-230's shape: a scratch project with a `desktop_commit` allowlist covering `docs/design/`, an untracked design
     note addendum under `docs/design/` whose mtime is older than `reconcile.desktop_quiet_s`. A reconcile pass
     commits it in one commit of its own, through `commit_governed`, and the next pass is not refused on c7.
   - The quiet period holds: the same file with an mtime inside the quiet period is left, and c7 names it with its
     reason.
   - A refusal stays on c7: a file `commit_governed` refuses (for example one the secret scan flags) is not
     committed, and c7 names it with the refusal's reason.
   - Negative controls: a tracked file edited in place is not committed; an untracked file outside the allowlist is
     not committed.
2. Build it in the reconciler, calling `commit_governed` unchanged. Add `reconcile.desktop_quiet_s` to seldon's
   config schema with a named default and a comment giving the HB-230 basis; read it from config, never a literal
   (Standards §2). Fail loud on a malformed value.
3. Mark R50 built: an erratum line in ADDENDUM 19 §3 (or the register record's consumer list, as R49's was in SEL-066)
   naming the code and the tests. If SEL-067 took the label R50 first, write the erratum the SEL-066 RESULT names.
4. Write the RESULT, with a "For the consumer" note to factory saying R50 is live, so factory's
   `stuck:dirty_tree:task_or_design_write` disposition in `scripts/lessons.yaml` can cite it as built. Do not edit
   factory from here.

Do not: change R1's existing classes, commit a tracked file edited in place, add a second glob dialect (reuse
R49's matcher if a pattern is needed), or write anything in another repository.

Acceptance:
- `check: python -m dotenv -f .env run -- python -m pytest tests/test_sel069_r50_desktop_write_reconciled.py -q` passes.
- `check: grep -rq "desktop_quiet_s" seldon/` passes.
- `check: test -f cc_tasks/2026-11-29_SEL-069_the_reconciler_commits_a_desktop_sessions_untracked_governed_write_once_it_has_been_quiet_RESULT.md` passes.
