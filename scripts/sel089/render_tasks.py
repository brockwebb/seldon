"""SEL-089 Part A step 4: render one verdict task per repository that holds failing notes, in the SEL-082 shape the
dispatcher's verdict work files for one note (`seldon/core/verdict_work.py::render`), widened to the repository's list.

Usage: python scripts/sel089/render_tasks.py <checkpoint.jsonl> <repo> <TOKEN> <date> > <draft.md>

The draft is filed with `seldon cc file --project <repo checkout> --content-file <draft.md>` (AD-038-R20). Read only.
Sizing: `dispatch.verdict_work.spend_tokens` (0.55M per note, SEL-082 and CTAI-040's estimate for one note) times the
note count, in parts of at most PART_SIZE notes so one session carries a bounded share.
"""
import json
import sys
from pathlib import Path

from seldon.core.verdict_work import SPEND_TOKENS_DEFAULT, label_of

#: Notes per part: SEL-082 and CTAI-040 each did one note in one session; five keeps a part near 2.75M tokens.
PART_SIZE = 5

ckpt, repo, token, date = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
last: dict = {}
for ln in ckpt.read_text(encoding="utf-8").splitlines():
    if ln.strip():
        r = json.loads(ln)
        last[r["key"]] = r
fails = [r for r in last.values() if r["repo"] == repo and r.get("verdict") == "fail"]
if not fails:
    sys.exit(f"render_tasks: {repo} has no failing note in {ckpt}")
fails.sort(key=lambda r: r["note"])
parts = [fails[i:i + PART_SIZE] for i in range(0, len(fails), PART_SIZE)]
letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
evidence = f"docs/evidence/{token.lower().replace('-', '')}"
spend = len(fails) * SPEND_TOKENS_DEFAULT / 1e6
missing = sum(1 for r in fails if any(p.startswith("missing: no `## Prior art` section") for p in r["problems"]))
sibling = sum(1 for r in fails if any(p.split(":", 1)[0].endswith(".md") and p.split(":", 1)[0] != r["note"]
                                      for p in r["problems"]))

w = []
a = w.append
a(f"# {token}: the design notes and addenda whose recorded prior-art verdict is FAIL ({len(fails)}) get a passing one")
a("")
a("**Status:** proposed")
a(f"**Repo:** {repo}. L4: commit on the task branch; the dispatcher merges on green.")
a(f"**Date:** {date}. **Authored by:** seldon SEL-089 (a dispatched session), Part A step 4: every note on {repo}'s "
  f"main with no passing verdict was verified and recorded; these failed. Source: seldon "
  f"`docs/evidence/sel089/verdicts.md` and `verify_checkpoint.jsonl` (each row names the ledger event).")
a("**Governing:** AD-036 (R1: a note carries External and Internal prior art with receipts; R4: a note governs a task "
  "only with a passing verdict for its current bytes; R37: a note with no verdict is verified and the verdict "
  "recorded). No new decision.")
a("**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).")
a("**Model:** primary")
a(f"**Spend:** est. {spend:.2f}M tokens. Basis: {len(fails)} note(s) at 0.55M each, the estimate of SEL-082 and "
  f"critical-thinking-ai CTAI-040 for the same work on one note (`dispatch.verdict_work.spend_tokens`).")
# Each part's share of the estimate (AD-037-R6 c): its note count over the total, the last taking the rounding.
shares = [round(len(p) / len(fails), 2) for p in parts]
shares[-1] = round(1 - sum(shares[:-1]), 2)
a(f"**Parts:** {', '.join(f'{letters[i]} {s:g}' for i, s in enumerate(shares))}.")
a("**Network:** none")
a("**Exclusive:** no")
a(f"**Touches:** docs/design/, {evidence}/, state/, governed/")
a("")
a(f"Each is listed because a task that names one in its Governing line is refused by criterion c14 until it passes. "
  f"{missing} of the {len(fails)} fail because the file has no `## Prior art` section: c14 judges an addendum by its "
  f"own path, and verify reads an addendum with its sibling addenda, not its base note, so the base's section does "
  f"not count for it. Before starting a note, check that the dispatcher has not already filed verdict work for it "
  f"(`prior_art_work_filed` events, AD-036-R38); skip one it has.")
if sibling:
    a("")
    a(f"{sibling} of the {len(fails)} fail on a receipt in ANOTHER file of the family (the problem line starts with that "
      f"file's path): a malformed or unrebuildable receipt in one committed addendum fails every sibling's verify. A "
      f"new addendum does not clear it, and the committed addendum is immutable (AD-036-R7; AD-036 ADDENDUM 06 records "
      f"that clearing such a receipt needs a ruling, an erratum mechanism or an exception). For these: first run the "
      f"verify again (a release can become rebuildable); if it still fails, find whether this repository has a "
      f"recorded erratum mechanism for a receipt and use it; if it has none, stop on that note and say in the RESULT's "
      f"first lines which ruling is needed. Never waive the verdict or edit the committed file.")
for i, p in enumerate(parts):
    a("")
    a(f"## Part {letters[i]}: {', '.join(label_of(r['note']) for r in p)}")
    a("")
    for r in p:
        a(f"- `{r['note']}` (sha256 `{r['sha256'][:12]}`, FAIL event `{r.get('event_id')}`):")
        for pr in r["problems"][:12]:
            a(f"  - {pr}")
        if len(r["problems"]) > 12:
            a(f"  - (and {len(r['problems']) - 12} more; run the verify to see them all)")
    a("")
    a("For each note of this part:")
    a("")
    a(f"1. Run `seldon prior-art verify <note>` and write its output to `{evidence}/<label>_verify_before.txt`. If it "
      f"PASSES unchanged (a receipt that could not run before may run now), the verdict is recorded: say so in the "
      f"RESULT and go to the next note.")
    a("2. Read the note's `## Prior art` section (if any) and list each receipt the verify failed and each external "
      "item cited from memory.")
    a("3. Run the internal and library arms (`seldon prior-art search --internal`, `--library`), one query at a time, "
      "for the note's subject and for each item from step 2. Keep the receipts.")
    a("4. For each external item: if a held copy supports the sentence that cites it, cite the held passage with its "
      "receipt. If nothing held supports it, mark it \"from recall, not held; not relied on\" and list it in the "
      "RESULT with its title for a later fetch. Do not fetch; this task has no network.")
    a("5. Complete or refresh the External and Internal subsections AD-036-R1 asks for (`### External` and "
      "`### Internal` under `## Prior art`), with the receipts. A committed note or addendum is immutable (AD-036-R7): "
      "complete its section through a NEW addendum that the verify reads with it (`prior_art.addenda_of`: every "
      "`*_ADDENDUM_*` file with the same AD-/DN- id, or `<stem>_ADDENDUM_*` for a file with no id). The verify of an "
      "addendum reads its sibling addenda, so one new addendum per family whose section covers every listed member's "
      "subject completes them all; verify each member to show it. Internal receipts that cite only the note's own "
      "family read as self-citations (AD-036-R14): cite at least one item outside it. Change no ruling. If the "
      "searches turn up held work that contradicts a ruling, do not rewrite it; say so in the RESULT's first lines.")
    a(f"6. Run `seldon prior-art verify <note>` until it passes and write its output to `{evidence}/<label>_verify.txt`."
      f" Commit the new addendum with the verdict ledger the verify appended to, in one commit, as the commit gate requires.")
a("")
a("Acceptance:")
a(f"- `check: test -d {evidence}` passes.")
for r in fails:
    a(f"- `check: python -m seldon prior-art verify --no-record {r['note']}` passes.")
a("")
a("## What not to do")
a("")
a("- Do not waive a verdict. No external web search and no citation from memory.")
a("- Do not edit a committed note or addendum, change a ruling, or delete a note; the prior art is completed through new addenda.")
a("")
print("\n".join(w))
