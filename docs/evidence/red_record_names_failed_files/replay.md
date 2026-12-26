# SEL-325: predicted beside actual

**What was run.** `replay.py`, on 2026-12-26, over squiddy's own event store and `kit/ledger/passes.jsonl`, in a clone of
squiddy checked out at each run's commit. squiddy itself was only read. The key was given as `payload.failing`.

## 1. The red scheduled runs through the changed reader

| `gate_run` | Commit | Recorded `failed_files` | Predicted | Actual |
|---|---|---|---|---|
| 4a0bc12b, 12-26T12:06Z | `8f3f6f4cd5bf` | none | `tests/test_sq269_a_batch_build_writes_the_authors_openalex_gave.py` and nothing else | that file and nothing else |
| b1a9e70a, 12-26T14:28Z | `c7145e2f53c6` | none | not predicted | the same one file |
| ab0a2fbb, 12-26T16:23Z | `0a69db5fe9a9` | none | not predicted | the same one file |
| 6f4adc6c, 12-20T20:29Z | `879c13a2db4b` | none | not predicted | none: "no failing line of kit/ledger/passes.jsonl decided this run" |
| 4ce479a0, 12-22T23:54Z | `0c62f3f31080` | none | not predicted | none, for the same reason |

The hypothesis stands: the line of 2026-12-26 gives the one file.

**A correction to the task's count.** It says three of three red runs named no file, those of 12-20, 12-22 and 12-26. The runs
of 12-20 and 12-22 had no failing line to read. Their recorded reason is `no_line`: the command wrote nothing, the fault that
SEL-275 fixed. The reds this key can name are the three of 2026-12-26; the task counted
the first.

**Without the key**, all five give no file and the reason "dispatch.gate_record declares no failed_field, so what the line says
failed is not read".

## 2. The merge gates that met the red main 4a0bc12b

Each was planned again on its own commit, with the red run as recorded and then with the reader's file in it. The planner is
this branch's in both columns, so only the names differ.

| Merge gate | Commit | Applied, before | Applied, after | Files owed to the budget, before and after |
|---|---|---|---|---|
| 22002ad2 | `f1c1a88db6a9` | `bounded` | `failed_files`, the one file | 272, 17 |
| 212ba14a | `fe7e359f150d` | `bounded` | `failed_files`, the one file | 267, 212 |
| ef1617e8 | `c6eb7bd7e7c8` | `bounded` | `failed_files`, the one file | 283, 223 |
| ce87be46 | `dcfb43a2f6be` | `bounded` | `failed_files`, the one file | 274, 91 |

The bounded set happened to hold the red file in all four "before" plans. So the change is not that the file runs. It is that the
record says which file is red, and the gate no longer owes main a whole run for not knowing.
