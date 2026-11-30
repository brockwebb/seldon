"""SEL-071 Part A: REVIEW-002 F-12 to F-16, the correctness findings.

- F-12: `ooda.rereferenced` replaced the old stem as a plain substring, so a sibling whose stem starts with it was
  rewritten too. Only the file's own stem changes: alone, or followed by `_RESULT`, `_ADDENDUM` or `_SUBRESULT`.
- F-13: `hive.resolve_command` resolved every word holding `/`, so a URL or a `key=a/b` argument became a path. Only
  the program word and `./` / `../` words are paths.
- F-14: `find_any_artifact_by_name` hides retired artifacts by default (SEL-067), and paper sync, `seldon paper
  impact` and issue lookup were not given the wider form, so a retired artifact read as absent. They now fall back to
  a retired artifact when no live one holds the name, and say so by its state.
- F-15: `seldon result verify --evidence` accepted a path outside the project and stored no hash. It now refuses one
  and stores `verified_evidence_sha256`; `seldon verify`'s "Evidence receipts" check flags drift.
- F-16: the pass-scope event cache copied payloads one level deep, so a nested list was shared between readers.

Each test was run red at the base before the fix (SEL-071 RESULT).
"""
from __future__ import annotations

import hashlib
import json
import os
import shlex
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

from tests.testdb import TEST_DATABASE

RESEARCH_YAML = Path(__file__).parent.parent / "seldon" / "domain" / "research.yaml"
DB = TEST_DATABASE

STEM = "2026-11-28_SEL-059_fix_the_parser"
NEW = "2026-11-28_SEL-060_fix_the_parser"


# ------------------------------------------------------------------------------------------------ F-12

def test_sel071_part_a_rereferenced_leaves_a_sibling_whose_stem_starts_with_this_one():
    from seldon.core import ooda as O

    text = (f"# SEL-059: fix the parser\n"
            f"- check: test -f cc_tasks/{STEM}_RESULT.md\n"
            f"- read cc_tasks/{STEM}_ADDENDUM_01.md and `{STEM}.md`\n"
            f"- **After:** cc_tasks/{STEM}_more_RESULT.md\n"
            f"- see {STEM}-2.md and {STEM}_RESULTS_table.md\n")
    out, changes = O.rereferenced(text, STEM, NEW, "SEL-059", "SEL-060")
    lines = out.splitlines()
    assert lines[1] == f"- check: test -f cc_tasks/{NEW}_RESULT.md"
    assert lines[2] == f"- read cc_tasks/{NEW}_ADDENDUM_01.md and `{NEW}.md`"
    assert lines[3] == f"- **After:** cc_tasks/{STEM}_more_RESULT.md", "a sibling's stem was rewritten"
    assert lines[4] == f"- see {STEM}-2.md and {STEM}_RESULTS_table.md"
    assert [c["line"] for c in changes] == [2, 3]


def test_sel071_part_a_rereferenced_still_carries_the_glob_and_the_bare_stem():
    from seldon.core import ooda as O

    text = f"Read *SEL-059*ADDENDUM*.md and {STEM}\n"
    out, _ = O.rereferenced(text, STEM, NEW, "SEL-059", "SEL-060")
    assert out == f"Read *SEL-060*ADDENDUM*.md and {NEW}\n"


# ------------------------------------------------------------------------------------------------ F-13

def test_sel071_part_a_resolve_command_leaves_words_that_are_not_paths(tmp_path):
    from seldon.core import hive as HV

    base = tmp_path / "kit"
    cmd = HV.resolve_command("{python} ../factory/scripts/hive.py mint --url https://board.local/a/b "
                             "key=a/b seldon/sessions ./local.sh", base)
    words = shlex.split(cmd)
    assert words == [sys.executable, str(tmp_path / "factory" / "scripts" / "hive.py"), "mint", "--url",
                     "https://board.local/a/b", "key=a/b", "seldon/sessions", str(base / "local.sh")]


def test_sel071_part_a_resolve_command_resolves_a_path_shaped_program_word(tmp_path):
    from seldon.core import hive as HV

    base = tmp_path / "kit"
    words = shlex.split(HV.resolve_command("scripts/run.sh a/b", base))
    assert words == [str(base / "scripts" / "run.sh"), "a/b"]
    # A bare program name and an absolute path are as written.
    assert shlex.split(HV.resolve_command("python x/y", base)) == ["python", "x/y"]
    assert shlex.split(HV.resolve_command("/bin/echo ../z", base)) == ["/bin/echo", str(tmp_path / "z")]


def test_sel071_part_a_resolve_argv_keeps_a_venv_interpreter_symlink(tmp_path):
    """The shared resolver joins lexically: a venv's `bin/python` is a symlink, and resolving it would name the base
    interpreter, which cannot import the venv's packages (DESK-003)."""
    from seldon.core import hive as HV

    real = tmp_path / "base_python"
    real.write_text("")
    venv_bin = tmp_path / "squiddy" / ".venv" / "bin"
    venv_bin.mkdir(parents=True)
    (venv_bin / "python").symlink_to(real)
    out = HV.resolve_argv(["../squiddy/.venv/bin/python", "-m", "squiddy.secret_scan"], tmp_path / "kit")
    assert out == [str(venv_bin / "python"), "-m", "squiddy.secret_scan"]


# ------------------------------------------------------------------------------------------------ F-14

@pytest.fixture
def domain_config():
    from seldon.domain.loader import load_domain_config
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture
def cli_project(tmp_path, monkeypatch):
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    username = os.getenv("NEO4J_USERNAME", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "password")
    (tmp_path / "seldon.yaml").write_text(
        f"project:\n  name: sel071-test\n  domain: research\n"
        f"neo4j:\n  uri: {uri}\n  username: {username}\n"
        f"  password: {password}\n  database: {DB}\n"
    )
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _make(driver, project, domain_config, artifact_type, props):
    from seldon.core.artifacts import create_artifact
    return create_artifact(project_dir=project, driver=driver, database=DB, domain_config=domain_config,
                           artifact_type=artifact_type, properties=dict(props), actor="human",
                           authority="accepted")


def _retire(driver, project, artifact_id, state="superseded"):
    from seldon.core.artifacts import update_artifact
    update_artifact(project_dir=project, driver=driver, database=DB, artifact_id=artifact_id,
                    properties={"state": state}, actor="cc", authority="accepted")


@pytest.mark.usefixtures("neo4j_available")
def test_sel071_part_a_resolution_falls_back_to_a_retired_artifact_and_prefers_a_live_one(
        neo4j_driver, clean_test_db, cli_project, domain_config):
    from seldon.core import graph as G

    old = _make(neo4j_driver, cli_project, domain_config, "Figure", {"name": "fig_a", "caption": "c", "description": "d"})
    _retire(neo4j_driver, cli_project, old, "withdrawn")
    with neo4j_driver.session(database=DB) as s:
        hit = G.resolve_any_artifact_by_name(s, "fig_a")
        assert hit["artifact_id"] == old
        assert G.retired_state(hit) == "withdrawn"
        assert G.resolve_any_artifact_by_name(s, "nothing_by_this_name") is None
    live = _make(neo4j_driver, cli_project, domain_config, "Figure", {"name": "fig_a", "caption": "c2", "description": "d"})
    with neo4j_driver.session(database=DB) as s:
        hit = G.resolve_any_artifact_by_name(s, "fig_a")
        assert hit["artifact_id"] == live, "a live namesake goes first, and two names are not ambiguous"
        assert G.retired_state(hit) is None


@pytest.mark.usefixtures("neo4j_available")
def test_sel071_part_a_paper_sync_links_a_retired_result_and_reports_it_by_state(
        neo4j_driver, clean_test_db, cli_project, domain_config):
    from seldon.paper import sync as PS

    rid = _make(neo4j_driver, cli_project, domain_config, "Result",
                {"name": "r_old", "value": 1, "units": "count", "description": "d"})
    _retire(neo4j_driver, cli_project, rid)
    section = cli_project / "paper" / "sections" / "01_intro.md"
    section.parent.mkdir(parents=True)
    section.write_text("# Intro\n\nWe found {{result:r_old:value}} things.\n")
    out = PS.sync_section(neo4j_driver, DB, cli_project, domain_config, section, None, register_untracked=True)
    assert out.status == "registered"
    assert out.refs_retired == ["result:r_old (superseded)"]
    with neo4j_driver.session(database=DB) as s:
        n = s.run("MATCH (:PaperSection {artifact_id: $sid})-[:CITES]->(r:Result {artifact_id: $rid}) "
                  "RETURN count(r) AS c", sid=out.artifact_id, rid=rid).single()["c"]
    assert n == 1


@pytest.mark.usefixtures("neo4j_available")
def test_sel071_part_a_paper_sync_updated_section_reports_a_retired_reference(
        neo4j_driver, clean_test_db, cli_project, domain_config):
    from seldon.paper import sync as PS

    rid = _make(neo4j_driver, cli_project, domain_config, "Result",
                {"name": "r_gone", "value": 1, "units": "count", "description": "d"})
    section = cli_project / "paper" / "sections" / "02_body.md"
    section.parent.mkdir(parents=True)
    section.write_text("# Body\n\nNothing yet.\n")
    first = PS.sync_section(neo4j_driver, DB, cli_project, domain_config, section, None, register_untracked=True)
    _retire(neo4j_driver, cli_project, rid, "withdrawn")
    section.write_text("# Body\n\nWe found {{result:r_gone:value}} things.\n")
    with neo4j_driver.session(database=DB) as s:
        art = dict(s.run("MATCH (a:Artifact {artifact_id: $id}) RETURN a", id=first.artifact_id).single()["a"])
    out = PS.sync_section(neo4j_driver, DB, cli_project, domain_config, section, art)
    assert out.status == "updated"
    assert out.refs_added == ["result:r_gone"]
    assert out.refs_retired == ["result:r_gone (withdrawn)"]


@pytest.mark.usefixtures("neo4j_available")
def test_sel071_part_a_paper_impact_resolves_a_retired_artifact_and_names_its_state(
        neo4j_driver, clean_test_db, cli_project, domain_config):
    from seldon.cli import main

    fid = _make(neo4j_driver, cli_project, domain_config, "Figure", {"name": "fig_old", "caption": "c", "description": "d"})
    _retire(neo4j_driver, cli_project, fid)
    out = CliRunner().invoke(main, ["paper", "impact", "fig_old"])
    assert out.exit_code == 0, out.output
    assert "superseded" in out.output


@pytest.mark.usefixtures("neo4j_available")
def test_sel071_part_a_issue_affects_resolves_a_retired_section_and_names_its_state(
        neo4j_driver, clean_test_db, cli_project, domain_config):
    from seldon.cli import main

    sid = _make(neo4j_driver, cli_project, domain_config, "PaperSection", {"name": "sec_old", "title": "Old"})
    _retire(neo4j_driver, cli_project, sid)
    out = CliRunner().invoke(main, ["issue", "create", "--description", "stale figure", "--type", "stale_content",
                                    "--importance", "low", "--urgency", "low", "--detection", "audit",
                                    "--target", "content", "--affects", "sec_old"])
    assert out.exit_code == 0, out.output
    assert "superseded" in out.output
    with neo4j_driver.session(database=DB) as s:
        n = s.run("MATCH (:Issue)-[:AFFECTS]->(p:PaperSection {artifact_id: $sid}) RETURN count(p) AS c",
                  sid=sid).single()["c"]
    assert n == 1


# ------------------------------------------------------------------------------------------------ F-15

def _track(project, *rels):
    """SEL-076 (REVIEW-004 F-02): a receipt needs evidence git tracks; make the project a repository and stage it."""
    import subprocess
    if not (project / ".git").exists():
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=project, check=True)
    subprocess.run(["git", "add", "--", *rels], cwd=project, check=True)


def _result(driver, project, domain_config, name):
    return _make(driver, project, domain_config, "Result",
                 {"name": name, "value": 5, "units": "count", "description": "d"})


@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("where", ["absolute", "parent"], ids=["absolute", "parent"])
def test_sel071_part_a_result_verify_refuses_evidence_outside_the_project(
        neo4j_driver, clean_test_db, cli_project, domain_config, tmp_path_factory, where):
    from seldon.cli import main
    from seldon.core.events import read_events

    rid = _result(neo4j_driver, cli_project, domain_config, f"r_out_{where}")
    outside = tmp_path_factory.mktemp("outside") / "report.json"
    outside.write_text("{}")
    arg = str(outside) if where == "absolute" else os.path.relpath(outside, cli_project)
    assert where == "absolute" or arg.startswith("..")
    before = len(read_events(cli_project))
    out = CliRunner().invoke(main, ["result", "verify", rid, "--actor", "cc", "--evidence", arg])
    assert out.exit_code != 0, out.output
    assert "inside the project" in out.output
    assert len(read_events(cli_project)) == before


@pytest.mark.usefixtures("neo4j_available")
def test_sel071_part_a_result_verify_records_the_evidences_sha256(
        neo4j_driver, clean_test_db, cli_project, domain_config):
    from seldon.cli import main
    from seldon.core.graph import get_artifact

    rid = _result(neo4j_driver, cli_project, domain_config, "r_hash")
    report = cli_project / "reports" / "rederive.json"
    report.parent.mkdir()
    report.write_text('{"gate": "PASS"}')
    _track(cli_project, "reports/rederive.json")
    out = CliRunner().invoke(main, ["result", "verify", rid, "--actor", "cc", "--evidence",
                                    "./reports/../reports/rederive.json"])
    assert out.exit_code == 0, out.output
    with neo4j_driver.session(database=DB) as s:
        node = get_artifact(s, rid)
    assert node["verified_evidence"] == "reports/rederive.json"
    assert node["verified_evidence_sha256"] == hashlib.sha256(report.read_bytes()).hexdigest()


@pytest.mark.usefixtures("neo4j_available")
def test_sel071_part_a_verify_flags_an_evidence_file_edited_or_deleted_since(
        neo4j_driver, clean_test_db, cli_project, domain_config):
    from seldon.cli import main
    from seldon.commands import verify as V

    held = _result(neo4j_driver, cli_project, domain_config, "r_held")
    edited = _result(neo4j_driver, cli_project, domain_config, "r_edited")
    gone = _result(neo4j_driver, cli_project, domain_config, "r_gone_file")
    for rid, name in ((held, "held.json"), (edited, "edited.json"), (gone, "gone.json")):
        (cli_project / name).write_text(f'{{"r": "{name}"}}')
        _track(cli_project, name)
        out = CliRunner().invoke(main, ["result", "verify", rid, "--evidence", name])
        assert out.exit_code == 0, out.output
    clean = V.check_evidence_receipts(neo4j_driver, DB, cli_project)
    assert clean.symbol == "pass", clean.summary
    (cli_project / "edited.json").write_text('{"r": "changed"}')
    (cli_project / "gone.json").unlink()
    res = V.check_evidence_receipts(neo4j_driver, DB, cli_project)
    assert res.name == "Evidence receipts"
    assert res.symbol == "fail"
    assert "edited.json" in res.summary and "gone.json" in res.summary
    assert "held.json" not in res.summary


# ------------------------------------------------------------------------------------------------ F-16

def test_sel071_part_a_a_readers_nested_mutation_does_not_reach_the_next_read(tmp_path):
    from seldon.core import events as E

    ev = E.make_event("dispatch_finished", "dispatcher", "accepted",
                      {"task_id": "t1", "parts": [{"name": "A", "checks": ["x"]}], "waiting": {"q": [1]}})
    E.append_event(tmp_path, ev)
    with E.pass_scope():
        first = E.read_events(tmp_path)
        first[0]["payload"]["parts"].append({"name": "B"})
        first[0]["payload"]["parts"][0]["checks"].append("y")
        first[0]["payload"]["waiting"]["q"].append(2)
        second = E.read_events(tmp_path)
    assert second[0]["payload"]["parts"] == [{"name": "A", "checks": ["x"]}]
    assert second[0]["payload"]["waiting"] == {"q": [1]}
    assert json.loads(json.dumps(second[0])) == second[0]
