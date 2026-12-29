"""SEL-363: the re-recorded serial transcript equals the one before it once the two finishes' `tests_removed_unsaid` and the
merge's `merged_onto` are removed, HEX tokens read without their numbers (`merged_onto` holds a sha, so later ones move up).

Usage: python docs/evidence/deleted_tests/transcript_check.py <pre-change fixture> <re-recorded fixture>
The pre-change fixture is `git show 239ef318:tests/fixtures/dispatch_serial_transcript.txt`."""
import re
import sys
from pathlib import Path

old, new = (Path(a).read_text(encoding="utf-8") for a in sys.argv[1:3])


def bare(text):
    text, a = re.subn(r', "tests_removed_unsaid": \[\]|"tests_removed_unsaid": \[\], ', "", text)
    text, b = re.subn(r'"merged_onto": "<HEX-\d+>", ', "", text)
    return re.sub(r"<HEX-\d+>", "<HEX>", text), (a, b)


(was, _), (now, removed) = bare(old), bare(new)
control = bare(new.replace('"outcome": "merged"', '"outcome": "mergex"', 1))[0] != was
print(f"keys removed: {removed}\nequal once removed: {was == now}\nplanted control reads unequal: {control}")
sys.exit(0 if removed == (2, 1) and was == now and control else 1)
