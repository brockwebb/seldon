# ADDENDUM 01 to SEL-285: a new test file that needs squiddy or factory is named in the README

**Date:** 2026-12-23. **Authored by:** factory OODA-555 (the coordinator's check-in), before launch. It changes no check, no header and no Part.

SEL-282's merge gate failed today, after 43 minutes, on one missing line. `tests/test_sel071_part_b.py` checks that `README.md` names every test
file that needs a sibling checkout, and SEL-282's new test file was not there. Your two new test files are about the graph search and about
filings, so one of them may meet the same rule.

- If a new test file imports `tests.squiddy_premise.require`, uses `pytest.importorskip("squiddy...`, or holds `REAL_SQUIDDY` or
  `not checked out beside seldon`, add its name to the right row of the README's table under "Some tests need a checkout or an install beside
  this one", and name `README.md` in the RESULT as a departure from Touches.
- Run `tests/test_sel071_part_b.py` before you record the last Part, whichever it is.
