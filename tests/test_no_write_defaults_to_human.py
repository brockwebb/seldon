"""SEL-142 Part C (factory filing 4584424b item 4): no CLI write defaults to a literal `human`.

critical-thinking-ai's store line 253 is the coordinator tick registering CTAI-012R as `coordinator-tick`; line 257,
five seconds later in the same `session_id`, is its supersede of CTAI-012 recorded as `human`. The `task` writes stamped
`CLI_ACTOR = "human"` and the `--actor` options of `artifact`, `events`, `link` and `dispatch redrive` defaulted to
`"human"`, though `seldon.config.resolve_cli_actor()` already told a Claude Code session from a person. Now each resolves
through it: the process's bound identity (`SELDON_ACTOR`), else `cc` inside a Claude Code session, else `human`; an
explicit `--actor` wins.
"""
from __future__ import annotations

from pathlib import Path

import click
import pytest
import yaml
from click.testing import CliRunner

from seldon.cli import main as cli
from seldon.commands import cc
from seldon.config import ACTOR_ENV, resolve_cli_actor
from seldon.core.artifacts import update_artifact
from seldon.core.events import read_events
from tests.test_num001r_task_numbers_allocated import DOMAIN, repo  # noqa: F401  (fixture)
from tests.testdb import TEST_DATABASE

MARKERS = ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", ACTOR_ENV)

#: Every CLI write SEL-142 found defaulting to `human`, as (command path, whether it has an `--actor` option).
ACTOR_OPTIONS = [("artifact", "create"), ("artifact", "update"), ("events", "migrate-legacy-ids"),
                 ("link", "create"), ("dispatch", "redrive")]


@pytest.fixture
def no_session(monkeypatch):
    for var in MARKERS:
        monkeypatch.delenv(var, raising=False)
    return monkeypatch


# ================================================================================================ the resolver

def test_with_no_marker_the_resolver_still_says_human(no_session):
    assert resolve_cli_actor() == "human"


@pytest.mark.parametrize("var,value", [("CLAUDECODE", "1"), ("CLAUDE_CODE_SESSION_ID", "abc")])
def test_inside_a_claude_code_session_the_resolver_says_cc(no_session, var, value):
    no_session.setenv(var, value)
    assert resolve_cli_actor() == "cc"


def test_a_bound_actor_wins_over_the_session_markers(no_session):
    no_session.setenv("CLAUDECODE", "1")
    no_session.setenv(ACTOR_ENV, "coordinator-tick")
    assert resolve_cli_actor() == "coordinator-tick"


def test_an_empty_bound_actor_is_not_one(no_session):
    no_session.setenv(ACTOR_ENV, "  ")
    assert resolve_cli_actor() == "human"


# ================================================================================================ the option defaults

def _command(path: tuple) -> click.Command:
    cmd = cli
    for word in path:
        cmd = cmd.commands[word] if not hasattr(cmd, "get_command") else cmd.get_command(click.Context(cmd), word)
    return cmd


def _actor_default(path: tuple):
    cmd = _command(path)
    opt = next(p for p in cmd.params if p.name == "actor")
    return opt.get_default(click.Context(cmd), call=True)


@pytest.mark.parametrize("path", ACTOR_OPTIONS)
def test_no_actor_option_defaults_to_a_literal_human(path, no_session):
    no_session.setenv("CLAUDECODE", "1")
    default = _actor_default(path)
    # `dispatch redrive` defaults to None and resolves in its body (it passes `actor` on to the redrive record).
    assert default in ("cc", None), f"{' '.join(path)} --actor defaults to {default!r} inside a session"


@pytest.mark.parametrize("path", [p for p in ACTOR_OPTIONS if p != ("dispatch", "redrive")])
def test_with_no_marker_the_option_default_is_still_human(path, no_session):
    assert _actor_default(path) == "human"


# ================================================================================================ the writes

neo4j = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


def _register(repo: Path, driver, name: str, actor: str = "cc") -> dict:
    p = repo / "cc_tasks" / name
    p.write_text(f"# {name}\n\n**Date:** 2026-12-04\n\n## Steps\n\nDo the thing.\n", encoding="utf-8")
    config = yaml.safe_load((repo / "seldon.yaml").read_text(encoding="utf-8"))
    return cc.register_task_file(project_dir=repo, config=config, driver=driver, database=TEST_DATABASE,
                                 domain_config=DOMAIN, session_id="tick-session", task_path=p, actor=actor,
                                 allow_untracked=True)


def _actors(repo: Path, event_type: str, artifact_id: str) -> list:
    return [e.get("actor") for e in read_events(repo) if e.get("event_type") == event_type
            and (e.get("payload") or {}).get("artifact_id") == artifact_id]


def _run(args: list) -> None:
    out = CliRunner().invoke(cli, args, catch_exceptions=False)
    assert out.exit_code == 0, out.output


@neo4j
@pytest.mark.parametrize("env,actor", [({"CLAUDECODE": "1"}, "cc"),
                                       ({ACTOR_ENV: "coordinator-tick"}, "coordinator-tick")])
def test_the_ticks_register_then_supersede_in_one_session_stamp_one_actor(repo, neo4j_driver, no_session, env,
                                                                         actor):
    """The filing's case: the tick registers the replay as itself, then supersedes the blocked task, in one session."""
    for k, v in env.items():
        no_session.setenv(k, v)
    no_session.setenv("SELDON_SESSION_ID", "tick-session")
    no_session.chdir(repo)
    blocked = _register(repo, neo4j_driver, "2026-12-01_CTAI-012_work.md", actor=actor)
    replay = _register(repo, neo4j_driver, "2026-12-02_CTAI-012R_replay.md", actor=actor)
    _run(["task", "supersede", blocked["artifact_id"], "--reason", "replayed", "--superseded-by",
          replay["artifact_id"]])
    stamped = {e.get("actor") for e in read_events(repo) if e.get("session_id") == "tick-session"}
    assert stamped == {actor}


@neo4j
def test_an_explicit_actor_wins(repo, neo4j_driver, no_session):
    no_session.setenv("CLAUDECODE", "1")
    no_session.chdir(repo)
    task = _register(repo, neo4j_driver, "2026-12-01_SEL-500_work.md")
    _run(["artifact", "update", task["artifact_id"], "-p", "note=x", "--actor", "desktop"])
    assert _actors(repo, "artifact_updated", task["artifact_id"])[-1] == "desktop"


@neo4j
def test_a_task_write_and_an_artifact_write_stamp_the_sessions_actor(repo, neo4j_driver, no_session):
    no_session.setenv("CLAUDECODE", "1")
    no_session.chdir(repo)
    task = _register(repo, neo4j_driver, "2026-12-01_SEL-500_work.md")
    _run(["artifact", "update", task["artifact_id"], "-p", "note=x"])
    _run(["task", "update", task["artifact_id"], "--state", "accepted"])
    assert _actors(repo, "artifact_updated", task["artifact_id"])[-1] == "cc"
    assert _actors(repo, "artifact_state_changed", task["artifact_id"])[-1] == "cc"


@neo4j
def test_with_no_session_a_task_write_still_stamps_human(repo, neo4j_driver, no_session):
    no_session.chdir(repo)
    task = _register(repo, neo4j_driver, "2026-12-01_SEL-500_work.md")
    _run(["task", "update", task["artifact_id"], "--state", "accepted"])
    assert _actors(repo, "artifact_state_changed", task["artifact_id"])[-1] == "human"


@neo4j
def test_a_redrive_with_no_actor_stamps_the_sessions_actor(repo, neo4j_driver, no_session):
    no_session.setenv("CLAUDECODE", "1")
    no_session.chdir(repo)
    task = _register(repo, neo4j_driver, "2026-12-01_SEL-500_work.md")
    update_artifact(project_dir=repo, driver=neo4j_driver, database=TEST_DATABASE, artifact_id=task["artifact_id"],
                    properties={"state": "blocked", "block_reason": "dispatcher: merge_blocked (exit 0)"},
                    actor="dispatcher", authority="accepted")
    _run(["dispatch", "redrive", task["artifact_id"]])
    redriven = [e for e in read_events(repo) if e.get("event_type") == "dispatch_redrive"]
    assert redriven and redriven[-1].get("actor") == "cc"
