#!/usr/bin/env python3
"""Lint a fix draft as factory's own readers will read it, then (with --file) file it with `seldon cc file`.

    file_fix.py <ABSOLUTE path of the draft> <repository's primary checkout> [--file] [--cause-open]

DIAG-005's `docs/evidence/diag005/tools/file_fix.py` with one case added. That tool refuses a draft whose
`**Failure class:**` line names no cause record, which is right for a fix. A task filed to FIND a cause says
`cause: not established` (factory FAC-318 Part A), and `failure_classes.parse_line` reads no record from such a line by
design. `--cause-open` admits exactly that case, and only when the draft carries a numbered step that states the line
again in its RESULT, which is the condition the diagnosis task sets for it.

Lint only (no --file) writes nothing anywhere. With --file the one write is `seldon cc file`, run with the target
repository as its working directory, which registers and commits the task there. Exit 0: linted (and filed); 1: not
filed, with the reason; 2: cannot run.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

FACTORY_SCRIPTS = Path("/Users/brock/GitHub/factory/scripts")
FILE_TIMEOUT_S = 900          # a registration under a loaded machine has taken minutes; this is a hang guard only
RESTATE_STEP = re.compile(r"^\d+\.\s.*failure-class line again", re.I | re.M)


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    if len(args) != 2 or flags - {"--file", "--cause-open"}:
        print(__doc__)
        return 2
    draft, repo = Path(args[0]), Path(args[1])
    if not draft.is_absolute() or not draft.is_file():
        print(f"cannot run: {draft} is not an absolute path of a file")
        return 2
    if not (repo / "cc_tasks").is_dir():
        print(f"cannot run: {repo} has no cc_tasks/")
        return 2
    sys.path.insert(0, str(FACTORY_SCRIPTS))
    import failure_classes as fc
    import touches_lint

    text = draft.read_text()
    found = touches_lint.findings(text, repo)
    parsed = fc.parse_line(text)
    print(f"touches_lint findings: {len(found)}")
    for f in found:
        print("  ", f)
    print("failure_classes.parse_line:", json.dumps(parsed, sort_keys=True)[:1500] if parsed else parsed)
    if found or not parsed:
        print(f"not filed: lint findings {found}; parse_line {parsed}")
        return 1
    if not parsed.get("cause_record"):
        open_cause = parsed["cause"].lower().startswith("not established")
        if not ("--cause-open" in flags and open_cause and RESTATE_STEP.search(text)):
            print("not filed: the line names no cause record, and it is not a `cause: not established` draft with a "
                  "numbered step that states the line again (or --cause-open was not given)")
            return 1
        print("cause: not established, with a numbered step that states the line again in the RESULT")
    if "--file" not in flags:
        return 0
    r = subprocess.run(["seldon", "cc", "file", "--project", str(repo), "--content-file", str(draft)],
                       cwd=repo, capture_output=True, text=True, timeout=FILE_TIMEOUT_S)
    print(r.stdout[-3500:])
    if r.returncode != 0:
        print(f"seldon cc file exited {r.returncode}: {r.stderr[-2500:]}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
