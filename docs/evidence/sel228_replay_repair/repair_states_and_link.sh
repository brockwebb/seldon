#!/usr/bin/env bash
# SEL-228 Part A step 3: the evented repairs for 19 of the 28 items that are not doubled REMEDIATED_BY edges.
# Every write goes through a seldon command, which appends to the event store first and then projects
# (seldon/core/artifacts.py commit_writes). Nothing here writes the graph by Cypher. Run from the repository root:
#   python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- bash docs/evidence/sel228_replay_repair/repair_states_and_link.sh
# Why each item gets the event it does: summary.md, section "The 28 other items".
set -euo pipefail

# 9 AgentRole/Workflow, live `active`, replay `proposed`. The store's legacy lines 1 to 9 move them proposed -> active,
# but come before their artifact_created (lines 31 to 39), so replay drops them. Both the log and the live graph say
# `active`. An artifact_updated sets it after creation, keeping the transition's original line as its history.
for id in \
  6813530a-6593-4201-b494-3cd588858f19 188fc871-5607-479c-b340-5748f1230f52 3d5d178e-54d4-41b8-a77a-22d67f53f5a0 \
  5d2f0178-36f6-444e-b3a7-b0ab88f45bb9 22e6e45f-5189-4b5c-b4f2-82d8d76a8da9 5e7dec49-6cf6-4735-b7bb-2ba916f0f217 \
  0adabae9-c722-4c9f-ac03-ca45b57c36b6 3cf1d01e-c97d-4cc7-9d15-6f8704bb1d22 d40b94e6-772a-48a0-a41f-5ec679486bd5; do
  seldon artifact update "$id" -p state=active
done

# 6 ResearchTasks, live `completed`, replay `proposed`. They were closed completed on 2026-04-18
# (handoffs/2026-04-18_evolution_burst_closeout.md lines 12 and 70; cc_tasks/2026-04-18_phase_c_closure.md
# Deliverable 4) by a write that left no event. 38b0698b's completion_note was written the same way.
for id in \
  14d2e57a-93bb-422c-9786-f8f967d7e378 3754fa65-4d05-4b1d-b74e-c36a54a247e4 71bc12e4-0026-4edc-9d7e-e091356481cc \
  de84cb6a-44fd-4dd9-afea-9482c1c64e1f e5af26f8-19f2-4f75-a129-8996356297e5; do
  seldon artifact update "$id" -p state=completed
done
seldon artifact update 38b0698b-9465-4c3d-a245-8905077c827a -p state=completed \
  -p "completion_note=Phase C synthesis complete. Four outputs delivered. See handoffs/2026-04-18_phase_c_evolution_burst_closeout.md."

# 3 DesignNotes, live `proposed`, replay `active`/`final`. Their artifact_created events (store lines 669 to 671) carry
# to_state `proposed` and also a caller's `state` inside `properties`. Live creation set the initial state; replay's
# props.update(properties) lets the caller's value win. `final` is not a DesignNote state at all, and
# cc_tasks/2026-04-18_phase_c_closure.md line 198 makes promotion a Desktop decision. So `proposed` stands.
for id in \
  5d15c856-937f-4e34-a7ec-9e582ab9d2a0 92f7a5bc-16cb-4cbd-886f-c2e7ff0468bc a3e3810b-9edd-4c08-b51b-55d64f8947f5; do
  seldon artifact update "$id" -p state=proposed
done

# 1 PRECEDES edge. Its link_created is store line 14817 (06:02:39Z), but its from-node's artifact_created is line 14841
# (05:19:25Z, appended later). Replay applies line order, so the link met no node. A new link_created now follows both
# nodes; live, create_link is a MERGE (SEL-101), so the live edge stays one.
seldon link create 481d2c09-c0e7-4c19-bc72-e8672f9601b6 precedes 3dffb4f2-e402-4113-bee9-07d5749fd840
