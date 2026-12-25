# Filing from factory: a prompt can have a version for one model, chosen where the model is chosen

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-25
**Reporter:** FAC-638, from factory `docs/design/2026-12-25_DN-030_one_source_of_settings_for_every_project.md`, section 7. It carries a need the operator stated in arnold's thread on 2026-12-24 (factory FAC-StRS-139).
**Exclusive:** no
**Touches:** docs/evidence/prompt_for_one_model/

## What was read

- He needs prompts and parameters that can be set for each model, so that another AI is asked in the way that suits it.
- **Parameters are done:** AD-035 R10 and R11 hold what each model takes and refuse the rest.
- **Prompts are not:** AD-035, its three addenda and its erratum name no place for one.
- Two held works measured why it matters. "format performance only weakly correlates between models" (Sclar et al., arXiv 2310.11324). "the best prompt formatting is not consistent across models" (Liang et al., arXiv 2211.09110). Anthropic's prompting guide has a section for each of its models, and some of its advice is to remove a sentence.

## What factory asks

One function beside `seldon.models.resolve_role`, and the same as a command for callers that are not Python:

1. Given a prompt file and a role, it returns the text, the path, its hash, and which was used: `model`, `family` or `default`.
2. It looks beside `reviewer.md` for `reviewer.for-<model id>.md`, then `reviewer.for-<family>.md`, then takes `reviewer.md`. A version is a whole file, not a patch.
3. A model with no version gets the usual prompt and the caller's record says so. It is not refused. A missing usual prompt is refused.
4. A file named for a model or family the registry does not hold is reported, so that a spelling mistake is not read as "no version".
5. It names no provider, so SQ-127 (squiddy, the route to other providers) can use it unchanged.

The file names are a proposal; seldon may choose better ones. No prompt in any project is known to have a second version today, so nothing has to move. First caller: factory's reviewers (`workers/*.md`, `scripts/authoring.py`), after this lands.

**Not urgent.** It answers a stated need of his, not a fault. Seldon's gate-time work goes first.
