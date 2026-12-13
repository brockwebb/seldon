# SEL-239 Part B: not built

Not built: Part A refuted seam 11. The reads it would move out of `_stop_already_observed`,
`_lease_acquisition_already_refused` and `dispatch_once`'s early refusals take 0.005 s (the event-store reads the rules
are over) to 0.48 s (every pass-entry read) alone across the five tests, and about 1.5 s at SEL-172's measured gate load,
against the 10 s refutation bound (`prediction.md`). The five tests' whole call phases are 6.0 s alone. No code or test
changed, so there are no seconds before and after to record, no SEL-169 seeds to re-run, and no test files outside the
Touches to list.
