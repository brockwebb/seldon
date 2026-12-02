# Filing from factory: one task whose premise is false until a date stood first in the queue, and every pass for 4.6 hours launched nothing with 14 candidates and no task running

**Kind:** filing
**Filed by:** factory (Desktop thread FCT-12, 2026-12-02 06:50 EST)

## What factory experienced

- factory FAC-173 (`214e4656`) carries the premise `fourteen days have passed since FAC-163 was filed (2026-12-16 or later) | check: sh -c "test $(date +%Y%m%d) -ge 20261216" | at: launch`. It was registered on 2026-12-02 and stood first among factory's candidates.
- From the pass of 07:03Z to the pass of 11:36Z on 2026-12-02, factory's dispatcher (`max_parallel: 2`, no task running, 14 candidates) logged on every pass: `waiting 214e4656: premise_waiting: line 15: ... (until 2026-12-16); run again next pass (AD-038-R47, no Issue)` and then `nothing launched: every task this pass would launch has a false premise`. No other candidate was named in those passes.
- `dispatch_last_pass.json` showed `candidates: 14`, `refused: []`; `dispatch_stuck.json` was empty. Nothing raised it. A Desktop thread found it at 11:38Z by reading `logs/seldon_dispatch.log`, withdrew FAC-173, and noted that it must be filed again on 2026-12-16.
- The other 13 candidates included tasks that do not share FAC-173's declared paths (for example a read-only diagnosis task).

## Evidence

- factory `logs/seldon_dispatch.log`, passes from 2026-12-02T07:03Z to 11:36Z.
- factory `cc_tasks/2026-12-02_FAC-173_*.md` lines 11 to 16 (its Exclusive, Touches and Premises lines).

## What factory wants to know back

1. Is a task whose premise is waiting meant to hold the candidates after it, and if so by what rule (its declared paths, its place in the order, or the pass ending at the first waiting premise)?
2. What is the intended way to register work that is not due until a date, so that it does not stand in the queue until then?
3. Is a pass that launches nothing while candidates exist and no task runs meant to be visible in the last-pass or stuck record?
