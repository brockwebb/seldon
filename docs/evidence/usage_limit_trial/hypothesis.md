# SEL-237: the hypothesis, written before any change

Written 2026-12-13 by the SEL-237 session, before any code or test was changed. Copied from the task file's
"The hypothesis, and what refutes it", with the quantities this session will measure named.

## The claims

1. **A launch into a refused limit costs no model tokens.** A finish is classed `usage_limit` only when no model
   served the session (`usage_limit.classify`). SEL-155's docstring gives about six seconds for such a session;
   OODA-382's ran 19 s from launch to finish. So one trial launch per interval is a free reading. Measured first, in
   `before.md`, on SEL-155's fixture (`tests/fixtures/usage_limit_stop/`) and on OODA-382's log: tokens billed,
   seconds, records written.
2. **A stale record is retired within one interval and one poll.** With a trial every `trial_every_s`, a record
   whose limit no longer refuses is retired within `trial_every_s` plus one poll of the first moment the limit
   would serve. On 2026-12-12 that is at most about 1.1 h after his reset at the starting value (3600 s), against
   the more than eight hours recorded.
3. **One refused launch per interval, machine-wide.** While the limit still refuses, the dispatchers on the machine
   together make at most one refused launch per interval, and no model turn.
4. **The refused tasks follow the hold.** After the record is retired, every task blocked `usage_limit` under it is
   redriven on its repository's next pass.

## What refutes it

- a refused trial that bills model tokens or does a model turn;
- two trials inside one interval in the seeded race (two dispatchers that find the trial due in the same second);
- a served trial that leaves the record in force;
- a redriven task launched while a record is in force.

If refuted, the session stops and reports it with the record. The rule is not tuned to the prediction.

## The number that shows the fix worked

Written on the retire's event (`usage_limit_lifted`):

- `held_s`: from `recorded_at` of the first refusal of this hold to the retire;
- `trials`: the trial launches the hold let through;
- `stale_s`, where a served trial ended it: the time from the last refused trial (or, with none, from the first
  refusal) to the retire. It bounds how long the record was untrue.

**Predicted `stale_s`: at most `trial_every_s` plus one poll** (3600 s + 300 s = 3900 s at the starting values).
