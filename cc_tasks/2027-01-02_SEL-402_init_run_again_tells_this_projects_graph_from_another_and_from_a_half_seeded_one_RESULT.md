# RESULT: SEL-402, init run again tells this project's graph from another's, and from a half-seeded one

**F-01, F-02 and F-04 are fixed.** When `seldon.yaml` is already there, `seldon init` and `seldon project new` now compare the artifacts in the
graph with the ones in this project's log. None of the 24 projects under `~/GitHub` is newly refused.

| The graph, beside this project's log | `seldon init` | with `--force` | `seldon project new` |
|---|---|---|---|
| holds artifacts, none of them in the log (another project's) | refused in a first init's words; exit 1 | the database step runs | `init refused`, stops there; exit 1. `--force-init` runs the step |
| lacks some of the log's artifacts | refused as before; says how many are missing | the same | `init ok`, with the same words |
| holds all of them | "was set up before"; exit 1 | the same | `init ok` |

Recall used: seldon:2027-01-01_SEL-397_a_project_whose_first_init_reached_no_graph_can_be_finished_by_running_i_RESULT, seldon:AD-026
**Failure class:** none | seen before: first | cause: as filed | change: removes the cause | sfv: unclassed
**Addenda to the task:** none. **Part A:** done. **Date:** 2027-01-01.

## What to know about the change

- **Ontology terms are left out of the comparison,** as the task asks.
- **A graph that is short of the log is not repaired by init.** Each run names `seldon rebuild`. If the graph also holds artifacts that are not in the
  log, it does not name rebuild and says that making the graph again would delete them.
- **`seldon project new` stops at another project's graph,** as a first run does. Its later steps commit through hooks and can switch on the
  dispatcher, and both can write to the graph.
- **The command in the warning keeps `--force`.** A forced project is not seeded twice: once its own tasks are in the graph, `--force` is refused.
- **AD-026** now says that a second init reads the template name in `seldon.yaml`, and how a second init decides.

**Left as it is:**

- If another project's graph holds no artifacts beyond ontology terms, a second init still says "was set up before". Nothing in the comparison
  can tell it from this project's own.
- If seeding is cut off partway, the ontology sync that follows it has not run either. `seldon rebuild` restores the tasks but not the terms;
  `seldon ontology sync` does that.

## Checks

- **Tests first:** 13 cases failed before the change: the six moved ones, one changed in SEL-397's file and six new ones. All 28 in the two files pass.
- **Related tests:** 393 passed, in the 20 test files that use init or `project new`, or are close to them. This includes the three files the task names.
- **Projects in use** (`docs/evidence/second_init_whose_graph/`, reads only): 24 read as set up before the change and 24 after, line for line the same.
  Six graphs lack 1 to 16 of their log's artifacts, and a second init there now says so. Five hold artifacts their log lacks; three of those are
  older checkouts of one project.
- **The findings record:** the three rows are `fixed`, their Issues are updated, `red_tests_queued.py` is removed, and `check` is OK.
- **The whole suite was not run.**

**The number to watch:** projects that `compare.py` prints as `another's`. Today: none. Nobody is assigned to read it.

## Outside Touches

- `docs/evidence/second_init_whose_graph/`: the script above and its counts.

**AI use:** a Claude session did this work and wrote this RESULT. No person has reviewed it.
