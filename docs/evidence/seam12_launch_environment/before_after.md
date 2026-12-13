# SEL-240 Part B: not built

Not built: Part A refuted seam 12. The whole-pass test seconds it would retire, net of the in-process tests that
replace them, are 5.73 s alone (row 4, `test_a_none_task_never_inherits_an_allowlist`; row 3 stays as the one
wiring test and retires nothing), 6.35 s at the widest reading, against the 10 s refutation bound (`prediction.md`).
No code or test changed, so there are no seconds before and after to record, no SEL-169 seeds to re-run, and no test
files outside the Touches to list.
