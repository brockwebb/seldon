"""SEL-397 (REVIEW-032 F-06): a project whose first init reached no graph is finished by running it again.

`cc_tasks/2027-01-01_SEL-397_a_project_whose_first_init_reached_no_graph_can_be_finished_by_running_i.md`.

Init writes `seldon.yaml` before its database step and goes on when that step fails. Run again, it refused because
`seldon.yaml` was there, and `seldon project new` said `init ok`, so no command made the database. Now the database step
runs alone when the database was never set up, and only then.

The cases that read a graph use this process's own test database (`tests/testdb.py`), emptied before each test.
"""
from __future__ import annotations

import pytest
import yaml
from click.testing import CliRunner

from seldon.commands import init as I
from seldon.commands.init import init_command
from seldon.core.events import read_events
from seldon.core.graph import create_artifact as graph_create_artifact
from tests.test_no_login_is_tried_without_a_password import (  # noqa: F401
    NO_NEO4J,
    PASSWORD_VARIABLES,
    no_credentials,
    offered,
)
from tests.test_sel019_project_new import _git, _new, kit, launchctl  # noqa: F401
from tests.testdb import TEST_DATABASE, drop_database

PAPER_TASKS = 5


def _init(*args):
    return CliRunner().invoke(init_command, list(args))


def _tasks(driver, database=TEST_DATABASE) -> int:
    with driver.session(database=database) as s:
        return s.run("MATCH (t:ResearchTask) RETURN count(t) AS n").single()["n"]


def _created(project) -> int:
    return len([e for e in read_events(project) if e["event_type"] == "artifact_created"])


def _point_at(project, uri, database=TEST_DATABASE):
    """Give `seldon.yaml` the address and database the second run must take from it."""
    path = project / "seldon.yaml"
    config = yaml.safe_load(path.read_text())
    config["neo4j"] = {"uri": uri, "database": database}
    path.write_text(yaml.safe_dump(config))


@pytest.fixture
def live_uri():
    return I._resolve_neo4j_uri()


@pytest.fixture
def unfinished(tmp_path, monkeypatch, live_uri, neo4j_driver):
    """A `paper` project whose first init found no Neo4j, which is now there. `NEO4J_URI` stays wrong."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("NEO4J_URI", NO_NEO4J)
    first = _init("unfinished-probe", "--template", "paper")
    assert first.exit_code == 0 and "Neo4j setup failed" in first.output, first.output
    _point_at(tmp_path, live_uri)
    return tmp_path


# ------------------------------------------------------------------ the database was never set up: the step runs alone

def test_f06_init_run_again_with_a_password_reaches_the_database_step(offered, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.chdir(tmp_path)
    CliRunner().invoke(init_command, ["no-password-probe"])
    monkeypatch.setenv(PASSWORD_VARIABLES[0], "given")
    again = CliRunner().invoke(init_command, ["no-password-probe"])
    assert ("neo4j", "given") in [auth for _, auth in offered()], again.output


def test_a_second_init_seeds_the_recorded_template_in_the_recorded_database(unfinished, neo4j_driver):
    config = (unfinished / "seldon.yaml").read_bytes()
    again = _init("unfinished-probe")    # no --template: `seldon.yaml` says `paper`
    assert again.exit_code == 0, again.output
    assert _tasks(neo4j_driver) == _created(unfinished) == PAPER_TASKS
    assert I._database_is_set_up(neo4j_driver, TEST_DATABASE)
    assert (unfinished / "seldon.yaml").read_bytes() == config


def test_a_database_that_does_not_exist_is_made(unfinished, live_uri, neo4j_driver):
    absent = f"{TEST_DATABASE}-absent"
    drop_database(neo4j_driver, absent)
    _point_at(unfinished, live_uri, absent)
    try:
        again = _init("unfinished-probe")
        assert again.exit_code == 0, again.output
        assert _tasks(neo4j_driver, absent) == PAPER_TASKS
    finally:
        drop_database(neo4j_driver, absent)


# ------------------------------------------------------------------------- a project in use is never seeded again

@pytest.mark.parametrize("force", [[], ["--force"]], ids=["plain", "force"])
def test_a_project_whose_database_was_set_up_is_refused(unfinished, neo4j_driver, force):
    assert _init("unfinished-probe").exit_code == 0
    again = _init("unfinished-probe", *force)
    assert again.exit_code == 1
    assert "seldon.yaml already exists. Aborting." in again.output
    assert _tasks(neo4j_driver) == _created(unfinished) == PAPER_TASKS


def test_a_graph_that_holds_another_projects_artifacts_is_not_changed(unfinished, neo4j_driver):
    """`--force`, and the rest of the comparison: `test_a_second_init_knows_whose_graph_it_found.py` (SEL-402)."""
    with neo4j_driver.session(database=TEST_DATABASE) as s:
        graph_create_artifact(s, "ResearchTask", {"artifact_id": "theirs", "state": "proposed"})
    again = _init("unfinished-probe")
    assert again.exit_code == 1 and "already contains artifacts" in again.output, again.output
    assert "was set up before" not in again.output
    assert _tasks(neo4j_driver) == 1 and _created(unfinished) == 0


@pytest.mark.parametrize("force", [[], ["--force"]], ids=["plain", "force"])
def test_a_graph_from_before_the_sync_point_was_written_is_this_projects_own(unfinished, neo4j_driver, force):
    assert _init("unfinished-probe").exit_code == 0
    with neo4j_driver.session(database=TEST_DATABASE) as s:
        s.run("MATCH (m:_SeldonMeta) DETACH DELETE m")
    again = _init("unfinished-probe", *force)
    assert again.exit_code == 1 and "was set up before" in again.output, again.output
    assert _tasks(neo4j_driver) == _created(unfinished) == PAPER_TASKS


def test_a_log_that_holds_artifacts_is_not_seeded_again(unfinished, neo4j_driver):
    """A project in use whose database was lost, or a clone of one: the log has the tasks, so `seldon rebuild` does."""
    assert _init("unfinished-probe").exit_code == 0
    with neo4j_driver.session(database=TEST_DATABASE) as s:
        s.run("MATCH (n) DETACH DELETE n")
    again = _init("unfinished-probe")
    assert again.exit_code == 0, again.output
    assert "seldon rebuild" in again.output
    assert _created(unfinished) == PAPER_TASKS and _tasks(neo4j_driver) == 0


def test_rebuild_is_not_named_for_a_graph_that_holds_artifacts(unfinished, neo4j_driver, monkeypatch, live_uri):
    """`seldon rebuild` empties the graph it is run on. A project in use whose `seldon.yaml` was deleted, and init run
    with `--force`: its graph is whole, or another project shares it."""
    assert _init("unfinished-probe").exit_code == 0
    (unfinished / "seldon.yaml").unlink()
    monkeypatch.setenv("NEO4J_URI", live_uri)
    step = I.initialize_project(unfinished, "unfinished-probe", "paper", I.template_loader.load_template("paper"),
                                force=True, database=TEST_DATABASE)
    assert step.status == I.DATABASE_DONE, step.detail
    assert "seldon rebuild" not in step.detail
    assert _tasks(neo4j_driver) == _created(unfinished) == PAPER_TASKS


def test_a_step_cut_off_before_its_last_write_is_run_again(unfinished, neo4j_driver, monkeypatch):
    def cut_off(*a, **k):
        raise OSError("the connection was cut")

    with monkeypatch.context() as m:
        m.setattr(I, "_apply_template", cut_off)
        assert "the connection was cut" in _init("unfinished-probe").output
    assert _init("unfinished-probe").exit_code == 0
    assert _tasks(neo4j_driver) == PAPER_TASKS


# ------------------------------------------------------------------- a graph that cannot be reached is not "never set up"

def test_a_graph_that_cannot_be_reached_is_said_and_nothing_is_written(offered, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.chdir(tmp_path)
    _init("no-password-probe")
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    again = _init("no-password-probe")
    assert again.exit_code == 1, again.output
    assert all(name in again.output for name in PASSWORD_VARIABLES)
    assert "already exists. Aborting" not in again.output
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before


def test_the_warning_names_the_command_to_run_again(offered, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.chdir(tmp_path)
    assert "seldon init 'two words'" in _init("two words").output


def test_a_seldon_yaml_that_names_no_database_is_refused(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "seldon.yaml").write_text("project: {name: x}\n")
    done = _init("x")
    assert done.exit_code == 1 and isinstance(done.exception, SystemExit)
    assert "neo4j" in done.output


# --------------------------------------------------------------------------------------------- `seldon project new`

def _init_line(output) -> str:
    (line,) = [ln for ln in output.splitlines() if ln.split()[:1] == ["init"]]
    return line


def test_project_new_reports_a_failed_database_step_and_finishes_it_later(
        tmp_path, kit, launchctl, monkeypatch, live_uri, neo4j_driver):  # noqa: F811
    target = tmp_path / "newproj"
    with monkeypatch.context() as m:
        m.setenv("NEO4J_URI", NO_NEO4J)
        for _ in range(2):    # the first run writes seldon.yaml; the second finds it
            res = _new(target, "--template", "paper")
            assert res.exit_code == 1, res.output
            assert _init_line(res.output).split()[1] == "refused", res.output
    _point_at(target, live_uri)
    _git(target, "commit", "-qam", "the address of the graph that is there")
    res = _new(target)
    assert res.exit_code == 0, res.output
    assert _init_line(res.output).split()[1] == "changed"
    assert _tasks(neo4j_driver) == PAPER_TASKS
    assert _git(target, "status", "--porcelain") == ""
    res = _new(target)
    assert _init_line(res.output).split()[1] == "ok" and "nothing changed" in res.output
    assert _tasks(neo4j_driver) == PAPER_TASKS
