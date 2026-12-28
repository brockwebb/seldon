"""SEL-352 (AD-034 ADDENDUM 66, factory filing b37cb90b): a merge gate runs under the gate settings main holds when it
starts, not under the copy its process loaded when the session started.

On 2026-12-25 arnold raised `gate_timeout_s` in the same commit that put a wait inside its tests. ARN-008 had been
launched 26 seconds before: its branch was moved onto that commit and gated under the old limit, which ended the gate
with no failed test. Each dispatcher test here plays that: the stub session commits a new `seldon.yaml` to the primary's
main while its supervisor or its pass is already running, and the merge gate that follows must obey it.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import gate_record as GR
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, git, make_project, register, run_cli, wait_settled, \
    write_stub

SLICE = {"name": "lint", "paths": ["lintme/**"], "tests": "none"}


def _gate_block(command: str) -> dict:
    return {"slices": [{**SLICE, "commands": [command]}], "test_command": "true {tests}"}


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _project(tmp_path, **extra) -> Path:
    p = make_project(tmp_path, dispatch_extra=extra)
    # The branches write under a directory main already holds, so each is planned by its paths (SEL-266 Part A).
    (p / "lintme").mkdir()
    (p / "lintme" / "README.md").write_text("# lintme\n", encoding="utf-8")
    git(p, "add", "lintme")
    git(p, "commit", "-q", "-m", "lintme")
    return p


def _settings_text(p: Path, **changed) -> str:
    """What a commit to main appends to `seldon.yaml` for its `dispatch` block to carry `changed`: the whole block
    again, since YAML's later key is the one read (the stub only appends)."""
    block = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))["dispatch"]
    return "\n" + yaml.safe_dump({"dispatch": {**block, **changed}})


def _run(p, driver, dc, *, main_yaml: str | None = None, extra: str = "", main_files: dict | None = None, **spec) -> dict:
    """Dispatch task `a`, whose session commits `main_yaml` to main's `seldon.yaml` while it runs. Its last finish."""
    add_task(p, "a", extra)
    register(p, driver, dc, "a", "2026-12-27T00:00:01Z")
    on_main = {**({"seldon.yaml": main_yaml} if main_yaml else {}), **(main_files or {})}
    write_stub(p, {"a": {"write": {"lintme/x.txt": "x\n"}, "worktree_name": "a",
                         **({"other_commit": {str(p): on_main}} if on_main else {}), **spec}})
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    wait_settled(p, driver, ["a"])
    return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED
            and e["payload"].get("source_file") == "cc_tasks/a.md"][-1]


def _gate_runs(p) -> list:
    return [e["payload"] for e in read_events(p) if e["event_type"] == GP.EVENT_GATE_RUN]


# ===================================================================================== the settings main holds now

@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("lanes", [1, 2], ids=["in_the_pass", "in_a_supervisor"])
def test_a_limit_raised_on_main_during_the_session_is_the_limit_its_gate_gets(tmp_path, neo4j_driver, clean_test_db,
                                                                             dc, lanes):
    """ARN-008's shape: the gate needs 3 s, the session started under a limit of 1 s, main now gives 60 s."""
    p = _project(tmp_path, gate_command="sleep 3", gate_timeout_s=1, max_parallel=lanes)
    header = "**Exclusive:** no\n**Touches:** lintme/\n" if lanes > 1 else ""
    fin = _run(p, neo4j_driver, dc, main_yaml=_settings_text(p, gate_timeout_s=60), extra=header)
    assert fin["outcome"] == "merged", fin.get("merge")
    (run,) = _gate_runs(p)
    assert run["outcome"] == "pass" and run["call_site"] == "merge_gate"
    assert run[GP.SETTINGS_KEY]["read_from"] == "main" and run[GP.SETTINGS_KEY]["main"] == run["base"]
    assert run[GP.SETTINGS_KEY]["moved"] == {"gate_timeout_s": {"session": 1, "main": 60}}


@pytest.mark.usefixtures("neo4j_available")
def test_a_gate_block_changed_on_main_during_the_session_is_the_block_its_gate_runs(tmp_path, neo4j_driver,
                                                                                   clean_test_db, dc):
    """The stricter direction: the slice's command passes as the session knew it and fails as main has it."""
    p = _project(tmp_path, gate=_gate_block("true"))
    fin = _run(p, neo4j_driver, dc, main_yaml=_settings_text(p, gate=_gate_block("test -f lintme/absent")))
    assert fin["outcome"] == "merge_blocked" and fin["merge"]["reason"] == "regate_red", fin
    (run,) = _gate_runs(p)
    assert run["commands"] == ["test -f lintme/absent"] and run["outcome"] == "fail"
    moved = run[GP.SETTINGS_KEY]["moved"]
    assert list(moved) == ["gate.slices"], "only the key that differs, by its name in the block"
    assert moved["gate.slices"]["session"][0]["commands"] == ["true"]
    assert moved["gate.slices"]["main"][0]["commands"] == ["test -f lintme/absent"]


@pytest.mark.usefixtures("neo4j_available")
def test_the_regate_after_an_overlap_reads_main_too(tmp_path, neo4j_driver, clean_test_db, dc):
    """Main changed a file the branch changed, so the gate is the round's `regate`; its command is main's."""
    p = _project(tmp_path, gate_command="false")
    before = (p / "lintme/README.md").read_text(encoding="utf-8")
    (p / "lintme/README.md").write_text("top\n\n\n\n\n\n" + before, encoding="utf-8")
    git(p, "commit", "-q", "-am", "room for two edits that do not conflict")
    fin = _run(p, neo4j_driver, dc, main_yaml=_settings_text(p, gate_command="true"),
               main_files={"lintme/README.md": "main's line\n"}, write={},
               replace={"lintme/README.md": ["top\n", "the branch's top\n"]})
    assert fin["outcome"] == "merged", fin.get("merge")
    (run,) = _gate_runs(p)
    assert run["call_site"] == "regate" and run[GP.SETTINGS_KEY]["moved"]["gate_command"] == {
        "session": "false", "main": "true"}


@pytest.mark.usefixtures("neo4j_available")
def test_the_declared_pass_record_is_mains_and_its_event_says_so(tmp_path, neo4j_driver, clean_test_db, dc):
    """`dispatch.gate_record` at the merge writes `gate_recorded`, not `gate_run`, so that record names the change."""
    recorder = tmp_path / "record.sh"
    recorder.write_text('printf \'{"commit":"%s","pass":true}\\n\' "$(git rev-parse HEAD)" >> gate.jsonl\n',
                        encoding="utf-8")
    line = f"sh {recorder}"
    decl = {"command": "false", "ledger": "gate.jsonl", "commit_field": "commit", "pass_field": "pass",
            "timeout_s": 60}
    p = _project(tmp_path, gate_record=decl)
    fin = _run(p, neo4j_driver, dc, main_yaml=_settings_text(p, gate_record={**decl, "command": line}))
    assert fin["outcome"] == "merged", fin.get("merge")
    (rec,) = [e["payload"] for e in read_events(p) if e["event_type"] == GR.EVENT_RECORDED]
    assert rec[GP.SETTINGS_KEY]["moved"] == {"gate_record.command": {"session": "false", "main": line}}


# ================================================================================================= what does not move

@pytest.mark.usefixtures("neo4j_available")
def test_a_branch_that_loosens_its_own_gate_is_gated_under_mains(tmp_path, neo4j_driver, clean_test_db, dc):
    """As before SEL-352: a branch's own `seldon.yaml` counts once it is on main, never for its own merge."""
    p = _project(tmp_path, gate_command="false")
    loosened = _settings_text(p, gate_command="true")
    fin = _run(p, neo4j_driver, dc, write={"lintme/x.txt": "x\n", "seldon.yaml": loosened})
    assert fin["outcome"] == "merge_blocked" and fin["merge"]["reason"] == "regate_red", fin
    (run,) = _gate_runs(p)
    assert run["outcome"] == "fail" and GP.SETTINGS_KEY not in run


@pytest.mark.usefixtures("neo4j_available")
def test_a_gate_whose_settings_did_not_move_writes_nothing_about_them(tmp_path, neo4j_driver, clean_test_db, dc):
    p = _project(tmp_path)
    fin = _run(p, neo4j_driver, dc, main_yaml="# a comment\n")
    assert fin["outcome"] == "merged", fin.get("merge")
    (run,) = _gate_runs(p)
    assert GP.SETTINGS_KEY not in run


@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("command,outcome", [("true", "merged"), ("false", "merge_blocked")])
def test_settings_that_do_not_load_on_main_leave_the_sessions_and_the_record_says_why(tmp_path, neo4j_driver,
                                                                                    clean_test_db, dc, command, outcome):
    """The gate still runs, under the copy that did load, and its own result decides: never a pass by default."""
    p = _project(tmp_path, gate_command=command)
    fin = _run(p, neo4j_driver, dc, main_yaml=_settings_text(p, gate_timeout_s="soon"))
    assert fin["outcome"] == outcome, fin
    run = _gate_runs(p)[0]
    said = run[GP.SETTINGS_KEY]
    assert said["read_from"] == "session" and "gate_timeout_s" in said["why"] and said["main"] == run["base"]


# ============================================================================= the reading itself, with no dispatcher

def _commit_yaml(p: Path, text: str) -> str:
    (p / "seldon.yaml").write_text(text, encoding="utf-8")
    # Past seldon's own commit gate, which refuses a file it cannot parse: main can hold one all the same.
    git(p, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-am", "settings")
    return git(p, "rev-parse", "HEAD").stdout.strip()


def test_leases_paths_lanes_and_the_stations_ceilings_stay_as_the_session_started(tmp_path):
    p = _project(tmp_path, gate_timeout_s=1)
    started = D.load_dispatch_config(p)
    sha = _commit_yaml(p, (p / "seldon.yaml").read_text(encoding="utf-8") + _settings_text(
        p, gate_timeout_s=60, lease_file=".seldon/other.lock", lease_dir=".seldon/other", log_dir="logs/other",
        max_parallel=4, merge_attempts=9, permission_mode="plan", stations={"check_timeout_s": 7}))
    now = W.gate_settings_at(p, started, sha)
    assert now["gate_timeout_s"] == 60
    assert {k for k in now if now[k] != started.get(k)} == {"gate_timeout_s", GP.SETTINGS_KEY}
    assert started["gate_timeout_s"] == 1 and GP.SETTINGS_KEY not in started, "the session's copy is not written to"


def test_the_interpreter_the_gate_command_runs_under_moves_with_it(tmp_path):
    p = _project(tmp_path)
    started = D.load_dispatch_config(p)
    python = p / "bin" / "python"
    python.write_text("#!/bin/sh\n", encoding="utf-8")
    python.chmod(0o755)
    sha = _commit_yaml(p, (p / "seldon.yaml").read_text(encoding="utf-8")
                       + _settings_text(p, stations={"interpreter": "bin/python", "check_timeout_s": 7}))
    now = W.gate_settings_at(p, started, sha)
    assert now["stations"]["interpreter"] == str(python)
    assert "check_timeout_s" not in now["stations"], "the rest of the stations' block is the session's"
    assert list(now[GP.SETTINGS_KEY]["moved"]) == ["stations.interpreter"]


@pytest.mark.parametrize("text", ["dispatch: [unclosed\n", "- a list\n", "project: {name: t}\n", None],
                         ids=["not_yaml", "not_a_mapping", "no_dispatch_block", "no_file"])
def test_every_way_mains_file_can_fail_to_load_keeps_the_copy_that_did(tmp_path, text):
    p = _project(tmp_path)
    started = D.load_dispatch_config(p)
    if text is None:
        git(p, "rm", "-q", "--cached", "seldon.yaml")
        git(p, "commit", "-q", "-m", "untracked")
        sha = git(p, "rev-parse", "HEAD").stdout.strip()
    else:
        sha = _commit_yaml(p, text)
    now = W.gate_settings_at(p, started, sha)
    said = now.pop(GP.SETTINGS_KEY)
    assert now == started and said["read_from"] == "session" and said["main"] == sha and said["why"], said
    json.dumps(said)
