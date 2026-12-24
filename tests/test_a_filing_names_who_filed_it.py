"""SEL-285 Part B (factory filing faa4e17e): a filing says who filed it, or its author is told at once.

A filing with no `**Filed by:**` line registered without a word (34 of 358 on 2026-12-24, all in squiddy), and the task
that answered it was then refused with advice to pass `--to`, an option `seldon cc file` does not have.

- AD-036-R66: registration refuses such a filing (`filing_unaddressed`) and shows the line to add.
- AD-036-R67: the task that answers one registered before that names the consumer in its own header, `**Return to:**
  <repository>`, which every path that resolves its Answers header reads.

Decision: docs/design/AD-036_ADDENDUM_34_a_filing_names_who_filed_it.md.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

from seldon.commands import dispatch_worktree as W
from seldon.commands.cc import cc_group, register_task_file
from seldon.core import filing as F
from seldon.core import returns as RT
from seldon.mcp_server import seldon_cc_file, seldon_cc_register
from tests.test_dispatch_stuck_and_journal import domain_config  # noqa: F401  (fixture)
from tests.test_sel008_cross_project_waits_and_block_reason import other_db  # noqa: F401  (fixture)
from tests.test_sel013r_answers_files_its_return import _config, _invoke
from tests.test_sel023_filing_kind_hand_dispatch_file_and_push import (
    FILING, RESULT, _numbered_consumer_task, _prop, _write)
from tests.test_sel074_four_filings import _returns_in, pair  # noqa: F401  (fixture)
from tests.test_sel111_return_closes_at_merge import _to, _worktree
from tests.testdb import TEST_DATABASE

neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

UNADDRESSED = FILING.replace("**Filed by:** consumer\n", "")
#: What the squiddy filings carried instead: a header that names the consumer, which nothing reads.
FROM = FILING.replace("**Filed by:** consumer", "**From:** consumer CTAI-141, 2026-12-23.")
NAME = "2026-12-24_filing_from_consumer_x.md"
TASK_REL = "cc_tasks/2026-12-24_SEL-906_answer_the_filing.md"


def _task(answers: str, extra: str = "") -> str:
    return ("# SEL-906: answer the filing\n\n**Spend:** zero.\n**Network:** none.\n**After:** none\n"
            f"**Answers:** {answers}\n{extra}\n## 1. x\n")


def _status(root: Path) -> str:
    return subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True).stdout


def _file(tmp_path: Path, producer: Path, text: str, name: str):
    draft = tmp_path / "draft.md"
    draft.write_text(text, encoding="utf-8")
    return _invoke("file", "--project", str(producer), "--content-file", str(draft), "--name", name)


def _count(driver) -> int:
    with driver.session(database=TEST_DATABASE) as s:
        return s.run("MATCH (t:ResearchTask) RETURN count(t) AS n").single()["n"]


def _old_filing(monkeypatch, producer, driver, dc, stem="2026-12-01_filing_from_consumer_old", text=UNADDRESSED):
    """A filing registered before the refusal existed: the same registration, with the refusal out."""
    with monkeypatch.context() as m:
        m.setattr(F, "unaddressed_refusal", lambda text: None, raising=False)
        return register_task_file(project_dir=producer, config=_config(producer), driver=driver,
                                  database=TEST_DATABASE, domain_config=dc, session_id=None, actor="desktop",
                                  allow_untracked=True, task_path=_write(producer, f"cc_tasks/{stem}.md", text)
                                  )["artifact_id"]


# ------------------------------------------------------------------------------------------- the header's reading

@pytest.mark.parametrize("value, name", [
    ("consumer", "consumer"), ("`consumer`.", "consumer"), ("**consumer**", "consumer"),
    ("consumer CTAI-141 (a dispatched session)", "consumer"),
    # factory's quiet window filed two like this; the comma was recorded as part of the name.
    ("factory, scripts/quiet_window.py (FAC-198), by code at zero tokens", "factory"),
    ("critical-thinking-ai", "critical-thinking-ai"), ("icsp_notebook", "icsp_notebook"),
])
def test_the_repository_is_the_first_name_on_the_line(value, name):
    text = FILING.replace("**Filed by:** consumer", f"**Filed by:** {value}")
    assert F.registration_properties(text) == {"task_kind": "filing", "filed_by": name}
    assert F.unaddressed_refusal(text) is None


@pytest.mark.parametrize("text", [UNADDRESSED, FROM, FILING.replace("**Filed by:** consumer", "**Filed by:**"),
                                  FILING.replace("**Filed by:** consumer", "**Filed by:** <your repo>")],
                         ids=["absent", "from", "empty", "placeholder"])
def test_a_filing_with_no_readable_line_is_refused_and_shown_the_line(text):
    refusal = F.unaddressed_refusal(text)
    assert refusal.startswith(f"{F.FILING_UNADDRESSED}: ")
    assert "`**Filed by:** <repository>`" in refusal


def test_a_task_that_is_not_a_filing_is_untouched():
    task = _task("producer:F-1")
    assert F.unaddressed_refusal(task) is None and "filed_by" not in F.registration_properties(task)


# ------------------------------------------------------------------------------------------- at filing, both doors

@neo4j_tests
@pytest.mark.parametrize("door", ["cli file", "mcp file", "cli register", "mcp register"])
def test_an_unaddressed_filing_is_refused_at_every_door_and_creates_nothing(pair, tmp_path, neo4j_driver, door):
    producer, _consumer = pair
    if door == "cli file":
        got = _file(tmp_path, producer, UNADDRESSED, NAME)
        assert got.exit_code == 1
        said = got.output
    elif door == "mcp file":
        said = seldon_cc_file(UNADDRESSED, project_dir=str(producer), filename=NAME)
    else:
        path = _write(producer, f"cc_tasks/{NAME}", UNADDRESSED)
        if door == "cli register":
            got = _invoke("register", str(path), "--allow-untracked")
            assert got.exit_code == 1
            said = got.output
            assert "cite the AD or DN" not in said, "that remedy is another refusal's"
        else:
            said = seldon_cc_register(f"cc_tasks/{NAME}", project_dir=str(producer), allow_untracked=True)
        path.unlink()
    assert F.FILING_UNADDRESSED in said and "**Filed by:** <repository>" in said, said
    assert _count(neo4j_driver) == 0
    assert _status(producer) == "", "a refused filing leaves the tree as it was"


@neo4j_tests
@pytest.mark.parametrize("door", ["cli", "mcp"])
def test_a_filing_with_the_line_registers_as_before(pair, tmp_path, neo4j_driver, door):
    producer, _consumer = pair
    if door == "cli":
        got = _file(tmp_path, producer, FILING, NAME)
        assert got.exit_code == 0 and "(filed by consumer)" in got.output, got.output
    else:
        assert seldon_cc_file(FILING, project_dir=str(producer), filename=NAME).startswith("Filed: ")
    assert _count(neo4j_driver) == 1 and _status(producer) == ""


@neo4j_tests
def test_a_filing_registered_before_the_rule_is_still_reported_registered(pair, neo4j_driver, domain_config,
                                                                          monkeypatch):
    producer, _consumer = pair
    _old_filing(monkeypatch, producer, neo4j_driver, domain_config)
    again = _invoke("register", "cc_tasks/2026-12-01_filing_from_consumer_old.md")
    assert again.exit_code == 0 and "already registered" in again.output, again.output


# --------------------------------------------------------------------------- a filing registered without the line

def _commands_named(message: str) -> list:
    return [c.split() for c in re.findall(r"`seldon cc ([^`]*)`", message)]


@neo4j_tests
def test_the_refusal_names_no_option_its_command_lacks(pair, tmp_path, neo4j_driver, domain_config, monkeypatch):
    producer, _consumer = pair
    fid = _old_filing(monkeypatch, producer, neo4j_driver, domain_config)
    got = _file(tmp_path, producer, _task(f"producer:{fid[:8]}"), Path(TASK_REL).name)
    assert got.exit_code == 1 and RT.ANSWERS_UNRESOLVED in got.output
    assert f"`**{RT.HEADER_RETURN_TO}:** <consumer>`" in got.output, got.output
    # Every option it names belongs to the command it is named with, and none stands alone.
    named = _commands_named(got.output)
    assert named, got.output
    for words in named:
        known = {o for p in cc_group.commands[words[0]].params for o in p.opts}
        assert {w for w in words if w.startswith("--")} <= known, words
    assert "--" not in re.sub(r"`seldon cc [^`]*`", "", got.output), got.output
    # `cc register` prints the same refusal, without the remedy for a malformed ref.
    path = _write(producer, TASK_REL, _task(f"producer:{fid[:8]}"))
    reg = _invoke("register", str(path), "--allow-untracked")
    assert reg.exit_code == 1 and f"**{RT.HEADER_RETURN_TO}:**" in reg.output
    assert "name the filing as" not in reg.output, reg.output


@neo4j_tests
@pytest.mark.parametrize("ref", ["id", "stem"])
def test_the_answering_task_names_the_consumer_and_its_filing_closes_at_the_merge(
        pair, tmp_path, neo4j_driver, domain_config, monkeypatch, ref):
    """From `seldon cc file` to the merge, with the session's return written on its branch: the path the old advice
    left to a later hand-run command."""
    producer, consumer = pair
    _numbered_consumer_task(consumer, neo4j_driver, domain_config)
    fid = _old_filing(monkeypatch, producer, neo4j_driver, domain_config)
    named = fid[:8] if ref == "id" else "2026-12-01_filing_from_consumer_old"
    got = _file(tmp_path, producer, _task(f"producer:{named}", "**Return to:** consumer\n"), Path(TASK_REL).name)
    assert got.exit_code == 0, got.output
    with neo4j_driver.session(database=TEST_DATABASE) as s:
        tid = s.run("MATCH (t:ResearchTask {source_file: $f}) RETURN t.artifact_id AS i", f=TASK_REL).single()["i"]
    assert _prop(neo4j_driver, tid, RT.PROPERTY, TEST_DATABASE) == f"producer:{fid}"
    _write(producer, TASK_REL.replace(".md", "_RESULT.md"), RESULT)
    _to(neo4j_driver, domain_config, producer, tid, "accepted", "in_progress")
    wt = _worktree(producer, "answering")
    out = RT.write_return(wt, _config(producer), wt / TASK_REL, tid)
    assert out["status"] == "written" and out.get(RT.FILINGS_CLOSE_AT_MERGE) is True, out
    assert len(_returns_in(consumer)) == 1
    finish = {"task_id": tid, "source_file": TASK_REL, "result_path": TASK_REL.replace(".md", "_RESULT.md")}
    merged = W.file_return_at_merge(producer, _config(producer), finish)
    assert merged.get("filings_closed") == [fid], merged
    assert _prop(neo4j_driver, fid, "state", TEST_DATABASE) == "completed"


@neo4j_tests
def test_the_command_the_refusal_gives_for_a_registered_task_returns_its_answer(pair, neo4j_driver, domain_config,
                                                                                monkeypatch):
    """A task registered with no Answers header (squiddy SQ-258): run once it is on main, the command files the return
    and closes the filing."""
    producer, consumer = pair
    _numbered_consumer_task(consumer, neo4j_driver, domain_config)
    fid = _old_filing(monkeypatch, producer, neo4j_driver, domain_config)
    text = "".join(ln for ln in _task("x:y").splitlines(True) if not ln.startswith("**Answers:**"))
    register_task_file(project_dir=producer, config=_config(producer), driver=neo4j_driver, database=TEST_DATABASE,
                       domain_config=domain_config, session_id=None, actor="cc", allow_untracked=True,
                       task_path=_write(producer, TASK_REL, text))
    _write(producer, TASK_REL.replace(".md", "_RESULT.md"), RESULT)
    refused = _invoke("return", TASK_REL, "--answers", f"producer:{fid[:8]}")
    assert refused.exit_code == 1
    (words,) = _commands_named(refused.output)
    words = " ".join(words).replace("<task file>", TASK_REL).replace("<consumer>", "consumer").split()
    done = _invoke(*words)
    assert done.exit_code == 0 and "return filed" in done.output, done.output
    assert _prop(neo4j_driver, fid, "state", TEST_DATABASE) == "completed"


@neo4j_tests
def test_return_to_never_overrides_the_filings_own_line(pair, neo4j_driver, domain_config, monkeypatch):
    producer, _consumer = pair
    _old_filing(monkeypatch, producer, neo4j_driver, domain_config, text=FILING)
    ref = "producer:2026-12-01_filing_from_consumer_old"
    assert RT.resolve_answers(_task(ref, "**Return to:** consumer\n"), producer, _config(producer)).project == "consumer"
    with pytest.raises(ValueError, match="is not the repository the filing"):
        RT.resolve_answers(_task(ref, "**Return to:** elsewhere\n"), producer, _config(producer))


@neo4j_tests
def test_return_to_is_held_to_a_filing_in_the_consumers_own_graph_too(pair, neo4j_driver, domain_config):
    producer, consumer = pair
    _numbered_consumer_task(consumer, neo4j_driver, domain_config)
    ok = RT.resolve_answers(_task("consumer:SQ-041", "**Return to:** consumer\n"), producer, _config(producer))
    assert ok.project == "consumer" and not ok.local
    with pytest.raises(ValueError, match="is not the repository the answer to"):
        RT.resolve_answers(_task("consumer:SQ-041", "**Return to:** elsewhere\n"), producer, _config(producer))


def test_a_return_to_line_that_names_no_repository_is_refused(tmp_path):
    with pytest.raises(ValueError, match="Return to"):
        RT.resolve_all(_task("producer:F-1", "**Return to:** <consumer>\n"), tmp_path, {})


# --------------------------------------------------------------------------------- where a filer learns the line

def test_every_place_that_tells_a_session_to_write_a_filing_names_the_line():
    from seldon.commands.cc import cc_file
    from seldon.commands.go import _ROLE_SECTION
    from seldon.core.dispatch import KIND_GRAMMAR
    for text in (_ROLE_SECTION, seldon_cc_file.__doc__, cc_file.help or cc_file.callback.__doc__, KIND_GRAMMAR):
        assert "**Kind:** filing" in text and "**Filed by:**" in text, text[:200]
