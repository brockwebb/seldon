# SEL-188R: instructions given to each full re-class subagent (verbatim)

No chunk of the first pass reached 90 % agreement with the blind sample check (`first_pass_check.md`), so every
scaffold test function not already in the sample is classed again here, blind.

Read `docs/evidence/sel188/data/blind_instructions.md` first and apply ALL of it (blindness, definitions, the six
rules for doubtful cases, stages, method), with these differences:

- Your list is one test FUNCTION a line, `tests/<file>::<function>` then a tab and the number of test ids it runs
  (parameters expanded). Class each function once. If its parameters differ in class, say so in `params` (for each
  parameter id or group, its class); otherwise leave `params` empty.
- Output file: `docs/evidence/sel188/data/full_<group>.tsv` (group name given to you), tab-separated, header:

  `function_id	n	class	also	rule_function	file_line	stage	evidence	params`

  one line per function, in list order, `function_id` exactly as in your list (with the `tests/` prefix).
- Do not open any other `docs/evidence/sel188/data/` file than these instructions, `blind_instructions.md` and your
  own list.

Reply with the file path, its line count, counts by class (functions and test ids), and any function you could not
class and why.
