"""SEL-170: the re-recorded serial transcript equals the pre-change one once SEL-170's additions are removed.

Usage (from the repository root), with the fixture as it stood before this task copied aside first:
    python docs/evidence/sel170/transcript_check.py /tmp/before.txt tests/fixtures/dispatch_serial_transcript.txt

Removed before comparing: the spend controls' rows of `limits_tried` (SEL-158's `band` stop row and `spend_look`
before; SEL-170's `band` admit row, `spend_kill`, `spend_kill_under`, `spend_kill_off` and `spend_look` after), the
`spend_kill_multiple` key the controls' fingerprint now carries, the empty `checks_unrunnable`,
`parts_with_no_check_run` (SEL-167) and `failed_files` (SEL-163) keys main added after SEL-158's re-record (the base
fixture lacks them, and the test is red on the base for that), and the numbers of
`<HEX-n>` tokens (`normalize` numbers them by first appearance, so one more HEX value in an earlier row renumbers every
later one). Prints True when equal; a planted rename of one kept row prints False (`--plant`).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SPEND_LIMITS = ("band", "spend_look", "spend_kill", "spend_kill_under", "spend_kill_off")


def _drop_spend_rows(line: str) -> str:
    """The line with every spend control's row removed from its `"rows": [...]` list, parsed as JSON (the HEX tokens
    are quoted first, so the list parses)."""
    key = '"rows": ['
    i = line.find(key)
    if i < 0:
        return line
    start = i + len('"rows": ')
    try:
        rows, end = json.JSONDecoder().raw_decode(line, start)
    except ValueError:
        return line
    kept = [r for r in rows if not (isinstance(r, dict) and r.get("limit") in SPEND_LIMITS)]
    return line[:start] + json.dumps(kept, sort_keys=True) + line[end:]


def norm(text: str) -> str:
    out = []
    for line in text.splitlines():
        line = re.sub(r"<HEX-\d+>", '"<HEX>"', line)
        line = re.sub(r', "spend_kill_multiple": (null|[0-9.]+)', "", line)
        # Keys main added after SEL-158's re-record, which the base fixture lacks (the base run of this test is red
        # on them): SEL-167's finish fields and SEL-163's gate `failed_files`.
        line = re.sub(r'"(checks_unrunnable|parts_with_no_check_run|failed_files)": \[\], ', "", line)
        line = re.sub(r', "(checks_unrunnable|parts_with_no_check_run|failed_files)": \[\]', "", line)
        out.append(_drop_spend_rows(line))
    return "\n".join(out)


if __name__ == "__main__":
    before, after = (Path(a).read_text(encoding="utf-8") for a in sys.argv[1:3])
    if "--plant" in sys.argv:
        after = after.replace('"limit": "network"', '"limit": "netwerk"', 1)
    print(norm(before) == norm(after))
