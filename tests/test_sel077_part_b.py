"""SEL-077 Part B: timestamps, command words and paper sync (REVIEW-004 F-07, F-08, F-10).

`cc_tasks/2026-11-30_SEL-077_the_supervisors_inspection_record_premise_timeouts_and_the_smaller_review_004_findings.md`;
review record `docs/reviews/2026-11-30_REVIEW-004_review_884_changed_lines_of_seldon_code_merged_since_3b2d2be1/`.

* F-07: one timestamp parser (`seldon.core.timestamps.parse_ts`) returns an aware UTC datetime or None, and
  `dispatch`, `stations` and `interruption` use it; no module in `seldon/` redefines a name it never used (pyflakes
  F811, `RedefinedWhileUnused`).
* F-08: a bare relative argument (`scripts/hive.py`, not `./scripts/hive.py`) that names a file under the checkout is
  not joined to it (SEL-071's reading of POSIX `exec`), so each config load that resolves a command warns about it.
* F-10: `paper sync` reports a section's retired references whatever its status, not only for an updated one.
"""
from __future__ import annotations

import os
import sys
import warnings
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from click.testing import CliRunner

from tests.testdb import TEST_DATABASE

DB = TEST_DATABASE
SELDON_PKG = Path(__file__).resolve().parent.parent / "seldon"
RESEARCH_YAML = SELDON_PKG / "domain" / "research.yaml"


# ================================================================== F-07: one timestamp parser, UTC

def test_sel077_part_b_no_module_redefines_a_name_it_never_used():
    """pyflakes F811 over the package: the class of REVIEW-003 F-21 and REVIEW-004 F-07, where a second definition
    silently replaced the first for every caller."""
    from pyflakes import checker, messages
    import ast

    found = []
    for path in sorted(SELDON_PKG.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for m in checker.Checker(tree, filename=str(path)).messages:
            if isinstance(m, messages.RedefinedWhileUnused):
                found.append(f"{path.relative_to(SELDON_PKG.parent)}:{m.lineno}: {m.message % m.message_args}")
    assert found == []


def test_sel077_part_b_parse_ts_returns_utc_or_none():
    from seldon.core.timestamps import parse_ts

    utc = datetime(2026, 11, 29, tzinfo=timezone.utc)
    assert parse_ts("2026-11-29T00:00:00Z") == utc
    naive = parse_ts("2026-11-29T00:00:00")
    assert naive == utc and naive.tzinfo is not None, "a naive timestamp is read as UTC"
    shifted = parse_ts("2026-11-29T02:00:00+02:00")
    assert shifted == utc and shifted.utcoffset() == timedelta(0)
    assert parse_ts(datetime(2026, 11, 29)) == utc
    assert parse_ts(None) is None and parse_ts("") is None and parse_ts("not a time") is None
    # A naive timestamp subtracts from an aware now (REVIEW-004 F-07: `now - written` raised TypeError).
    assert (datetime(2026, 11, 29, 0, 5, tzinfo=timezone.utc) - parse_ts("2026-11-29T00:00:00")).total_seconds() == 300


def test_sel077_part_b_dispatch_stations_and_interruption_share_the_parser():
    from seldon.core import dispatch as D
    from seldon.core import interruption as I
    from seldon.core import stations as Q
    from seldon.core.timestamps import parse_ts

    assert D._parse_ts is parse_ts and Q._parse_ts is parse_ts and I._parse_ts is parse_ts


# ================================================================== F-08: a bare relative argument is warned about

@pytest.fixture
def checkout(tmp_path):
    base = tmp_path / "kit"
    (base / "scripts").mkdir(parents=True)
    (base / "scripts" / "hive.py").write_text("")
    return base


def _bare_warnings(record) -> list:
    from seldon.core import hive as HV
    return [str(w.message) for w in record if issubclass(w.category, HV.BareRelativeArgumentWarning)]


def test_sel077_part_b_the_hive_load_warns_about_a_bare_relative_argument(checkout):
    from seldon.core import hive as HV

    with pytest.warns(HV.BareRelativeArgumentWarning) as record:
        out = HV.load_hive({"mint_command": "{python} scripts/hive.py mint"}, checkout)
    (msg,) = _bare_warnings(record)
    assert "dispatch.hive.mint_command" in msg and "scripts/hive.py" in msg and "./scripts/hive.py" in msg
    assert out["mint_command"].split()[1] == "scripts/hive.py", "the word is still not joined: a warning, no rewrite"


@pytest.mark.parametrize("command", [
    "{python} ./scripts/hive.py mint",       # written relative on its face: joined, nothing to warn about
    "{python} scripts/absent.py mint",       # names no file under the checkout
    "{python} -m x key=scripts/hive.py",     # not a bare path word
    "scripts/hive.py mint",                  # the program word, joined by execvp's rule
    "{python} hive.py",                      # no slash: never joined, before or after SEL-071
], ids=["dot-slash", "absent", "key-value", "program-word", "no-slash"])
def test_sel077_part_b_no_warning_for_words_that_are_not_bare_relative_files(checkout, command):
    from seldon.core import hive as HV

    with warnings.catch_warnings(record=True) as record:
        warnings.simplefilter("always")
        HV.load_hive({"mint_command": command}, checkout)
    assert _bare_warnings(record) == []


def test_sel077_part_b_project_premises_warn_about_a_bare_relative_argument(checkout):
    from seldon.core import hive as HV
    from seldon.core import lane as LN

    with pytest.warns(HV.BareRelativeArgumentWarning, match=r"dispatch\.premises\[0\]\.check"):
        LN.load_premises([{"statement": "s", "check": "{python} scripts/hive.py check"}], checkout)


def test_sel077_part_b_the_reference_class_warns_about_a_bare_relative_argument(checkout):
    from seldon.core import hive as HV
    from seldon.core import reference_class as RC

    config = {"registration": {"reference_class": {"command": ["{python}", "scripts/hive.py", "{task}"]}}}
    with pytest.warns(HV.BareRelativeArgumentWarning, match=r"registration\.reference_class\.command"):
        RC.settings(checkout, config)


def test_sel077_part_b_the_secret_scan_warns_about_a_bare_relative_argument(checkout):
    from seldon.core import desktop_commit as DC
    from seldon.core import hive as HV

    config = {"desktop_commit": {"scan": {"roots": ["handoffs/"], "command": ["{python}", "scripts/hive.py"]}}}
    with pytest.warns(HV.BareRelativeArgumentWarning, match=r"desktop_commit\.scan\.command"):
        DC.settings(checkout, config)


# ================================================================== F-10: retired references for every status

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
        f"project:\n  name: sel077-test\n  domain: research\n"
        f"neo4j:\n  uri: {uri}\n  username: {username}\n"
        f"  password: {password}\n  database: {DB}\n"
    )
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _result(driver, project, domain_config, name):
    from seldon.core.artifacts import create_artifact
    return create_artifact(project_dir=project, driver=driver, database=DB, domain_config=domain_config,
                           artifact_type="Result", properties={"name": name, "value": 1, "units": "count",
                                                               "description": "d"},
                           actor="human", authority="accepted")


def _retire(driver, project, artifact_id, state="superseded"):
    from seldon.core.artifacts import update_artifact
    update_artifact(project_dir=project, driver=driver, database=DB, artifact_id=artifact_id,
                    properties={"state": state}, actor="cc", authority="accepted")


def _artifact(driver, artifact_id) -> dict:
    with driver.session(database=DB) as s:
        return dict(s.run("MATCH (a:Artifact {artifact_id: $id}) RETURN a", id=artifact_id).single()["a"])


@pytest.mark.usefixtures("neo4j_available")
def test_sel077_part_b_an_unchanged_section_reports_a_reference_retired_since_its_last_sync(
        neo4j_driver, clean_test_db, cli_project, domain_config):
    from seldon.paper import sync as PS

    rid = _result(neo4j_driver, cli_project, domain_config, "r_later")
    section = cli_project / "paper" / "sections" / "01_intro.md"
    section.parent.mkdir(parents=True)
    section.write_text("# Intro\n\nWe found {{result:r_later:value}} things.\n")
    first = PS.sync_section(neo4j_driver, DB, cli_project, domain_config, section, None, register_untracked=True)
    assert first.refs_retired == []
    _retire(neo4j_driver, cli_project, rid)
    out = PS.sync_section(neo4j_driver, DB, cli_project, domain_config, section,
                          _artifact(neo4j_driver, first.artifact_id))
    assert out.status == "unchanged"
    assert out.refs_retired == ["result:r_later (superseded)"]


@pytest.mark.usefixtures("neo4j_available")
def test_sel077_part_b_paper_sync_prints_retired_references_for_registered_and_unchanged_sections(
        neo4j_driver, clean_test_db, cli_project, domain_config):
    from seldon.cli import main

    rid = _result(neo4j_driver, cli_project, domain_config, "r_old")
    _retire(neo4j_driver, cli_project, rid, "withdrawn")
    section = cli_project / "paper" / "sections" / "01_intro.md"
    section.parent.mkdir(parents=True)
    section.write_text("# Intro\n\nWe found {{result:r_old:value}} things.\n")
    note = "note: result:r_old (withdrawn) is retired; the reference resolves to it"
    registered = CliRunner().invoke(main, ["paper", "sync", "--register-untracked"])
    assert registered.exit_code == 0, registered.output
    assert "REGISTERED" in registered.output and note in registered.output
    unchanged = CliRunner().invoke(main, ["paper", "sync"])
    assert unchanged.exit_code == 0, unchanged.output
    assert "unchanged" in unchanged.output and note in unchanged.output
