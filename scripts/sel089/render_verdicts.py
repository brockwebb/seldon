"""SEL-089 Part A step 3: render docs/evidence/sel089/verdicts.md from the census and the verify checkpoint.

Usage: python scripts/sel089/render_verdicts.py docs/evidence/sel089/census.json \
           docs/evidence/sel089/verify_checkpoint.jsonl > docs/evidence/sel089/verdicts.md

Per repository: the notes that now pass, and each that fails with its problems exactly as verify printed them. The
newest row per unit key is the unit's outcome (a retried error is superseded by its retry). Read only.
"""
import json
import sys
from pathlib import Path

census = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
rows = [json.loads(ln) for ln in Path(sys.argv[2]).read_text(encoding="utf-8").splitlines() if ln.strip()]
last: dict = {}
for r in rows:
    last[r["key"]] = r                    # file order is completion order: the newest row wins

listed = [(repo, row["note"]) for repo, b in census["unverified"].items() for row in b["rows"]]
by_note = {(r["repo"], r["note"]): r for r in last.values()}
missing = [u for u in listed if u not in by_note]

out = []
w = out.append
total = len(listed)
passed = sum(1 for r in last.values() if r.get("verdict") == "pass")
failed = sum(1 for r in last.values() if r.get("verdict") == "fail")
errored = sum(1 for r in last.values() if r.get("status") == "error")
w("# SEL-089: the recorded verdict of every design note and addendum the census listed as unverified")
w("")
w(f"**Census:** `docs/evidence/sel089/census.json`, `scripts/sel084/census.py ../../../..` at launch: {total} notes "
  f"with no passing verdict for their current bytes. **Run:** `scripts/sel089/verify_all.py`, one recorded "
  f"`seldon prior-art verify` per note in the note's own repository (AD-036-R10, R11, R37); each row of "
  f"`verify_checkpoint.jsonl` carries the ledger event id and the commit. **No verdict was waived.**")
w("")
w(f"**Outcome:** {passed} PASS, {failed} FAIL, {errored} ended in errors, {len(missing)} not run.")
w("")
w("| repository | listed | pass | fail | error |")
w("|---|---|---|---|---|")
for repo, b in census["unverified"].items():
    rs = [by_note.get((repo, x["note"])) for x in b["rows"]]
    if not rs:
        continue
    w(f"| {repo} | {len(rs)} | {sum(1 for r in rs if r and r.get('verdict') == 'pass')} | "
      f"{sum(1 for r in rs if r and r.get('verdict') == 'fail')} | "
      f"{sum(1 for r in rs if r and r.get('status') == 'error')} |")
w("")
for repo, b in census["unverified"].items():
    if not b["rows"]:
        continue
    w(f"## {repo}")
    w("")
    rs = [(x["note"], by_note.get((repo, x["note"]))) for x in b["rows"]]
    passes = [(n, r) for n, r in rs if r and r.get("verdict") == "pass"]
    fails = [(n, r) for n, r in rs if r and r.get("verdict") == "fail"]
    errs = [(n, r) for n, r in rs if r and r.get("status") == "error"]
    w(f"### Pass ({len(passes)})")
    w("")
    for n, r in passes:
        w(f"- `{n}` (sha256 `{r['sha256'][:12]}`, event `{r.get('event_id')}`)")
    w("")
    w(f"### Fail ({len(fails)})")
    w("")
    for n, r in fails:
        w(f"- `{n}` (sha256 `{r['sha256'][:12]}`, event `{r.get('event_id')}`):")
        for p in r.get("problems") or []:
            w(f"  - PROBLEM: {p}")
    w("")
    if errs:
        w(f"### Errors ({len(errs)})")
        w("")
        for n, r in errs:
            w(f"- `{n}`: {r.get('error')}")
        w("")
if missing:
    w("## Not run")
    w("")
    for repo, n in missing:
        w(f"- {repo}: `{n}`")
    w("")
print("\n".join(out))
