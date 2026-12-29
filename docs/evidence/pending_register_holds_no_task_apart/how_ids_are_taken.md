# How a new record's id was taken, in the five repositories that run two lanes (SEL-359 step 2)

Read on 2026-12-29 from each repository's register, `seldon.yaml`, git log and task headers, and from seldon's code at `a2a59fb5`.

**Answer.** The session chooses the id. It reads the highest number in its own branch's register or notes and adds one. Seldon gives no
number, except to lessons and operator catches, and those it took by counting the same branch's records. Nothing stopped two open
branches from choosing one id. Only the merge's `_verify_pending` would have noticed.

| repository | ids | records created, of them on a branch | what kept two branches apart |
|---|---|---|---|
| squiddy | `R-n` | 754, 274 | the planner's wait on `docs/decisions/register/pending/`; one lane until 2026-12-26 |
| seldon | `AD-nnn-Rn` | 403, 249 | the same wait; `one_at_a_time: [seldon/]` since 2026-12-26 |
| factory | `F-nnn` | 84, 83 | the same wait, and `decisions.md`, one file every such task names |
| critical-thinking-ai | `DN-nnn-Rn` | 9, 9 | few records; the same wait when two declare it |
| arnold | `ADR-nnn`, names by note | 155, 2 | few records from branches |

- squiddy's R-489 to R-507 came from tasks merged one after another on 2026-12-27 (`git log -- docs/decisions/register`).
- `seldon decision accept` checked the id against `u.get(id)`: this checkout's chain and its own pending files, and no other checkout's.
- "decided the same id" is in no kept dispatch log or event store of the five. The wait explains that; it is not evidence that the ids were safe.
- So step 4 is needed, and the cause line keeps its second half.

**The case in the building of this task.** Its author wrote `AD-033-R16` into the code from memory. `next_id`, run over the real registers,
answered `AD-033-R17`: R16 was taken on 2026-11-27.

`next_id` over the real repositories, from this branch: squiddy `R-509` (0.56 s, 6 checkouts), factory `F-085` (0.07 s, 4), seldon
`AD-034-R80` (1.16 s, 8), arnold `ADR-019` (0.08 s, 2), critical-thinking-ai `DN-001-R8` (0.09 s, 5).
