# AD-034 ADDENDUM 47: a process without coverage.py spoils a row only when it runs the project's code

**Date:** 2026-12-23. **Status:** Accepted. Decided in the task that builds it, SEL-280
(`cc_tasks/2026-12-23_SEL-280_a_helper_process_that_runs_none_of_the_project_s_code_no_longer_refuse.md`, filed by
factory OODA-541). The operator may override it afterwards.
**Amends:** AD-034-R30 (Amendment 47.1), whose Amendment 44.1 lists what makes no table. No new ruling.
**Reads, does not amend:** AD-034-R38 and ADDENDUM 33 (the scheduled run re-records the table), Amendment 44.2 (a table
of another recorder version is not trusted).
**Code:** `seldon/core/gate_reach_hook/sitecustomize.py` (`_watch_unmeasured`), `seldon/core/gate_reach.py` (`_reads`).
**Tests:** `tests/test_a_helper_that_runs_no_project_code_does_not_spoil_a_recording.py`.
**Evidence:** `docs/evidence/helper_without_coverage/` (`before.txt`, `red.txt`, `green.txt`, `after.md`).

## 1. Why

SEL-267 made a process without coverage.py refuse the whole table, because the row lacks what that process ran. That
rule was in the code and in no ruling. Seven of factory's test files start the interpreter the third-party Msgboard
package is installed in. It has no coverage.py and runs none of factory's code, so the rows lack nothing. Factory's
three re-records from 2026-12-21 to 12-23 were refused for them, and its table passed its age limit.

## 2. Prior art

### External

- **Ekstazi** (Gligoric 2015, `gligoric2015phd`, read for AD-034 ADDENDUM 32): a test depends on the project files its
  run used. *Followed:* a process that uses none of them adds no dependency.
- saved receipt: d5172d6cdb0d66d4

  The rows the two graphs returned match the words "test", "select" and "regression" and are not about test selection
  for a code change, going by the lines the search printed.

### Internal

- SEL-267 (filing 38940c97): the row of a process that ran the project's code unmeasured makes no table. *Followed.*
  *Departed from* where it took every process without coverage.py for one that did.
- SEL-277: a nested recorder's own probe writes nothing to the outer unit. *Followed,* unchanged.
- ADDENDUM 33: what a row measures. *Followed:* what counts as the project's code is the function that fills the row.
- saved receipt: 8d9552aea3b85786

## 3. The ruling, as amended

<a id="AD-034-R30-SEL-280"></a>Amendment 47.1, of AD-034-R30: A unit makes no table when one of its processes ran the project's code without coverage.py. The project's code is what the row would name had coverage.py measured that process: a file under the recorded roots' `code_roots` (the unit's own test files too), a copy named in `copies`, or a copy of a `copy_roots` package. When the recorder cannot tell what such a process ran, or it started another process the recorder does not watch, the unit makes no table either. A process without coverage.py that ran none of the project's code does not spoil the row, which names its interpreter in `helpers`.

## 4. What follows from it

- **The hook reports and the driver decides.** The hook writes each file such a process runs, from Python's `exec` audit
  event. The driver applies `_relname`, the function that fills the row, so the two cannot disagree about what is code.
- **No file, project or interpreter is named as exempt.**
- **The recorder's version changes** (the hook's bytes are in it), so each project's table is re-recorded once.
- **What it still cannot see** is what the recorder could never see in any process: a Python child started with `-I`,
  `-S` or `-E`. Before this, such a child was refused when its parent had no coverage.py, by accident of the parent.

## 5. What to watch

Factory's first `gate_reach_recorded` event after its link moves to a release with this change reads `recorded`.
