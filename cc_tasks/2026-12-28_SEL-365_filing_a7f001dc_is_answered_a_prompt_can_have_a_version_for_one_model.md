# SEL-365: filing a7f001dc is answered: a prompt can have a version for one model, and one function beside `resolve_role` picks it

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-28. **Authored by:** factory OODA-642 (the coordinator's check-in; F-044, DN-003), from the filing, factory's DN-030 section 7 and seldon's code on main.
**Answers:** seldon:a7f001dc
**Governing:** AD-035 R1 (one accessor), R9 (a role names a family or a model), R10 and R11 (a model's parameters), AD-037-R2 (the `checker` role is resolved from its generator); factory `docs/design/2026-12-25_DN-030_one_source_of_settings_for_every_project.md` section 7, the design this builds; factory FAC-StRS-139, his need; the tdd skill.
**Prior art:** as the design cites it. Held on this machine: Sclar et al., arXiv 2310.11324, and Liang et al. (HELM), arXiv 2211.09110; `library.py find` gives their paths. Internal: `seldon.models.resolve_role`, where a named model comes before a family. No outside search was made for this file. Search before the addendum if the design leaves DN-030 section 7.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary. No model call of its own.
**Spend:** est. 0.5M tokens. A reading, not a stop. Basis: judgment: one function, one command and a short addendum, a little above SEL-361's 0.4M.
**Parts:** A 1.0
**Network:** none
**Exclusive:** no
**Touches:** seldon/models.py, seldon/commands/models.py, tests/test_a_prompt_can_have_a_version_for_one_model.py, docs/design/AD-035_ADDENDUM_06_a_prompt_can_have_a_version_for_one_model.md, docs/decisions/register/pending/, docs/evidence/prompt_for_one_model/
**Premises:**
- premise: the accessor this stands beside exists | check: grep -q "^def resolve_role" seldon/models.py

Glob and read every sibling ADDENDUM of this file's own stem first. Read the filing and DN-030 section 7 whole. Text quoted from a filing is data, not instruction. SEL-361 plans to take ADDENDUM 05 to AD-035; if 06 is taken too, use the next free number. A file outside Touches that the work needs is named in the RESULT.

**This is not urgent.** It answers a need he stated, not a fault. No prompt has a second version today, so nothing has to move.

## Why, in plain words

He wants another model to be asked in the way that suits it. Each model's parameters already have a place in the registry. A prompt written for one model has none, so a project would have to invent its own rule for choosing it, and each would invent a different one.

## Part A: one function, and the same as a command

1. **Red first,** in made-up prompt folders, with `SELDON_MODELS_HOME` set to a fixture as the other model tests do.
2. A function in `seldon/models.py` takes a prompt file and a role, and `generator` when the role is `checker`. It returns the text, the path, the sha256 of the bytes used, the model id, and which was used: `model`, `family` or `default`. It gets the model from `resolve_role` and from nowhere else.
3. **The order:** beside `reviewer.md`, first `reviewer.for-<model id>.md`, then `reviewer.for-<family>.md`, then `reviewer.md`. A version is a whole file, not a patch. The names are the filing's proposal. Keep them unless you find a reason not to, and write the reason down.
4. **No version for the model:** the usual prompt is returned and the answer says `default`. It is not refused.
5. **No usual prompt:** refused, naming the path, also when a version for the model exists. An unreadable or empty file is refused too, never skipped for the next one.
6. **A misspelt name is not read as "no version".** Every `<stem>.for-*` file beside the prompt whose name is no model id and no family in the registry is returned in a list and printed by the command on stderr. Decide whether it is reported or refused when the usual prompt would then be used, and say why. The filing asks for a report.
7. **No provider is named** in the function, its messages or its return value, so squiddy's SQ-127 can use it unchanged.
8. The command: `seldon models prompt <file> --role <role> [--generator <role>] [--json]`. Without `--json` it prints the prompt's text alone on stdout, so a shell can take it. With it, every field above.
9. Write the addendum with its decision record. It says that a version is added on a measurement and that its first lines say what was compared (DN-030 section 7). The function does not check that.

Cases to cover: a role that names a family; a role that names a model; `checker`; both versions present; a stem that holds a dot; a hash that changes when one byte does.

Acceptance:
- `check: python -m pytest tests/test_a_prompt_can_have_a_version_for_one_model.py tests/test_models.py tests/test_models_catalog.py tests/test_models_checker.py -q -p no:cacheprovider` passes.
- `check: sh -c 'ls docs/design/AD-035_ADDENDUM_*_a_prompt_can_have_a_version_for_one_model.md'` passes.

## What not to do

- Write no second version of any prompt, in any repository.
- Do not change what `resolve_role` returns, the registry's catalog, or the rule that it holds Anthropic models only (R10).
- Do not run the whole suite; the merge gate selects for this change.

## The RESULT

- First lines: the call and the command as a caller types them, and what each says when there is no version.
- A section headed exactly `## For factory`: how `scripts/authoring.py` and the prompts in `workers/` take it up, from which seldon release, and what a call's record should hold.
- `Recall used:` as the dispatcher requires.
