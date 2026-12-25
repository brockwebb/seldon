"""SEL-302: the re-recorded serial transcript equals the one before it once SEL-302's additions are removed.

    git show 528a349b:tests/fixtures/dispatch_serial_transcript.txt > "$TMPDIR/before.txt"
    python docs/evidence/guard_signals/transcript_check.py "$TMPDIR/before.txt" tests/fixtures/dispatch_serial_transcript.txt

Removed before comparing: the launch line's one new sentence, the `signals` rows of `limits_tried`, and the numbers of
the `<HEX-n>` tokens (`normalize` numbers them by first appearance). Prints True when equal.
"""
import re
import sys
from pathlib import Path

SENTENCE = re.compile(r"Stop only what you started: .*? this session's own processes\. ".replace("'", "'(?:\\\\?\"'\\\\?\"')?"))

ROW = re.compile(r', \{(?:"admit": true, )?"exit": 0, "limit": "signals".*?"spelling": "\w+"\}')


def norm(text: str) -> str:
    return re.sub(r"<HEX-\d+>", "<HEX>", ROW.sub("", SENTENCE.sub("", text)))


if __name__ == "__main__":
    before, after = (norm(Path(a).read_text(encoding="utf-8")) for a in sys.argv[1:3])
    print(before == after)
    if before != after:
        for a, b in zip(before.splitlines(), after.splitlines()):
            if a != b:
                k = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                print(repr(a[max(0, k - 80):k + 120]), "\n->", repr(b[max(0, k - 80):k + 120]))
