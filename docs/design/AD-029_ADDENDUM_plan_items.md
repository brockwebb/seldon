# AD-029 ADDENDUM (plan items): a plan item is keyed at registration by its task's `**Plan:**` header, one item one task; the item itself stays the plan file its owner writes

**Date:** 2026-12-04
**Status:** Accepted
**Origin:** `cc_tasks/2026-12-04_SEL-133_filing_35f96767_is_answered_a_second_task_for_a_filed_plan_item_is_refused_and_plan_items_as_graph_content_is_decided.md`
(Part B), answering factory filing `35f96767`
(`cc_tasks/2026-12-02_filing_from_factory_a_plans_items_and_their_edges_cannot_be_recorded_before_they_are_tasks.md`).
**Amends:** AD-029, whose Context says "A multi-task plan therefore could not be stored in the graph at all". That
stays true of items not yet filed; this addendum decides what seldon records of them and what it leaves to the plan
file.
**Related:** AD-034 ADDENDUM 22 (R48, a `precedes` edge says its kind); AD-038-R13 (`number_taken`, the refusal this
copies); AD-013 ADDENDUM 02 (authored once, computed everywhere else); factory DN-017 (D1 to D6) and F-065; factory
FAC-178 (`scripts/plans.py`, `scripts/plans.yaml`).
**Evidence:** `docs/evidence/plan_items/how_many_plan_headers.md` (12 task files carry the header across nine
registered repositories; one item, `critical-thinking-ai:cc_tasks/plans/2026-12-02_the_book.md#W7`, is named by two).

## The four questions, decided

### (1) Items before tasks: the item stays the plan file, read by a parser; an item-to-item edge is the Waits-on cell

**Decision.** A plan item is not a ResearchTask in a state before `proposed`, and not an artifact type of its own. It
stays a row of the plan file its goal's owner writes (`cc_tasks/plans/<date>_<slug>.md`, DN-017 D1), read by a parser
(factory's FAC-178 `scripts/plans.py` today). An edge between two items is the later item's Waits-on cell. It becomes
graph content when both ends are tasks: the successor's `**After:**` header names the predecessor's task with its
R48 kind, so it is a `precedes` edge written at registration (DN-017 D2: "its waits-on become `precedes` edges at
filing").

**Why, from the prior art.**
- **Adopted: the declaration is a file its owner writes, and the scheduler parses it.** Make's description file
  "really defines the graph of dependencies" (Feldman 1979, p1). An Oozie workflow definition is an XML file in the
  application (Oozie spec, section 2). An Airflow DAG is a Python file the scheduler parses. In each the run record
  (Make's timestamps, Oozie's and Airflow's task instances in the metadata database) holds instances of declared
  nodes. It does not hold the declaration as authored rows. Airflow does keep a serialized copy of each parsed DAG in
  its database, but that copy is derived from the file and never edited there. This is AD-013 ADDENDUM 02's rule in
  seldon: authored once, computed everywhere else.
- **Departed from: a pre-`proposed` ResearchTask state.** JES3 holds a dependent job in its network before it runs
  (IBM 1978, p34), so a held task is prior art. Seldon's ResearchTask is not a held job. It has a source file, a spec
  hash, candidacy headers and a number, and every surface that reads tasks would have to learn to skip a new state:
  the dispatcher's candidacy checks, `go`, `verify`, R41, numbering and recall. An item has none of these until it
  is filed. Adding the state would make each of those readers re-decide "is this a task", which is the drift
  AD-029 §5 warns of when three surfaces each derive readiness.
- **Deferred: an artifact of its own.** If seldon ever reads plans itself (question 3), the item becomes a derived
  node projected from the plan file by that reader. The plan would still be authored in the file, so it would not be
  a second record a person edits. No such reader exists yet, and nothing in seldon needs the node today.

### (2) The item-to-task link is the `**Plan:**` header; one item, one task (built, SEL-133 Part A)

**Decision.** The link is the `**Plan:** [<repository>:]<path>#<item>` line in the task file's header block
(DN-017 D2), as factory's FAC-178 writes it and reads it (`plans.yaml` `plan_header_pattern`, `header_chars`). A
`seldon cc file --plan-item` flag is **declined**. Twelve task files already carry the header, and the header travels
in the task file. A flag would be a second way to write the same key. Unless the flag wrote the header itself, the
key would live only in the registration call.

Registration refuses (`plan_item_taken`, `seldon/core/filing.py` `plan_item_refusal`, called from
`seldon/commands/cc.py` beside `number_taken`) a task whose header names an item that a registered task of the same
repository already names, unless that task is `superseded` or `withdrawn`. The refusal names the holder's number and
id.
- The comparison is on the full reference. `<repository>:` naming this repository is the bare form.
- An R re-filing (`SEL-010R`) over an open holder of the same number registers, as AD-038-R13 lets it.
- An addendum or a RESULT is never a holder.
- A `**Plan:**` line that does not parse refuses (`plan_header_unparsable`), quoting the grammar.

**Prior art.** An idempotency key: one request key, one effect. Stripe's `Idempotency-Key` and the IETF httpapi
working group's Idempotency-Key header draft both make a second request under a used key return the first result
instead of making a second effect. Here the second request is refused by name, which is AD-038-R13's form for a task
number (a unique constraint checked at insert, optimistic concurrency with no reservation).

**Bounds, stated.** The refusal reads this repository's graph only. If one item were filed into two different
repositories (`factory:<plan>#W3` registered in seldon and also in squiddy), neither registration would see the
other. Factory's `plans.filings` sees both, because it reads every repository's headers. That case is in the RESULT's
For factory section. A `rejected` holder still holds its item, as AD-029 §3 keeps a rejected predecessor
unsatisfied: refused work needs the plan revised, not a quiet re-filing.

**Fan-out items.** critical-thinking-ai's W7 ("two chapters a task") is one item filed as several tasks. CTAI-065 and
CTAI-066 both carry `#W7`, and CTAI-066 also added the amendment row W13 for itself. Under this rule CTAI-066's header
must name `#W13`, its own row. **Adopted: Airflow's dynamic task mapping**, in which each mapped instance of a
declared task gets its own key (`map_index`). Here the instance's key is its amendment row, the form DN-017 D3 and
that plan's own note already use. No map-index grammar (`#W7[2]`) is added: the amendment row already is the
instance, and it carries the Origin a map index would not.

### (3) Ready items in `seldon go` and the portfolio brief: declined, with the condition that reopens it

**Decision.** Not built and not planned now. Factory's tick already computes ready, unfiled items from every
registered repository's plans at zero tokens (DN-017 D4, `plan_ready`), and it is the reader that files them.

Computing "ready" needs the whole plan grammar: the Waits-on tokens (items, other repositories' tasks, dates under
`date_wait_format`, quoted conditions), `done_states`, and how a filing counts. That grammar lives in factory's
`plans.py`. A second implementation in seldon would be a second computation of ready, which AD-029 §5 rejects ("one
computation of 'ready', read by every surface"). The two would drift with every change to factory's grammar, and
FAC-192's date waits were added only two days after FAC-178.

**Reopened when** a reader other than factory's tick needs ready items: a portfolio without factory, or a session
orienting on `seldon go` that should be told to file. The build then **adopts** factory's parser as one shared module
both import. It does not re-implement it.

### (4) Amendments: an added item is a row whose Origin names where it came from, and the file's history dates it

**Decision.** An item added after the plan's first filing is an amendment row whose Origin cell reads
`added by <who> from <task>'s RESULT` (factory `plans.yaml` `origin_amendment_pattern`). It is committed with the
filing that needs it (DN-017 D3). When it was added is the plan file's git history: the row's first commit, compared
with the registration time of the plan's first filed task. That is enough to tell a plan from a log (DN-017 section
6's measure: amendment rows against items filed). Seldon builds nothing for this. Part A's refusal enforces the half
that needed code: a step the plan does not hold cannot be filed under an item another task already holds.

**Prior art.** **Adopted:** a declared plan that a named role amends as results arrive. Plan-and-Act's planner
"updates the plan after each ... step" (Erdogan et al. 2025, p4). LLMCompiler replans when "the execution graph may
need to adapt based on intermediate results" (Kim et al. 2024, p4). CAID's manager "dynamically updates the task
delegation plan" (2026, p1). Shake "stores the dependency graph discovered in the previous build" (Mokhov et al.
2018, p6): what the run discovers is recorded, not left unstated. **Departed from:** Oozie's fixed definition
("workflow definitions must be a strict DAG", with no change during a run). A factory goal runs once and learns as it
goes, as DN-017 §8 already departs.

## Rules

- **AD-029-R1. A task file's `**Plan:** [<repository>:]<path>#<item>` header is its plan item's key: registration refuses (`plan_item_taken`) a task whose header names the full reference a registered task of the same repository already names while that task is neither superseded nor withdrawn (an R re-filing of that task's own number excepted, as AD-038-R13), never reads an addendum or a RESULT as a holder, and refuses a `**Plan:**` header line that does not parse (`plan_header_unparsable`); the plan item itself is not graph content but its plan file's row, read by its parser, and a wait between two items becomes a `precedes` edge when both are tasks.**

## Considered and rejected

- **A `--plan-item` flag on `seldon cc file`.** A second way to write one key. See (2).
- **Reading the plan file at registration**, to refuse an item the plan does not hold. Part A reads nothing about
  plans beyond the header (the task's bound). The plan's own validity is factory's `plans.py check`, which already
  refuses `unknown_item`. Doing it in seldon too would be a second parser.
- **Recording `plan_item` as a ResearchTask property.** The holder is read from its file's header, as factory's
  `header_filings` reads it. A property would need a `research.yaml` schema change, and tasks already registered
  with the header (12 today) would carry no value without a backfill. It is planned only if the header read becomes
  measurably slow: today it runs only for a file that carries the header, and reads at most 4,000 characters of each
  live task.
