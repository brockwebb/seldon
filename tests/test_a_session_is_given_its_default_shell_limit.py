"""SEL-353: a dispatched session's shell calls get the default time limit the project declares.

`docs/evidence/shell_limit/decision.md`. A shell call that names no limit stops at the CLI's default of two minutes;
`dispatch.session_shell_timeout_s` raises it through `BASH_DEFAULT_TIMEOUT_MS`. Unset, nothing changes, and a value in
the operator's own environment stands.

Scratch projects only: no database, no model call. The session is a small program that prints its environment.
"""
from __future__ import annotations

import inspect
import sys
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch as S
from seldon.commands import dispatch_ooda as OODA
from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D

KEY = "session_shell_timeout_s"
ENV = "BASH_DEFAULT_TIMEOUT_MS"
_PRINT = f"import os, sys; open(sys.argv[1], 'w').write(os.environ.get('{ENV}', 'unset'))"


def _config(tmp_path: Path, **extra) -> dict:
    return D.load_dispatch_config(tmp_path, {"dispatch": {
        "enabled": True, "branch": "main", "standing_band_ref": "controls.yaml#spend.daily_tokens",
        "poll_interval_s": 300, "permission_mode": "bypassPermissions", "stop_file": ".seldon/DISPATCH_STOP",
        "log_dir": "logs/dispatch", "lease_file": ".seldon/dispatch.lock", **extra}})


def _limit_in_session(tmp_path: Path, monkeypatch, cfg: dict) -> str:
    monkeypatch.setattr(S, "_read_egress", lambda *a, **k: [])
    out = tmp_path / "limit.txt"
    code = S._run([sys.executable, "-c", _PRINT, str(out)], tmp_path, tmp_path / "session.log", "child-sel353",
                  extra_env=S._worktree_env(tmp_path, {"env": {}}, cfg))
    assert code == 0
    return out.read_text(encoding="utf-8")


def test_a_declared_limit_reaches_the_session_in_milliseconds(tmp_path, monkeypatch):
    monkeypatch.delenv(ENV, raising=False)
    assert _limit_in_session(tmp_path, monkeypatch, _config(tmp_path, **{KEY: 300})) == "300000"


def test_a_declared_limit_stands_over_the_operators_own(tmp_path, monkeypatch):
    monkeypatch.setenv(ENV, "45000")
    assert _limit_in_session(tmp_path, monkeypatch, _config(tmp_path, **{KEY: 300})) == "300000"


@pytest.mark.parametrize("own, seen", [(None, "unset"), ("45000", "45000")])
def test_an_undeclared_limit_changes_nothing(tmp_path, monkeypatch, own, seen):
    if own is None:
        monkeypatch.delenv(ENV, raising=False)
    else:
        monkeypatch.setenv(ENV, own)
    assert _limit_in_session(tmp_path, monkeypatch, _config(tmp_path)) == seen


@pytest.mark.parametrize("value", [0, -5, 1.5, "300", True, [300], 601])
def test_a_limit_the_cli_could_not_honour_refuses_at_load(tmp_path, value):
    """601: over the CLI's own ten-minute maximum, which this key does not raise."""
    with pytest.raises(D.DispatchConfigError, match=f"dispatch.{KEY}"):
        _config(tmp_path, **{KEY: value})


def test_the_maximum_itself_is_accepted(tmp_path):
    assert _config(tmp_path, **{KEY: 600})[KEY] == 600


def test_every_launcher_builds_its_environment_where_the_limit_is_laid():
    """The serial pass, the worktree supervisor and the OODA session; driving one needs a claimed task and a database."""
    for module in (S, W, OODA):
        assert "_worktree_env(project_dir, spec, cfg)" in inspect.getsource(module), module.__name__


def test_seldons_own_sessions_get_five_minutes():
    root = Path(__file__).resolve().parents[1]
    cfg = D.load_dispatch_config(root, yaml.safe_load((root / "seldon.yaml").read_text(encoding="utf-8")))
    assert cfg[KEY] == 300
