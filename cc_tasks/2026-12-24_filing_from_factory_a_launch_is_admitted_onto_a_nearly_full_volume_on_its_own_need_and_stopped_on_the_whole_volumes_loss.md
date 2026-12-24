# Filing from factory: a launch is admitted onto a volume that is already nearly full, on its own need, and is then stopped on the whole volume's loss

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-24. **Author:** factory DIAG-039, a read-only diagnosis the tick's failure-class trigger filed (factory DN-019 D4) for the class `kind:session_stop:disk_ceiling`. Its RESULT and evidence are in factory: `cc_tasks/2026-12-24_DIAG-039_why_the_failure_class_kind_session_stop_disk_ceiling_recurs_diagnosed_read_only_RESULT.md` and `docs/evidence/diag039/` (on main once DIAG-039 merges).

**Failure class:** kind:session_stop:disk_ceiling | seen before: 10 (hazbrief-mcp:HB-197, hazbrief-mcp:HB-198, hazbrief-mcp:HB-199, factory:FAC-271, squiddy:SQ-219, squiddy:SQ-219R, factory:FAC-459, squiddy:SQ-245, ...) | cause: the volume is taken to nearly full by writers outside any session (iCloud Drive downloaded 41.5 GB into its cache on the evening of 2026-12-13; swap on the same container grows under load), and c12 admits a launch on twice its own tree whatever the volume's state, so a session is started on a volume it cannot finish on (record: squiddy seldon_events.jsonl:15612; factory docs/evidence/diag039/cloudkit_births.md) | change: catches its effects | sfv: none (a resource guard stopped a session on a nearly full volume: no state of the pipeline was lost, invented or superseded)

This is not a complaint about the disk station. It stopped two more sessions with under 2 GB left on the volume,
which is its job. SEL-042 kept both off main, and SEL-283 has since given a session's scratch an owner. It is a report
of what the record shows about admission, and it asks for a decision. It proposes no design.

## What factory saw

1. **Two stops since DIAG-014, both squiddy.**
   - SQ-219, 2026-12-14T04:41:25Z (squiddy `seldon_events.jsonl` line 15612): launched at 04:25Z with 4.95 GB free
     against a need of 2.42 GB, stopped 16 minutes later at 1.91 GB. Its export stage had already failed with ENOSPC.
   - SQ-245, 2026-12-21T16:59:11Z (line 16690): launched with 27.83 GB free, stopped at 1.68 GB, `consumed_bytes`
     26.15 GB. Its own whole-suite pass peaks at 4.89 GB of disk (SQ-245R's RESULT, step 3), so about 21 GB of that
     figure was not the session's.
2. **The volume was taken down by nothing a session did.** On the evening of 2026-12-13 free space fell from 71 GB at
   22:10Z to 1.9 GB at 04:46Z. iCloud Drive's daemon wrote 41.5 GB of downloads of his old Documents files into
   `~/Library/Caches/CloudKit/com.apple.bird` between 23:30Z and 00:40Z; they are still there (factory
   `docs/evidence/diag039/cloudkit_births.md` and `cloudkit_match.md`). No dispatched session's transcript of that
   night names those folders. On 2026-12-21 nothing left on disk explains the 26 GB (`born_2026-12-21_window.md`);
   swap, a copy of hazbrief under test (FAC-523, load 44) and Docker's image are the candidates and cannot be split.
   The disk tool's own readings agree: `~/Library/Caches` held 6.01 GB on 2026-12-05 and 46.34 GB on 2026-12-15
   (factory `docs/evidence/disk_outside_repositories/where.md` line 173, `docs/evidence/disk_ceiling_disposition/measure.md`
   line 168).
   **It is the second time.** squiddy's SQ-010 ADDENDUM 02 found the same writer on 2026-10-11: "The one large consumer
   is iCloud Drive's cache. It wrote 43 GiB between 07:00 and 08:59, the hours the volume filled; SQ-010's own peak was
   about 4.4 GB" (squiddy `docs/evidence/sq010/disk_growth.md`, D1; 115.2 GiB that day). `disk_state`'s docstring
   grounds c12 on that incident as "copies of the tree" (`disk_incident.md`, the first reading); the addendum's
   finding, written the same day, is not in it.
3. **Launches went on all night onto the falling volume.** Every dispatcher's launch records its free space in
   `criteria.c12`. Of 2,132 launches in all repositories from 2026-11-10 to 2026-12-24, 12 were admitted with under
   10 GB free, and all 12 are that one night, 03:07Z to 05:09Z on 2026-12-14. Seven had under 6 GB: factory OODA-423
   (5.54), FAC-445 (5.24), squiddy SQ-219 (4.95), icsp_notebook ICSP-022 (1.94), factory OODA-424 (4.55), FAC-446
   (3.53), OODA-425 (5.01). Each was `ok: true`, because the need is twice the launch's own tree: 0.45 GB for
   factory, 1.21 GB for icsp_notebook, 2.42 GB for squiddy (`docs/evidence/diag039/free_series.csv`).
4. **Admission and the stop read different things.** `disk_state` admits on the launch's own need and says why a
   machine-wide floor was not chosen: it "would refuse a 2 MB repository's launch for a reason that is not that
   launch's" (`core/dispatch.py`, `disk_state`'s docstring). `disk_in_run` stops on the volume's loss since launch and
   says so: "an upper bound on the run's own use: anything else writing to the volume counts too". So a launch is
   admitted as if the volume's state were not its concern and stopped because it is.
5. **What each stop cost.** A replay each: SQ-219R (three whole-suite passes of about 35 minutes each and a recall of the
   library's texts, which macOS had evicted that night) and SQ-245R (one pass of 40 minutes). The class register
   counts 2.2 million tokens over 35 days for the class's fixes.

## What the sources say, as far as factory can read them

- seldon's own AD-034 ADDENDUM 11 adopts Kubernetes' separation of a pod's own storage limit from the node's
  thresholds, cited from memory and not held.
- The other half of that design, also from memory and **requiring verification** (factory's Library holds no copy:
  `scripts/library.py find "node-pressure eviction"` and `find "Kubernetes scheduler taints"` on 2026-12-24 found no
  work): a node under disk pressure carries a condition, and the scheduler places no new pod on it until the
  condition clears. Eviction handles what is running; the condition handles what would start.
- squiddy's kit does this for its own batch jobs: "A batch job checks free space before it starts and stops cleanly
  instead of starving the operating system" (`squiddy/disk.yaml`, header; DN-035 R-163, floor 15 GB).

## What is asked

A decision, recorded as seldon records them: whether a launch waits, as a launch premise waits, while the volume's
free space is under a declared level, whatever the launch's own need. If yes, the level is a parameter and the record
gives its range: the launch readings' 5th percentile is 20.1 GB, 1.5% of launches had under 15 GB and 0.6% under
10 GB, all of the last on the one night above. If no, the reason belongs beside `disk_state`'s docstring, because the
record of 2026-12-14 is the case it did not have.

factory is building the sensor for the other half (a reading of the volume and its holders every tick, factory's own
task from DIAG-039), so the next fall is explained while it happens. Nothing here is urgent: the volume has had 62 GB
or more free at every launch since 2026-12-21T17:43Z.
