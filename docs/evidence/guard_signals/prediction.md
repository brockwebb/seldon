# SEL-302: what the change is expected to do

Observed: two calls on record did harm (2026-12-04, one merge gate; 2026-12-25, Neo4j, a session, two scheduled jobs). How many calls had
the same shape is in `replay.md`.

- **Predicted:** no process a session did not start is ended by a `pkill`, a `killall` or a searched `kill` typed into a dispatched
  session's Bash tool. Sessions change to a kept pid: over the 50 sessions after release that first meet the refusal, most make their next stop
  by pid, by group or by their own path, and few meet it a second time.
- **Refuted if:** more than half of those 50 meet it twice, or a session stops its run by a route this guard cannot read (a script file, an
  interpreter's string) more often than sessions did before. Then the printed line is not the easy way, and it is the line that must change.
- **Where it is read:** the session logs, by `extract.py` and `replay.py` here: calls refused, and the same session's next stop. The one number
  that shows it works is the count of processes ended by a session that did not start them: 0.
