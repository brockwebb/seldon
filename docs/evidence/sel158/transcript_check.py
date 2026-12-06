"""SEL-158: the re-recorded serial transcript equals the pre-change one once SEL-158's additions are removed.

Usage (from the repository root):
    git show 741e3589:tests/fixtures/dispatch_serial_transcript.txt > /tmp/before.txt
    python docs/evidence/sel158/transcript_check.py /tmp/before.txt tests/fixtures/dispatch_serial_transcript.txt

Removed before comparing: the spend controls' rows of `limits_tried` (`spend_ceiling` before, `band` and the
`spend_look` admit row after), every `"spend": {...}` key of `dispatch_finished`, and the numbers of `<HEX-n>` tokens
(`normalize` numbers them by first appearance, so one more HEX value in an earlier row renumbers every later one).
Prints True when equal.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROW = r'\{(?:"admit": true, )?"limit": "(?:spend_ceiling|band|spend_look)"[^{}]*\{[^{}]*\}\}, '


def norm(text: str) -> str:
    text = re.sub(r"<HEX-\d+>", "<HEX>", text)
    text = re.sub(r'"spend": \{[^{}]*\}, ', "", text)
    text = re.sub(r', "spend": \{[^{}]*\}', "", text)
    return re.sub(ROW, "", text)


if __name__ == "__main__":
    before, after = (Path(a).read_text(encoding="utf-8") for a in sys.argv[1:3])
    print(norm(before) == norm(after))
