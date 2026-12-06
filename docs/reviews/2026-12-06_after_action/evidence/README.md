# Evidence for the after action of 2026-12-01 to 2026-12-06 (seldon SEL-157)

Every number in `../report.md` comes from a script here. All scripts are read-only against the four repositories
(`/Users/brock/GitHub/{seldon,factory,squiddy,critical-thinking-ai}`) and write only into this folder.

    python docs/reviews/2026-12-06_after_action/evidence/run_all.py            # every s*.py, output saved beside it
    python docs/reviews/2026-12-06_after_action/evidence/run_all.py s2_fix_waits.py

Each `<script>.out.txt` starts with the UTC time of its run. The window is fixed (2026-12-01T00:00Z to
2026-12-06T07:00Z), but the stores keep growing and factory's `state/failure_classes.json` is rewritten at every
tick, so a later run can differ where a script reads a state file or a task's later state (a merge, a
supersession). The saved outputs are the last full run, 13:51Z on 2026-12-06. The report was drafted from
earlier runs the same afternoon and its figures were compared again with this one.

| file | report section | what it computes |
|---|---|---|
| `lib.py` | all | the shared readers: store paths, tasks, launches, finishes, the window |
| `s0_inventory.py` | header | what the record holds per repository; which task-file headers exist |
| `s1_stops.py` | 1, 5 | his stop and the lifts, the usage-limit cluster, dirty-tree episodes, finished work that did not merge, refusals, passes that did not run, red gates, held alarms, tasks filed into a stopped repository, who first named each not-landed task |
| `s1_task_times.py` | 1 | filed, launched and finished times of the tasks the timeline names |
| `s2_fix_waits.py`, `s2_fix_rows.json` | 2 | fix tasks' waits, the launches in between, recurrences from the failure-class register; the rows |
| `s3_mechanisms.py` | 3 | uses of each ordering and holding mechanism |
| `s4_where_time_went.py` | 4 | session, gate and waiting hours; tokens by kind and by what a task changed; commits |
| `s5_asleep.py`, `s5_gate_trigger.py`, `s5_mcp_stale.py` | 5 | sleeps and dark passes; factory's written gate trigger; the search for the stale MCP server episode |
| `s6_machine_that_builds.py` | 6 | what `import seldon` resolves to, the launchd jobs, release events, the seldon code each session ran |
| `s7a_inventory.py`, `s7a_weekly.py` | 7a | the standing stores, before-and-after counts, the eight weekly numbers |

Two files were written by helper sessions this task started, from prose and from held copies, not by script.
They are leads and notes, and the report uses them only where it says so:

- `prose_leads.md`: dated facts pulled from factory's handoffs FCT-12 to FCT-15, the results of factory FAC-294,
  FAC-295 and FAC-296, and the `for_operator` notes, each with its file and line. The report's "noticed by" and
  "cause named" columns rest on it where the event store holds neither, and each such cell is marked with its
  source (H12 to H15, R294 to R296). The task times and stop times in the timeline were read from the stores by
  `s1_stops.py` and `s1_task_times.py`, not taken from the prose.
- `published_work_notes.md` and `library_find.txt`: what factory's Library answered for 154 queries, and for each
  held copy read, the statements it supports with page and quotation. Section 8 cites only these. The quotations
  were not re-read by the session that wrote the report, except one spot check (the "flake, by definition" line
  is in the held post).

Known limits of the scripts are stated in the report's last section. One more: `s5_mcp_stale.py` reads one file
outside the four repositories, the Desktop application's own log of the seldon MCP server, and prints only a
count and two truncated lines.
