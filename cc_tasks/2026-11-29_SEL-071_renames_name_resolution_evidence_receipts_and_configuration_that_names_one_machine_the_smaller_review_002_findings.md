# SEL-071: renames, name resolution, evidence receipts and configuration that names one machine, the smaller REVIEW-002 findings

**Status:** proposed
**Author:** REVIEW-002 (a dispatched session that did not write the reviewed code), 2026-11-29, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-11-29_REVIEW-002_review_2864_changed_lines_of_seldon_code_merged_since_078b80d0
**Found in:** seldon:docs/reviews/2026-11-29_REVIEW-002_review_2864_changed_lines_of_seldon_code_merged_since_078b80d0/review.md#F-12
**Governing:** AD-038 ADDENDUM 19 (a renumbered task carries its own references), SEL-067's retired-state resolution (AD-037-R24/R25), AD-036 (prior art), the constitution's section 2 (never hardcode).
**Prior art:** named per finding in the review record. Fowler, *Refactoring*, "Rename" (F-12); content-addressed receipts, a sha256 beside the path, as git's blob ids (F-15).
**Spend:** est. 600k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/ooda.py, seldon/core/hive.py, seldon/core/graph.py, seldon/paper/sync.py, seldon/commands/paper.py, seldon/commands/issue.py, seldon/core/events.py, seldon/commands/result.py, seldon/core/reference_class.py, seldon/core/stations.py, seldon/core/desktop_commit.py, seldon/commands/dispatch.py, seldon.yaml, pyproject.toml, README.md, tests/
**Parts:** A 0.5, B 0.5.

REVIEW-002 found these in the code merged between 078b80d0 and fe88fb5c (`**Found in:**` names the first; this task remediates F-12 to F-21, each an Issue). None is of a class the review could fix itself. Each fix names its finding's Issue and carries a test that fails first.

## Part A: correctness (F-12 to F-16)

- F-12: `rereferenced` replaces the old stem as a plain substring (`seldon/core/ooda.py:495`), so it also rewrites a sibling whose stem starts with it. Replace only at a stem boundary.
- F-13: `hive.resolve_command` resolves any word holding `/` against the base (`seldon/core/hive.py:78`), so a URL or a `key=a/b` argument is rewritten as a path. Resolve only the program word and `./`/`../` words.
- F-14: `find_any_artifact_by_name` now hides superseded and withdrawn artifacts from every caller, including paper sync, `seldon paper` and issue lookup, which were not given `include_superseded` (`seldon/paper/sync.py:464`, `seldon/commands/paper.py:472`, `seldon/commands/issue.py:36`). Resolve them widened and report a retired hit by its state.
- F-15: `seldon result verify --evidence` accepts an absolute or `../` path (`seldon/commands/result.py:422`) and stores only the path, with no content hash. Require a path inside the project and record its sha256; have `seldon verify` flag drift.
- F-16: the pass-scope event cache copies payloads one level deep (`seldon/core/events.py:205`), so a caller mutating a nested list changes what later reads in the pass see.

Acceptance:
- `check: python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel071 and part_a"` passes.

## Part B: configuration and adopters (F-17 to F-21)

- F-17: the delta that took one machine's paths out of `dispatch.hive` added two: the project premise's `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/...` (`seldon.yaml:428`) and `reference_class.command` (`seldon.yaml:629`, its docstring `seldon/core/reference_class.py:7`). Support `{python}` and kit-relative resolution there as `hive.resolve_command` does.
- F-18: the README says the Neo4j tests "fail" when `.env` is sourced; CLAUDE.md says they are silently skipped; neither lists the tests that need sibling checkouts (`README.md:34-35`).
- F-19: `pyproject.toml`'s comment says the floors are the measured 3.8 and 3.16, and the floors are `pytest-xdist>=3.0` and `pytest-randomly>=3.12` (`pyproject.toml:26-29`).
- F-20: `evaluate_queue` takes a `view` it deletes, and its docstring says a trace reader sees it (`seldon/commands/dispatch.py:223`, `del view` at `:239`). Record it or drop it.
- F-21: `desktop_commit.scan.command` (`seldon.yaml:464`) resolves against the working directory, not `WT.anchor`, as `reference_class` and `hive` now do, so in a worktree it names a path that does not exist.

Acceptance:
- `check: python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel071 and part_b"` passes.
- `check: test -f cc_tasks/2026-11-29_SEL-071_renames_name_resolution_evidence_receipts_and_configuration_that_names_one_machine_the_smaller_review_002_findings_RESULT.md` passes.

**This task may not:** touch another repository.
