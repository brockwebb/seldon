"""No unused import, undefined name or other pyflakes message in `seldon/` (REVIEW-005 F-09, Issue c437c223; SEL-081).

SEL-381 moved this check here from `tests/test_sel081_store_lock_and_reconcile.py`, asserting the same. It stands alone
because any change to a module of `seldon/` can break it and it takes seconds: `dispatch.gate.budget.must_run` in
`seldon.yaml` puts it early in the budget of every gate whose change touches one (AD-034 ADDENDUM 70). A line marked
`# noqa: <code>` is excused, as flake8 does. Needs no Neo4j.
"""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SELDON_PKG = ROOT / "seldon"

#: flake8's codes for the pyflakes messages (flake8's `plugins/pyflakes.py` FLAKE8_PYFLAKES_CODES), for honouring a
#: `# noqa: <code>` on the reported line as flake8 does. A message class not listed here cannot be excused.
FLAKE8_CODES = {
    "UnusedImport": "F401", "ImportShadowedByLoopVar": "F402", "ImportStarUsed": "F403", "LateFutureImport": "F404",
    "ImportStarUsage": "F405", "ImportStarNotPermitted": "F406", "FutureFeatureNotDefined": "F407",
    "UndefinedName": "F821", "UndefinedExport": "F822", "UndefinedLocal": "F823", "DuplicateArgument": "F831",
    "RedefinedWhileUnused": "F811", "UnusedVariable": "F841", "UnusedAnnotation": "F842",
    "FStringMissingPlaceholders": "F541", "IsLiteral": "F632", "MultiValueRepeatedKeyLiteral": "F601",
}


def _excused(line: str, message) -> bool:
    code = FLAKE8_CODES.get(type(message).__name__)
    if code is None or "# noqa" not in line:
        return False
    tail = line.split("# noqa", 1)[1]
    return not tail.startswith(":") or code in tail


def test_no_pyflakes_message_in_the_package():
    """Every pyflakes message over `seldon/`, not F811 alone (SEL-077's test): REVIEW-005 F-09 found unused imports,
    an undefined name (`mcp_server.py`'s `Optional`, harmless only because annotations are lazy) and placeholder-less
    f-strings that F811 does not see. Line length is not gated: the project declares no limit (no `[tool.*]` line
    length in pyproject.toml), and the two lines F-09 named were wrapped by hand."""
    from pyflakes import checker

    found = []
    for path in sorted(SELDON_PKG.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines()
        for m in checker.Checker(ast.parse(text, filename=str(path)), filename=str(path)).messages:
            if _excused(lines[m.lineno - 1], m):
                continue
            found.append(f"{path.relative_to(ROOT)}:{m.lineno}: {m.message % m.message_args}")
    assert found == []
