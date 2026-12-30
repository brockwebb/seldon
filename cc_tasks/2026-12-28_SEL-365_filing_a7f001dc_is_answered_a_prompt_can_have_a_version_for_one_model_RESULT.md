# RESULT: SEL-365, a prompt can have a version for one model, and one function picks it

**Date:** 2026-12-30. **Outcome:** done, Part A. No addendum. No prompt was given a second version.

1. **In Python:** `seldon.models.resolve_prompt("workers/reviewer.md", "judge")`, and `generator="extractor"` when the role is `checker`.
   With no version for the model it returns the usual prompt and `used` is `default`.
2. **As a command:** `seldon models prompt workers/reviewer.md --role judge [--generator <role>] [--json]`. With no version it prints the
   usual prompt's bytes and nothing else, exit 0. With `--json`, `"used": "default"`.
3. **The order** is the filing's: `reviewer.for-<model id>.md`, then `reviewer.for-<family>.md`, then `reviewer.md`.
4. **A misspelt name is reported, not refused:** in `unknown`, and on stderr. The usual prompt is complete and the record says `default`.
   A refusal would also stop good calls the day a refresh retires a model that a version was made for.
5. **Refused, naming the path, exit 1:** a usual prompt that is missing (also when a version exists), and a usual or chosen file that is
   unreadable, not UTF-8 or empty.

Recall used: seldon:AD-037-R2, seldon:LESSON-003

**Decision:** AD-035-R16, `docs/design/AD-035_ADDENDUM_06_a_prompt_can_have_a_version_for_one_model.md`.

## Choices the task left open

- **The file names are kept.** I found no reason to change them.
- **The lock's model ids count as known, beside the registry's.** Three of today's four family heads (`claude-fable-5-2`,
  `claude-opus-5-6`, `claude-sonnet-5-6`) have no entry in the registry's catalog. Read by the registry alone, a correct version for one
  of them would have been called a misspelling.
- **Names are compared as the folder lists them.** This disk ignores case, so `for-Opus` would work here and fail on another. It is
  listed as unknown.
- **A `.for-` file with another suffix** (`reviewer.for-opus.txt`) is listed too.

## What it does not do

- It does not check that a version's first lines say what was measured.
- A model id with a `/` in it cannot be a file name, so it can have only its family's version. No id in the registry has one. SQ-127 is
  where that would first matter.
- The function and its messages name no provider. The model id it returns is whatever `resolve_role` gives.

## Checked

- The new tests failed first, all 25 (`docs/evidence/prompt_for_one_model/red.txt`), and pass now (`green.txt`).
- They caught one fault of mine on the way: with a version in use, every version beside it was listed as unknown.
- The four test files of the acceptance line pass: 83 tests.
- The command run by hand against the live registry and lock: `docs/evidence/prompt_for_one_model/command.txt`.
- The two quotations in DN-030 were found word for word in the held PDFs of arXiv 2310.11324 and 2211.09110.
- The whole suite was not run; the merge gate selects.

Outside Touches: `state/prior_art_queries.jsonl` and `state/prior_art_receipts.jsonl`, which the two prior-art searches write and
commit, and `governed/ledger/events.jsonl`, where the check of the addendum's receipts records its verdict.

## For factory

**From which release:** the first seldon release that holds this task's merge. `seldon models prompt --help` exits 0 there and 2 before.

**`scripts/authoring.py`:**

- `load_worker` reads `workers/<name>.md` itself. Keep that read for the header, because the header says the role.
- Then ask `seldon models prompt workers/<name>.md --role <role> --json`, the way `model_for` already asks for the model, and take the
  body from `text`. `--role` on authoring's own command line replaces the Worker's role, so ask after that is settled.
- Take the text from `--json`, not from a shell's `$(...)`, which drops the newlines at the end and so changes the hash.
- `text` is the whole file, header included. Strip the header as today. A version needs the same header, with `name` equal to the
  Worker's name and not to its file's, or `load_worker`'s own check would refuse it.
- **The score belongs to one file.** `score.sha256` in the header is of one text, so a version starts with no score of its own.
- Print `unknown` when it is not empty.
- The merge step's prompt is `merge_prompt` in `scripts/authoring.yaml`, not a file. It can have no version until it is one.

**`workers/`:** nothing to move or rename. A version is `workers/plain.for-<model id or family>.md`, added on a measurement, and its first
lines say what was compared and what it gained. Those lines fit in the header, where they are not sent to the model.

**What a call's record should hold:** `used`, `path` and `sha256` from the answer, beside the `model` and `effort` the row has now.
`worker_sha256` is a hash of what authoring takes from the file, so keep it as it is and add the new one under its own name.
