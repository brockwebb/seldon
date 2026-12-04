# SEL-146: a check that needs a shell is refused in every project, and the reader names a tilde, a comment and a leading assignment

**Status:** proposed
**Author:** REVIEW-013 (a dispatched session that did not write the reviewed code), 2026-12-04, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-04_REVIEW-013_review_1039_changed_lines_of_seldon_code_merged_since_246767c8
**Found in:** seldon:docs/reviews/2026-12-04_REVIEW-013_review_1039_changed_lines_of_seldon_code_merged_since_246767c8/review.md#F-02
**Failure class:** paths:factory:scripts/age_watch.py | seen before: 29 (factory:FAC-163, FAC-166, FAC-172, FAC-173, DIAG-002, FAC-185, FAC-188, FAC-195, ...; the lookup of seldon/core/stations.py returned this class, which none of a11a308e, fbdf66dc or 8f17ed37 is in) | cause: SEL-110 put the check refusal inside the Parts gate, which returns before it in a project with no `qc.parts_baseline` (record: seldon/core/stations.py:2476) | change: removes the cause | sfv: unclassed
**Governing:** AD-037-R24 as amended on 2026-12-03 (cc:a11a308e, SEL-110). It says: "A task file is also refused at registration (`check_needs_shell`) when a `check:` it carries ... holds shell syntax". The code comments cite this as AD-037-R26, which is the release repin rule; REVIEW-013 F-06 records that.
**Prior art:** POSIX Shell Command Language (IEEE Std 1003.1-2017), §2.3 rule 9 (a `#` begins a comment), §2.6.1 (tilde expansion) and §2.9.1 (variable assignments before a command name). Each changes what a line means under a shell and is passed literally under exec.
**Spend:** est. 200k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/stations.py, seldon/core/dispatch.py, tests/test_sel146_check_shell_every_project.py, seldon/core/ooda.py, docs/decisions/register/pending/, docs/reviews/2026-12-04_REVIEW-013_review_1039_changed_lines_of_seldon_code_merged_since_246767c8/
**Parts:** A 1.

REVIEW-013 F-02 is major and was confirmed by probe on 2026-12-04. `parts_registration_refusal`
(`seldon/core/stations.py:2476`) returns None when the project names no `qc.parts_baseline`. Registration's only
check-side call to `check_shell_refusal` sits after that return (`:2489`), and premises are checked separately
(`:2552`). So a task file in a project without a Parts baseline registers with `check: test -f a && test -f b`. The
probe ran `parts_registration_refusal(f, d, {})` and got `None`; with a baseline it returned `check_needs_shell`.
Factory, whose filing 8f17ed37 SEL-110 answered, declares no `qc:` block, so the refusal never reaches the project
that asked for it.

REVIEW-013 F-03 (minor, shown by the same probe): `stations.shell_syntax` returns `[]` for three inputs:
- `test -f ~/x`, a tilde (§2.6.1);
- `pytest tests/ # slow`, a comment (§2.3 rule 9);
- `FOO=1 pytest`, a leading assignment (§2.9.1).

Under exec, each of them means something other than what it says.

## Part A: one refusal for every project's checks

1. Write the red tests first in `tests/test_sel146_check_shell_every_project.py` and run them red on this code:
   - a task file whose Acceptance check holds `&&`, registered in a project with no `qc:` block, is refused `check_needs_shell`, and the same file in a project with a baseline is still refused;
   - a file listed in `qc.parts_baseline` is still not refused on the Parts side;
   - the dispatcher's `evaluate` (`registration=False`) still never refuses a registered task for it (AD-038-R48);
   - `shell_syntax` names an unquoted word-initial `~`, an unquoted word-initial `#` and a first word matching `NAME=`, and names none of `"~"`, `'#'`, `a#b`, `x=1` as a later argument, or `PYTHONPATH=.` under `env`.
2. Fix:
   - Move the check-side `check_shell_refusal(file_checks(text))` out of `parts_registration_refusal` into its own registration-only static check, called beside the premise check and not gated by `qc.parts_baseline`.
   - Extend `shell_syntax` with the three forms.
   - Amend AD-037-R24's text through `seldon decision amend`, so that the rule says the refusal holds in every project and lists the three forms. Change the code comments that cite AD-037-R26 for SEL-110 (`stations.py`, `ooda.py`, `dispatch.py`) to AD-037-R24.
   - Count how many open task files in seldon, factory and squiddy the wider rule would refuse. Read only; record the count in the RESULT.
3. Run the tests green. Then run the SEL-110 tests and the full suite.

**This task may not:** expand any variable for a check (the SEL-105 ruling: refusal over expansion), re-read registered tasks, or edit a file in another repository.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel146 or sel110"` passes.
