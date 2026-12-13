# SEL-237 Part A step 1: prior art read

Written 2026-12-13 by the SEL-237 session (`Network: none`).

## 1. This repository's own record

- `seldon/core/usage_limit.py` docstring (SEL-155): the hold rests on HTTP 429 with `Retry-After` (RFC 6585
  section 4; RFC 9110 section 10.2.3): "a refusal that says when to come back is retried at that time ... and a
  client that has been told to wait does not send meanwhile." It concludes "no probe is needed", "since the stream
  states the reset time". What that misses: `Retry-After` is the server's statement at the moment of refusal. On
  2026-12-12 the account's owner changed the fact behind it (the plan's counter was reset) and the provider's
  `resetsAt` did not move: the first reading after the rename (seldon, 2026-12-12T22:15:06Z) still names
  `resetsAt` 1797645600 (2026-12-19T02:00:00Z), with `status: allowed` and `utilization` 0.04 (`before.md`
  section 2). So the reset time alone could never have told a reader that the limit was lifted; only a request can.
- `seldon/core/interruption.py` `probe` (SEL-040, AD-034-R21): a TCP connect to the API host. It reads no limit,
  so it cannot stand in for a trial here.
- `seldon/core/recurring_hold.py` line 28 names the circuit breaker (Nygard, *Release It!*) and marks it
  "requires verification, not held".
- Factory FAC-295's RESULT: the provider's reading (`rate_limit_event`) is in every session's stream; it already
  wrote that he resets the counter mid-week.

## 2. This machine's other repositories: squiddy R-275 (SQ-147, 2026-11-26)

`squiddy/docs/design/2026-11-26_DN-042_ADDENDUM_02_a_lanes_breaker_closes_again_by_a_timed_trial_call.md` built
the same thing for a lane's spend breaker, from the same failure shape: "A lane the breaker has stopped makes no
calls, so it adds no outcome, so the window never moves" (its section 1). Its ruling R-275:

- "An open breaker refuses `breaker_open` until `breaker.cooldown_seconds` ... after the last failure in its window.
  The first reservation on the lane after that is granted as the lane's ONE trial call";
- "an outcome the breaker counts as an error ... re-opens the breaker ... and ... the cool-down restarts from it;
  any other outcome (the call reached the provider and came back) closes it";
- "`no_dispatch` (the call was never sent ...) voids the trial ... and the next reservation is the trial";
- "Every transition is a ledger row";
- its cool-down, 900 s, "declared with NO MEASURED BASIS".

SEL-237 follows R-275's form, and departs in two places, both stated in the AD-038 addendum:

1. **Where the outcome is read.** R-275's trial is a call whose outcome its own process sees. Here the trial is a
   whole session in another process (a launched CLI), whose served-or-refused answer is read from its stream: at the
   supervisor's first inspection after the first model record (served), or at its finish (refused, or neither).
2. **A void trial does not make the next launch the trial at once.** A trial whose session ends neither served nor
   refused (a launch that failed before any record, a supervisor that died) clears the open trial, and the next trial
   is due one interval after the void one was claimed, not at once: a launch that fails before the CLI's first record
   would otherwise be retried on every pass on every repository. The interval is the bound R54 keeps.

## 3. The circuit breaker's half-open state (Nygard; Fowler)

The pattern this task applies: after a timeout an open breaker lets one request through (half-open); its success
closes the breaker, its failure re-opens it and restarts the timeout.

**Requires verification: no held copy was read.** Searched 2026-12-13, all local (the task declares
`Network: none`, which gates the Library's fetch and any web read):

- squiddy's Library, newest export `graphs/library/exports/library_graph_20261203_sq178_relocate_2026-12-03_nodes.jsonl`:
  `grep -i "half.open"` found nothing; `grep -i circuit` found only an operator's chat mention of
  `github.com/arlyon/aiobreaker` and quantum-circuit claims. No node states the half-open rule.
- `grep -rli "half-open\|half open"` over `~/GitHub` (markdown, text, jsonl): squiddy's SQ-147 files and DN-042
  ADDENDUM 02 above, whose section 5 says the same: "**UNVERIFIED:** no held source states the half-open rule ...
  The rule above is the pattern as commonly described, from memory; confirm it when a held copy exists."
- The interpreter's site-packages (`/opt/anaconda3/lib/python3.12/site-packages`): no circuit-breaker library;
  "half-open" occurs only as interval semantics (Google API discovery documents, sympy, intervaltree).

So the half-open rule is used here as R-275 used it: as commonly described, from memory, with the words "requires
verification" kept until the Library holds Nygard's chapter or Fowler's "CircuitBreaker" (2014).
