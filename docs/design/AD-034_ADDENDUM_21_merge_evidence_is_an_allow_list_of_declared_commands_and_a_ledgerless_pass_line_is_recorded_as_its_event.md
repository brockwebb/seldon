# AD-034 ADDENDUM 21: merge evidence is an allow-list of declared commands, and a ledger-less pass line is recorded as its event

**Date:** 2026-11-30. **Status:** Accepted. Implemented by SEL-076
(`cc_tasks/2026-11-30_SEL-076_merge_evidence_is_an_allow_list_of_declared_commands_and_a_verifications_evidence_is_a_tracked_file.md`),
from REVIEW-004's findings F-01 and F-09
(`docs/reviews/2026-11-30_REVIEW-004_review_884_changed_lines_of_seldon_code_merged_since_3b2d2be1/review.md`).
**Amends:** AD-034-R26 (what a Stop gate's check proves), R41 (the kinds of record a merge completion names).
**Code:** `seldon/commands/dispatch_worktree.py` (`executed_command`, `_shell_string`, `evidential_check`,
`_arguments_run_the_tree`, `_shell_chain_evidential`, `_read_lines`); `seldon/commands/dispatch.py` (`_gate_reading`);
`seldon/core/dispatch.py` (`load_evidence_commands`, `DEFAULT_EVIDENCE_COMMANDS`, `NO_EVIDENCE_PROGRAMS`, the retired
key's refusal); `seldon/core/gate_record.py` (`coverage`); `seldon/core/completion_gate.py` (`EVIDENCE_SOURCES`,
`evidence_kind`); `seldon/domain/research.yaml` (`completion_gate_kind`); `seldon.yaml` (`dispatch.evidence_commands`).
**Tests:** `tests/test_sel076_part_a.py` (84 of its 149 fail on the base classifier behind an adapter to the new API);
the SEL-062, SEL-070 and SEL-072 classifier tests, moved onto the allow-list.

## 1. Evidence

1. **F-01. The deny-list missed forms a fourth time.** `evidential_check` classified free text by excluding what it
   knew to be vacuous (constant programs, readers of the task's own RESULT, list operators). REVIEW-001 F-08,
   REVIEW-002 F-10 and REVIEW-003 F-01 each found a form it missed and each fix added an exclusion. REVIEW-004's probe,
   on seldon's declared patterns (`pytest\b`, `seldon (?:gate run|verify)\b`), still counted `pytest --version`,
   `pytest --co -q`, `pytest-watch`, `bash x.sh -c pytest` and `sh -c "cd .. && pytest"`, and, undeclared,
   `grep -e x <RESULT>`. SEL-072's mutation test ran only forms its author listed.
2. **F-09. A pass line read from an event was labelled a ledger commit.** Under `branch_line: discard` the merge round
   reads the gate's appended lines from `gate_recorded` events (`_read_lines`) and commits none. `GR.coverage` did not
   say which source decided, and `EVIDENCE_SOURCES["gate_record"]` labelled every deciding line `ledger_commit`, so a
   completion named a commit as a ledger record that no ledger commit holds.

## 2. Prior art

This task's Network line is `none`, so none of these was fetched for it. They are cited from memory and unverified.

### External

- **Fail-safe defaults** (Saltzer and Schroeder, "The Protection of Information in Computer Systems", Proc. IEEE,
  1975): base access decisions on permission rather than exclusion. A deny-list fails open on every form it did not
  foresee; an allow-list fails closed. Here the permission is a declared command template, and every form not
  permitted is no evidence, so the merge needs a gate record or runs the project's gate.
- **Mutation testing** (DeMillo, Lipton and Sayward, "Hints on Test Data Selection", IEEE Computer, 1978): a check is
  adequate by the faults it detects. The test plants the fault (a tree whose one test fails) and runs every command
  the classifier accepts on it and on the same tree green: each must pass on the green and fail on the red, so a
  command that passes everywhere, or fails everywhere (a broken command, `pytest tests/ || true` with no shell), is
  caught as well as one that cannot fail.
- **pytest's command line** (`pytest --help`, pytest 8.x): `--co`/`--collect-only`, `--fixtures`, `--markers`,
  `--cache-show`, `--setup-plan`, `--setup-only`, `--version`/`-V` and `--help`/`-h` run no test; `--pyargs` runs an
  installed package's; `PYTEST_ADDOPTS` and an `-o addopts=` override add arguments the command line does not show.
  pytest refuses abbreviated long options (`--vers` is an error), so those spellings are the whole set.
- **POSIX `sh` operands** (IEEE Std 1003.1, `sh`): `-c` is an option only before the first operand; in
  `bash x.sh -c pytest`, `x.sh` is the script and `-c` its argument.

### Internal

- AD-034 ADDENDUMs 15, 17 and 18 (R26 as amended by SEL-062, SEL-070 and SEL-072): the deny-list this replaces.
- AD-034 ADDENDUM 08 (R16 to R18, SEL-024): the declared pass record and `branch_line: discard`.

## 3. Rulings

- **Amends AD-034-R26: A branch shall merge only on recorded evidence that a gate passed for its tip (a declared pass record, the round's re-gate, a kept branch's regate, or a Stop gate that ran and passed an evidential check); a check is evidential only when the argv its runner executes (no shell: `env`, `python -m` and `dotenv run` read through, and a launcher form it cannot follow read as the launcher itself) begins word for word with one of the project's declared evidence command templates (`dispatch.evidence_commands`; `pytest` when undeclared; never a shell, launcher, bare interpreter, constant program or file reader) and its remaining arguments name no path outside the tree, no help or version option, no shell list operator and, under a pytest template, no option that runs no test; a `sh -c` string is evidential only as an `&&` chain of literal commands each of which is; a check recorded `unrunnable` is never evidence; with none the round shall run the project's gate command, and with no gate command the task shall be blocked ungated.**
  F-01. `dispatch.evidential_checks` (regular expressions) is retired and refused at load, naming its successor.
  seldon declares `pytest` and `seldon gate run`. `seldon verify` is no longer evidence here: it checks the graph, not
  the branch's code, and passes on a tree whose test fails.
- **Amends AD-034-R41: A ResearchTask the dispatcher launched and blocked (blocked now, or blocked after its newest launch) moves into `completed` only through a guard on that transition, met by every path (`seldon cc complete` and the MCP `seldon_cc_complete`, `seldon task close` and `seldon_task_close`, `seldon task update`, any walk): it passes on a passing, clean, full `gate_run` record of the tree the dispatch branch holds at that moment (a scheduled run, `seldon gate main`, or a full `seldon gate run` there) when the task's own dispatch branch on record has every commit's patch on that branch (`git cherry`), and records that record's id on the task as `completion_gate`; otherwise it refuses as `blocked_ungated` (no evidence) or `branch_not_on_main` (naming the branch and its unmerged commits) and writes nothing. The dispatcher's own completion after a merge passes only with that merge's R26 evidence, of a source the merge round produces and naming the record that source refers to, and records its source as `completion_evidence`, the record's id as `completion_gate` and the record's kind as `completion_gate_kind` (`gate_run`, `regate`, `ledger_commit`, `gate_recorded` or `stop_gate`; a declared pass record's deciding line is a `ledger_commit` when the ledger holds it and a `gate_recorded` event when it was read under `branch_line: discard`); the merge round asks the same of its evidence before the fast-forward, and evidence it cannot record is no evidence. The operator's `seldon cc complete --ungated "<reason>"` completes it anyway and records the reason on the task as `completed_ungated`. A project with no dispatch block has no gate to require.**
  F-09. `GR.coverage` returns `recorded_kind` and, for a read line, `recorded_event`; coverage recorded before this
  ruling names no kind and is read as a ledger commit, as it was.

## 4. What this does not change

- A project's gate command, gate record and slices; R39's closure; R42's redrive.
- What the Stop gate itself runs: a session's checks run as before, and a check that is no evidence still blocks the
  session when it fails. Only what the merge counts changed.

## 5. Costs, stated

- A project that declares nothing now counts only pytest runs. hazbrief-mcp's Stop gate checks (`uv run pytest ...`,
  mostly inside `sh -c` chains with `grep`) were evidence under the deny-list and are not now, so its merges run its
  gate (it has one, with a scoped tier) unless it declares `evidence_commands: ['uv run pytest']`, and a chain mixing
  a grep stays no evidence. squiddy merges on its declared pass ledger, which R26 reads first. ai-readiness-kg
  declares no gate command, so a merge there with no pytest check now blocks `ungated` (fail-safe; the operator's
  `--ungated` completes it). This task may not touch those repositories, so each is the consumer's own declaration.
