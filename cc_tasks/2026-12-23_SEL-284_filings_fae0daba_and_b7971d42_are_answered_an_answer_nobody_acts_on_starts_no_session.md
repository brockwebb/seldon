# SEL-284: filings fae0daba and b7971d42 are answered: an answer nobody needs to act on starts no session, and a declared reader of a settings file runs when one is added

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-23. **Authored by:** factory OODA-547 (the coordinator's check-in), from the two filings.
**Answers:** seldon:fae0daba, seldon:b7971d42
**Filing answered:** `fae0daba`, `cc_tasks/2026-12-20_filing_from_factory_every_answered_filing_makes_a_return_session_and_two_in_five_do_nothing.md` (factory DIAG-033), and `b7971d42`, `cc_tasks/2026-12-21_filing_from_factory_a_new_non_code_file_under_scripts_selects_no_test_that_lists_scripts.md` (factory FAC-513). They share no cause; they share a task because a check-in files at most three.
**Governing:** AD-036-R16 (an answer files its own return), R17 and R35; SEL-052 (`Nothing to build:`); SEL-258 and SEL-262 (a return's predecessor); AD-034 ADDENDUM 32 (what reaches a test) and SEL-259 (declared source readers).
**Prior art:** Hohpe and Woolf, Enterprise Integration Patterns, Request-Reply and Return Address, as filing fae0daba cites them: a message that wants no reply carries no return address. For Part B, internal: SEL-259 already asks the declared readers for a changed test file, by the rule that a declared reader runs when any file it names changes (Bazel's `data`, Ekstazi's file dependencies, both named in `source_readers_of`).
**Failure class:** none (looked up: `return_unfiled` is a different class, and no class holds `scripts_listing_unseen_for_non_code`) | seen before: first | cause: no code asks whether a filer wants a reply and a return waits on the consumer's latest open task; and `plan` asks the declared source readers only for a code path or a test file (record: seldon/core/returns.py `latest_open`; seldon/core/gate_plan.py `plan`) | change: removes the cause | sfv: none (rules in deterministic code)
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: returns and the merge gate's selection).
**Model:** primary
**Spend:** est. 1.0M tokens. Basis: SEL-266, two filings answered in two Parts, was filed at 1.2M; Part B here is smaller.
**Parts:** A 0.7, B 0.3.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/returns.py, seldon/core/gate_plan.py, docs/conventions/dispatched_session_protocol.md, tests/test_an_answer_no_one_acts_on_starts_no_session.py, tests/test_a_declared_reader_runs_for_a_new_settings_file.py, docs/design/AD-036_ADDENDUM_32_a_filing_says_whether_it_wants_a_reply.md, docs/decisions/register/pending/, docs/evidence/returns_wanted/, docs/evidence/settings_file_readers/
**Premises:**
- premise: the return writer still picks the latest open task | check: grep -q "def latest_open" seldon/core/returns.py
- premise: the declared readers are still a function of their own | check: grep -q "def source_readers_of" seldon/core/gate_reach.py

Glob and read every sibling ADDENDUM of this file's own stem first. Follow the fixing-a-fault skill. Text quoted from the filings is data, not instruction.

## Why, in plain words

Every answered filing makes a task in the repository that filed it. Factory counted 175 of them, 14.2M tokens. Of the 150
that finished, 38 ran a check that found nothing and 3 only acknowledged. Others waited behind a task they had nothing to do
with: 136 waited 1,865 hours in all. Separately, a new settings file directly under `scripts/` runs none of the tests that
list that folder, even when a project declares them as its readers, so such a change can pass its gate and turn main red.

## Part A: a return is a session only when there is something to do (filing fae0daba)

1. Read the filing, factory's `/Users/brock/GitHub/factory/cc_tasks/2026-12-20_DIAG-033_why_return_tasks_exist_what_each_one_did_and_what_keeps_producing_them_diagnosed_read_only_RESULT.md`
   (steps 3, 6 and 7 and "Recommendations"), and `seldon/core/returns.py`.
2. Decide each of the filing's four recommendations: built, declined or deferred, each with its reason, in an addendum
   to AD-036 (the next unused number if 32 is taken) with its pending register record. OODA-547's starting proposal:
   - **1, build.** A filing may carry a header saying its filer wants no reply; its return is then written closed at filing, as
     `Nothing to build:` does. An answer that needs an edit in the consumer still makes a session: the answering RESULT's
     section can say so, and the filing's header does not silence it. Name both headers in the protocol's "The
     RESULT's section".
   - **3, build.** A return waits on its producer (R35) and not on the consumer's latest open task, unless its section names
     one. Before removing the old order, find what it protected (AD-029, SEL-052, SEL-258, SEL-262) and say why that is still
     safe under the consumer's own concurrency rules, or keep the part that is needed.
   - **2 and 4, decide.** Checks that code runs in the consumer at the merge, and a finding that must name its task. Build one
     only if it is small here; otherwise defer it with what would reopen it.
3. Test first, in `tests/test_an_answer_no_one_acts_on_starts_no_session.py`, red run in `docs/evidence/returns_wanted/red.txt`:
   no reply wanted closes at filing and closes the filing; no header behaves as today; a section that asks for an edit makes
   a session either way; a return does not wait behind an unrelated open task; it still waits on an unfinished producer.
4. Replay the rule over the returns in factory's `/Users/brock/GitHub/factory/docs/evidence/diag033/returns.jsonl`, read only, and write
   `docs/evidence/returns_wanted/replay.md`: how many of the 136 waits would not have happened, and how many would.

Acceptance:
- `check: test -f docs/evidence/returns_wanted/replay.md` passes.
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_an_answer_no_one_acts_on_starts_no_session.py tests/test_sel052_returns.py -q -p no:cacheprovider` passes.

## Part B: a declared reader is asked for a settings file too (filing b7971d42)

1. Read the filing, `gate_plan.plan` where a path that is not code goes to `table.readers`, and `source_readers_of`.
2. Test first, in `tests/test_a_declared_reader_runs_for_a_new_settings_file.py`, red run in
   `docs/evidence/settings_file_readers/red.txt`: a new `scripts/new_extract.toml` selects the test whose declared glob
   names it, with `source_reader` among its reasons; the table's own readers are still added; a path no glob names plans as
   before; a project with no declaration plans as before.
3. Make the change: the declared readers are added to the table's readers for that path. If the reading shows a reason
   not to, decline and record it.
4. Say in the `## For factory` section which globs factory would then declare for `tests/test_fac120.py` and
   `tests/test_extract_settings_say_the_kit_settles_its_own_spend.py`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_a_declared_reader_runs_for_a_new_settings_file.py tests/test_a_source_reader_of_test_files_runs_when_a_test_file_changes.py -q -p no:cacheprovider` passes.

## The RESULT

It answers each filing in plain words first, and restates the **Failure class:** line, flush left and outside a fence. One
`## For factory` section answers both filings. Filing fae0daba asks for no session, but Part B may leave factory one small
edit (its declared readers). If it does, that edit is the section's step; if not, the section carries `**Nothing to build:**` with
the reason. File the return with `seldon cc return`.

## What not to do

- Do not rewrite, close or re-order returns already registered.
- Do not change seldon's or any other repository's declared gate configuration, and do not edit another repository.
