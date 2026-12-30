# AD-035 ADDENDUM 06: a prompt can have a version for one model

**Date:** 2026-12-30. **Status:** Accepted. Decided in the task that builds it, SEL-365
(`cc_tasks/2026-12-28_SEL-365_filing_a7f001dc_is_answered_a_prompt_can_have_a_version_for_one_model.md`), from factory's filing
`a7f001dc`. The operator may override it afterwards.
**Adds:** AD-035-R16.
**Reads, does not amend:** AD-035-R1 (one accessor), R9 (a role names a family or a model), R10 and R11 (a model's parameters);
AD-037-R2 (`checker` is resolved from its generator).
**Implements:** factory `docs/design/2026-12-25_DN-030_one_source_of_settings_for_every_project.md`, section 7.
**Code:** `seldon/models.py` (`resolve_prompt`); `seldon/commands/models.py` (`seldon models prompt`).
**Tests:** `tests/test_a_prompt_can_have_a_version_for_one_model.py`.
**Evidence:** `docs/evidence/prompt_for_one_model/`.

## 1. What was wrong

The operator wants another model to be asked in the way that suits it. A model's parameters have a place, the registry. A prompt
written for one model had none, so each project would have made its own rule for choosing it.

## 2. Prior art

### Internal

- `seldon.models.resolve_role`: a named model comes before a family. *Followed.*
- The search found no project that already picks a prompt by model.
- saved receipt: 2ce834447d0ae453

### External

- Sclar et al., arXiv 2310.11324, and Liang et al. (HELM), arXiv 2211.09110: the best way to ask differs from model to model. Both are
  held, and the search below finds them. *They are why a version may exist*; neither says how to store one.
- DN-030 read LiteLLM's prompt management, which names the model inside the prompt file. *Not followed*, for DN-030's reason: with the
  model in the file's name, one prompt can serve several. Not read again here (`Network: none`).
- saved receipt: 332112ee9d911a31

## 3. The ruling

**AD-035-R16.** A prompt's version for one model shall be a whole file beside it, named `<stem>.for-<model id><suffix>` or `<stem>.for-<family><suffix>`, and `seldon.models.resolve_prompt`, which is `seldon models prompt` on the command line, shall be the one place it is chosen: the version for the exact model that `resolve_role` gives, then the one for its family, then the usual prompt. The answer shall carry the text, the path, the sha256 of the file's bytes, the model id and which was used (`model`, `family` or `default`). A usual prompt that is missing, and a usual or chosen file that is unreadable or empty, shall be refused by path and never skipped for another. A `<stem>.for-*` file that names no model or family in the registry or the lock shall be listed in the answer and named on stderr, and shall not refuse the call. A version is added on a measurement, and its first lines say what was compared and what it gained.

## 4. What follows from it

- **The file names are the filing's.** No reason was found to change them. The suffix is kept, so an editor still knows the file's kind.
- **A misspelt name is reported, not refused, also when the usual prompt is then used.** The usual prompt is a complete one, and the
  record says `default`. A refusal would also stop good calls: a refresh can retire a model overnight, and a version made for it would
  then name nobody. The report catches both cases.
- **The lock's ids count as known, beside the registry's.** A refresh can move a family to a model the catalog has no entry for. Today
  three of the four heads are such models.
- **Names are compared as the folder lists them.** This machine's disk ignores case, so `for-Opus` would otherwise be used here and not on
  another disk. It is listed as unknown instead.
- **The usual prompt is read even when a version is used,** so a folder that holds only a version is refused on every model alike.
- **A step held to a measured pilot needs its pilot again** when a version is added, because the prompt's hash is part of what it checks.

## 5. What it does not do

- It does not check that a version's first lines say what was measured. That is for whoever reviews the version. Those lines are part of
  the file, so they are sent to the model unless the caller strips a header, as factory's Workers do.
- A model id that holds a `/` cannot be a file name, so such a model can have only its family's version. No id in the registry holds one.
  Whoever adds a provider whose ids do (squiddy's SQ-127) decides how it is written.
- No prompt has a second version today, and this adds none.
