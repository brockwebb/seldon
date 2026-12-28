# d6b792fc ADDENDUM 01: put off until 2027-01-03, with its one small question answered

**Date:** 2026-12-28. **Authored by:** factory OODA-638 (a dispatched check-in), which was handed this filing (FAC-599).

**Premises:**
- premise: put off until 2027-01-03, the filing asks to wait for the two readings of a second lane that are due on 2027-01-01 and 2027-01-02 | check: test $(date +%Y%m%d) -ge 20270103 | at: launch

- **The small question: what does seldon compute free memory from?** Nothing. It reads no memory figure at all. Its machine reading is the one-minute load average and the number of processors (`seldon/core/host_load.py`), written on the record and judged by nothing. A search of `seldon/` on 2026-12-28 for `vm_stat`, `virtual_memory`, `memory_pressure` and `free_mem` finds none. So the fault the filing warns of, free pages read as free memory, is not here. Whoever builds the capacities must choose the figure.
- **What it waits for:** SEL-311 and SQ-287 are the two readings (the filing calls them SEL-309 and SQ-277). Both are filed and wait for their date.
- **The third thing it waits for has not begun.** FAC-644, the reading of Archon, was committed to factory as a file on 2026-12-25 and never registered, so no dispatcher will run it. The check-in that is handed this filing on 2027-01-03 should first register it: `seldon cc register cc_tasks/2026-12-25_FAC-644_archon_is_read_in_depth_against_seldon_to_say_whether_its_three_parts_are_ported_borrowed_as_designs_or_left.md` in factory's primary checkout.
- **The date is this check-in's choice,** the day after the later reading is due.
