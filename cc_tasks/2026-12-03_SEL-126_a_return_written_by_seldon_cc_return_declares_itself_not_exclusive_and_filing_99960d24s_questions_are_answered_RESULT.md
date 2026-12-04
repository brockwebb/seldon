# RESULT: SEL-126, a return written by `seldon cc return` declares itself not exclusive, and filing 99960d24's three questions are answered

**Task:** SEL-126. **Branch:** `worktree-glimmering-marinating-oasis`.
**Commits:** `a058ebc3` (Part A: the writer, its test, the evidence), then this RESULT.
**Addenda:** none (no `*SEL-126*ADDENDUM*.md` exists).

Recall used: seldon:AD-034-R1, seldon:AD-038-R48

- AD-034-R1 is the reason the fix goes in the writer and not the reader. Under `declared`, absent means exclusive,
  and the task forbids changing that for any other task.
- AD-038-R48 is the reason the count in question 3 edits nothing. The 82 bare returns are registered, and their spec
  regions are refused at the tool.
- AD-034-R45 / SEL-098, AD-036-R12, SEL-116, SEL-065 and SEL-074 did not change the approach. Under `optimistic` an
  absent header is already not exclusive, and the new headers pass through the consumer's registration like any
  other.

Spend: 135,783 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 1,413 s), against the 0.4M estimate.

## Part A: a return declares what it holds

**What changed** (`seldon/core/returns.py`):
- `DEFAULT_HEADERS` gains `"Exclusive": "no"`.
- A new `default_touches(token)` returns `docs/evidence/<token lower case, hyphen dropped>/`. That is the form
  factory files by (FAC-200): factory's own directories are `fac206/`, `fac06r/` and `fac102/`, not `fac-206/`. The
  task text said "lower case"; I followed the form actually on disk.
- `_with_default_touches(headers, token)` places `Touches` right after `Exclusive`, only when two things hold:
  nothing set `Touches`, and the merged `Exclusive` reads `no` (parsed with the dispatcher's own `_EXCLUSIVE_RE`).
  An `Exclusive: yes` from a section or from `returns.headers` is left with no write set, as an exclusive task needs
  none.
- **Where the Touches is computed:** in `write_return`, right after `N.allocate(...)` returns the return's `token`.
  The headers are merged before the consumer's number exists, so that is the first point where the token is known.
  The dry run uses the same path.
- Not changed: `parse_concurrency`, the `declared` default and every project's `dispatch.concurrency`.

**Precedence, unchanged in order:** section > `returns.headers` > `DEFAULT_HEADERS`. The default Touches is added
last and never overrides a Touches from either source.

**Tests:** `tests/test_sel126_return_declares_its_concurrency.py`, 6 tests:
- a bare return carries `Exclusive: no` and a `Touches` that `parse_concurrency` reads with no error, as exactly
  `[docs/evidence/<token>/]`;
- a section `Exclusive: yes` is kept, with no Touches added;
- a section `Touches` is kept as written;
- a producer `returns.headers: {Exclusive: yes}` overrides the default;
- a `Nothing to build` return still completes at filing with a clean consumer tree;
- a unit test on the constant and `default_touches`.

**Red first:** before the change, 3 failed (the bare-return test, the section-Touches test and the unit test) and 3
passed. The 3 that passed already held: an override of Exclusive to `yes`, the config override, and nothing-to-build.

**Checks:**
- `pytest tests/test_sel126_return_declares_its_concurrency.py tests/test_sel052_returns.py -q -p no:cacheprovider`:
  11 passed.
- `test -f docs/evidence/sel126/returns_without_concurrency.md`: present.
- The other return test files: sel013r, 28 passed (run together with the two above, 39 passed); sel023, sel035,
  sel065, sel074, sel082, sel086, sel111 and sel124, 146 passed.
- Full suite at `a058ebc3` plus the RESULT commits (`python -m dotenv -f .env run -- python -m pytest tests/ -q -p
  no:cacheprovider -n 6`, `PYTHONPATH=<worktree>`): 5121 passed, 8 skipped, EXIT 0, in 2,544 s. A first launch was
  killed by SIGTERM at 22% with no failure before it. The sender is unknown: the machine was running other sessions'
  suites at the same time. The relaunch ran clean.

**Decision record:** none written. This extends AD-036-R16 point 3's list of defaulted headers ("`Spend`, `Network`,
`Framework layer served` and `Parts` come from the section ... else from `DEFAULT_HEADERS`") by two. It does not
contradict R16: the rule names the source order, and the order is unchanged. The task's Touches does not include
`docs/design/`. If an erratum to R16 point 3 is wanted so the list reads six, file it there.

## The filing's three questions

**(1) Was a return meant to be exclusive?** No. That was the `declared` default applying to a file that declared
nothing. AD-036 ADDENDUM 09 (R16 point 3) lists the headers a return is defaulted, and they are Spend, Network,
Framework layer and Parts. No AD-036 text says a return should run alone. `grep -in "exclusive\|touches"` over
`docs/design/AD-036*.md` finds only unrelated uses (ADDENDUM 04 "touches the grammar", ADDENDUM 23 a statistics
method and a family task's Touches). The `DEFAULT_HEADERS` comment calls a return "a small, local task", which is
the opposite of exclusive. From this change on, a return is `Exclusive: no` unless its section or the producer's
`returns.headers` says otherwise.

**(2) Is a concurrency deferral visible to a tool?** Only in the pass log, plus a live read. It is in no record a tool
reads. Table and line numbers: `docs/evidence/sel126/finding_concurrency_deferral_unrecorded.md`. In short:
- **Log:** `dispatch_worktree.py:370-379`.
- **Live `seldon dispatch status`:** shows `ineligible on c6` with `deferred`, through `_survey` (`dispatch.py:345-352`)
  and the printout at `:954-961`.
- **Last-pass record:** no. `_record_last_pass`, `dispatch.py:2335-2355`, goes through `first_refusal_reason`
  (`core/dispatch.py:3290-3328`), which has no c6 branch.
- **Stuck streak:** no. `_stuck_refusals`, `dispatch.py:2609-2619`, uses the same reason.
- **Portfolio brief:** no. `portfolio.py:272-286` reads only those two.
- **Ready mark:** no. `task.py:303` reads the precedes view only.

The finding records the fix it would take: a `deferred` list in the last-pass file, a `deferred_<reason>` stuck
criterion with its threshold in config, the brief's count, and the reason beside the ready mark. It is not built
here.

**(3) How many?** 90 return files across the nine registered repositories. 82 carry neither header. In the retained
dispatch logs, 2 of them waited or held others this way, both factory's: FAC-206 (28 wait lines, and 203 lines of
others waiting on it) and FAC-223 (1). Factory's retained log starts 2026-12-02T01:12Z, so FAC-158's 2026-12-01
waits are not in it, and the wait count is a lower bound. The table, the command and its scope rules are in
`docs/evidence/sel126/returns_without_concurrency.md`; the script is beside it.

## Limits and observations

- Factory's ADDENDUM 01 says FAC-206's header was edited to `Exclusive: no` in OODA-215. At factory `main` it reads
  neither header today. The count reads `main`, and I did not look into why.
- Dispatch logs are truncated in place (factory's has no rotated copy before 2026-12-02), so a wait older than the
  window cannot be counted from any record. That is one more reason for the question 2 finding.
- The 82 bare returns already registered keep their headers. Any still open is the consumer's to supersede and
  re-file (AD-038-R48), as factory did with FAC-210R and FAC-223R.

## For factory

**Nothing to build:** seldon's `cc return` now writes `**Exclusive:** no` and `**Touches:** docs/evidence/<id>/` (factory's FAC-200 form) on every return it files, so factory's templates and tick need no change; any already-registered return still open is factory's to supersede as before.

What landed, for factory's next check-in to read:
- Every return seldon files into factory from this merge on carries `**Exclusive:** no` and
  `**Touches:** docs/evidence/<token lower case, no hyphen>/`, unless the answering RESULT's `For factory` section
  sets either header. Factory's tick should stop raising returns as `touches` changes. If one still appears, it was
  written before this merge.
- Question 1: a return was never meant to be exclusive; the default applied because the writer declared nothing.
- Question 2: a concurrency deferral is only in `logs/seldon_dispatch.log`, plus a live `seldon dispatch status`.
  The fix is filed as a seldon finding (`docs/evidence/sel126/finding_concurrency_deferral_unrecorded.md`), not
  built.
- Question 3: in factory, 40 of its 44 returns have neither header. In the retained log, FAC-206 and FAC-223 waited
  this way.
