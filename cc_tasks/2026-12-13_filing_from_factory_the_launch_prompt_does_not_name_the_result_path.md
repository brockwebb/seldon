# Filing from factory: the launch prompt names the task file but not the RESULT path the finish reads, so a session that finishes its work can still be recorded session_failed:no_result

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-13. **Author:** factory OODA-412 (a dispatched check-in; F-044, DN-003), change 3.
Governing: seldon `ooda.result_path` and the dispatcher's finish check (`result_present`); factory's open filing here, `cc_tasks/2026-11-02_FAC-03_filing_result_filename_convention_mismatch.md` (ask (a), never answered); seldon LESSON-003 (`docs/decisions/register/00609_seldon-lesson-003_accept.yaml`).

**Failure class:** kind:session_failed:no_result | seen before: 47 (seldon:RECALL-001, seldon:MCP-001, seldon:DISP-001, squiddy:SQ-036, factory:FAC-01, factory:FAC-02, hazbrief-mcp:HB-165, hazbrief-mcp:HB-253, ...) | cause: the launch prompt `DISPATCH_LINE` (`seldon/commands/dispatch.py:82`) names the task file and its addenda but not `cc_tasks/<stem>_RESULT.md`, the only path the finish check reads, so a session whose task file does not name that path either writes its RESULT elsewhere or not at all (record: icsp_notebook `seldon_events.jsonl` `dispatch_finished` 27c30ef1 at 2026-12-13T20:53:09Z, exit 0, every Part's Stop-gate check passed, `result_present: false`) | change: removes the cause | sfv: none (an instruction the launch never gave, not a state reading)

This reports what factory saw. It names no fix beyond what the FAC-03 filing already asked, and it does not design seldon's change.

## 1. What the factory saw

- icsp_notebook ICSP-013 (`8dc8a347`) ran 45 minutes, recorded `part_complete` for all five Parts, passed every
  Stop-gate check, committed its work (`96e14e9`, `3b8bfbf` on `worktree-cheerful-purring-alpaca`) and exited 0. It
  wrote its RESULT content into `docs/icsp013_delivery_report.md` and wrote no `cc_tasks/<stem>_RESULT.md`. The task
  file's `## Output` says "RESULT first line: ..." and never names a path. The launch prompt does not name one either
  (this check-in's own launch prompt, read at `seldon/commands/dispatch.py:82`, is the same text). The finish
  recorded `session_failed` and kept the branch. v7.28 had already been deployed live from that branch. Landing it
  takes a hand-written addendum and a redrive, filed by OODA-412.
- This is the same mechanism as factory FAC-01 and FAC-02 (2026-11-01 and 11-02), reported in the FAC-03 filing. That
  filing's ask (a) was "The launch prompt names the exact RESULT path". `DISPATCH_LINE` today still interpolates only
  `{rel}` and `{stem}`.
- What answered FAC-01 and FAC-02 covered one repository only: a rule in factory's `CLAUDE.md`, and LESSON-003 pushed
  as recall to sessions. icsp_notebook's `CLAUDE.md` holds no such rule. Of the repositories with proposed task files
  that never name a `_RESULT` path, arnold, brock_projects, federal-survey-concept-mapper, hazbrief-mcp and
  icsp_notebook have no such rule in their `CLAUDE.md` (a grep this check-in ran on 2026-12-13 at about 21:10Z).
- The class `kind:session_failed:no_result` counts 48 instances in 47 tasks. Most of them, the 2026-12-05 cluster, are
  launches the weekly usage limit refused, which SEL-155 answers. That is a different cause. This filing is about the
  subset where the session ran to the end and the RESULT was missing or misnamed: FAC-01, FAC-02 and ICSP-013 are
  the instances read here. The register does not separate the two causes. A count of the subset is not claimed.

## 2. What would show it is gone

A dispatched session whose task file names no RESULT path writes `cc_tasks/<full stem>_RESULT.md`. In the record,
`kind:session_failed:no_result` gets no new instance with `exit_code: 0` and every Stop-gate check passed.
