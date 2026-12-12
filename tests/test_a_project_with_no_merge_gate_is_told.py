"""SEL-232 Part A (answers factory filing `c9b931e4`): a project that dispatches with no merge gate is told so at
adoption, at `--enable`, in `seldon go`, and when a task none of whose checks is merge evidence is registered.

`cc_tasks/2026-12-12_SEL-232_filing_c9b931e4_is_answered_a_project_that_dispatches_with_no_merge_ga.md`; the ruled
design is SEL-152's on filing 10 (`docs/evidence/filing_rulings_2026_12_05/rulings.md`); the rule is AD-034-R67
(`docs/design/AD-034_ADDENDUM_41_a_project_with_no_merge_gate_is_told_before_a_session_is_spent.md`).

The notice is a sensor: nothing here refuses an adoption, a registration or a launch (AD-034-R26 and FRICTION-002
stand). Each test was seen to fail on main's code at `6dd084f9` before the change.
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from seldon.commands import dispatch_worktree as W
from seldon.core import adopt as A
from seldon.core import dispatch as D
from tests.test_dispatch import _seldon_yaml, project  # noqa: F401  (fixture)
from tests.test_sel010r2_ooda_gate_and_adopt import PROJECT_YAML, adoptee, kit  # noqa: F401  (fixtures)

#: A task whose only checks are readers: what AR-009 carried (`grep -q`, `test -f`), none of it merge evidence.
READER_TASK = """\
# SEL-T: a task with reader checks only

**Spend:** est. 0.1M **Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (a test fixture).
**Parts:** A 1.0

## Part A: do it

- `check: grep -q x README.md` passes.
- `check: test -f README.md` passes.
"""

#: The same task with one evidence check beside the readers.
PYTEST_TASK = READER_TASK + "- `check: python -m pytest tests/test_x.py -q` passes.\n"

#: A task with no check line at all: AR-005, AR-006 and AR-007.
NO_CHECK_TASK = """\
# SEL-T: a task with no check

**Spend:** est. 0.1M **Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (a test fixture).
**Parts:** A 1.0

## Part A: do it

- judgment: the operator reads it.
"""


def _block(**over) -> dict:
    return {"enabled": True, D.EVIDENCE_COMMANDS_KEY: D.DEFAULT_EVIDENCE_COMMANDS, **over}


# ══════════════════════════════════════════════════════════════════════════════
# Adoption asks the gate, with "none" an answer the block's comment records
# ══════════════════════════════════════════════════════════════════════════════

def _answers(adoptee, kit, config=None):
    config = yaml.safe_load(PROJECT_YAML) if config is None else config
    return {k: d for k, _q, d in A.questions(adoptee, config, A.kit_config(kit), kit)}


def test_adoption_asks_the_gate_command_and_none_is_its_default(adoptee, kit):
    qs = {k: (prompt, default) for k, prompt, default in A.questions(adoptee, yaml.safe_load(PROJECT_YAML),
                                                                     A.kit_config(kit), kit)}
    assert "gate_command" in qs
    prompt, default = qs["gate_command"]
    assert default == A.NO_GATE_ANSWER == "none"
    assert "none" in prompt and "ungated" in prompt


def test_none_is_recorded_by_the_blocks_comment_and_writes_no_key(adoptee, kit):
    out = A.adoption(adoptee, _answers(adoptee, kit), kit_dir=kit)
    assert "gate_command" not in out["added"]["dispatch"]
    text = out["seldon_yaml"]
    assert A.NO_GATE_NOTE_RE.search(text), text
    block = yaml.safe_load(text)["dispatch"]
    assert "gate_command" not in block and "gate_record" not in block
    A.write_adoption(adoptee, out)
    # A second adoption asks again (the key is still absent) and writes the note once only.
    again = A.adoption(adoptee, _answers(adoptee, kit, yaml.safe_load((adoptee / "seldon.yaml").read_text())),
                       kit_dir=kit)
    assert again["seldon_yaml"] is None


def test_an_answered_gate_command_is_written_and_asked_no_more(adoptee, kit):
    out = A.adoption(adoptee, {**_answers(adoptee, kit), "gate_command": "pytest tests/ -q"}, kit_dir=kit)
    assert out["block"]["gate_command"] == "pytest tests/ -q"
    assert not A.NO_GATE_NOTE_RE.search(out["seldon_yaml"])
    A.write_adoption(adoptee, out)
    config = yaml.safe_load((adoptee / "seldon.yaml").read_text())
    assert "gate_command" not in _answers(adoptee, kit, config)


def test_a_project_with_a_gate_record_is_not_asked(adoptee, kit):
    config = {**yaml.safe_load(PROJECT_YAML), "dispatch": {"gate_record": {"ledger": "x.jsonl"}}}
    assert "gate_command" not in _answers(adoptee, kit, config)


# ══════════════════════════════════════════════════════════════════════════════
# The one line: adoption, `--enable`, and its words
# ══════════════════════════════════════════════════════════════════════════════

def test_the_line_names_what_is_blocked_and_what_clears_it():
    line = D.no_merge_gate_line(_block())
    assert line is not None
    for words in ("`ungated`", "AD-034-R26", "`dispatch.gate_command`", "`dispatch.gate_record`", "`pytest`"):
        assert words in line, words
    assert "\n" not in line


@pytest.mark.parametrize("over", [{"gate_command": "pytest -q"}, {"gate_record": {"ledger": "x"}}])
def test_either_key_silences_the_line(over):
    assert D.no_merge_gate_line(_block(**over)) is None


def test_the_adopt_cli_prints_the_line(adoptee, kit):
    from seldon.commands.dispatch import dispatch_group
    res = CliRunner().invoke(dispatch_group, ["adopt", "--project", str(adoptee), "--yes", "--dry-run",
                                              "--standing-band-ref", os.path.relpath(kit / "controls.yaml", adoptee)
                                              + "#spend.daily_tokens"])
    assert res.exit_code == 0, res.output
    assert [ln for ln in res.output.splitlines() if ln.startswith(D.NO_MERGE_GATE_PREFIX)] != []
    assert "--- seldon.yaml as it would be written ---" in res.output


def test_the_adopt_cli_with_a_gate_prints_no_line(adoptee, kit):
    from seldon.commands.dispatch import dispatch_group
    res = CliRunner().invoke(dispatch_group, ["adopt", "--project", str(adoptee), "--yes", "--dry-run",
                                              "--gate-command", "pytest tests/ -q",
                                              "--standing-band-ref", os.path.relpath(kit / "controls.yaml", adoptee)
                                              + "#spend.daily_tokens"])
    assert res.exit_code == 0, res.output
    assert D.NO_MERGE_GATE_PREFIX not in res.output


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_project_new_enable_prints_the_line(tmp_path, monkeypatch):
    from tests.test_sel019_project_new import KIT_YAML, FakeLaunchctl, _new
    from seldon.core import project_new as PN
    # sel019's kit, built here: its `kit` fixture's name is taken by sel010r2's, imported above.
    k = tmp_path / "kit"
    (k / "bin").mkdir(parents=True)
    (k / "seldon.yaml").write_text(KIT_YAML.format(agents=tmp_path / "LaunchAgents"), encoding="utf-8")
    (k / "controls.yaml").write_text(yaml.safe_dump({"spend": {"daily_tokens": 1_000_000}}), encoding="utf-8")
    monkeypatch.setattr(PN, "KIT_DIR", k)
    monkeypatch.setattr(PN, "launchctl", FakeLaunchctl())
    res = _new(tmp_path / "newproj", "--dispatch", "--enable")
    assert res.exit_code == 0, res.output
    lines = [ln for ln in res.output.splitlines() if ln.strip().startswith(D.NO_MERGE_GATE_PREFIX)]
    assert len(lines) == 1, res.output


# ══════════════════════════════════════════════════════════════════════════════
# `seldon go`: the Gate line is a warning while the state lasts
# ══════════════════════════════════════════════════════════════════════════════

def _gate_line(project_dir: Path) -> str:
    from seldon.commands.go import _get_dispatch_section
    out = _get_dispatch_section(str(project_dir))
    lines = [ln for ln in out.splitlines() if ln.startswith("**Gate")]
    assert lines, out
    return lines[0]


def test_go_warns_while_enabled_and_no_gate(project):
    line = _gate_line(project)
    assert line.startswith("**Gate: WARNING**"), line
    assert "`ungated`" in line


def test_go_describes_without_warning_when_disabled(project):
    _seldon_yaml(project, enabled=False)
    assert "WARNING" not in _gate_line(project)


def test_go_describes_without_warning_with_a_gate_command(project):
    _seldon_yaml(project, gate_command="pytest -q")
    line = _gate_line(project)
    assert "WARNING" not in line and "full only, no slices" in line


# ══════════════════════════════════════════════════════════════════════════════
# Registration: the notice, by `evidential_check`
# ══════════════════════════════════════════════════════════════════════════════

def test_reader_checks_only_get_the_notice_naming_the_evidence_commands(tmp_path):
    notice = W.merge_gate_notice(READER_TASK, _block(), cwd=tmp_path)
    assert notice is not None and notice.startswith(D.NO_MERGE_GATE_PREFIX)
    assert "2 check(s)" in notice and "`pytest`" in notice and "`ungated`" in notice


def test_no_check_line_gets_the_notice_saying_none(tmp_path):
    notice = W.merge_gate_notice(NO_CHECK_TASK, _block(), cwd=tmp_path)
    assert notice is not None and "no `check:` line" in notice


def test_declared_evidence_commands_are_the_ones_named(tmp_path):
    block = _block(**{D.EVIDENCE_COMMANDS_KEY: D.load_evidence_commands(["uv run pytest"])})
    notice = W.merge_gate_notice(PYTEST_TASK, block, cwd=tmp_path)
    assert notice is not None and "`uv run pytest`" in notice


@pytest.mark.parametrize("text,over", [
    (PYTEST_TASK, {}),
    (READER_TASK, {"gate_command": "pytest -q"}),
    (READER_TASK, {"gate_record": {"ledger": "x"}}),
    (READER_TASK, {"enabled": False}),
    (NO_CHECK_TASK, {"gate_command": "pytest -q"}),
])
def test_no_notice_with_a_gate_an_evidence_check_or_dispatch_off(tmp_path, text, over):
    assert W.merge_gate_notice(text, _block(**over), cwd=tmp_path) is None


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_registration_prints_the_notice_and_records_it_on_its_event(project, neo4j_driver):
    from seldon.commands.cc import register_task_file
    from seldon.domain.loader import load_domain_config
    from tests.testdb import TEST_DATABASE
    domain_config = load_domain_config(Path(__file__).parent.parent / "seldon" / "domain" / "research.yaml")
    config = _seldon_yaml(project)
    config["neo4j"] = {"database": TEST_DATABASE, "uri": os.getenv("NEO4J_URI", "bolt://localhost:7687")}
    (project / "seldon.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=project, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=project, check=True, capture_output=True)
    said = []
    for stem, text in (("2026-12-12_SEL-T1_readers", READER_TASK), ("2026-12-12_SEL-T2_pytest", PYTEST_TASK)):
        path = project / "cc_tasks" / f"{stem}.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text(text.replace("SEL-T", stem.split("_")[1]), encoding="utf-8")
        out = register_task_file(project_dir=project, config=config, driver=neo4j_driver, database=TEST_DATABASE,
                                 domain_config=domain_config, session_id="s", task_path=path, allow_untracked=True,
                                 emit=said.append)
        assert out["artifact_id"]
    notices = [s for s in said if s.strip().startswith(D.NO_MERGE_GATE_PREFIX)]
    assert len(notices) == 1, said
    created = [json.loads(ln) for ln in (project / "seldon_events.jsonl").read_text().splitlines() if ln.strip()]
    created = {e["payload"]["properties"]["source_file"]: e["payload"]["properties"]
               for e in created if e["event_type"] == "artifact_created"
               and "ResearchTask" in str(e["payload"].get("artifact_type"))}
    readers = created["cc_tasks/2026-12-12_SEL-T1_readers.md"]
    assert readers[D.MERGE_GATE_NOTICE_PROPERTY].startswith(D.NO_MERGE_GATE_PREFIX)
    assert D.MERGE_GATE_NOTICE_PROPERTY not in created["cc_tasks/2026-12-12_SEL-T2_pytest.md"]
