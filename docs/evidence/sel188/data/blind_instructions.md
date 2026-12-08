# SEL-188R: instructions given to each blind sample-check subagent (verbatim)

You are classifying sampled tests of the seldon repository, read-only, for SEL-188R Part A step 1.
Worktree (read code here, nowhere else): /Users/brock/GitHub/seldon/.claude/worktrees/iridescent-dreaming-umbrella

**Blindness.** Do NOT open, grep or list anything under `~/kg-archive/inbox/sel188_preclass_2026-12-07/`, nor any
file under `docs/evidence/sel188/` except your own sample list and these instructions. Another pass classed these tests;
your answer is compared with it, so it must not be seen. Do not run any test or any `seldon` command. Read only.

**Definitions** (SEL-183, AD-041-R1/R2/R5; read `docs/evidence/sel183/classification_launch.md` and
`docs/evidence/sel183/classification_next4.md` for worked examples, and AD-041 section 6 in
`docs/design/AD-041_the_dispatcher_is_layered_into_rules_ports_and_a_thin_pass_and_a_rule_is_tested_where_it_lives.md`):
- **R1**: the rule the claim checks already lives in a function free of effects (no git, file, database, child
  process or clock I/O, or it only takes such facts as arguments). Name it with file:line. A test that reaches a pure
  rule through a reader (the task file, `seldon.yaml`, the store) is still R1, noted "(reads X)".
- **R2**: the rule lives inside a command or an effectful function and would need extracting. Name the lines.
- **W**: the claim is wiring: it needs a whole dispatcher pass or a whole command run end to end on real adapters
  (a child sees an env var; a commit lands; two passes leave the store byte-identical; an event is written by the pass).
- **W-adapter**: the claim is one real adapter's behaviour (git, flock, Neo4j, a child process, a hook process) and
  would become that adapter's contract test.

**Rules for the doubtful cases (apply exactly):**
1. *Two-claim tests.* Give every claim's class. `class` = the class of the CHEAPEST claim (order R1 < R2 < W-adapter
   < W), and `also` = the classes of the other claims (empty if one claim). Example: a test that runs two whole
   passes to check the planner's decision and also that the marks are ordered is `class R1, also W`.
2. *Whole-command tests* (a multi-step `seldon` command, or a library call that does several effects end to end,
   against real git and/or Neo4j, asserting its end state): the end-state claim is W. If the test also asserts a
   decision taken inside the command, that decision is R1/R2 by where it lives, and W goes in `also`.
3. *A real hook run as a child process:* the hook's decision (what it refuses or allows) is R1/R2 by the function
   the hook calls; the claim that the process itself behaves (exit code contract, reads its stdin, is registered in
   settings, child env) is W-adapter.
4. *Scaffold imported but no pass run* (the test builds a project only to supply a config, a file or a store, then
   calls a function directly): class by the function called (R1 if pure, R2 if the rule is inline in effectful code).
5. *Source-text pins* (the test reads a module's text and looks for a string): R1, with evidence starting "pin:".
6. A parametrized test: class each parameter id you were given (they are usually the same; say so).

**Stage** (AD-041-R2): one of eligibility, launch planning, launch, finish classification, gate plan and record,
merge decision, sweep and reconcile, standing conditions and streaks, release and promotion, controls and limits,
check-in; or `other: <short name>` (for example `other: desktop commit`, `other: completion guard`, `other: hooks`,
`other: registration`, `other: event store`).

**Method.** Read each test body and the helpers it uses, then open the code it reaches and find the function and
line where the decision is made. Cite lines in this worktree. Do not cite a function you have not opened.

**Output.** Write one file, `docs/evidence/sel188/data/blind_<chunk>.tsv` (chunk name given to you), tab-separated,
with this header line and one line per sampled test id, in the order of your sample list:

`test_id	class	also	rule_function	file_line	stage	evidence`

- `test_id` exactly as in the sample list (with `tests/` prefix and any `[param]`).
- `class` one of R1, R2, W, W-adapter, unknown. `also` comma-separated classes or empty.
- `rule_function` the function name (or `-`), `file_line` like `seldon/core/dispatch.py:694` (or a range for R2).
- `evidence` one short phrase from the test body. No tabs inside fields.

Then reply with: the file path, the line count, your counts by class, and any test you could not class and why.
