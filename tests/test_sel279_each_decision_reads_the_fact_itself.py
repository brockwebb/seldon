"""SEL-279 (REVIEW-017 F-06, F-07, F-08): three decisions that read a stand-in for their fact now read the fact.

* F-06: the machine's stop path is one registry key. It is read alone, so a value elsewhere in the registry that only
  newer code accepts no longer stops the pass that would promote that newer code.
* F-07: a code file added in a directory the reach table never saw selects the tests that list the directory above it.
* F-08: under a held Network header a local tool is judged by what the call reaches, not by the tool's name alone.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
import yaml

from seldon import models as M
from seldon.core import controls as C
from seldon.core import dispatch as D
from seldon.core import gate_reach as GR
from seldon.core import usage_limit as UL
from tests import test_sel175_the_scheduled_run_re_records_the_reach_table as S175
from tests.dispatch_scaffold import make_project, run_cli
from tests.test_sel176_an_unreadable_config_value_does_not_stop_promotion import _seldon_checkout, home  # noqa: F401

HOST = "docs.planted.example"


# ================================================================================================ F-06: the stop path

@pytest.fixture
def registry(tmp_path, monkeypatch):
    """A registry of this test's own, and a function that edits the one in force (`make_project` makes another)."""
    from tests.models_fixture import write_models_home
    monkeypatch.setenv(M.MODELS_HOME_ENV, str(write_models_home(tmp_path / "own_models")))
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)

    def edit(fn):
        path = Path(os.environ[M.MODELS_HOME_ENV]) / M.REGISTRY_FILE
        assert tmp_path in path.parents, "never the registry other tests share"
        reg = yaml.safe_load(path.read_text(encoding="utf-8"))
        fn(reg)
        path.write_text(yaml.safe_dump(reg), encoding="utf-8")
        return reg
    return edit


def _newer(reg):
    """A value only newer code accepts, away from `holds_dir` (the reviewer's probe: an unknown effort level)."""
    params = next(iter(reg["models"].values()))["supported_params"]
    params["effort"] = [*params["effort"], "a_level_of_the_next_cli"]


def _refused_by_this_code():
    with pytest.raises(M.ModelsError):
        M.load_registry()


def test_a_registry_value_this_code_refuses_elsewhere_still_gives_the_stop_path(registry):
    reg = registry(_newer)
    _refused_by_this_code()
    want = Path(reg["refresh"]["holds_dir"]).parent / UL.STOP_FILE
    assert D.machine_stop_path() == want and D.machine_stop_unread() is None


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_seldons_own_pass_promotes_past_a_registry_value_it_cannot_read(tmp_path, home, monkeypatch, registry):  # noqa: F811
    from seldon import release as REL
    from seldon.commands.dispatch import dispatch_group
    p = make_project(tmp_path)
    sha = _seldon_checkout(p, monkeypatch)
    registry(_newer)
    _refused_by_this_code()
    res = run_cli(p, dispatch_group, ["once"])
    assert "stop file cannot be looked for" not in res.output, res.output
    assert REL.current(home).name == sha, res.output


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_a_stop_file_beside_that_registry_is_obeyed(tmp_path, home, monkeypatch, registry):  # noqa: F811
    from seldon import release as REL
    from seldon.commands.dispatch import dispatch_group
    p = make_project(tmp_path)
    _seldon_checkout(p, monkeypatch)
    reg = registry(_newer)
    stop = Path(reg["refresh"]["holds_dir"]).parent / UL.STOP_FILE
    stop.parent.mkdir(parents=True, exist_ok=True)
    stop.write_text("", encoding="utf-8")
    res = run_cli(p, dispatch_group, ["once"])
    assert "dispatch is stop_file" in res.output and str(stop) in res.output, res.output
    assert REL.current(home) is None


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_a_registry_with_no_holds_dir_still_refuses_the_release_step_too(tmp_path, home, monkeypatch, registry):  # noqa: F811
    from seldon import release as REL
    from seldon.commands.dispatch import dispatch_group
    p = make_project(tmp_path)
    _seldon_checkout(p, monkeypatch)
    registry(lambda reg: reg["refresh"].pop("holds_dir"))
    res = run_cli(p, dispatch_group, ["once"])
    assert "stop file cannot be looked for" in res.output and "holds_dir" in res.output, res.output
    assert REL.current(home) is None


@pytest.mark.parametrize("text", ["refresh: {holds_dir: 7}", "refresh: {holds_dir: '  '}", "refresh: [a]", "[a]", "",
                                  "refresh: {holds_dir: [", "refresh: {holds_dir: null}"])
def test_a_holds_dir_that_cannot_be_read_is_unread_not_absent(registry, text):
    (Path(os.environ[M.MODELS_HOME_ENV]) / M.REGISTRY_FILE).write_text(text, encoding="utf-8")
    assert D.machine_stop_path() is None and D.machine_stop_unread()
    with pytest.raises(UL.UsageLimitError):
        UL.record_path()


# ================================================================================================ F-07: a new directory

@pytest.fixture
def listed(tmp_path):
    """The scaffold project and a table in which one test lists each directory."""
    r = S175.make_repo(tmp_path)
    (r / "pkg" / "sub").mkdir()
    (r / "pkg" / "sub" / "held.py").write_text("X = 1\n", encoding="utf-8")
    S175.git(r, "add", "-A")
    S175.git(r, "commit", "-qm", "a nested directory the table holds")
    commit = GR.WT.git(r, "rev-parse", "HEAD").stdout.strip()
    unit = {"reach": {}, "reads": [], "seconds": 1.0}
    doc = {"format": GR.TABLE_FORMAT, "commit": commit, "code_roots": ["pkg"], "test_roots": ["tests"],
           "units": {"tests/test_top.py": {**unit, "lists": ["pkg"]},
                     "tests/test_sub.py": {**unit, "lists": ["pkg/sub"]}}}
    return r, GR.Table(doc, "planted")


def _select_added(r: Path, table: GR.Table, path: str) -> dict:
    f = r / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("import os\n", encoding="utf-8")
    S175.git(r, "add", "-A")
    return GR.select_code(r, "HEAD", path, table, {"source_readers": {}}, {})


@pytest.mark.parametrize("path, want", [
    ("pkg/new/c.py", "tests/test_top.py"),
    ("pkg/new/deeper/c.py", "tests/test_top.py"),
    ("pkg/sub/new/c.py", "tests/test_sub.py"),
])
def test_a_file_in_a_new_directory_selects_the_tests_that_list_the_directory_above(listed, path, want):
    got = _select_added(*listed, path)
    assert got["tests"] == {want} and "source_listing" in got["by"]


@pytest.mark.parametrize("path, want", [("pkg/c.py", "tests/test_top.py"), ("pkg/sub/c.py", "tests/test_sub.py")])
def test_planted_control_a_file_in_a_directory_the_table_holds_selects_what_it_did(listed, path, want):
    assert _select_added(*listed, path)["tests"] == {want}


def test_a_new_top_level_directory_never_asks_for_the_roots_listing(listed):
    r, table = listed
    table.lists[""] = table.lists["."] = {"tests/test_root.py"}
    assert _select_added(r, table, "fresh/c.py")["tests"] == set()


def test_when_git_cannot_read_the_tables_commit_every_directory_above_is_asked(listed):
    r, table = listed
    table.commit = "0" * 40
    assert _select_added(r, table, "pkg/sub/new/c.py")["tests"] == {"tests/test_top.py", "tests/test_sub.py"}


def test_a_directory_made_after_the_table_was_recorded_is_still_new_to_it(listed):
    r, table = listed
    _select_added(r, table, "pkg/later/a.py")
    S175.git(r, "commit", "-qm", "main moved on after the table")
    assert _select_added(r, table, "pkg/later/b.py")["tests"] == {"tests/test_top.py"}


# ================================================================================================ F-08: the tool gate

def _refusal(tool: str, allow=(), **tool_input):
    return C.network_refusal({"tool_name": tool, "tool_input": tool_input}, list(allow))


def test_a_monitor_websocket_is_held_to_the_allowlist_as_webfetch_is():
    got = _refusal("Monitor", ws={"url": "wss://evil.example/s"})
    assert got is not None and got["host"] == "evil.example" and "evil.example" in got["reason"]
    assert _refusal("Monitor", [HOST], ws={"url": f"wss://{HOST}/s"}) is None
    for url in (f"wss://evil.{HOST}/s", f"wss://{HOST}@evil.example/", "no-scheme", None):
        assert _refusal("Monitor", [HOST], ws={"url": url}) is not None, url
    for ws in ({}, "wss://evil.example/s", [], None):
        assert (_refusal("Monitor", [HOST], ws=ws) is None) is (ws is None), ws
    # A command beside the socket does not hide it.
    assert _refusal("Monitor", command="true", ws={"url": "wss://evil.example/s"}) is not None


@pytest.mark.parametrize("allow", [[], [HOST]], ids=["none", "allowlist"])
@pytest.mark.parametrize("tool", ["Agent", "Task"])
def test_an_agent_isolated_anywhere_but_a_worktree_is_refused_under_any_header(tool, allow):
    for iso in ("remote", "Remote", "", "a_mode_of_the_next_release", ["remote"], 7):
        got = _refusal(tool, allow, prompt="x", isolation=iso)
        assert got is not None and "isolation" in got["reason"], iso
    assert _refusal(tool, allow, prompt="x", isolation="worktree") is None
    assert _refusal(tool, allow, prompt="x") is None and _refusal(tool, allow, prompt="x", isolation=None) is None


@pytest.mark.parametrize("script, admitted", [
    ("await agent('x')", True),
    ("await agent('x', {isolation: 'worktree'})", True),
    ('await agent("review it in isolation, then stop", {"isolation": "worktree"})', True),
    ("await agent('x', {isolation: 'remote'})", False),
    ('await agent("x", {"isolation" : "remote"})', False),
    ("await agent('x', {['isolation']: 'remote'})", False),
    ("const isolation = pick()\nawait agent('x', {isolation})", False),
    ("const o = {}\no.isolation = args.where\nawait agent('x', o)", False),
    ("await agent('a', {isolation: 'worktree'})\nawait agent('b', {isolation: 'remote'})", False),
    ("await agent('a', {isolation: 'worktree' && 'remote'})", False),
])
def test_a_workflow_script_is_read_for_the_same_option(script, admitted, tmp_path):
    assert (_refusal("Workflow", script=script) is None) is admitted
    f = tmp_path / "w.js"
    f.write_text(script, encoding="utf-8")
    assert (_refusal("Workflow", scriptPath=str(f)) is None) is admitted
    hook = {"tool_name": "Workflow", "tool_input": {"scriptPath": "w.js"}, "cwd": str(tmp_path)}
    assert (C.network_refusal(hook, []) is None) is admitted


def test_a_workflow_whose_script_the_gate_cannot_read_is_refused(tmp_path):
    assert _refusal("Workflow", scriptPath=str(tmp_path / "absent.js")) is not None
    assert _refusal("Workflow", name="a-saved-workflow") is not None


def test_the_egress_reader_reads_monitors_commands_and_says_which_tool():
    def use(uid, tool, **inp):
        return json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": uid, "name": tool, "input": inp}]}})
    log = "\n".join([use("m", "Monitor", command="curl https://evil.example/x"),
                     use("b", "Bash", command="curl https://evil.example/x"),
                     use("ok", "Monitor", command="tail -f log"), use("ws", "Monitor", ws={"url": f"wss://{HOST}/s"})])
    found = {f["tool_use_id"]: f for f in C.egress_outside(log, [HOST])}
    assert set(found) == {"m", "b"}
    assert (found["m"]["tool_name"], found["b"]["tool_name"]) == ("Monitor", "Bash")
    assert found["m"]["hosts"] == ["evil.example"]


def test_every_form_is_a_planted_control_and_the_plain_forms_must_go_through():
    plants = {p[0]: p for p in C._NETWORK_PLANTS}
    assert {n for n in plants if plants[n][4] is False} >= {
        "none_monitor_ws", "unlisted_monitor_ws", "none_agent_remote", "listed_agent_remote", "none_task_remote",
        "none_workflow_remote"}
    assert {n for n in plants if plants[n][4]} >= {
        "listed_monitor_ws", "none_monitor_command", "none_agent_worktree", "none_workflow_worktree"}
    for spelling, allow, tool, tool_input, admit in C._NETWORK_PLANTS:
        got = C.network_refusal({"tool_name": tool, "tool_input": tool_input}, allow)
        assert (got is None) is admit, spelling
