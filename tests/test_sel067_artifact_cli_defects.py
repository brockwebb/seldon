"""SEL-067 Part B: the three `seldon artifact` / `seldon result` CLI defects ai-readiness-kg found.

- 814e95d7 (ai-readiness-kg `cc_tasks/2026-09-07_eda_and_charts_RESULT.md` section 7.7): `artifact create` minted
  twin Figures; a superseded Figure could not point at its successor by an edge; a Figure could not originate
  `computed_from` to the DataFile it draws.
- 066e5b69 (ai-readiness-kg `cc_tasks/2026-09-07_scan_run_2_RESULT.md` sections 7.4 and 7.5): `artifact list` never
  printed names, so a caller's `name in $(seldon artifact list ...)` guard was always false; name resolution counted
  superseded twins, so a name once duplicated stayed unresolvable.
- 83134297 (ai-readiness-kg `cc_tasks/2026-09-12_publish_l0_RESULT.md` section 1): `result verify` recorded
  `actor=human` for a machine re-derivation, with no place for its evidence. (`result publish` is not built here:
  SEL-067 ADDENDUM 01.)

Each test was run red against main before the fix (SEL-067 RESULT, Part B).
"""
import json
import os
import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from seldon.cli import main
from seldon.core.artifacts import create_artifact, create_link, update_artifact
from seldon.core.events import read_events
from seldon.core.graph import get_artifact
from seldon.domain.loader import load_domain_config

from tests.testdb import TEST_DATABASE

pytestmark = pytest.mark.usefixtures("neo4j_available")

RESEARCH_YAML = Path(__file__).parent.parent / "seldon" / "domain" / "research.yaml"
DB = TEST_DATABASE
FIGURE = {"name": "fig_coverage", "caption": "Coverage", "description": "what the scan covered"}
SCRIPT = {"name": "make_chart", "path": "scripts/make_chart.py"}
DATAFILE = {"name": "coverage.csv", "path": "data/coverage.csv"}


@pytest.fixture
def domain_config():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture
def cli_project(tmp_path, monkeypatch):
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    username = os.getenv("NEO4J_USERNAME", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "password")
    (tmp_path / "seldon.yaml").write_text(
        f"project:\n  name: cli-test\n  domain: research\n"
        f"neo4j:\n  uri: {uri}\n  username: {username}\n"
        f"  password: {password}\n  database: {DB}\n"
    )
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _make(driver, project, domain_config, artifact_type, props):
    return create_artifact(project_dir=project, driver=driver, database=DB, domain_config=domain_config,
                           artifact_type=artifact_type, properties=dict(props), actor="human",
                           authority="accepted")


def _retire(driver, project, artifact_id):
    """ai-readiness-kg's own way of retiring a twin (RESULT 7.7): `state=superseded` set as a property."""
    update_artifact(project_dir=project, driver=driver, database=DB, artifact_id=artifact_id,
                    properties={"state": "superseded"}, actor="cc", authority="accepted")


def _count(driver, artifact_type, name):
    with driver.session(database=DB) as s:
        return s.run(f"MATCH (a:Artifact:{artifact_type} {{name: $n}}) RETURN count(a) AS c", n=name).single()["c"]


# ── 814e95d7: unique names on create ─────────────────────────────────────────

def test_creating_a_second_figure_with_a_live_name_is_refused_and_names_the_existing_one(
    neo4j_driver, clean_test_db, cli_project, domain_config
):
    first = _make(neo4j_driver, cli_project, domain_config, "Figure", FIGURE)
    args = ["artifact", "create", "Figure"] + [x for k, v in FIGURE.items() for x in ("-p", f"{k}={v}")]
    result = CliRunner().invoke(main, args)
    assert result.exit_code != 0, result.output
    assert first in result.output
    assert _count(neo4j_driver, "Figure", FIGURE["name"]) == 1


def test_allow_duplicate_name_creates_the_deliberate_twin(neo4j_driver, clean_test_db, cli_project, domain_config):
    _make(neo4j_driver, cli_project, domain_config, "Figure", FIGURE)
    args = ["artifact", "create", "Figure", "--allow-duplicate-name"] + [
        x for k, v in FIGURE.items() for x in ("-p", f"{k}={v}")]
    result = CliRunner().invoke(main, args)
    assert result.exit_code == 0, result.output
    assert _count(neo4j_driver, "Figure", FIGURE["name"]) == 2


def test_a_superseded_namesake_does_not_block_its_replacement(
    neo4j_driver, clean_test_db, cli_project, domain_config
):
    old = _make(neo4j_driver, cli_project, domain_config, "Figure", FIGURE)
    _retire(neo4j_driver, cli_project, old)
    args = ["artifact", "create", "Figure"] + [x for k, v in FIGURE.items() for x in ("-p", f"{k}={v}")]
    result = CliRunner().invoke(main, args)
    assert result.exit_code == 0, result.output


def test_a_namesake_of_another_type_does_not_block(neo4j_driver, clean_test_db, cli_project, domain_config):
    _make(neo4j_driver, cli_project, domain_config, "Script", {"name": FIGURE["name"], "path": "scripts/x.py"})
    args = ["artifact", "create", "Figure"] + [x for k, v in FIGURE.items() for x in ("-p", f"{k}={v}")]
    result = CliRunner().invoke(main, args)
    assert result.exit_code == 0, result.output


def test_a_result_created_through_artifact_create_keeps_ad028_uniqueness_in_every_state(
    neo4j_driver, clean_test_db, cli_project, domain_config
):
    """AD-028: a Result name is unique per graph, whatever the holder's state; `artifact create` meets the same rule
    `result register` already applies."""
    props = {"name": "r_one", "value": 1, "units": "count", "description": "d"}
    old = _make(neo4j_driver, cli_project, domain_config, "Result", props)
    _retire(neo4j_driver, cli_project, old)
    args = ["artifact", "create", "Result"] + [x for k, v in props.items() for x in ("-p", f"{k}={v}")]
    result = CliRunner().invoke(main, args)
    assert result.exit_code != 0, result.output
    assert old in result.output


# ── 814e95d7: supersession and figure provenance are edges ───────────────────

@pytest.mark.parametrize("artifact_type,props", [
    ("Figure", FIGURE),
    ("Result", {"name": "r_two", "value": 2, "units": "count", "description": "d"}),
])
def test_a_figure_or_result_can_record_its_successor_as_a_superseded_by_edge(
    neo4j_driver, clean_test_db, cli_project, domain_config, artifact_type, props
):
    old = _make(neo4j_driver, cli_project, domain_config, artifact_type, props)
    new_props = dict(props, name=props["name"] + "_b")
    new = _make(neo4j_driver, cli_project, domain_config, artifact_type, new_props)
    create_link(project_dir=cli_project, driver=neo4j_driver, database=DB, domain_config=domain_config,
                from_id=old, to_id=new, from_type=artifact_type, to_type=artifact_type,
                rel_type="superseded_by", actor="cc", authority="accepted")
    with neo4j_driver.session(database=DB) as s:
        n = s.run("MATCH (:Artifact {artifact_id: $a})-[r:SUPERSEDED_BY]->(:Artifact {artifact_id: $b}) "
                  "RETURN count(r) AS c", a=old, b=new).single()["c"]
    assert n == 1


def test_a_figure_can_originate_computed_from_to_the_datafile_it_draws(
    neo4j_driver, clean_test_db, cli_project, domain_config
):
    fig = _make(neo4j_driver, cli_project, domain_config, "Figure", FIGURE)
    data = _make(neo4j_driver, cli_project, domain_config, "DataFile", DATAFILE)
    create_link(project_dir=cli_project, driver=neo4j_driver, database=DB, domain_config=domain_config,
                from_id=fig, to_id=data, from_type="Figure", to_type="DataFile",
                rel_type="computed_from", actor="cc", authority="accepted")
    with neo4j_driver.session(database=DB) as s:
        n = s.run("MATCH (:Figure {artifact_id: $a})-[r:COMPUTED_FROM]->(:DataFile {artifact_id: $b}) "
                  "RETURN count(r) AS c", a=fig, b=data).single()["c"]
    assert n == 1


# ── 066e5b69: list prints names; resolution skips superseded twins ───────────

def test_artifact_list_prints_each_name(neo4j_driver, clean_test_db, cli_project, domain_config):
    _make(neo4j_driver, cli_project, domain_config, "Script", SCRIPT)
    result = CliRunner().invoke(main, ["artifact", "list", "--type", "Script"])
    assert result.exit_code == 0, result.output
    assert SCRIPT["name"] in result.output


def test_artifact_list_names_only_prints_one_name_per_line(neo4j_driver, clean_test_db, cli_project, domain_config):
    _make(neo4j_driver, cli_project, domain_config, "Script", SCRIPT)
    _make(neo4j_driver, cli_project, domain_config, "Script", {"name": "other", "path": "scripts/o.py"})
    result = CliRunner().invoke(main, ["artifact", "list", "--type", "Script", "--names-only"])
    assert result.exit_code == 0, result.output
    assert sorted(result.output.split()) == ["make_chart", "other"]


def test_artifact_list_json_carries_name_state_and_id(neo4j_driver, clean_test_db, cli_project, domain_config):
    aid = _make(neo4j_driver, cli_project, domain_config, "Script", SCRIPT)
    result = CliRunner().invoke(main, ["artifact", "list", "--type", "Script", "--json"])
    assert result.exit_code == 0, result.output
    rows = json.loads(result.output)
    assert rows == [{"artifact_id": aid, "artifact_type": "Script", "name": "make_chart", "state": "proposed"}]


def test_artifact_list_json_of_nothing_is_an_empty_list(neo4j_driver, clean_test_db, cli_project):
    result = CliRunner().invoke(main, ["artifact", "list", "--type", "Script", "--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output) == []


def test_script_name_resolves_past_a_superseded_twin(neo4j_driver, clean_test_db, cli_project, domain_config):
    twin = _make(neo4j_driver, cli_project, domain_config, "Script", SCRIPT)
    live = _make(neo4j_driver, cli_project, domain_config, "Script", SCRIPT)
    _retire(neo4j_driver, cli_project, twin)
    result = CliRunner().invoke(main, ["result", "register", "--name", "r_three", "--value", "3",
                                       "--units", "count", "--description", "d", "--script-name", SCRIPT["name"]])
    assert result.exit_code == 0, result.output
    with neo4j_driver.session(database=DB) as s:
        to = s.run("MATCH (:Result {name: 'r_three'})-[:GENERATED_BY]->(s:Script) RETURN s.artifact_id AS id"
                   ).single()["id"]
    assert to == live


def test_include_superseded_widens_resolution_back_to_the_twin(
    neo4j_driver, clean_test_db, cli_project, domain_config
):
    twin = _make(neo4j_driver, cli_project, domain_config, "Script", SCRIPT)
    _make(neo4j_driver, cli_project, domain_config, "Script", SCRIPT)
    _retire(neo4j_driver, cli_project, twin)
    result = CliRunner().invoke(main, ["result", "register", "--name", "r_four", "--value", "4",
                                       "--units", "count", "--description", "d", "--script-name", SCRIPT["name"],
                                       "--include-superseded"])
    assert result.exit_code != 0
    assert "Multiple" in result.output


def test_link_from_name_resolves_past_a_superseded_twin(neo4j_driver, clean_test_db, cli_project, domain_config):
    twin = _make(neo4j_driver, cli_project, domain_config, "Figure", FIGURE)
    live = _make(neo4j_driver, cli_project, domain_config, "Figure", FIGURE)
    _retire(neo4j_driver, cli_project, twin)
    _make(neo4j_driver, cli_project, domain_config, "Script", SCRIPT)
    result = CliRunner().invoke(main, ["link", "create", "--from-name", FIGURE["name"], "--rel", "generated_by",
                                       "--to-name", SCRIPT["name"]])
    assert result.exit_code == 0, result.output
    assert live in result.output


# ── 83134297: verify records who verified, and on what evidence ──────────────

def test_result_verify_records_the_actor_and_its_evidence(neo4j_driver, clean_test_db, cli_project, domain_config):
    rid = _make(neo4j_driver, cli_project, domain_config, "Result",
                {"name": "r_five", "value": 5, "units": "count", "description": "d"})
    report = cli_project / "rederive.json"
    report.write_text('{"gate": "PASS"}')
    # SEL-076 (REVIEW-004 F-02): a receipt needs evidence git tracks.
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=cli_project, check=True)
    subprocess.run(["git", "add", "rederive.json"], cwd=cli_project, check=True)
    result = CliRunner().invoke(main, ["result", "verify", rid, "--actor", "cc", "--evidence", "rederive.json"])
    assert result.exit_code == 0, result.output
    events = [e for e in read_events(cli_project) if e["payload"].get("artifact_id") == rid]
    moved = [e for e in events if e["event_type"] == "artifact_state_changed"]
    assert [(e["actor"], e["payload"]["to_state"]) for e in moved] == [("cc", "verified")]
    with neo4j_driver.session(database=DB) as s:
        node = get_artifact(s, rid)
    assert node["state"] == "verified"
    assert node["verified_evidence"] == "rederive.json"


def test_result_verify_refuses_evidence_that_is_not_there_and_writes_nothing(
    neo4j_driver, clean_test_db, cli_project, domain_config
):
    rid = _make(neo4j_driver, cli_project, domain_config, "Result",
                {"name": "r_six", "value": 6, "units": "count", "description": "d"})
    before = len(read_events(cli_project))
    result = CliRunner().invoke(main, ["result", "verify", rid, "--actor", "cc", "--evidence", "missing.json"])
    assert result.exit_code != 0
    assert len(read_events(cli_project)) == before
    with neo4j_driver.session(database=DB) as s:
        assert get_artifact(s, rid)["state"] == "proposed"


def test_result_verify_without_options_is_still_a_human_verification(
    neo4j_driver, clean_test_db, cli_project, domain_config
):
    rid = _make(neo4j_driver, cli_project, domain_config, "Result",
                {"name": "r_seven", "value": 7, "units": "count", "description": "d"})
    result = CliRunner().invoke(main, ["result", "verify", rid])
    assert result.exit_code == 0, result.output
    moved = [e for e in read_events(cli_project) if e["event_type"] == "artifact_state_changed"]
    assert moved[-1]["actor"] == "human"
