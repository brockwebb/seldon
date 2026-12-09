# DIAG-008 ADDENDUM 01: the operator read fseventsd at 24 GB, and it is the second time

**Date:** 2026-12-09 08:15 EST. **Author:** factory coordinator, Desktop thread FCT-21.

At 08:12 EST the operator reported from the machine: the macOS file-events process (`fseventsd`) holds about 24 GB of memory, "that is currently killing the machine right now", "this is the second time that this has happened", and the machine has not been restarted in a long time. He is restarting it. The base task says the machine was short of memory (swap 35.8 of 36.9 GB at 07:56 UTC) and names the suites as the load. This reading says a large share of that memory was one system process, not the suites' own.

Add to Part A, as its own condition:

1. What on this machine writes and removes files at a rate that could do this: count, from the records, the files and directories one whole-suite gate creates and removes (scaffold projects, temporary git repositories, worktrees, squiddy's `~/.cache/squiddy/record_pass/` clones), and how many such gates ran between 2026-12-09 03:06 and 13:00 UTC.
2. Read what Apple and others have published on `fseventsd` memory growth before naming a cause. The coordinator's hypothesis, untested: the event daemon holds events for a slow or stuck subscriber while the suites create and delete files by the hundred thousand. Which subscribers watch `~/GitHub`, `~/.cache` and the temporary folders was not read.
3. Say whether the first occurrence is in the record (the operator did not give its date), and whether it too followed a run of whole-suite gates.
4. The restart ends any session then running. Do not treat a session ended near 2026-12-09 13:15 to 13:45 UTC as a failure to explain.

Nothing else in the base task changes.
