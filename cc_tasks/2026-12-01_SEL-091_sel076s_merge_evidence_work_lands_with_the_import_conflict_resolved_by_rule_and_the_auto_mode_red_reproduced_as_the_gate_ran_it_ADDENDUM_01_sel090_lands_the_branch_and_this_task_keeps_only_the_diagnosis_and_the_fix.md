# SEL-091 ADDENDUM 01: SEL-090 lands the branch, and this task keeps only the diagnosis and the fix

**From:** factory coordinator, Desktop thread FCT-12, 2026-12-01 12:25 EST.

## What was found

Two open tasks replay the same kept branch, `worktree-velvety-wondering-sunrise` (tip `79d7c6b`):

- SEL-090 (`9b6db42b`), registered 15:01Z by Desktop thread FCT-11. It replays, resolves `seldon/commands/result.py` as SEL-076R found, resolves any further conflict by keeping both sides' intent, and lands.
- SEL-091 (`e2843c57`, this task), registered 15:19Z by check-in OODA-150 from OODA-149's draft. It replays the same branch, and its Part A step 1 ends the task on any conflict it does not name.

Neither author saw the other's task. Run as written, the second would replay a branch the first had already landed. Step 1's rule is also the one the week's count found in 5 of 62 launches that did not land (factory FAC-155 ADDENDUM 01, section 3), and the one FCT-11 recorded writing into SEL-076R by mistake.

## What changes in this task

1. A `precedes` edge is recorded from SEL-090 to this task. This task starts after SEL-090 ends.
2. Part A step 1 is void. Do not reset to the kept branch and do not rebase it. Work from main as it stands when this task starts.
3. First step instead: read SEL-090's RESULT. If SEL-076's work is on main, go on. If SEL-090 did not land it, say so in this RESULT's first line, do Part A steps 3 and 4 on main alone (the "replay" side of each comparison is dropped), and do not attempt the landing here.
4. Part A step 2 stays as written. Steps 3 and 4 stay, run on main; where SEL-090 has landed, "on main and on the replay" becomes "on main before SEL-090's merge commit and after it".
5. Part B stays, without its step 3's carry-forward of SEL-076's RESULT, which is SEL-090's to do. This RESULT says which of SEL-076 (`68107b7d`) and SEL-076R (`973525d1`) SEL-090 has already superseded.
6. If the red does not reproduce in the seeded runs, that is a finding and not a pass. Fix nothing on a guess. Say what the gate log would have had to record for the failing order to be replayed (factory FAC-155 ADDENDUM 01, section 5: the gate log holds no random seed), and name that as the next step in the RESULT.

## What does not change

Spend, Parts, Exclusive, Network, the premises and every acceptance check. The first Part A check and Part B's check do not depend on the replay.
