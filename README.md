# Seldon

**The queen of the colony.**

Seldon is a research operating system that guarantees reproducibility, traceability, and continuity for AI-assisted scientific and engineering work — regardless of domain, scale, or which agents do the work.

## What Seldon Is

Seldon is the persistent graph intelligence that decomposes research work into bounded tasks, provides each agent with exactly the context it needs, validates what comes back, and maintains the collective state across sessions, agents, and projects.

Individual agents — Claude Code sessions, subagents, automated scripts — are stateless, disposable workers. They are spawned, receive a precisely-scoped graph slice, do their work, write structured output back to the graph, and terminate. No agent holds state that isn't in the graph. Any agent can be replaced by any other agent given the same context slice.

**The graph is the mind. The agents are the hands.**

## Install

Python 3.10 or later and a running Neo4j 5. From a clone:

```bash
pip install -e ".[dev]"
```

The `dev` extras carry what the test suite and the dispatcher's gate command (`dispatch.gate_command` in
`seldon.yaml`) need: pytest, pytest-asyncio, pytest-xdist (the gate runs `-n 6`), pytest-randomly (every run is in a
fresh random order), pyflakes (`tests/test_no_unused_import_or_undefined_name_in_the_package.py` fails on any pyflakes
message in `seldon/`) and coverage (7.10 or later: the reach recorder measures each test file with it).

Put the Neo4j credentials in a `.env` at the repository root (gitignored; `NEO4J_USERNAME` and `NEO4J_PASSWORD`, or `NEO4J_USER` and `NEO4J_PASS`, with
`NEO4J_URI` when it is not `bolt://localhost:7687`), then run the suite through python-dotenv:

```bash
python -m dotenv -f .env run -- python -m pytest tests/ -q -n 6
```

Do not `source .env` first: it does not source cleanly in zsh, and the Neo4j tests then fail rather than run. They
fail, never skip, when Neo4j is unreachable or its credentials are unresolved (`tests/conftest.py`); set
`SELDON_TESTS_ALLOW_NEO4J_SKIP=1` only to excuse that tier on purpose.

Some tests need a checkout or an install beside this one:

| Needs | Test files | Without it |
|---|---|---|
| squiddy installed in this environment | `test_pa002_release_resolve.py`, `test_a_receipt_that_passed_on_a_release_passes_on_it_again.py` | fails; `SELDON_TESTS_ALLOW_NO_SQUIDDY=1` excuses it on purpose (`tests/squiddy_premise.py`) |
| a squiddy new enough for its module | `test_sel038_journals_and_held_releases.py`, `test_sel043_release_rows.py` | the dependent tests skip (`importorskip`) |
| `../squiddy` with its `.venv` (the kit's `squiddy_command`) | `test_sel019_project_new.py` | its real-kit test skips |
| `../factory` | `test_sel052_prior_art_reach.py` | its live-portfolio test skips |
| the consumer projects beside seldon | `test_parts_gate_in_projects.py` | each project not checked out skips by name |

`seldon go` lists every command.

## What Seldon Guarantees

These are the architectural properties — the -ilities — that Seldon enforces for any project it manages. Features change. These don't.

| Property | Guarantee |
|----------|-----------|
| **Recoverability** | Any agent can crash at any point. Graph state is always consistent. Work units are re-dispatchable from the last valid state. |
| **Scalability** | Horizontal: more artifacts = more work units, same context size per unit. A 20,000-variable pipeline is 10x more work units but the same size per unit. |
| **Composability** | Agents are interchangeable. Context slices are combinable. Any agent can do any task given the right slice. |
| **Auditability** | Event-sourced append-only log is a complete history. Every mutation is traceable — who wrote it, when, from what input, with what authority. |
| **Reproducibility** | Same input slice produces same output. Deterministic. Re-runnable. Verifiable. |
| **Resilience** | No single agent failure corrupts the collective. No single session loss destroys project state. The graph persists across all discontinuities. |
| **Evolvability** | Schema changes are events. Old data remains valid. New patterns layer on without breaking existing structure. |

## How It Works

**The database is the context window.** Not a supplement to the LLM context window — the replacement. The graph stores millions of tokens of project state, queryable at sub-second latency with precise retrieval. Each agent gets a slice of hundreds or thousands of tokens — exactly what it needs, nothing more. No compression, no summarization, no drift.

**The graph decomposes work.** A large pipeline with 2,000 variables isn't one task. It's hundreds of tasks, each operating on a small subgraph. The graph structure itself defines the decomposition — each processing step has bounded inputs and outputs. Topological sort on the DAG determines sequencing.

**Agents are stateless drones.** Spawned, given a context slice, do work, write back, terminate. The graph is the coordination layer. Agents don't talk to each other. They talk to the graph. Agent A finishes a task, writes nodes back. Agent B queries for the next incomplete task, gets its slice, works on it.

**Validation enforces integrity.** Every write-back passes through schema validation and referential integrity checks before committing to the event log. Malformed outputs are rejected. The graph never enters an inconsistent state.

## Architecture

```
You (Product Manager) ──→ Specifications
                              │
                              ▼
                    ┌─────────────────┐
                    │     Seldon      │
                    │   (The Queen)   │
                    │                 │
                    │  Graph Store    │  ← Persistent state
                    │  Event Log     │  ← Complete history
                    │  Domain Config │  ← Schema + rules
                    │  Query Engine  │  ← Context slicing
                    │  Validator     │  ← Integrity enforcement
                    └────────┬────────┘
                             │
                    Decompose + Slice + Dispatch
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
         ┌─────────┐   ┌─────────┐   ┌─────────┐
         │ Agent A  │   │ Agent B  │   │ Agent C  │
         │ (Drone)  │   │ (Drone)  │   │ (Drone)  │
         │          │   │          │   │          │
         │ Context  │   │ Context  │   │ Context  │
         │ Slice: X │   │ Slice: Y │   │ Slice: Z │
         └────┬─────┘   └────┬─────┘   └────┬─────┘
              │              │              │
              └──────────────┼──────────────┘
                             │
                    Write back + Validate
                             │
                             ▼
                    ┌─────────────────┐
                    │  Graph Store    │  ← Updated state
                    └─────────────────┘
```

## Current State

What ships, as of the code in this repository (`seldon go` lists every command and MCP tool from the code itself):

- **The store.** Every mutation is an event appended to a tracked JSONL log (`seldon_events.jsonl`); Neo4j 5 holds
  the graph built from it and is required (see Install). `seldon rebuild` rebuilds the graph from the log.
- **The CLI and the MCP server.** `seldon` is the CLI (AD-003). `seldon-mcp` exposes the same functions to Claude
  Desktop. Artifacts, links, results, tasks, issues, the decision register, requirements, governed documents, the
  ontology, the prior-art search with receipts, the paper build and audit, and `verify` are all commands.
- **The commit gate.** `seldon hooks` installs a pre-commit and commit-msg gate. `seldon commit-governed` is the
  one path for a Desktop session's governed writes.
- **The standing dispatcher.** `seldon dispatch` runs under launchd. It reconciles the system's own uncommitted
  writes, judges each registered task against its candidacy criteria, and launches it headless in its own git
  worktree. It runs the project's gate, merges on green and completes the task. It also runs the stations: Part
  checks, the stop gate and the session guard. Spend is recorded and stops no session: the one spend stop,
  `dispatch.stations.spend_kill_multiple`, is off until it is set. Parallel dispatch is built: a project holds
  `max_parallel: 1` until an accepted record anchored at AD-037-R9 names it and states its baseline, and seldon runs
  two (`seldon:SEL-309-OPT-IN`). A coordination lane for small tasks is opt-in (factory uses it).
- **Consumers.** `seldon project new` makes a consumer project in one command. squiddy, factory, hazbrief-mcp,
  aacps-ai-policy, ai-readiness-kg and critical-thinking-ai run on seldon.

Not built: graph-generated task files (agents still receive hand-written task files, not graph slices), and
cross-project queries through Wintermute.

**History.** Seldon began as skills over structured markdown files (the "Phase A" this section once described). The
[SAS Graph Code Conversion](https://github.com/brockwebb/sas_graph_code_conversion) project was its first proof of
concept.

## Relationship to Other Systems

| System | Role |
|--------|------|
| **Seldon** | The queen. Holds the graph, decomposes work, slices context, validates output. |
| **Wintermute** | The collective memory. Cross-domain knowledge graph. Seldon manages per-project state; Wintermute holds cross-project connections. |
| **LeStat** | The forager. Autonomous knowledge intake that feeds Wintermute. |
| **ANTS** | Historical. The proto-Seldon. Core patterns (NetworkX, event sourcing, authority model) carry forward. |
| **Agents (CC sessions)** | The drones. Stateless workers that receive context slices and write back results. |

## Key Architectural Decisions

See [`docs/design/seldon_architectural_decisions.md`](docs/design/seldon_architectural_decisions.md) for the full AD registry.

- AD-001: Clean build from ANTS patterns
- AD-002: Domain-agnostic core + swappable domain config
- AD-003: CLI commands, not MCP servers
- AD-004: Per-project database, no shared infrastructure
- AD-005: Standard update/retrieve interface
- AD-006: Result Registry as first-class artifact
- AD-007: Task tracking as first-class artifact
- AD-009: Database as context architecture
- AD-010: Collective architecture — stateless agents, persistent graph

## License

MIT
