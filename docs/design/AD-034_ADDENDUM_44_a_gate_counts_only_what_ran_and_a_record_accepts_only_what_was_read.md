# AD-034 ADDENDUM 44: a gate counts only what ran, and a record accepts only what was read

**Date:** 2026-12-22. **Status:** Accepted. Written by SEL-274
(`cc_tasks/2026-12-22_SEL-274_a_gate_counts_only_what_ran_and_a_record_accepts_only_what_was_read.md`), from REVIEW-016
findings F-13 to F-23.
**Amends:** AD-034-R30, R32, R57 and R58 (Amendments 44.1 to 44.4), AD-038-R44 (44.5) and AD-036-R63 (44.6). No new
ruling.
**Reads, does not amend:** AD-034-R46 as amended by ADDENDUM 30 (a `lands` edge goes first), whose edge section 4 below
now writes from the header alone; AD-034-R38 (the scheduled run and its re-record); AD-034-R56 (the budget).
**Code:** `seldon/core/gate_reach.py`, `seldon/core/gate_reach_hook/sitecustomize.py`, `seldon/core/gate_budget.py`,
`seldon/core/gate_plan.py` (`reach_age`), `seldon/commands/dispatch_gate.py` (`record_reach`),
`seldon/core/controls.py`, `seldon/core/filing.py`, `seldon/core/prior_art.py`.
**Tests:** `tests/test_sel274_a_gate_counts_only_what_ran.py`.

## 1. What was wrong

One cause, in eleven places: a reader took a missing or unreadable measurement for a clean one. A gate that timed out
counted as having run every test file. A unit the recorder never observed was written down as reaching nothing. A tool
the network gate had no name for went through. A printed template, pasted with its blanks unfilled, passed as a record
that someone had read the rows. The evidence for each is in the review's `findings.yaml` and the reviewers' reports
beside it.

## 2. Prior art

### External

- **Fail-safe defaults** (Saltzer and Schroeder 1975, already the ground of AD-038 ADDENDUM 24's gate): base a decision
  on permission, not exclusion, so that a gap in the list refuses instead of admitting. *Followed* by 44.5, and in the
  same sense by 44.2 to 44.4: no evidence is not good evidence.
- **Ekstazi** (Gligoric 2015, `gligoric2015phd`, read for AD-034 ADDENDUM 32): a test depends on every file it opened
  when it ran. *Followed* by 44.1. ADDENDUM 32 had left out the `.py` files, because an import opens them too, and kept
  a list by hand in their place.
- **Elbaum, Rothermel and Penix 2014** (`elbaum2014cirts`, read for ADDENDUM 34): a suite "not been executed within
  window We" always runs. *Followed* by 44.3: a gate that ran nothing executed nothing.
- **Memon et al. 2017** (`memon2017googletesting`, read for SEL-260): a change is a culprit candidate only when it lies
  between the last pass and the failure. *Followed* by 44.4: a change that ran the file itself and passed has a later
  pass than the gate it was charged for.
- saved receipt: 62e228ae02e1fe60

  This task's own search of the two graphs returned rows that match the query's words and are not about test selection.
  The four sources above were named by the earlier notes, which read them.

### Internal

- AD-034 ADDENDUM 32 section 3 (its table of known misses, whose second row is the source reader) and ADDENDUM 34
  (R56 to R58). *Followed, with the amendments below.*
- SEL-136 (REVIEW-012 F-04): the first time the network gate's list of names was short. F-19 is the second.
- SEL-142 (AD-034 ADDENDUM 30): why a named branch wrote a `lands` edge. *Departed from,* section 4.
- saved receipt: 64012d37e7e00c0d

## 3. The rulings, as amended

<a id="AD-034-R30-SEL-274"></a>Amendment 44.1, of AD-034-R30: A blank or comment line is one that Python's tokenizer says holds no code, so a line inside a string is code. The recorder also records the `.py` files a process of a test file opened itself and the package directories it listed itself, told apart from an import by the frames that made the call; a changed code file selects the test files that read its source, and an added or deleted one also those that listed its directory. `source_readers` stays for what the recorder cannot see. A unit with no reads log, no measured process or unreadable coverage data is run again, and after its retries makes no table.

<a id="AD-034-R32-SEL-274"></a>Amendment 44.2, of AD-034-R32: A reach table made by another version of the recorder than the one reading it cannot be trusted, as a table past `max_age_s` cannot. The scheduled run comes due for it (AD-034-R38) and re-records it even when main has not changed since it was recorded.

<a id="AD-034-R57-SEL-274"></a>Amendment 44.3, of AD-034-R57: A gate counts as having run its files only when it did not time out and its record holds a positive number of tests run. Where the full tier is the `gate_record` command, whose record counts no tests, a pass counts and nothing else does.

<a id="AD-034-R58-SEL-274"></a>Amendment 44.4, of AD-034-R58: A failed file is not charged to a change when a later gate of the same branch, before its landing, ran that file, by 44.3's reading.

<a id="AD-038-R44-SEL-274"></a>Amendment 44.5, of AD-038-R44: Under a held Network header the tool gate admits the tools it knows to stay on the machine (`controls.LOCAL_TOOLS`) and judges WebFetch, WebSearch and the MCP calls, `ReadMcpResourceDirTool` among them, by the header. It refuses every other tool under any header.

<a id="AD-036-R63-SEL-274"></a>Amendment 44.6, of AD-036-R63: A read-none line whose reader holds `<` or `>` is `malformed`. The search prints the form with its reader and its row count left for the reader to write.

## 4. Decisions and their costs

- **A tool the gate does not know is refused (44.5).** The list of what to refuse has been short twice, and each time a
  tool that reaches out went through silently. A list of what to admit is wrong in the other direction: a new local tool
  is refused, which the session reads at once and `network_refused` records. The cost is that a Claude Code release that
  renames a working tool needs one name added; the control plants an unknown tool (refused) and `Bash` (admitted) on
  the launch line, so a list that lost `Bash` holds the launch instead of breaking the session. `SendMessage` is
  refused too: its recipient can be a cloud session, and the name does not say. Two of 403 logged sessions used it.
- **Only the `**Lands:**` header writes a `lands` edge.** SEL-142 took the rule from SEL-138, where naming a branch marks a
  second filing of the same work. A diagnosis also names the branch it reads. No test can tell "land X" from "do not
  land X" in prose, so the form without a header is dropped, and registration prints the header line to add.
- **A changed recorder costs one round of full plans per project.** From the promotion of a release whose recorder
  differs until that project's next scheduled run re-records its table, every plan that needs the table is full, and new
  launches are held as they are for a table past its age.

## 5. What to watch

- After the first re-record by row format 3, `reach.paths[...].by` holds `source_read` for most `seldon/` changes, and the
  pyflakes test file is among those selected. If it is not, 44.1 is refuted.
- The selected test-seconds per change (`gate_budget_reading`) will rise by the source readers' cost. The budget still
  bounds what runs before a merge, so a selected source reader can be left to the scheduled run.
- `network_refused` records naming a tool outside `mcp__*`, WebFetch and WebSearch: each is either a reach stopped or a
  local tool missing from the list.
