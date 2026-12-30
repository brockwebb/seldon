"""SEL-367 (AD-034-R82): a dispatched session loads the plugins its project declares, and a finish says what else loaded.

`docs/evidence/declared_plugins/readings.md`. The vendor has no "only these" form, so the launch turns off by name every
plugin the CLI lists that `dispatch.session_plugins` does not name; the finish compares the session's start record with
the list, which is how a plugin that arrived in between is seen.

Scratch projects only: no database, no model call. The CLI is a small program that prints a plugin list.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch as S
from seldon.core import dispatch as D
from seldon.core.events import read_events

KEEP = "superpowers@claude-plugins-official"
HIS_OWN = "qodo@claude-plugins-official"
SYNCED = "claude-context-optimizer@synced"
OFF_ALREADY = "greptile@claude-plugins-official"
BUILTIN = "cc-plugin-privacy@builtin"
CHILD = "child-sel367"
LISTED = [{"id": KEEP, "enabled": True}, {"id": HIS_OWN, "enabled": True}, {"id": SYNCED, "enabled": True},
          {"id": OFF_ALREADY, "enabled": False}, {"id": BUILTIN, "enabled": True}]


def _config(tmp_path: Path, **extra) -> dict:
    return D.load_dispatch_config(tmp_path, {"dispatch": {
        "enabled": True, "branch": "main", "standing_band_ref": "controls.yaml#spend.daily_tokens",
        "poll_interval_s": 300, "permission_mode": "bypassPermissions", "stop_file": ".seldon/DISPATCH_STOP",
        "log_dir": "logs/dispatch", "lease_file": ".seldon/dispatch.lock", **extra}})


def _cli(tmp_path: Path, printed: str, code: int = 0) -> str:
    """A CLI that answers `plugin list --json` with `printed` and nothing else."""
    out = tmp_path / "printed.txt"
    out.write_text(printed, encoding="utf-8")
    cli = tmp_path / "claude"
    cli.write_text(f"#!{sys.executable}\nimport sys\nif sys.argv[1:] != ['plugin', 'list', '--json']: sys.exit(9)\n"
                   f"print(open({str(out)!r}).read())\nsys.exit({code})\n", encoding="utf-8")
    cli.chmod(0o755)
    return str(cli)


def _settings(cfg: dict, cli: str) -> dict:
    spec = {"cli_path": cli, "args": ["--model", "m", "--settings", '{"switchModelsOnFlag":false}']}
    cmd = S._launch_cmd(cfg, "p", spec, worktree=True, settings={"worktree": {"baseRef": "head"}})
    assert cmd.count("--settings") == 1
    return json.loads(cmd[cmd.index("--settings") + 1])


# ------------------------------------------------------------------------------------------------ the launch

def test_the_launch_turns_off_every_listed_plugin_the_project_does_not_name(tmp_path):
    got = _settings(_config(tmp_path, session_plugins=[KEEP]), _cli(tmp_path, json.dumps(LISTED)))
    assert got["enabledPlugins"] == {KEEP: True, HIS_OWN: False, SYNCED: False, OFF_ALREADY: False}
    assert got["switchModelsOnFlag"] is False and got["worktree"] == {"baseRef": "head"}


def test_a_named_plugin_that_is_not_installed_is_not_asked_for(tmp_path):
    """`true` for a plugin that is not on disk is a request to fetch it, which would change the operator's own plugins."""
    got = _settings(_config(tmp_path, session_plugins=[KEEP, "absent@synced"]), _cli(tmp_path, json.dumps(LISTED)))
    assert "absent@synced" not in got["enabledPlugins"]


def test_a_named_plugin_the_operator_turned_off_stays_off(tmp_path):
    """REVIEW-030 F-02: the project's list says what a session may load; it does not undo his own switch."""
    got = _settings(_config(tmp_path, session_plugins=[KEEP, OFF_ALREADY]), _cli(tmp_path, json.dumps(LISTED)))
    assert got["enabledPlugins"] == {KEEP: True, HIS_OWN: False, SYNCED: False}


def test_an_empty_list_turns_off_everything_but_the_clis_own(tmp_path):
    got = _settings(_config(tmp_path, session_plugins=[]), _cli(tmp_path, json.dumps(LISTED)))
    assert got["enabledPlugins"] == {KEEP: False, HIS_OWN: False, SYNCED: False, OFF_ALREADY: False}


def test_without_the_keys_nothing_changes_and_the_cli_is_not_asked(tmp_path):
    got = _settings(_config(tmp_path), "/no/such/claude")
    assert got == {"switchModelsOnFlag": False, "worktree": {"baseRef": "head"}}


@pytest.mark.parametrize("printed, code", [("not json", 0), ("{}", 0), (json.dumps(LISTED), 3)])
def test_a_plugin_list_that_cannot_be_read_launches_as_before_and_is_said(tmp_path, capsys, printed, code):
    got = _settings(_config(tmp_path, session_plugins=[KEEP]), _cli(tmp_path, printed, code))
    assert "enabledPlugins" not in got
    assert "plugins" in capsys.readouterr().err


def test_a_cli_that_cannot_start_launches_as_before_and_is_said(tmp_path, capsys):
    assert "enabledPlugins" not in _settings(_config(tmp_path, session_plugins=[KEEP]), "/no/such/claude")
    assert "plugins" in capsys.readouterr().err


@pytest.mark.parametrize("value, off", [(False, True), (True, False)])
def test_the_accounts_servers_are_left_out_only_when_the_project_says_so(tmp_path, value, off):
    got = _settings(_config(tmp_path, session_account_servers=value), "/no/such/claude")
    assert got.get("disableClaudeAiConnectors", False) is off


# ------------------------------------------------------------------------------------------------ the file is loaded

@pytest.mark.parametrize("value", ["superpowers@synced", ["superpowers"], ["@synced"], ["a b@synced"], [3], None,
                                   [KEEP, KEEP], [KEEP, "superpowers@synced"], [BUILTIN]])
def test_a_list_that_cannot_be_honoured_refuses_at_load(tmp_path, value):
    """Two of one name: the CLI loads one of them. `@builtin`: the CLI's own, which no launch turns off."""
    with pytest.raises(D.DispatchConfigError, match="dispatch.session_plugins"):
        _config(tmp_path, session_plugins=value)


@pytest.mark.parametrize("value", ["off", 0, None, []])
def test_an_account_servers_value_that_is_not_yes_or_no_refuses_at_load(tmp_path, value):
    with pytest.raises(D.DispatchConfigError, match="dispatch.session_account_servers"):
        _config(tmp_path, session_account_servers=value)


# ------------------------------------------------------------------------------------------------ the finish

def _init(plugins, servers=()) -> str:
    return json.dumps({"type": "system", "subtype": "init", "cwd": "/w", "plugins": [
        {"name": p.split("@")[0], "path": "/p", "source": p} for p in plugins],
        "mcp_servers": [{"name": n, "status": "connected", "source": s} for n, s in servers]})


def _finish(p: Path, cfg: dict | None, log: str | None, child: str = CHILD) -> dict:
    (p / "logs").mkdir(exist_ok=True)
    if log is not None:
        (p / "logs" / "t.log").write_text(log, encoding="utf-8")
    S._emit(p, None, D.EVENT_LAUNCHED, {"task_id": "t-1", "child_session_id": child,
                                        **(S.LOADS.launch_fields(cfg) if cfg else {})})
    S._emit(p, None, D.EVENT_FINISHED, {"task_id": "t-1", "child_session_id": child, "outcome": "done",
                                        "log_path": "logs/t.log"})
    return [e for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED][-1]["payload"]


HEAD = "=== 2026-12-30T10:00:00Z | dispatch | claude -p x\n"


def test_the_finish_names_what_loaded_undeclared_and_what_was_declared_and_did_not(tmp_path, capsys):
    cfg = _config(tmp_path, session_plugins=[KEEP, "short-form-reports@synced"], session_account_servers=False)
    p = _finish(tmp_path, cfg, HEAD + _init([KEEP, "new-one@synced", BUILTIN], [
        ("context-manager", "user"), ("claude.ai Claude Docs", "claudeai")]) + "\n")
    assert p["session_loads"] == {"plugins_undeclared": ["new-one@synced"],
                                  "plugins_missing": ["short-form-reports@synced"],
                                  "account_servers_undeclared": ["claude.ai Claude Docs"]}
    assert p["outcome"] == "done"
    assert "new-one@synced" in capsys.readouterr().err


def test_a_session_that_loaded_only_what_is_declared_says_so_with_empty_lists(tmp_path):
    p = _finish(tmp_path, _config(tmp_path, session_plugins=[KEEP]), HEAD + _init([KEEP, BUILTIN], [
        ("claude.ai Claude Docs", "claudeai")]) + "\n")
    assert p["session_loads"] == {"plugins_undeclared": [], "plugins_missing": []}


def test_a_finish_of_a_launch_that_declared_nothing_carries_nothing(tmp_path):
    """Also the launch made before the key was merged: the list it is held to is the one it was launched with."""
    assert "session_loads" not in _finish(tmp_path, None, HEAD + _init([SYNCED]) + "\n")


def test_the_reading_is_of_the_last_launch_in_the_log(tmp_path):
    log = HEAD + _init([SYNCED]) + "\n" + HEAD + _init([KEEP]) + "\n"
    p = _finish(tmp_path, _config(tmp_path, session_plugins=[KEEP]), log)
    assert p["session_loads"]["plugins_undeclared"] == []


@pytest.mark.parametrize("log", [None, HEAD + _init([KEEP]) + "\n" + HEAD + "claude: it did not start\n"])
def test_a_session_with_no_start_record_is_written_as_not_read(tmp_path, log):
    p = _finish(tmp_path, _config(tmp_path, session_plugins=[KEEP]), log)
    assert p["session_loads"] is None and p["session_loads_error"]


# ------------------------------------------------------------------------------------------------ seldon's own

def test_seldons_own_sessions_declare_their_plugins_and_no_account_server():
    root = Path(__file__).resolve().parents[1]
    cfg = D.load_dispatch_config(root, yaml.safe_load((root / "seldon.yaml").read_text(encoding="utf-8")))
    assert {"fixing-a-fault@synced", "short-form-reports@synced"} <= set(cfg["session_plugins"])
    assert cfg["session_account_servers"] is False
