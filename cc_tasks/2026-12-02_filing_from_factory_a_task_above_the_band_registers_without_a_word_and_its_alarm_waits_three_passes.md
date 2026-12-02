# Filing from factory: a task whose Spend is above the band registers without a word and then waits for a person, and its alarm comes after three passes however long a pass takes

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-02. **Author:** factory DIAG-002 (`39850782`), a read-only diagnosis the age watch filed (factory
DN-015-D3) for the kind `refused:above_band`. Its RESULT and evidence are in factory:
`cc_tasks/2026-12-02_DIAG-002_why_refused_above_band_keeps_waiting_diagnosed_read_only_RESULT.md` and
`docs/evidence/diag002/` (on main once DIAG-002 merges). Every line below is read from event stores, pass logs and
seldon's code at `dbe96d22`; what was not read is said.

## What factory saw

Three tasks were refused `above_band` in 14 days. None cleared without a person.

| task | Spend | band | filed by | first refused | alarm | ended |
|---|---:|---:|---|---|---|---|
| critical-thinking-ai CTAI-006 | 2.5M | 2.0M | a Desktop thread, by hand | 2026-11-26T14:55:53Z | 0.17 h later | a Desktop thread re-filed it at 1.8M after 3.2 h and 38 passes |
| hazbrief-mcp HB-262 | 12.1M | 10.0M | seldon SEL-089's session, by script | 2026-12-01T23:57:09Z | 0.17 h later | a Desktop thread withdrew it at 01:06:39Z, for the week's order |
| squiddy SQ-169 | 7.15M | 2.0M | the same session, the same script | 2026-12-02T02:56:55Z | 4.52 h later | open; 10.7 h at 13:40Z |

The band is each repository's own reference: 2,000,000 for the six that point at squiddy's, 10,000,000 in hazbrief-mcp's
`controls/spend.yaml`, 55,000,000 in ai-readiness-kg's `controls.yaml`. SQ-169 is the only open task above its band
today (`docs/evidence/diag002/open_tasks_above_band.txt`).

**1. Registration accepts a file the dispatcher can never launch.** `static_checks` on SQ-169's file returns
`candidate=True reason=None tokens=7150000 failures=[]` with the band at 2,000,000
(`docs/evidence/diag002/registration_static_checks_SQ-169.txt`). AD-038 ADDENDUM 04 section 4 leaves the comparison
to the pass because "the band is a live reference (`standing_band_ref`) that can move between registration and the
pass". The band's line in `squiddy/spend.yaml` has one commit, `2743c8a0` of 2026-10-04: it has not moved in 59 days.
hazbrief-mcp's has one too, `0ef58acc` of 2026-11-06.
An above-band task differs from the other live criteria: no later pass can clear it. Spend is read from the base
file only (AD-038-R11), so the only ways out are a new task file or a higher band. SEL-011 moved
`spend_unreadable`, `network_undeclared` and `concurrency_undeclared` to registration for the same reason: a file
could pass registration and sit unlaunched "with nothing said".

**2. The size came from a per-note constant times a count.** SEL-084 told SEL-089 to file "one task per repository
that holds failures, sized from its count". `scripts/sel089/render_tasks.py` line 32 is
`spend = len(fails) * SPEND_TOKENS_DEFAULT / 1e6`, with no look at the band: 13 notes 7.15M, 22 notes 12.1M, 13 notes
7.15M. The constant is `dispatch.verdict_work.spend_tokens`, 0.55M, whose basis in `seldon/core/verdict_work.py`
line 41 is factory's build class template. The measured one-note runs are a fifth of it
(`docs/evidence/diag002/verdict_work_actuals.txt`, the meter's tokens at the last stop gate):

| task | notes | estimate | used |
|---|---:|---:|---:|
| seldon SEL-082 | 1 | 550k | 118k |
| critical-thinking-ai CTAI-040 | 1 | 550k | 93k |
| factory FAC-168 | 1 | 550k | 87k |
| seldon SEL-094 | 3 | 1,650k | 243k in its first session, 395k over two |

SEL-082 and CTAI-040 had finished before SEL-089 filed. At 118k a note, SQ-169's 13 notes are 1.5M, under the band.

**3. The alarm counts passes, and a pass can take hours.** `dispatch_stuck` is written after three passes that read
the task. squiddy runs one slot and a pass lasts as long as the session it launches: its passes on 2026-12-02 began
at 02:56:35Z, 05:24:12Z, 07:27:59Z, 10:05:26Z and 12:42:04Z (`docs/evidence/diag002/squiddy_pass_log_SQ-169.txt`). So
SQ-169's alarm came 4.52 h after its first refusal, where CTAI-006's and HB-262's came after 0.17 h. For a refusal no
later pass can clear, the second and third passes add nothing but the wait.

**4. The alarm does not say what would clear it.** The `dispatch_stuck` payload for SQ-169 (squiddy
`seldon_events.jsonl` line 12944) carries `criterion`, `failed: ["c4"]`, `passes` and `first_seen`. It does not carry
the declared tokens or the band, which c4 holds at that moment. A reader has to open the task file and resolve the
band to learn by how much.

**5. Who owns it is said in two ways.** SEL-084's RESULT lists `above_band` under "A person's, by design ... (a
spend gate)". Nothing in seldon puts it to a person, and factory's check-in is told to re-file it. The record shows
re-filing within the band is what is done (CTAI-006R).

## What factory asks

1. `seldon cc file` and `seldon cc register` hold the declared tokens against the band as it resolves at that moment
   and refuse a file above it with the two numbers, as they refuse the three criteria SEL-011 moved; the pass keeps
   c4 for a band that moves later. If a refusal is too strong while the band is a reference into another repository,
   then at least a line on registration's output and an event a reader can count.
2. A refusal that no later pass can clear (c4 above the band) is alarmed on its first pass, not its third.
3. The `dispatch_stuck` payload for c4 carries `declared_tokens` and `standing_band`.
4. `dispatch.verdict_work.spend_tokens` is set from the measured verdict tasks (the four above), and a script that
   files a batch holds its total against the band before it files, splitting by family or by Part when it is over.
5. One sentence in AD-038 on whose `above_band` is: the filer's to re-file within the band, with the operator asked
   only when the work cannot be split under it.

## What factory did not read

- Why the band is 2,000,000, and whether a task above it is ever meant to run with the operator's approval.
- Whether `seldon cc file` from an MCP tool (CTAI-006's route) and from the CLI share `static_checks` in every case.
- The 9 lines of seldon's `seldon_events.jsonl` that do not parse or carry no timestamp.
- Why hazbrief-mcp's band is still 10,000,000: its file says the figure was for the submission window to 2026-11-20
  and that the reference to squiddy's is restored after it.

Factory's own part is filed as factory FAC-188 (the tick reads the refusal's state and raises an above-band task at
first sight) and squiddy SQ-173 (SQ-169's work within the band).
