"""SEL-281: each module of `seldon/commands/` can be the first one a process imports.

A scoped merge gate runs selected files (AD-034), so a test file may be the first to import any command module. An
import cycle that works only from one end then turns an innocent branch red.
"""
from __future__ import annotations

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
COMMANDS = ROOT / "seldon" / "commands"
MODULES = sorted("seldon.commands" if p.stem == "__init__" else f"seldon.commands.{p.stem}"
                 for p in COMMANDS.glob("*.py"))
#: How many fresh interpreters run at once: the imports are independent, and one after another they take 20 s.
WORKERS = 4
#: A bound on one import, so a hang fails by name. An import takes about half a second.
IMPORT_LIMIT_S = 120


def _import_first(module: str) -> tuple[int, str]:
    # `-c` puts the working directory first on sys.path, so the child imports this tree's seldon.
    code = f"import {module} as m; print(m.__file__)"
    try:
        r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True,
                           timeout=IMPORT_LIMIT_S)
    except subprocess.TimeoutExpired:
        return 1, f"import {module} did not end in {IMPORT_LIMIT_S} s"
    return r.returncode, r.stdout + r.stderr


@pytest.fixture(scope="module")
def imported() -> dict:
    with ThreadPoolExecutor(WORKERS) as pool:
        return dict(zip(MODULES, pool.map(_import_first, MODULES)))


@pytest.mark.parametrize("module", MODULES)
def test_a_command_module_can_be_imported_first(imported, module):
    code, output = imported[module]
    assert code == 0, f"{module} cannot be the first module imported:\n{output}"
    assert str(COMMANDS) in output, f"{module} was imported from another tree: {output}"
