"""SEL-223R (AD-036-R54 as amended by AD-036 ADDENDUM 31): a lesson is a record in the decision register.

The register half of SEL-223 (kept branch commit `1b1e76a8`), taken without its selection: a lesson is `kind: lesson`,
validated beside `catch`; it binds no task; it carries `applies_to` (`session`, `path:<repository path>`,
`command:<name>`, `error:<text>`) and its source quoted and hashed as a decision's source is; `seldon decision lesson`
writes it through the register's one write path (AD-033). Which lessons reach a session, and how, is factory's context
manager's (factory DN-029), so nothing here tests a selection or a launch prompt. Each test fails before SEL-223R: the
kind, the field and the verb do not exist.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from seldon.core import decisions as dr

SRC = "docs/notes.md"
NOTE = "# Notes\n\nThe widget guard refuses a compound command; a /tmp script run as one plain command passes.\n"
LESSON = "The widget guard refuses a compound command; a /tmp script run as one plain command passes."


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


def _config() -> dict:
    return {"project": {"name": "test", "domain": "research"}, "event_store": {"path": "seldon_events.jsonl"},
            "decisions": {"repository": "test"}}


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    for args in (["init", "-q", "-b", "main"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        _git(tmp_path, *args)
    (tmp_path / "seldon.yaml").write_text(yaml.safe_dump(_config()), encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / SRC).write_text(NOTE, encoding="utf-8")
    (tmp_path / "seldon_events.jsonl").write_text("", encoding="utf-8")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "init")
    return tmp_path


def _cli(repo: Path, args: list):
    from seldon.commands.decision import decision_group

    prev = Path.cwd()
    os.chdir(repo)
    try:
        return CliRunner().invoke(decision_group, args, catch_exceptions=False)
    finally:
        os.chdir(prev)


def _lesson(repo: Path, *applies: str, statement: str = LESSON, lines: str = "3-3"):
    args = ["lesson", "--statement", statement, "--source", SRC, "--lines", lines,
            "--reason", "seen in TST-000's session", "--decided-by", "cc:0000aaaa", "--date", "2026-12-12"]
    for a in applies:
        args += ["--applies-to", a]
    return _cli(repo, args)


def _base() -> dict:
    """A complete lesson record as the register stores it, less `applies_to`."""
    return {"event": "accept", "id": "test:LESSON-009", "date": "2026-12-12", "decided_by": "cc:x",
            "operator_stated": False, "kind": "lesson", "status": "accepted", "statement": LESSON,
            "source": {"path": SRC, "lines": [3, 3], "sha256": "x", "text": "t"}, "scope": ["test"],
            "rationale": {"path": SRC}, "consumer": [dr.LESSON_CONSUMER], "seq": 1, "written_by": "w",
            "prev_hash": "0" * 64, "record_hash": "x"}


def test_a_lesson_record_validates(repo):
    assert dr.validate_shape(dict(_base(), applies_to=["session"])) == []
    assert dr.validate_shape(dict(_base(), applies_to=["session", "path:src/widget.py", "command:git",
                                                       "error:too complex to verify"])) == []


def test_a_lesson_without_applies_to_is_refused_by_name(repo):
    assert "a lesson requires applies_to (AD-036-R54)" in dr.validate_shape(_base())
    bad = dr.validate_shape(dict(_base(), applies_to=["sometimes", "path:/abs/x.py", "path:../up.py", "error:"]))
    for entry in ("'sometimes'", "'path:/abs/x.py'", "'path:../up.py'", "'error:'"):
        assert any(entry in f for f in bad), (entry, bad)
    # `applies_to` is a lesson's field only.
    wrong = dict(_base(), kind="decision", applies_to=["session"])
    assert "applies_to belongs to a lesson only (AD-036-R54)" in dr.validate_shape(wrong)
    # The command refuses it too, by name, and writes nothing.
    out = _lesson(repo)
    assert out.exit_code != 0 and "applies_to" in out.output, out.output
    assert not (repo / "docs" / "decisions" / "register").exists()


def test_seldon_decision_lesson_writes_it_through_the_registers_one_write_path(repo):
    out = _lesson(repo, "session", "path:src/widget.py", "error:too complex to verify", "command:git")
    assert out.exit_code == 0, out.output
    assert "docs/decisions/register/00001_test-lesson-001_accept.yaml" in out.output, out.output
    reg = dr.Register("test", repo, dr.DEFAULT_REGISTER_DIR)
    assert reg.verify() == []                                    # the hash chain the one write path keeps
    rec = dr.fold(reg.events())["test:LESSON-001"]
    assert (rec.status, rec.get("kind"), rec.get("statement")) == ("accepted", "lesson", LESSON)
    assert rec.get("applies_to") == ["session", "path:src/widget.py", "error:too complex to verify", "command:git"]
    src = rec.get("source")
    assert src["path"] == SRC and src["lines"] == [3, 3] and src["text"] == NOTE.splitlines()[2]
    assert src["sha256"] == dr.sha256_file(repo / SRC)           # the quote is hashed as a decision's source is
    assert rec.get("scope") == ["test"]
    assert rec.get("consumer") == [dr.LESSON_CONSUMER]
    assert dr.check(repo, _config()) == []
    # Numbered in its home register, as a catch is.
    assert _lesson(repo, "session").exit_code == 0
    assert "test:LESSON-002" in dr.fold(reg.events())
    # `show` prints its keys.
    shown = _cli(repo, ["show", "test:LESSON-001"])
    assert shown.exit_code == 0 and "applies_to: session, path:src/widget.py" in shown.output, shown.output
    assert "  source: docs/notes.md:3-3" in shown.output, shown.output


def test_the_command_refuses_a_bad_span_or_a_missing_source_and_writes_nothing(repo):
    out = _lesson(repo, "session", lines="7-9")
    assert out.exit_code != 0 and "not a span" in out.output, out.output
    out = _cli(repo, ["lesson", "--statement", LESSON, "--source", "docs/absent.md", "--lines", "1",
                      "--applies-to", "session", "--reason", "r", "--decided-by", "cc:x"])
    assert out.exit_code != 0 and "docs/absent.md" in out.output, out.output
    out = _lesson(repo, "session", lines="three")
    assert out.exit_code != 0
    assert not (repo / "docs" / "decisions" / "register").exists()


def test_bind_skips_a_lesson_as_it_skips_a_catch(repo):
    assert _lesson(repo, "session").exit_code == 0
    u = dr.universe(repo, _config())
    assert dr.bind(u, f"# widget guard\n{LESSON}\nLESSON-001 test:LESSON-001", 0.0) == []
