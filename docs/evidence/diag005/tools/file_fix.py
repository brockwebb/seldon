"""DIAG-005: lint one fix draft in memory with factory's own functions (nothing written), and with `--file` file it
into the named repository's primary checkout with `seldon cc file` (the one writing step this diagnosis is allowed
outside its own branch). Prints the lint, and the command's output and exit code.

usage: file_fix.py <draft> <repository name> [--file]
"""
import json
import subprocess
import sys
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
sys.path.insert(0, str(FACTORY / "scripts"))
import failure_classes as fc  # noqa: E402
import touches_lint  # noqa: E402

draft, repo = Path(sys.argv[1]), Path("/Users/brock/GitHub") / sys.argv[2]
text = draft.read_text()
found = touches_lint.findings(text, repo)
parsed = fc.parse_line(text)
print(f"touches_lint findings: {len(found)}")
for f in found:
    print("  ", f)
print("failure_classes.parse_line:", json.dumps(parsed, sort_keys=True)[:1200] if parsed else parsed)
long = [n for n, l in enumerate(text.splitlines(), 1) if len(l) > 120 and not l.startswith("**") and "check:" not in l
        and not l.startswith("# ")]
print(f"body lines over 120 characters: {long}")
if "--file" not in sys.argv:
    sys.exit(0)
if found or not parsed or not parsed.get("cause_record"):
    sys.exit(f"not filed: lint findings {found}; parse_line {parsed}")
r = subprocess.run(["seldon", "cc", "file", "--project", str(repo), "--content-file", str(draft)],
                   cwd=repo, capture_output=True, text=True, timeout=900)
print(r.stdout[-3500:])
print("[stderr]", r.stderr[-2500:])
print("EXIT", r.returncode)
