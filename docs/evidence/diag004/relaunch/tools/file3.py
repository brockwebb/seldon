"""DIAG-004 relaunch: file the third fix into seldon's primary checkout with `seldon cc file` (the one writing step
this diagnosis is allowed outside its own branch), after linting the draft in memory once more. Prints the command's
output and exit code."""
import subprocess
import sys
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
SELDON = Path("/Users/brock/GitHub/seldon")
sys.path.insert(0, str(FACTORY / "scripts"))
import failure_classes as fc  # noqa: E402
import touches_lint  # noqa: E402

draft = Path(sys.argv[1])
text = draft.read_text()
found = touches_lint.findings(text, SELDON)
parsed = fc.parse_line(text)
if found or not parsed or not parsed.get("cause_record"):
    sys.exit(f"not filed: lint findings {found}; parse_line {parsed}")
r = subprocess.run(["seldon", "cc", "file", "--project", str(SELDON), "--content-file", str(draft)],
                   cwd=SELDON, capture_output=True, text=True, timeout=900)
print(r.stdout[-3500:])
print("[stderr]", r.stderr[-2500:])
print("EXIT", r.returncode)
