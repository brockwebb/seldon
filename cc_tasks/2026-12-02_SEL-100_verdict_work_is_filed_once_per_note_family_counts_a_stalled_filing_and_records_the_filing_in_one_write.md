# SEL-100: the dispatcher's verdict work is filed once per note family, counts a stalled filing against its budget and records the filing in the same write

**Status:** proposed
**Author:** REVIEW-008 (a dispatched session that did not write the reviewed code), 2026-12-02, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-02_REVIEW-008_review_2164_changed_lines_of_seldon_code_merged_since_4d5691aa
**Found in:** seldon:docs/reviews/2026-12-02_REVIEW-008_review_2164_changed_lines_of_seldon_code_merged_since_4d5691aa/review.md#F-01
**Governing:** AD-036 (R38: the dispatcher files verdict work, bounded per note; R40: an addendum or erratum is judged by its family's verdict), SEL-088, SEL-095, SEL-084 (AD-036-R37: a missing verdict is produced at registration).
**Prior art:** the transactional outbox / idempotency-key pattern (one write records the side effect and the fact it happened); DSPy Assertions' bounded retry count, as AD-036-R38 already cites.
**Spend:** est. 400k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/verdict_work.py, seldon/commands/dispatch.py, seldon/commands/cc.py, seldon/core/governing_commit.py, tests/
**Parts:** A 1.

REVIEW-008's findings on `seldon/core/verdict_work.py` (SEL-088) and on verdict recording at registration (SEL-084), each an Issue with `found_in seldon:docs/reviews/2026-12-02_REVIEW-008_review_2164_changed_lines_of_seldon_code_merged_since_4d5691aa/review.md#<id>`. Read `review.md` there for the live reading behind each.

- **F-01** (major): `held_notes` groups c14's rows by member note (`verdict_work.py:125`) while it judges each member by its family's verdict (`pa.judge_path`, `:138`, SEL-095). Two held members of one family get two filings, two tokens and two paid tasks for one family's work, with non-overlapping `**Touches:**`, so they can run at once.
- **F-03** (minor, plausible): the filed task's `**Governing:** AD-036 ...` line (`verdict_work.py:243`) is resolved by `prior_art.governing_notes` against the filing project's own `docs/design/` (`prior_art.py:2434`). A consumer with its own `AD-036_*.md` that has no passing verdict would hold the verdict task on c14. No consumer has one today (glob of `~/GitHub/*/docs/design/*AD-036_*.md`, 2026-12-02), and `tests/test_sel088_held_fail_gets_verdict_work.py:86-96` proves the invariant only against seldon's own tree.
- **F-04** (minor): `plan` counts a filed task in any state outside `ENDED_STATES` as open (`verdict_work.py:178`), so a verdict task that stays `proposed` or `blocked` keeps its note `open` indefinitely, and the `prior_art_work_exhausted` escalation to a person never fires.
- **F-05** (minor, plausible): `act` files the task (`file`, which commits and registers it) and only then emits `prior_art_work_filed` (`verdict_work.py:332-338`). If that emit raises (for example `StoreLockTimeout`), `_verdict_work` prints and returns, and the next pass finds no filing and files the note again, outside the per-note bound.
- **F-06** (minor): the comment at `seldon/commands/cc.py:1579` says a missing verdict is recorded "after every refusal", but `gc.verify_missing` records it before the `ledger_paths` refusal (`:1591`) and before the commit's refusal.
- **F-07** (note, plausible): registration now runs `prior_art.verify_note` synchronously (`cc.py:1585`); one verify has taken over 10 minutes (`scripts/sel089/verify_all.yaml`'s `unit_timeout_s` comment). Registration is called from MCP and from the reconciler inside a pass.

## Part A: one filing per family, a bounded open state, one write, and registration's verify bounded

Write each red test first and run it red on this code; then fix; then run it green.

1. F-01: two held members of one family yield one filing. Key `held_notes`, `plan`'s filed, refused and exhausted sets by the family (`row["family"] or note`) with the family's sha256; render one task whose `**Touches:**` names the family's files.
2. F-03: render the verdict task into a temporary consumer whose own `docs/design/AD-036_x.md` has no passing verdict, and assert `prior_art.registration_holds` is empty. Fix by making the Governing reference one that resolves to seldon's note and not the consumer's (a qualified `seldon:AD-036` that `governing_notes` does not resolve locally), or state in the RESULT why another form is right.
3. F-04: a filed task still `proposed` or `blocked` past a configured interval (`dispatch.verdict_work`, new key, validated by `load_settings`, its default and basis stated beside it) counts as an ended attempt, so the bound and the escalation are reached.
4. F-05: an `emit` that raises after `file` succeeded does not lead to a second filing on the next pass. Record the filing where `plan` reads it in the same write as the task's registration (a property on the task's own `artifact_created`, read back by `plan`), or make `plan` also read the graph's tasks filed for the note.
5. F-06 and F-07: either move `verify_missing` after the registration's last refusal, or correct the comment; and bound the registration-time verify with a configured timeout, after which the hold stands and the verdict work path takes it. State which was chosen.

**This task may not:** waive a verdict, change c14's rule, or file verdict work for a note c14 does not hold.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel100 or sel088 or sel084"` passes.
