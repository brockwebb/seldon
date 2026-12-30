# SEL-386: what the change is expected to do

- **Predicted.** At the next Part left on purpose, the finish carries `parts.left` with a reason. If a task carries the rest, the
  dispatcher ends the block at the first pass after that task completes, with no one's act between. If none does, a check-in files one,
  and that is its only act.
- **Where to read it.** `python docs/evidence/part_left_on_purpose/episodes.py 2026-12-31 <repositories>` lists each
  `parts_not_in_merge` finish and what came after it. The actor of the move to `superseded` is `dispatcher` when code ended it.
- **The number that shows it works:** blocks for a left Part that a person or a check-in closed by hand after the carrying task was
  known. It was 3 of 4 from 2026-12-25 to 12-29. Expected: 0.
- **Refuted if,** of the next four Parts left on purpose, two or more carry no `parts.left`: sessions do not use the command, and the
  Stop gate's words must change. Or if one block is ended whose Part was not done, which is a fault to fix at once.
- **When it can be read.** Four such cases took five days before. Each repository counts from the day its release holds SEL-386.
