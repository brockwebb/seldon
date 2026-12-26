"""SEL-320: the re-recorded serial transcript equals the one before it once exactly the guard's default is removed.

    python docs/evidence/shared_secrets_folder/transcript_check.py <fixture before> <fixture after>

Before: `git show 4a8d9891:tests/fixtures/dispatch_serial_transcript.txt`. Removed from the new one: each
` --deny-path <folder>` on a launch line, the folder in the controls' `deny_paths`, and the `guard` rows of `limits_tried`.
HEX and UUID tokens are read without their numbers. A planted change to one kept outcome must read unequal."""
import re
import sys
from pathlib import Path

FOLDER = "/nonexistent/seldon-guarded"


def plain(text: str) -> str:
    return re.sub(r"<(HEX|UUID)-\d+>", r"<\1>", text)


def rows_out(line: str) -> tuple:
    """A `limits_tried` line without its `guard` rows. The tokens are not JSON, so the rows are cut at their own start."""
    head, sep, rest = line.partition('"rows": [')
    body, end, tail = rest.rpartition('], "spec": ')
    parts = re.split(r', (?=\{(?:"admit": (?:true|false), )?(?:"[a-z_]+": [^{}\[\]]*?, )*?"limit": ")', body)
    kept = [x for x in parts if '"limit": "guard"' not in x]
    return head + sep + ", ".join(kept) + end + tail, len(parts) - len(kept)


def strip(text: str) -> tuple:
    text, flags = re.subn(rf" --deny-path {re.escape(FOLDER)}(?![\w/])", "", text)
    text, spec = re.subn(rf'"deny_paths": \["{re.escape(FOLDER)}"\]', '"deny_paths": []', text)
    rows, out = 0, []
    for line in text.split("\n"):
        if '"event_type": "limits_tried"' in line:
            line, n = rows_out(line)
            rows += n
        out.append(line)
    return plain("\n".join(out)), (flags, spec, rows)


old, new = (Path(a).read_text(encoding="utf-8") for a in sys.argv[1:3])
got, counts = strip(new)
planted, _ = strip(new.replace('"outcome": "merged"', '"outcome": "mergex"', 1))
equal, control = got == plain(old), planted != plain(old)
print(f"removed (flags, spec lists, guard rows): {counts}\nequal once removed: {equal}\nplanted control reads unequal: {control}")
sys.exit(0 if equal and control else 1)
