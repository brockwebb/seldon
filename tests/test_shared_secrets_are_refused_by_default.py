"""SEL-320 (filing 68103a00; AD-038-R44 as amended by ADDENDUM 36): the folders of shared secrets are refused to every
dispatched session, in every project, with nothing written in the project's `seldon.yaml`.

No test opens, lists or creates a real folder of the default. The guard decides from a call's text, so the shipped
default is read as text, and every test that needs a folder points the default at one of its own (`own_default`).
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from seldon.cli import main
from seldon.commands import dispatch as S
from seldon.core import controls as C
from seldon.core import dispatch as D
from seldon.core import sessions_port as SP
from seldon.core.events import read_events
from tests.dispatch_scaffold import SELDON_REPO, make_project

SHIPPED = ("~/.secrets", "~/.config/factory")


def _resolved(path) -> str:
    return str(Path(os.path.expanduser(str(path))).resolve())


@pytest.fixture
def own_default(tmp_path, monkeypatch):
    """Point the default at a folder of this test's own, which does not exist. Returns a setter for other lists."""
    def use(*paths):
        f = tmp_path / f"defaults{len(list(tmp_path.glob('defaults*')))}.yaml"
        f.write_text(yaml.safe_dump({"deny_paths": [str(p) for p in paths]}), encoding="utf-8")
        monkeypatch.setattr(C, "GUARD_DEFAULTS_FILE", f)
        return f
    use(tmp_path / "shared")
    return use


def _cfg(tmp_path, **extra):
    p = make_project(tmp_path, dispatch_extra=extra or None)
    return p, D.load_dispatch_config(p)


def _command(p, cfg) -> str:
    return S._session_settings(p, cfg)["hooks"]["PreToolUse"][0]["hooks"][0]["command"]


# ============================================================================ the default and the project's own list

def test_a_project_that_lists_nothing_refuses_the_shipped_folders(tmp_path):
    p, cfg = _cfg(tmp_path)
    assert "guard" not in yaml.safe_load((p / "seldon.yaml").read_text())["dispatch"]
    assert C.guard_paths(cfg) == [_resolved(x) for x in SHIPPED]
    for x in SHIPPED:
        assert f"--deny-path {_resolved(x)}" in _command(p, cfg)
        assert C.refusal({"tool_name": "Bash", "tool_input": {"command": f"cat {x}/a.env"}, "cwd": str(p)},
                         C.guard_paths(cfg))


def test_a_projects_own_list_adds_to_the_default(tmp_path, own_default):
    _, cfg = _cfg(tmp_path, guard={"deny_paths": [str(tmp_path / "check")]},
                  hive={"secrets_dir": str(tmp_path / "board")})
    assert C.guard_paths(cfg) == [_resolved(tmp_path / n) for n in ("shared", "check", "board")]


@pytest.mark.parametrize("guard", [{"deny_paths": []}, {}, None])
def test_an_empty_list_does_not_switch_the_default_off(tmp_path, own_default, guard):
    _, cfg = _cfg(tmp_path, guard=guard)
    assert C.guard_paths(cfg) == [_resolved(tmp_path / "shared")]


def test_a_project_that_repeats_a_default_changes_nothing(tmp_path, own_default):
    """Factory lists one of the folders today. Dropping the entry leaves the same limits, so nothing is tried again."""
    repeated, bare = tmp_path / "repeated", tmp_path / "bare"
    repeated.mkdir(), bare.mkdir()
    _, with_entry = _cfg(repeated, guard={"deny_paths": [str(tmp_path / "shared")]})
    _, without = _cfg(bare)
    assert C.guard_paths(with_entry) == C.guard_paths(without)


def test_the_folders_are_written_in_one_place():
    listed = yaml.safe_load(C.GUARD_DEFAULTS_FILE.read_text(encoding="utf-8"))["deny_paths"]
    assert listed == list(SHIPPED)
    code = {f: f.read_text(encoding="utf-8") for f in (SELDON_REPO / "seldon").rglob("*.py")}
    assert not [str(f) for f, text in code.items() for x in listed if x in text]


@pytest.mark.parametrize("body", ["deny_paths: []\n", "deny_paths: [relative/folder]\n", "[]\n", "deny_paths: 3\n",
                                  "deny_path: [/a]\n"])
def test_a_default_that_names_no_usable_folder_is_refused_at_load(tmp_path, own_default, body):
    own_default().write_text(body, encoding="utf-8")
    p = make_project(tmp_path)
    with pytest.raises(D.DispatchConfigError, match="guard"):
        D.load_dispatch_config(p)


def test_a_missing_default_file_is_refused_at_load(tmp_path, monkeypatch):
    p = make_project(tmp_path)
    monkeypatch.setattr(C, "GUARD_DEFAULTS_FILE", tmp_path / "absent.yaml")
    with pytest.raises(D.DispatchConfigError, match="absent.yaml"):
        D.load_dispatch_config(p)


# ============================================================================ the refusal's words

def _said(p, cfg, tool, **tool_input) -> str:
    """What the tool gate a session is launched with answers: a refusal's reason, or the empty string."""
    import shlex
    args = SP.own_tool_gate_args(shlex.split(_command(p, cfg)))
    r = CliRunner().invoke(main, ["dispatch", "tool-gate", *args], env={"SELDON_SESSION_ID": None}, input=json.dumps(
        {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input, "cwd": str(p)}))
    assert r.exit_code == 0, r.output
    return json.loads(r.output)["hookSpecificOutput"]["permissionDecisionReason"] if r.output.strip() else ""


def test_the_refusal_says_whether_the_default_or_the_project_named_the_folder(tmp_path, own_default):
    p, cfg = _cfg(tmp_path, guard={"deny_paths": [str(tmp_path / "check")]})
    default = _said(p, cfg, "Bash", command=f"cat {tmp_path}/shared/a")
    own = _said(p, cfg, "Bash", command=f"cat {tmp_path}/check/a")
    assert "in every project" in default and C.GUARD_DEFAULTS_FILE.name in default
    assert "dispatch.guard.deny_paths" not in default
    assert "dispatch.guard.deny_paths" in own and "in every project" not in own


def test_the_ways_the_refusal_gives_go_through(tmp_path):
    """Most refused calls only wrote about the folder (docs/evidence/shared_secrets_folder/replay.md), so the words give
    the way that works, and each way is tried here against the shipped folders."""
    p, cfg = _cfg(tmp_path)
    refused = _said(p, cfg, "Bash", command="cat > n.md <<'E'\nThe source is `~/.secrets/master.env`.\nE")
    for way in ("Write or Edit tool", "without its leading `~/`", "start it lower"):
        assert way in refused
    text = "The source is `~/.secrets/master.env`."
    assert _said(p, cfg, "Write", file_path=str(p / "n.md"), content=text) == ""
    assert _said(p, cfg, "Edit", file_path=str(p / "n.md"), old_string="x", new_string=text) == ""
    assert _said(p, cfg, "Bash", command=r"grep -rn '\.secrets' docs") == ""
    assert _said(p, cfg, "Grep", pattern=r"\.secrets", path=str(p)) == ""
    assert _said(p, cfg, "Grep", pattern="x", path="~") and _said(p, cfg, "Bash", command="find ~ -name x")


# ============================================================================ the planted requests (AD-038-R45)

def test_each_default_folder_is_tried_though_it_does_not_exist(tmp_path, own_default):
    own_default(tmp_path / "shared", tmp_path / "short")
    p, cfg = _cfg(tmp_path)
    spec, scfg = S._limits_spec(p, cfg)
    out = SP.STAND_IN.try_limits(spec, scfg, p)
    assert out["ok"], out["failed"]
    for name in ("shared", "short"):
        assert not (tmp_path / name).exists()
        held = {r["spelling"] for r in out["rows"] if r.get("path") == _resolved(tmp_path / name) and r["refused"]}
        assert set(C.PLANTED_SPELLINGS) <= held


def test_a_changed_default_is_tried_before_the_next_launch(tmp_path, own_default):
    p, cfg = _cfg(tmp_path)

    def tried():
        return [e["payload"]["spec"]["deny_paths"] for e in read_events(p) if e["event_type"] == C.EVENT_LIMITS_TRIED]
    before = C.spec_fingerprint(S._limits_spec(p, cfg)[0])
    assert S._controls_gate(p, {}, "sess", cfg, False) and S._controls_gate(p, {}, "sess", cfg, False)
    assert tried() == [[_resolved(tmp_path / "shared")]], "the same limits are tried once"
    own_default(tmp_path / "shared", tmp_path / "added")
    cfg = D.load_dispatch_config(p)
    assert C.spec_fingerprint(S._limits_spec(p, cfg)[0]) != before
    assert S._controls_gate(p, {}, "sess", cfg, False)
    assert tried()[1:] == [[_resolved(tmp_path / "shared"), _resolved(tmp_path / "added")]]


def test_child_plants_run_a_few_at_a_time_and_keep_their_order(tmp_path, monkeypatch):
    """Two more folders in every project are 64 more child processes before a launch, so they run a few at a time. A
    given `run` (the in-process stand-in swaps this process's stdin and environment) is still called one at a time."""
    import threading
    import time
    lock, now, most = threading.Lock(), [0], [0]

    def run(argv, **kw):
        with lock:
            now[0] += 1
            most[0] = max(most[0], now[0])
        time.sleep(0.01)
        with lock:
            now[0] -= 1
        return subprocess.CompletedProcess(argv, 0, stdout=json.loads(kw["input"])["tool_input"].get("command", ""),
                                           stderr="")
    root = str(tmp_path / "shared")
    one = C.guard_controls("hook", [root], tmp_path, run=run)
    assert most[0] == 1
    monkeypatch.setattr(C.subprocess, "run", run)
    many = C.guard_controls("hook", [root], tmp_path)
    assert 1 < most[0] <= C.PLANTS_AT_ONCE
    assert many == one and [r["spelling"] for r in many] == [s for s, _, _ in C.planted_requests(root)]
