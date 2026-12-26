"""SEL-184 (AD-041-R3, plan item 1): the controls' planted probe is called through the sessions port, and the port's
stand-in gives the real probe's result.

The contract test (SWE ch. 13: a fake owned beside the real thing, both under the same tests) runs the scaffold's launch
line through the real adapter (`controls.try_limits`, one `python -P -m seldon dispatch tool-gate` child per plant) and
through the stand-in (the same plants handed to the same tool gate in process), and asserts the whole result is the
same: every row, its refusal, its exit code and its output, the fingerprint, `ok` and `retry`. Two launch lines are
tried: the scaffold's own (the guard's default folder, one of this file's own: SEL-320) and the scaffold with a guarded
secrets directory beside it, because whole-pass tests run both.

The other tests pin the wiring of the seam: the scaffold installs the stand-in unless a test asks for the real probe,
a hook line the stand-in does not own goes to a real child, and nothing in production installs the stand-in (R8:
production behaviour does not change).
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.core import controls as CT
from seldon.core import dispatch as D
from seldon.core import sessions_port as SP
from tests.dispatch_scaffold import SELDON_REPO, make_project


@pytest.fixture(autouse=True)
def _one_default_folder(tmp_path, monkeypatch):
    defaults = tmp_path / "guard_defaults.yaml"
    defaults.write_text(f"deny_paths: [{tmp_path / 'shared'}]\n", encoding="utf-8")
    monkeypatch.setattr(CT, "GUARD_DEFAULTS_FILE", defaults)


def _spec(p: Path) -> tuple:
    return S._limits_spec(p, D.load_dispatch_config(p))


@pytest.mark.parametrize("guarded", [False, True], ids=["scaffold_launch_line", "scaffold_with_a_guarded_directory"])
def test_the_stand_in_gives_the_real_probes_result_for_the_scaffolds_launch_line(tmp_path, guarded):
    extra = {"hive": {"secrets_dir": str(tmp_path / "secrets")}} if guarded else None
    p = make_project(tmp_path, dispatch_extra=extra, real_probe=True)
    spec, scfg = _spec(p)
    assert len(spec["deny_paths"]) == 1 + guarded, spec
    real = SP.REAL.try_limits(spec, scfg, p)
    stand_in = SP.STAND_IN.try_limits(spec, scfg, p)
    assert real["ok"] is True and real["rows"], real
    assert stand_in == real


def test_a_hook_line_the_stand_in_does_not_own_goes_to_a_real_child(tmp_path):
    """A release's line (`env PYTHONPATH=...`) or a foreign command is not this interpreter's tool gate: the stand-in
    hands it to a real child, so a broken launch line still fails its controls under the stand-in."""
    spec = CT.limits_spec("true", [], {"spend_ceiling_factor": 1.2})
    scfg = {"spend_ceiling_factor": 1.2, **_spec(make_project(tmp_path, real_probe=True))[1]}
    real = SP.REAL.try_limits(spec, scfg, tmp_path)
    stand_in = SP.STAND_IN.try_limits(spec, scfg, tmp_path)
    assert real["ok"] is False and real["failed"], "`true` lets every refused network plant through"
    assert stand_in == real


def test_the_scaffold_installs_the_stand_in_unless_a_test_asks_for_the_real_probe(tmp_path):
    assert SP.for_project(make_project(tmp_path / "a")) is SP.STAND_IN
    assert SP.for_project(make_project(tmp_path / "b", real_probe=True)) is SP.REAL
    assert SP.for_project(tmp_path / "never_built") is SP.REAL


def test_nothing_in_production_installs_the_stand_in():
    """R8: only tests call `use_stand_in`; a pass in production always reaches the real probe."""
    callers = sorted(str(f.relative_to(SELDON_REPO)) for f in (SELDON_REPO / "seldon").rglob("*.py")
                     if re.search(r"\buse_stand_in\(", f.read_text(encoding="utf-8"))
                     and f.name != "sessions_port.py")
    assert callers == []
