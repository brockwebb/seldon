# SEL-215 Part A step 1: what the held sources and seldon's own record say a test's timeout should be, and how it is kept current

Read in full on 2026-12-10 (UTC): the two held papers (text extracted with `pdftotext -layout` from
`factory/corpus/inbox/berndt2024timeoutflakiness.pdf` and `factory/corpus/inbox/luo2014flakytests.pdf`), AD-034
ADDENDUM 23 (`docs/design/AD-034_ADDENDUM_23_...`), SEL-079's RESULT section A3, and SEL-183's design note
(`docs/design/AD-041_...`). Only held text is quoted. No web search or fetch was made (the task's Network is `none`).

## 1. Berndt, Baltes and Bach 2024, "Taming Timeout Flakiness: An Empirical Study of SAP HANA" (`berndt2024timeoutflakiness`)

**What a timeout should be.**
- The cost model: "𝐶(𝑡𝑚𝑎𝑥) = 𝑇𝑡𝑚𝑎𝑥 + 𝑚((1 − 𝑃(𝑇 < 𝑡𝑚𝑎𝑥)) · 𝑇𝑡𝑚𝑎𝑥 + 𝑃𝑏 𝑡𝑚𝑎𝑥 (𝑚 + 1)" (Eq. 3, p. 4), with `m` the
  reruns a flaky failure triggers (3 at SAP) and `P_b` the probability of a real hang; the pass probability is
  estimated from the test's own execution times with "Tolhurst's adaption of Cantelli's inequality" (Eq. 1).
- Because "Determining 𝑃𝑏 ... is rather difficult", they "restrict the upper bound of 𝑡𝑚𝑎𝑥 to: 𝑡𝑚𝑎𝑥 ∈ [𝑇, 2 · max(𝑇)]
  ... the new max duration cannot be larger than twice the value of the highest previous execution time" (Eq. 4).
- The result: "Our optimized timeout values remove 80 % of timeout-flaky failures compared to the original timeout
  values ... decreases the median timeout value by 1/4 from 15 minutes to 11 minutes" (Answer to RQ4).
- But the static baseline did better on flakiness: "compared to the static timeout value of 120 minutes, our optimized
  timeout values lead to a higher level of timeout flakiness. In fact, a static timeout value of 120 minutes
  eliminates 99.5 % of flaky timeouts" (p. 7).

**How it is kept current, and what SAP actually did.**
- "SAP HANA's testing environment is constantly changing. Thus, the execution time distribution of a test might change
  over time ... one could envision a system in which changes in the test code trigger a recalculation of the test
  timeout values. However, this would lead to a "cold start" problem, because immediately after the changes, not
  enough execution time data is available." (section 6)
- "Therefore, as a first step to mitigate timeout flakiness, the SAP HANA team decided to start with a simpler
  approach. For all tests, we now set the timeout value to a static value of two hours, that is, the baseline we
  evaluated in this work." (section 6)
- The tail that no per-test history covers: with timeouts raised tenfold, "approximately half of them were not
  interrupted after reaching the configured timeout value. In fact, their execution lasted more than twice the
  configured timeout value ... this occurred for multiple tests at once, all of which were executed on the same
  machine ... we assume that these timeouts were caused by broken hardware rather than software defects" (section
  5.2). And Tolhurst's bound "overestimate[s] the timeout probability of a test in exceptional cases where the test's
  execution time distribution is affected by outliers" (section 6).
- On developers' hand values: "When increasing timeout values, developers usually choose values that are 33 % to
  100 % higher than the previous value" (Answer to RQ3); "manually adjusting timeout values is a tedious and
  ineffective task" (abstract).

**Fit to seldon (read, not yet measured).** SAP's "test" is a whole component suite run on a fleet of about 1,000
servers, timed out by the framework from a configuration file. seldon's ceilings are waits *inside* one test
(`_wait_settled` 90 s, a rendezvous 60 s), and the gate record keeps only the whole test's seconds. Eq. 4's
`2 · max(T)` is over the quantity that is bounded; a per-wait ceiling needs per-wait samples, which the record does
not hold.

## 2. Luo, Hariri, Eloussi and Marinov 2014, "An Empirical Analysis of Flaky Tests" (`luo2014flakytests`)

**What a test's wait should be.**
- "74 out of 161 (45%) commits are from the Async Wait category ... the test execution makes an asynchronous call
  and does not properly wait for the result of the call" (section 3.1.1). The largest cause it counts.
- Table 4 (Async Wait fixes): "Add/modify waitFor 42 (Remove 23, Decrease 19); Add/modify sleep 20 (Remove 0,
  Decrease 20)". "the fixes where sleep calls are used to fix Async Wait flaky tests are only decreasing the chance
  of a flaky failure: running tests on different machines may make the sleep calls time out and trigger the flaky
  failures again" (section 5.1.1).
- "Using a waitFor is the most efficient and effective way to fix Async Wait flaky tests. Because waitFor makes
  explicit the condition that has to be satisfied before the execution can proceed ... The remaining cases only
  decrease the flakiness because those waitFor calls are bounded with a timeout" (section 5.1.1).
- On the bound's size: "developers set much higher timeouts when using waitFor rather than sleep; in particular, the
  average waiting time for waitFor calls in our cases is 13.04 seconds, while the average waiting time for sleep
  calls is 1.52 seconds. The higher upper bound on waitFor makes them more robust against flakiness ... While the
  tests with waitFor may still fail when run on an extremely slow machine, using waitFor is much more efficient and
  reliable than using a sleep."
- "Even when there is no explicit timeout on some waitFor, the test itself can have a timeout. Such a timeout is
  practically useful for preventing a single test from hanging the entire test suite forever."

**How it is kept current.** Luo does not compute a bound; it says to wait on the condition and keep the bound as a
hang guard. Nothing in the paper keeps a bound current from recorded runs.

## 3. AD-034 ADDENDUM 23 (SEL-095): a check's limit computed from its recorded passes

- **R50:** samples are "the category's passing durations in the Stop-gate and re-gate records, in time order, and no
  stopped or timed-out run is a sample"; the look is "RFC 6298's timer over the samples (`SRTT + 4 RTTVAR`, alpha 1/8,
  beta 1/4, floor 1 s)"; the stop is "twice the longest sample at 20 samples or more, and below 20 the larger of
  `check_timeout_s` and twice the longest"; "doubled for each limit stop of the category since its last pass"
  (Karn's algorithm, RFC 6298 sections 5.5 and 5.7).
- Its reading of Berndt: "the new max duration cannot be larger than twice the value of the highest previous
  execution time" (p. 6), and the cold start after a change (p. 10). **Adopted** as the point to stop and as a new
  category key for a changed command.
- Section 4: "**Other limits.** Gate timeouts, test waits, lock timeouts and session limits are unchanged. They wait
  for SEL-094's records and their own tasks (DN-013 section 4.6)." This task is that test-waits question.
- R53 (and AD-034 ADDENDUM 31's R55 for the gate_record pass): besides the wall stop, a **gap stop**: a process with
  no new output for its gap stop is a hang; "a look is a row ... and only a stop acts".

**How it is kept current:** every passing run is a new sample; a changed command is a new category (cold start at
the hand value).

## 4. SEL-079's RESULT, section A3: every timed wait in `tests/test_dispatch_parallel.py`

- "`_wait` polls every 0.25 s up to `timeout`, 90 s by default. `_wait_settled` is `_wait` on `_settled` with 90 s.
  `RENDEZVOUS_CEILING_S` (60 s) is waited inside the stub session. `SESSION_GONE_CEILING_S` (20 s) is waited after a
  SIGKILL."
- The exposure is what runs inside the wait: "a wait is exposed when one or more finishes run inside it, and the risk
  grows with the number of hooked commits made one after another inside one wait."
- SEL-079 removed the cause (the hooked commits under the pass lease) and did not edit the waits; the file then ran
  "20 runs at load1 38 to 131, **0 red**" on its branch. Per-test call times on main were 72 to 252 s, about half that
  after the fix.
- The ceiling is a wait on a condition (`_settled`), polled: Luo's waitFor with a bound. What failed under load was
  the bound, not a missing condition.

## 5. SEL-183's design note (AD-041): rules in process, a thin pass

- R5: "A test lives at the layer of the claim it makes: a rule's claim in a rule test, an adapter's in its contract
  test against the real thing, and wiring in one or two whole-pass tests per stage on the real adapters".
- R1: a rule "touch[es] no git, file, database, child process or clock ... and takes the time as an argument". A
  rule test has no wait at all, so it has no ceiling to compute.
- Section 5 (SWE at Google ch. 11, Test Sizes): "a small test runs in one process with no I/O, no sleep and no
  network". Ch. 14: keep "a handful of large tests".
- So under AD-041 the waits that remain are the wiring tests' (R5's one or two per stage), and any test whose claim
  is a rule's loses its waits when it moves.

## 6. What the five say together

| source | a test's bound should be | kept current by |
|---|---|---|
| Berndt 2024 | per test, in `[mean, 2 x max]` of its recorded runs; but SAP adopted one static generous bound (2 h), which removed 99.5 % of flaky timeouts against the computed values' 80 % | recomputation from runs, with a cold start after a change; SAP chose not to |
| Luo 2014 | a wait on the condition (waitFor), with a bound that only guards a hang; a sleep only lowers the rate | not addressed |
| AD-034 ADDENDUM 23 | for a check: look `SRTT + 4 RTTVAR`, stop `2 x max` (≥ 20 samples), doubled per stop; a gap stop for a hang | each passing run a sample; a changed command a new category |
| SEL-079 A3 | the 90/60/20 s ceilings are polls on conditions; the cause of their reds was work placed inside the wait, removed at its source | not addressed; the waits were left as set |
| AD-041 (SEL-183) | a rule test has no wait; waits stay only in a few wiring tests per stage | the migration, seam by seam |
