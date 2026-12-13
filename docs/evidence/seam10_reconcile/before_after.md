# SEL-238 Part B: not built

Not built: Part A refuted seam 10. The reads it would move out of `classify` (git status, file texts, mtimes and configuration reads) take 0.34 test-seconds alone across the five tests (0.48 s in the worst run) and under 3 s at any measured gate load, against the 10 s refutation bound (`prediction.md`). No code or test changed, so there are no seconds before and after to record, no SEL-169 seeds to re-run, and no test files outside the Touches to list.
