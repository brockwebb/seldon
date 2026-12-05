# AD-038 ADDENDUM 25: a task above the band is refused at registration and alarmed on its first pass

**Date:** 2026-12-04. **Status:** Accepted. Implemented by SEL-140
(`cc_tasks/2026-12-04_SEL-140_filing_b33fcbdd_is_answered_a_task_above_the_band_is_refused_at_registration_and_alarmed_on_its_first_pass.md`),
authored by factory OODA-269. The operator may override it afterwards.
**Answers:** factory filing `b33fcbdd`
(`cc_tasks/2026-12-02_filing_from_factory_a_task_above_the_band_registers_without_a_word_and_its_alarm_waits_three_passes.md`),
from factory DIAG-002's diagnosis.
**Amends:** AD-038-R12 (ADDENDUM 04: registration runs the dispatcher's static checks), whose section 4 left the band
to the pass. ADDENDUM 04 is committed and so immutable (AD-036-R7); the task asked for one sentence beside its section
4, and this addendum is where that sentence lives (section 4a below). **Reads, does not amend:** AD-038-R11 (Spend is
read from the base file only); DESK-001 Part B step 6 and SEL-022 (first-pass alarms for refusals that never clear by
themselves).
**Code:** `seldon/core/dispatch.py` (`above_band_message`, `static_checks(band=)`, c4's `message`,
`STUCK_AFTER_PASSES_BY_CRITERION_DEFAULT`, `STUCK_AFTER_PASSES_BY_CRITERION_UNLESS_NAMED`); `seldon/commands/cc.py`
(`registration_static_refusal`); `seldon/commands/dispatch.py` (`_stuck`'s payload and evidence line);
`seldon/core/verdict_work.py` (`SPEND_TOKENS_DEFAULT`, `SPEND_BASIS`).
**Tests:** `tests/test_above_band_at_registration.py` (12), red first in
`docs/evidence/above_band_at_registration/red_before_fix.txt`.

## 1. Evidence

Factory DIAG-002 read three tasks refused `above_band` in 14 days (critical-thinking-ai CTAI-006 2.5M against 2.0M,
hazbrief-mcp HB-262 12.1M against 10.0M, squiddy SQ-169 7.15M against 2.0M). Each registered without a word. None
cleared without a person. SQ-169's `dispatch_stuck` came 4.52 h after its first refusal, because a pass lasts as long
as the session it launches and the alarm counted three. The bands behind them had one commit each in 59 and 28 days. A
Spend line is read from the base file only (AD-038-R11), so the only ways out of `above_band` are a new task file or a
higher band. No later pass can clear it.

## 2. Prior art

### External

- **Fail fast** (Shore, "Fail Fast", *IEEE Software* 21(5), 2004): a condition that no later step can change is
  reported where it is first known. Adopted: the band is known at registration, and a file above it is refused there.
- **Admission control at submission** (Slurm, `slurm.conf(5)` `EnforcePartLimits`): with it set, a job whose request
  exceeds the partition's limits is rejected at `sbatch` rather than left pending with reason `PartitionTimeLimit`.
  Adopted: refuse at the front door. The pass keeps c4 as Slurm keeps its pending reasons, for a limit lowered after
  submission.
- **Reference-class forecasting** (Flyvbjerg, "From Nobel Prize to Project Management", *Project Management Journal*
  37(3), 2006): an estimate is read off the actual outcomes of the class of like work. Adopted for the verdict-work
  estimate. The class is four runs, so its top is taken, not a percentile.

### Internal

- AD-038 ADDENDUM 04 section 4 (`docs/design/AD-038_ADDENDUM_04_registration_runs_the_dispatchers_static_checks.md:61`):
  "Registration does not hold Spend against it: the band is a live reference". It still is. What changes is that
  registration reads it live as well, at the moment it registers.
- SEL-011 moved `spend_unreadable`, `network_undeclared` and `concurrency_undeclared` to registration because a file
  could pass registration and sit unlaunched with nothing said. `above_band` is the fourth such case.
- DESK-001 Part B step 6 and SEL-022: `dirty_tree` and `api_key_present` alarm on their first pass because they never
  clear by themselves (`seldon/core/dispatch.py:854`).

## 3. Ruling

AD-038-R12 is amended (record `seldon:AD-038-R12`, an amend event). <a id="AD-038-R12-SEL-140"></a>Amendment 25.1:
`seldon cc register` and `seldon cc file` (CLI and MCP, which share `register_task_file`) resolve the standing band at
the moment they register. They refuse a task file whose declared Spend is above it as `above_band`. The refusal names
the declared tokens, the band and `standing_band_ref`. A band that cannot be resolved refuses as
`dispatch_config_unreadable`, as a `dispatch:` block that does not load does. A `**Kind:** filing` file is not held to
the band. The pass keeps c4 for a band that moves down after registration, and its c4 carries the same message. A
candidate refused `above_band` raises `dispatch_stuck` on its first refused pass. The threshold is in the kit default,
and in the keys a copied project map cannot leave out (SEL-022's rule). So the four consumers that carry the copied
`{dirty_tree: 1}` map (factory, hazbrief-mcp, critical-thinking-ai and ai-readiness-kg, read 2026-12-04) get it, and so
does squiddy, which names no map. A
project that names `above_band` keeps its own value. The `dispatch_stuck` payload for it carries `declared_tokens`,
`standing_band` and `band_ref`, and its notification states both numbers.

## 4a. Whose `above_band` is (beside ADDENDUM 04 section 4)

An `above_band` refusal is the filer's: they re-file the work as tasks that each fit within the band, and the operator
is asked only when the work cannot be split under it.

## 5. The verdict-work estimate

`dispatch.verdict_work.spend_tokens` defaults to 150,000 a note, down from 550,000. The 550,000 came from factory's
build-class template. Measured one-note runs used about a fifth of it (FAC-168 86,825; CTAI-040 93,464; SEL-082
118,275; SEL-094 131,712 a note over three; `docs/evidence/above_band_at_registration/spend_per_note.md`). The filed
task's Spend line now names that basis. `scripts/sel089/render_tasks.py` was a one-off: SEL-089's census, one commit,
no caller. It is left as it is. Any batch it or anything else files is now held against the band at registration.

## 6. What it does not change

- The band's value or its reference. Nothing here says when a task above the band may run with the operator's
  approval.
- Tasks registered before it. SQ-169 and any other open task above its band are still refused at the pass. Any whose
  streak has not rung yet rings on the next pass that counts it. A streak that already rang does not ring again.
