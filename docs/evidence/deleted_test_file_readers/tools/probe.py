"""SEL-264 Part A step 5: factory's FAC-463 probe shape (`docs/evidence/fac463/tools/plan_deleted_test.py` in factory)
in seldon terms. Plants a project whose `coverage_map.source_readers` names a test file by a glob (factory's
`tests/test_fac119.py` entry over `tests/test_fac96_*`), a declaration check that reads every glob
(`tests/test_coverage_map.py`, factory's `test_factory_code_selection_coverage_map.py`) and a test file that imports the
one deleted (factory's `test_fac119.py` line 32); a branch deletes it; prints the plan `gate_plan.plan` makes, with the
seldon this is run from.

Usage: python docs/evidence/deleted_test_file_readers/tools/probe.py   (no network, no Neo4j; a temporary git repo)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR

PYTEST = f"{sys.executable} -m pytest -q -p no:cacheprovider -o addopts="
DELETED = "tests/test_fac96_protected_and_governed_paths.py"
FILES = {
    "pkg/__init__.py": "",
    "pkg/mod.py": "def alpha():\n    return 1\n",
    DELETED: "PROTECTED = ['a']\n\n\ndef test_fac96():\n    assert PROTECTED\n",
    "tests/test_fac119.py": ("from test_fac96_protected_and_governed_paths import PROTECTED\n\n\n"
                             "def test_fac119():\n    assert PROTECTED\n"),
    "tests/test_coverage_map.py": "def test_every_glob_matches():\n    assert True\n",
    "tests/test_alpha.py": "from pkg.mod import alpha\n\n\ndef test_alpha():\n    assert alpha() == 1\n",
    ".gitignore": "__pycache__/\n",
}
#: Factory's declaration forms: `test_fac119.py` by a glob over test_fac96, and the declaration check over
#: `tests/*.py` (as SEL-259's `factory_probe.txt` read factory's entry for it).
READERS = {"tests/test_fac119.py": ["tests/test_fac96_*.py"], "tests/test_coverage_map.py": ["tests/*.py"]}
TABLE = "reach/table.json.gz"
T0 = 1_780_000_000


def git(cwd: Path, *args: str, when: int | None = None) -> str:
    env = dict(os.environ)
    if when is not None:
        env.update(GIT_COMMITTER_DATE=f"@{when} +0000", GIT_AUTHOR_DATE=f"@{when} +0000")
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=env)
    if r.returncode != 0:
        raise SystemExit(f"git {args} failed: {r.stderr}")
    return r.stdout.strip()


def main() -> int:
    with tempfile.TemporaryDirectory() as d:
        r = Path(d) / "repo"
        r.mkdir()
        git(r, "init", "-q", "-b", "main")
        git(r, "config", "user.email", "t@t")
        git(r, "config", "user.name", "t")
        for rel, text in FILES.items():
            (r / rel).parent.mkdir(parents=True, exist_ok=True)
            (r / rel).write_text(text, encoding="utf-8")
        git(r, "add", "-A")
        git(r, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", "code", when=T0)
        units = {f: {"reach": {}, "seconds": 1.0} for f in FILES if f.startswith("tests/")}
        GR.write_table(r / TABLE, commit=git(r, "rev-parse", "HEAD"), recorder="probe", copies={},
                       code_roots=["pkg"], test_roots=["tests"], units=units, source="SEL-264 probe")
        git(r, "add", "-A")
        git(r, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", "table", when=T0 + 60)
        git(r, "checkout", "-q", "-b", "feat")
        git(r, "rm", "-q", DELETED)
        git(r, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", "delete", when=T0 + 120)
        cfg = GP.load_gate_config({"slices": [{"name": "documents", "paths": ["docs/**"], "tests": "none"}],
                                   "test_command": f"{PYTEST} {{tests}}",
                                   "coverage_map": {"table": TABLE, "copies": {}, "forced": [],
                                                    "source_readers": READERS, "max_age_s": 2 * 86400}},
                                  f"{PYTEST} tests")
        p = GP.plan(r, cfg, base="main", gate_command=f"{PYTEST} tests", events=[], branch="feat")
        keep = {k: p.get(k) for k in ("changed", "tier", "reason", "files_selected", "tests", "always",
                                      "deleted_tests")}
        keep["reach_paths"] = (p.get("reach") or {}).get("paths")
        print(f"seldon: {Path(GP.__file__).resolve()}")
        print(json.dumps(keep, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
