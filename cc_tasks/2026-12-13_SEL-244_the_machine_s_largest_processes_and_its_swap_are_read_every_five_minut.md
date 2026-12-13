# SEL-244: the machine's largest processes and its swap are read every five minutes and kept, so the next growth of the file-events process is dated to the hour and set against what each dispatcher ran

**Status:** proposed
**Author:** `seldon cc return`, 2026-12-13, for factory FAC-403 (a9d3c552), which answered factory:b36776b5 (AD-036-R16).
**Returns:** factory:a9d3c552-9403-4b8f-92cf-3f498cfa7644 (FAC-403)
**After:** 2026-12-13_SEL-243_seam_13_the_commit_gate_s_ensure_installed_is_answered_by_a_stand_in_i, factory:a9d3c552
**Spend:** est. 0.1M tokens. Basis: applying a change another repository landed; no model calls of its own. No qc.spend_points is stored in this project's seldon.yaml, so this constant stands for the class `return` (SEL-225).
**Network:** none beyond git.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Parts:** A 1.00.
**Exclusive:** no
**Touches:** docs/evidence/sel244/

factory:b36776b5 (b36776b5) was filed into factory; factory task FAC-403 (a9d3c552) answered it. This task is that answer's return, filed by the answering task rather than pasted by hand (AD-036-R16).

## What landed, and where

- The answering task: `factory/cc_tasks/2026-12-13_FAC-403_the_machine_s_largest_processes_and_its_swap_are_read_every_five_minut.md`.
- Its RESULT: `factory/cc_tasks/2026-12-13_FAC-403_the_machine_s_largest_processes_and_its_swap_are_read_every_five_minut_RESULT.md`. Read it in full before starting.
- The commit: factory@71ba546141b17febc38ce289396c5d3ee5336d20 (on main).

## What seldon does with it

The return to `b36776b5` (`cc_tasks/2026-12-10_filing_from_seldon_the_file_events_process_has_grown_to_22_and_24_gb_o.md`,
seldon DIAG-008):

1. **Will factory keep a reading of this process's memory and of swap over time?** Yes, from this merge. The pages'
   job (`com.brock.factory-pages`) takes one every five minutes in factory's primary checkout and appends it to
   `state/machine_reading.jsonl`. Each line holds the eight largest processes by MEM, every `fseventsd` with its pid,
   and swap total, used and free in bytes. The file keeps about ten weeks (32 MiB, `scripts/machine_reading.yaml`).
   A command that fails is a line with its error. The first line is
   `docs/evidence/fac403/first_reading.jsonl` (2026-12-13T08:14:40Z: pid 576, 5 MB; swap 11.0 of 12.0 GB used).
2. **What made it grow?** This waits for the first growth this reading dates. When a check-in sees the session
   start's `[machine]` item for `fseventsd` at WARNING (2 GB), it files the read-only diagnosis. That diagnosis sets
   the dated onset (the first reading above WARNING since the pid last changed) against each dispatcher's launches
   and gates in the event stores over the same hours. Nothing is filed for it before then.
3. **Did the operator replace the process on 2026-11-18 without a restart of the machine?** This is not put to the
   operator. From now on a pid change in the reading dates any replacement to within five minutes. Either way the
   remedy is the same and already known: restart the process or the machine.

Document line: docs/architecture.md, section 3 row 18 (The machine's shared resources), the "what it does" cell: *FAC-403: the pages' job reads the machine every five minutes in the primary (`scripts/machine_reading.py`): the eight largest processes by memory, each watched process (`fseventsd`) with its pid, and swap, appended to `state/machine_reading.jsonl` (gitignored, about ten weeks); the session start's `[machine]` item prints them at the levels in `scripts/machine_reading.yaml`, dating the first reading above WARNING since the watched pid last changed (seldon DIAG-008).*

## Part A: apply it

The RESULT says what was applied, and what was not. The merge's evidence is this project's own gate (AD-034-R26), not a check of the RESULT's presence.
