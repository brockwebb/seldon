# REVIEW-013: 1039 changed lines of seldon's code merged since 246767c8

**Task:** `cc_tasks/2026-12-04_REVIEW-013_review_1039_changed_lines_of_seldon_code_merged_since_246767c8.md`. **Date:** 2026-12-04.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work
bar), F-010 (a finding is an Issue). **Record:** in this directory:
- `findings.yaml`;
- the reviewer's report `reviewer_part1.md`, verbatim;
- the Issues' checkpoint `issues.jsonl`.

## What was covered

- **Range:** `main` from `246767c8` (exclusive) to `3a927a6b`.
  - `3a927a6b` is an ancestor of `main` (`git merge-base --is-ancestor`, exit 0).
- **Counted files:** 16 files, 1039 added and deleted lines, re-counted by script to match the task:
  - `seldon.yaml`
  - `seldon/commands/{audit_dispatch,cc,dispatch,dispatch_worktree,gate,prior_art,release}.py`
  - `seldon/core/{completion_gate,dispatch,gate_plan,ooda,prior_art,returns,stations}.py`
  - `seldon/release.py`
- **The change:** SEL-110, SEL-118 and SEL-123 to SEL-128:
  - registration's `check_needs_shell`;
  - the secondary sweep's prediction lens;
  - an erratum's receipt correction;
  - the Stop gate's `For <consumer>` check;
  - R41 reading a merged finish;
  - returns declaring `Exclusive: no`;
  - the release step's bulkhead, `OwnCodeMerged` and retention by count;
  - the evidence env allow-list and `gate run --task`.
- **How the review ran:** one group and one diff (`/tmp/kestrel_0412/change.diff`, 1742 lines), read by one fresh
  general-purpose subagent. Its prompt, in order:
  - the scope paragraph, naming `CLAUDE.md` as the governing note;
  - factory's `review_prompt_change.md`, with the diff path filled in;
  - `review_prompt_generic.md`, verbatim.

  The reviewer:
  - ran no subagents, did not run the suite, and did not read `cc_tasks/`, `handoffs/` or `docs/evidence/`;
  - used 179k tokens over 44 tool uses;
  - ran pyflakes over the changed modules, which reports only three lines that already carry `noqa`;
  - wrote its report to `reviewer_part1.md`.
- **What the reviewer read:** the disk at this worktree's base (`e5939b28`), which is later than the range's end.
  - Between `3a927a6b` and `e5939b28`, SEL-130 to SEL-135 merged into `seldon/`. They are code for the next REVIEW
    and are not reviewed here.
  - Every location in `findings.yaml` is a line at `e5939b28`, read live.
  - The two queued defects are still present at that commit.

## How each finding was checked

I read the live line behind every finding.

- **F-02 and F-03:** confirmed by probe on 2026-12-04.
  - `parts_registration_refusal` returns `None` for a `&&` check under a config with no `qc.parts_baseline`.
    With a baseline it returns `check_needs_shell`.
  - Factory's `seldon.yaml` has no `qc:` block.
  - `shell_syntax` returns `[]` for `test -f ~/x`, `pytest tests/ # slow` and `FOO=1 pytest`.
- **F-01:** confirmed on reading `dispatch_regate`'s control flow. The dispatching session found it while checking
  the reviewer's L4-1 (untested `OwnCodeMerged` routes):
  - `out` is bound only by `out = W.regate(...)`;
  - the new `except OwnCodeMerged` falls through to `(rec,) = out`.
- **F-05 (`env -i`):** the reader's gap is confirmed, but its effect is not. On this machine, `env -i pytest` exits
  127, and `env -i python3` runs a 3.9 interpreter with no pytest. `PATH` is a refused name, so no allowed
  assignment can restore it. Recorded below the work bar.
- **F-07:** factory's `portfolio.repositories` lists seldon and every dispatching consumer, so the conditional gap
  is not live.
- **F-06:** found by the dispatching session. The SEL-110 comments cite AD-037-R26; the register records that rule
  as an amendment of AD-037-R24.
- **F-04:** the decided answer to filing 99960d24 (SEL-126). Recorded, not worked.
- **F-08:** the definition AD-034 ADDENDUM 27 decided. Recorded, not worked.
- **F-17 is rejected.** Refusing a receipt correction outside an erratum is AD-036-R41's fail-closed rule.
- **Duplicates:** I searched every `docs/reviews/*/findings.yaml` for the functions, flags and claims named.
  - F-15 (`-P` against `requires-python >=3.10`) is REVIEW-011 F-07.
  - F-16 (merge evidence parsed from command text) is REVIEW-009 F-05.
- **Merged reviewer findings:**
  - L4-1 and L7-2 are sources of F-01.
  - L4-2 is merged into F-07.

## Work

- **Part B fixes:** no finding is of class `data_loss`, `unbounded_spend` or `operator_authority`, so Part B fixes
  nothing here.
- **Queued:**
  - SEL-145 takes F-01.
  - SEL-146 takes F-02 and F-03. Its steps also correct F-06's citation.
- **Recorded below the work bar (DN-016):** every other minor or note finding. Each keeps an Issue.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | other | `seldon/commands/dispatch.py:1398` | `dispatch regate` assigns `out` only from `W.regate(...)`. regate merges with pass_made=True (dispatch_worktree.py:3780), so a merge that changes seldon's own code raises OwnCodeMerged, and so can the land_lost route. The new `except OwnCodeMerged` prints "merged" and falls through to `(rec,) = out`, which raises UnboundLocalError: a traceback and exit 1 after a merge that succeeded, with `_record_and_push` skipped. OwnCodeMerged subclasses Exception (:1112). It reaches `dispatch once` only because `_breaker_and_stale` re-raises it ahead of its broad catch (:571). Of its four routes, only R30's land_lost through `dispatch once` is tested (tests/test_sel127_release_pass.py:247). | fixed by SEL-145; tests `tests/test_sel145_own_code_merged_routes.py::test_dispatch_regate_whose_merge_changed_seldons_own_code_exits_0_and_commits_the_stores_lines` (both routes), `::test_dispatch_once_ends_the_pass_when_a_breaker_and_stale_step_merges_seldons_own_code` (both steps), `::test_own_code_merged_is_not_an_exception_so_no_except_exception_contains_it`, `::test_a_pass_step_that_reports_every_exception_passes_own_code_merged_through` |
| F-02 | major | CONFIRMED | other | `seldon/core/stations.py:2476` | check_needs_shell (SEL-110, AD-037-R24 as amended) refuses a check only inside parts_registration_refusal, which returns None when the project names no qc.parts_baseline. A project without a Parts baseline therefore registers `check: test -f a && test -f b`: on 2026-12-04, parts_registration_refusal(f, d, {}) returned None, and with a baseline it returned check_needs_shell. Factory declares no qc block, so the rule never reaches the filer of 8f17ed37. | queued: 2026-12-04_SEL-146_a_check_that_needs_a_shell_is_refused_in_every_project_and_the_reader_names_tilde_comment_and_assignment |
| F-03 | minor | CONFIRMED | other | `seldon/core/stations.py:497` | stations.shell_syntax returns [] for `test -f ~/x` (tilde, POSIX 2.6.1), `pytest tests/ # slow` (comment, 2.3 rule 9) and `FOO=1 pytest` (leading assignment, 2.9.1), shown by probe on 2026-12-04. Under exec each of these means something other than what it says. | queued: 2026-12-04_SEL-146_a_check_that_needs_a_shell_is_refused_in_every_project_and_the_reader_names_tilde_comment_and_assignment |
| F-04 | minor | PLAUSIBLE | other | `seldon/core/returns.py:77` | A return written by `seldon cc return` now declares `Exclusive: no` with a Touches of only its own evidence directory, while the change it applies may write code. Under `declared` concurrency the scheduler then treats it as non-overlapping, and Touches is an audit only (dispatch_worktree.py:2657). The reviewer said major. | wont_fix: recorded below the work bar (DN-016) - no failing test shows it. It is the decided answer to filing 99960d24 Q1 (SEL-126 RESULT: a return was never meant to be exclusive; factory FAC-158/206/210/223 asked for this, because one exclusive return held the consumer's whole queue). An overlap it hides ends as a refused merge (the merge round's conflict check), not as lost work. A Touches derived from the For <consumer> section would be a new decision for the producer's returns.headers. The Issue keeps it. |
| F-05 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:1323` | `env -i` stays in the closed set read through as merge evidence (_ENV_READ_FLAGS), and tests/test_sel076_part_a.py:218 pins it. Yet -i removes PYTHONPATH, which is the reason SEL-128 gave for refusing `env -u PYTHONPATH`. The reviewer said major. | wont_fix: recorded below the work bar (DN-016) - no failing test shows a false pass. -i also clears PATH, and PATH is a refused name (dispatch.EVIDENCE_ENV_REFUSED_*), so no allowed assignment can restore it. On this machine `env -i pytest --version` exits 127 (not found), and `env -i python3` runs the CommandLineTools 3.9 interpreter, which has neither pytest nor seldon. A check of that form fails, so it is never passing evidence. Evidence-reader gaps stay class other (REVIEW-002 to REVIEW-004 precedent). The Issue keeps it for the next reader change. |
| F-06 | note | CONFIRMED | other | `seldon/core/stations.py:463` | SEL-110's code comments cite AD-037-R26 for check_needs_shell (stations.py:463, :609, :623, :2468, :2488, :2550; ooda.py:337, :461; dispatch.py:1733). The register records that rule as an amendment of AD-037-R24 (REGISTER.md:490, record 00510). AD-037-R26 is SEL-114's release repin rule (REGISTER.md:493): the citation is a provenance error. | wont_fix: recorded below the work bar (DN-016): a citation error that no test can show. SEL-146 edits the same comments for F-02, and its step 2 corrects the citation to AD-037-R24 there. The Issue keeps it. |
| F-07 | minor | PLAUSIBLE | other | `seldon/commands/release.py:242` | retain() protects only the releases a lease names in repositories on factory's portfolio.repositories list (registered_repositories). A dispatching checkout missing from that list could have the release its supervisor runs pruned once release.keep newer releases exist. No test holds a lease outside the list (tests/test_sel127_release_pass.py:352). The reviewer said major (conditional). | wont_fix: recorded below the work bar (DN-016) - no failing test shows it. Factory's seldon.yaml portfolio.repositories (lines 161-170, read 2026-12-04) lists seldon and every dispatching consumer. The gap needs a consumer adopted outside that list, while `seldon project new` registers through it. The Issue keeps it. |
| F-08 | minor | PLAUSIBLE | other | `seldon/core/completion_gate.py:178` | merged_finish cross-checks only a gate_run's summary against its record. For merge_gate, regate and gate_record evidence it trusts the summary on the finish, and an ancestor check of the merge commit still passes after the merge is reverted on main. | wont_fix: recorded below the work bar (DN-016) - no failing test shows it. Those summaries are written by the dispatcher's own merge round into its own finish, and R39 reads the same definition (gate_plan.full_pass_evidence) as AD-034 ADDENDUM 27 decided. A revert is a new change that its own gate judges. The Issue keeps it. |
| F-09 | minor | CONFIRMED | other | `seldon/commands/dispatch.py:1081` | A release step that fails outside promote_if_due, or a retention that is skipped (an unreadable lease blocks every removal), is printed to the pass's stderr and recorded nowhere. Only release_removed and release_held are events, so disk growth can return with no record in the store. | wont_fix: recorded below the work bar (DN-016) - no failing test shows it. It is printed on every pass, so it reaches the launchd job's log and is not silent. A standing-condition event like release_unpinned would be a new record type. The Issue keeps it. |
| F-10 | minor | PLAUSIBLE | other | `seldon/core/ooda.py:340` | CHECK_NEEDS_SHELL is in MECHANICAL_CODES, but R18's repair rewrites only premises (wrap_shell_premises). A refusal caused by a Part or Acceptance check is therefore retried once and recorded refused_again, for a cause the retry cannot fix. | wont_fix: recorded below the work bar (DN-016) - no failing test shows it. R18 is bounded to one retry, so the cost is one recorded retry and the refusal still names the check. The Issue keeps it. |
| F-11 | note | PLAUSIBLE | other | `seldon/core/completion_gate.py:137` | commit_on_branch passes `commit` from an event payload to `git merge-base --is-ancestor` with no `--` and no hex check, so a value starting with `-` would be read as an option. | wont_fix: recorded below the work bar (DN-016) - no failing test shows it. The value is a merge commit SHA that the merge round writes to the machine's own store. The Issue keeps it. |
| F-12 | note | CONFIRMED | other | `seldon/commands/dispatch.py:1093` | On a pass ended by OwnCodeMerged, the `else: _database_back(...)` branch is skipped, so a database-unavailable standing condition clears one pass later. | wont_fix: recorded below the work bar (DN-016) - no failing test shows it. The next pass clears it. The Issue keeps it. |
| F-13 | note | CONFIRMED | other | `seldon/core/ooda.py:458` | No test calls wrap_shell_premises directly, so its rewrite of a shell premise that is true is reached only through registration's retry. | wont_fix: recorded below the work bar (DN-016) - no failing test shows a defect, only a missing unit test. The Issue keeps it. |
| F-14 | note | CONFIRMED | other | `seldon/commands/verify.py:491` | verify.py starts `sys.executable -m seldon` at :491, :500, :538 and :663 without -P, so in seldon's own checkout these children import the live tree ahead of the release. This is the cwd-shadowing class that SEL-127 fixed for supervisors. | wont_fix: recorded below the work bar (DN-016) - no failing test shows it. verify.py did not change in this range, and verify runs as a check in the tree it verifies, where the tree's own code is the code meant (AD-037-R14). The Issue keeps it. |
| F-15 | major | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:930` | The supervisor argv adds `-P`, which exists from Python 3.11, while pyproject.toml:8 declares requires-python >=3.10. | duplicate: REVIEW-011 F-07 recorded the same claim: -P against pyproject's >=3.10 floor, with the fix at pyproject.toml:8. This range adds one more -P site. That record keeps it (DN-016 D2). |
| F-16 | major | PLAUSIBLE | other | `seldon/commands/dispatch_worktree.py:1323` | Merge evidence is still inferred by parsing free-form command strings, and each review adds a launcher form (SEL-076, SEL-107, SEL-128). The reviewer proposed a capability pattern: named evidence commands whose argv the runner builds. | duplicate: REVIEW-009 F-05 recorded the same root cause at the same reader ("merge evidence is judged from a check's command text"), queued to SEL-107. That record keeps it (DN-016 D2). |
| F-17 | note | PLAUSIBLE | other | `seldon/core/prior_art.py:1912` | A line starting `- receipt correction:` is parsed as a correction anywhere outside a fence, so the same line in a non-erratum family member fails the whole family. | rejected: This is the rule as decided, not a defect. AD-036-R41 says only an erratum may carry a receipt correction, and apply_corrections (prior_art.py:2131) fails a correction outside one, naming the reason. A prose line in that exact grammar is a correction attempt, and refusing it loudly is the fail-closed reading. Grammar examples in a note sit in fences, which the parser skips (:1907). |
<!-- findings-table:end -->
