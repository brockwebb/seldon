# SEL-261: the hypothesis, written before the change

Written at base `1713432e`, before `seldon/core/stations.py` changed. The readings before the change are in
`before.txt`; the red run of the new test is in `red.txt`.

1. `docs/evidence/diag012/tools/forms.py forms` reads 0 premises as no date (before: 2 of 8). The five local whole-day
   answers (FAC-173, FAC-349, FAC-414, FAC-415, SEL-061) are unchanged. FAC-397's, the one whole day under `date -u`,
   names UTC midnight (`2026-12-13T00:00:00Z`).
2. `docs/evidence/diag012/tools/replay.py --at 2026-12-16T06:27:33Z`, under "seldon's premise_until as it is", holds
   FAC-468 and gives an age of 15 s (before: 457 s).
3. `dated_wait_until` for FAC-468 answers its moment at 2026-12-16T12:00Z (before: None) and None after 18:03Z.

Refuted by: a local whole-day premise answering anything but its `YYYY-MM-DD`; a dated wait on disk released before its
own check would pass. If refuted, the task stops and reports it with the record.
