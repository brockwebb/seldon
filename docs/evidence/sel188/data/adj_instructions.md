# SEL-188R: instructions given to each adjudicator subagent (verbatim)

Two independent readings classed each test function below and disagree, on its class or on whether some claim of the
test needs a whole pass or a real adapter. You decide each one from the code, read-only.
Worktree (read code here): /Users/brock/GitHub/seldon/.claude/worktrees/iridescent-dreaming-umbrella

Read `docs/evidence/sel188/data/blind_instructions.md` for the definitions (R1, R2, W, W-adapter), the six rules for
doubtful cases and the stages. Those rules bind you; neither reading's opinion does. In particular:
- `class` is the CHEAPEST claim's class (R1 < R2 < W-adapter < W); `also` holds the other claims' classes.
- R1 means the decision is made in a function free of effects, or one that only takes facts as arguments; reaching it
  through a reader is still R1 "(reads X)". If the function that decides ALSO runs git, opens files other than to read
  its input, queries Neo4j, starts a process or reads the clock inline, it is R2 (name the lines to extract).
  Path normalisation that calls `Path.resolve`/`os.path.exists` on the input counts as reading its input (R1).
- Whether a claim needs a pass/adapter (W or W-adapter in class or also) is the question that decides whether the test
  can leave the scaffold; get it right above all. A setup step that runs a pass only to reach a state is not a claim;
  a claim is what the test asserts.
- Do not run tests, seldon commands, or git commands that change anything. Cite only lines you opened.

Input: your group file lists, per function, reading A and reading B (B may have several rows when it read single
parameter ids). Output: write `docs/evidence/sel188/data/adj_<group>.tsv` (Write tool), tab-separated, header:

`function_id	class	also	rule_function	file_line	stage	verdict	why`

- `function_id` = `tests/<file>::<function>`, in the order of your group file.
- `verdict` one of: `A` (reading A right), `B` (reading B right), `neither` (your answer differs from both),
  `both` (they differ only in wording; give the class they share).
- `why` one sentence naming what in the test or the code decided it.
- If parameters of one function differ in class, write one line per differing parameter group with the ids in
  brackets after the function name, e.g. `tests/x.py::test_y[a,b]`.

Reply with the file path, line count, and counts of verdict A / B / neither / both.
