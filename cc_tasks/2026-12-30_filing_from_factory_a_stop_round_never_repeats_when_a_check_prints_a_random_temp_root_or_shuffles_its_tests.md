# Filing from factory: a Stop round never repeats when a check prints a randomly named temp root or shuffles its tests, so the no-progress rule cannot fire and the session ends at the CLI's cap

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-30. **Author:** factory DIAG-053 (a read-only diagnosis the tick filed; DN-015), from squiddy REVIEW-015-F1 (`2d417b65`) and SQ-318 (`becff3f2`), seldon PA-002 (`314a3942`), factory DIAG-028 (`3603175b`), and seldon's code in release `e671878a`.
**Exclusive:** no
**Touches:** docs/evidence/no_progress_unlisted_variation/
**Failure class:** kind:stop_gate_unpassed:block | seen before: 4 (seldon:PA-002, factory:DIAG-028, squiddy:REVIEW-015-F1, squiddy:SQ-318) | cause: the no-progress rule compares a hash of each check's whole output, and a check that prints a randomly named pytest temp root (`<repository>-pytest-<8 characters>`), a test order pytest-randomly shuffles, or a new event id gives a new hash on every run, so no refused round repeats its predecessor and the session runs until the CLI's own cap ends it with `block` as the last verdict (record: factory docs/evidence/diag053/replay_fingerprint.txt; squiddy `stop_gate` records of child sessions of tasks 2d417b65 and becff3f2, ten rounds and ten fingerprints each; seldon seldon/core/stations.py `output_fingerprint` and `no_progress_volatile`) | change: none in factory | sfv: none (a comparison in code that never matches; no state of the pipeline was lost, invented or superseded)

This reports what factory read. Seldon decides whether and how to change it.

## In plain words

SEL-257 widened the mask on 2026-12-15, and it works for what it named: since then nine sessions with a failing check were let go in two to four rounds. Two were not, both in squiddy, both on releases that hold SEL-257. Each ran ten refused rounds and was ended by the CLI's cap.

In both, nothing the session did changed between rounds. What changed was a pytest row's output, for two reasons the mask does not name and one it cannot:

1. **A randomly named temp root.** Squiddy's tests take a private basetemp, `squiddy-pytest-<8 characters>` (`tests/basetemp_plugin.py`). Any warning or traceback that prints a path under it differs on every run. Factory (`factory-pytest-`, `tests/conftest.py`) and seldon itself (`seldon-pytest-`, `tests/pytest_basetemp.py`) make the same kind of name. The list's `pytest-\d+` matches only part of it, when the first random character is a digit.
2. **A shuffled test order.** pytest-randomly is pinned in squiddy's and seldon's development dependencies and is installed in `/opt/anaconda3`, factory's interpreter. It picks a new seed each run. The failing test's place in the progress line moves (`.....F.....`, then `.......F...`), and so does the order of the warnings summary. No list of patterns masks an order.
3. **A new id.** `seldon prior-art verify` prints `verdict recorded in the governed ledger: event <id>` on each run. That was PA-002's failing check on 2026-10-20, before the rule existed. Under today's mask its 22 stored tails are still 22 different texts.

## What was measured

Five sessions have ended at the cap, by the CLI's `stop-hook-block-cap` notification in their logs. No other kept log has it (6,267 logs read). SEL-361 counted four on 2026-12-29; SQ-318 is the fifth, the same day.

| Session | Refused rounds | Minutes from first refusal to the cap | What made each round differ |
|---|---:|---:|---|
| seldon PA-002, 2026-10-20 | 22 | 28 | no rule yet; today, the event id |
| icsp_notebook ICSP-019, 2026-12-14 | 27 | not read | pip's temp directory (SEL-257 fixed it) |
| factory DIAG-028, 2026-12-14 | 12 | 35 | the scoped gate's row hashed raw (SEL-257 fixed it) |
| squiddy REVIEW-015-F1, 2026-12-25 | 10 | 32 | a **passing** pytest row: 52 warnings naming paths under the temp root, in a shuffled order |
| squiddy SQ-318, 2026-12-29 | 10 | 7 | the **failing** pytest row: the temp root in the traceback, and the shuffled order |

In REVIEW-015-F1 the failing row gave the same hash in rounds 2 to 10. The passing row gave ten hashes in ten rounds.

**It is reproduced.** SQ-318's check, run twice in its kept worktree with nothing changed between, gives two fingerprints under release `e671878a`'s own `output_fingerprint` and mask. Six lines differ. With a pattern for the temp root added, two lines still differ, both the progress line. The command and its output are in factory, `docs/evidence/diag053/replay_fingerprint.txt`; the tool is `docs/evidence/diag053/tools/replay_fingerprint.py`.

## Where it happens and where it does not

| | Happens | Does not |
|---|---|---|
| The check | a pytest row that prints a failure or a warnings summary | a pytest row that passes clean (factory FAC-670 and squiddy REVIEW-015-F2 repeated at once); `test`, `grep`, a script |
| The row | a `check:` row, hashed over its whole output | the scoped gate's row since SEL-257: its masked last 200 characters repeat (factory OODA-518, OODA-526, OODA-530) |
| The same failing check, same day | squiddy REVIEW-015-F1, which also ran a pytest check | squiddy SQ-265 and REVIEW-015-F2: let go in two rounds |

## What it costs

- Up to ten rounds of the task's checks and the scoped gate after the work is over: 32 minutes of a squiddy slot on 2026-12-25.
- The gate tells the session "a round whose check output repeats this one's lets the session go". For these checks that never comes true. DIAG-028's session used 137,000 tokens between its first and last refusal.
- The finish reads `block`, not `no_progress`, so the record files the same event under another kind. Factory's tick counted four of these as a class with no cause and filed this diagnosis.

No session was merged on a gate that had not passed. SEL-361 showed that, and nothing here says otherwise.

## What factory would want answered

1. Whether "no progress" should be read from what the session did, not only from what its checks printed: the same failing rows as the last refused round (part, command, exit) and a tree the session has not changed since. The output compare can stay beside it. A round's record does not hold the tree's commit today, so factory could not replay this over the store. REVIEW-015-F1's failing check happened to print it: one commit from round 2 to round 10.
2. Or whether the variation should be removed at its source where seldon controls it. Seldon sets each check's environment. A seed held for the whole launch would make one launch's rounds repeat and still vary between launches; pytest-randomly takes `--randomly-seed`. A project whose interpreter lacks the plugin refuses that option, so it cannot be passed blind.
3. Whether the default list should name the private temp roots, since seldon's own test plugin makes one. That answers the first cause and not the second.
4. Whether the gate's words to a refused session should stop promising an end the rule may not deliver.
5. Declining is an answer. The cap works, and five in about 2,840 sessions is rare. The cost is the list above.

## What factory predicts, and what would refute it

- If rounds are compared by failing rows and an unchanged tree, REVIEW-015-F1 ends at its third refusal and not its tenth, and SQ-318 by its fourth. Refuted if either still runs to the cap in a replay.
- Not checked: whether any session in the record repeated its failing rows on an unchanged tree and then passed. Such a session would be let go a round early by the first option. The output rule lets it go today as well, when its output repeats.
- The number to watch: finishes read `stop_gate_unpassed` whose last verdict is `block` and whose log holds the cap's notification. Five to date. After a change, none whose rounds changed nothing in the tree.

## Prior art

- Held and read: Luo, Hariri, Eloussi and Marinov, "An Empirical Analysis of Flaky Tests" (FSE 2014; factory `corpus/inbox/luo2014flakytests.pdf`), section 5, Randomness: "the developers should control the seed of the random generator such that each individual run can be reproduced yet the seed can be varied across runs." Option 2 does that. Its test-order findings are about verdicts that change with order; here the verdict is steady and only the printed order moves.
- Internal, read: LOOP-001 (AD-034 ADDENDUM 04); SEL-257 and its decision `docs/evidence/no_progress_volatile_rounds/decision.md`, whose limits say "a volatile token the list does not name still defeats the rule". This filing is two such tokens and one variation that is not a token. SEL-257 rejected hashing the failing rows only, because the failing row can be the volatile one. SQ-318 confirms that, and option 1 does not hash output at all.
- Named by SEL-257 and not held by the Library on 2026-12-30: Reproducible Builds' list of sources of variation (build path, randomness, ordering). It requires verification before a record cites it.

## What factory does itself

Nothing in seldon. Factory's class register now holds this cause for the class. Two of the four failing checks were written wrong by factory's own filers, and each has its own record: a squiddy check naming the kit pass (FAC-635) and one naming the wrong Python (OODA-656, which filed SQ-318R).

## For the return

When this is answered, factory needs to know what a check-in should read when a task is blocked with `block` as its last verdict: whether the work is likely sound and only a check is wrong, as it was both times in squiddy.
