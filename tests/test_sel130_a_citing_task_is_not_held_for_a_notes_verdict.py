"""SEL-130 (AD-036 ADDENDUM 25, the gate acts where a note is written): a task that cites a note is never held for that
note's verdict, the note without a passing verdict is listed, and registration looks in the library.

The condition (`docs/evidence/sel130/cause.md`): c14 re-ran the "did you look before you designed" gate at every launch
of every task citing a note, and since SEL-095 over the note's whole family. So four receipt lines committed in
squiddy's DN-043 ADDENDUM 03 on 2026-10-21 held four squiddy tasks on 2026-12-03, none of which designs anything under
DN-043, and the dispatcher filed verdict work for them (SQ-184, SQ-194) that could not pass.

The rulings tested here:
- AD-036-R44: a task is never refused registration or launch because a note on its Governing line, or a member of that
  note's family, lacks a passing verdict (no c14 criterion; registration says UNVERIFIED and registers).
- AD-036-R45: such a note is listed (`prior_art.unverified_notes`, `seldon go`'s `## Prior-art backlog`); the
  dispatcher files no verdict work by itself (`dispatch.verdict_work.enabled` defaults to false).
- AD-036-R43: a new note without receipts is still committed only as a draft (unchanged, asserted again).
- AD-036-R47: registration runs the library arm on the task's subject, bounded, prints its hits, and a task filed with
  hits and no `**Prior art:**` line is listed; a timeout is said and refuses nothing.

Real git, the real hook and real Neo4j for the registrations, as `tests/test_cc_register_commits_note.py`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import yaml

from seldon.core import dispatch as D
from seldon.core import filing_look as FL
from seldon.core import prior_art as pa
from seldon.core import verdict_work as VW
from tests.test_cc_register_commits_note import _git, _status, make_repo, seldon_cc_register

BASE = "docs/design/AD-098_base.md"
ADDENDUM = "docs/design/AD-098_ADDENDUM_03_revision_retirement.md"
TASK = "cc_tasks/2026-12-04_SEL-T_a_fix_under_ad_098.md"
NEW_NOTE = "docs/design/AD-097_a_new_design.md"

#: The DN-043 ADDENDUM 03 defect, reproduced: a library receipt whose rows field holds prose.
MALFORMED = ("# AD-098 ADDENDUM 03 revision retirement\n\n## 2. Prior art\n\n### External\n\n"
             '- library receipt: query "retirement of a revision" | release lib.json sha256:' + "a" * 64
             + " | rows the three passages on retirement and holds\n\n### Internal\n\n"
             '- internal receipt: query "unit of extraction" | repo sib@{sib} | hits docs/design/DN-001_unit.md:5\n')


def _fake_look(tmp_path: Path, body: str) -> list:
    """A `prior_art.filing_look.command` standing in for the library worker: it reads the request on stdin, as the
    worker does, and runs `body`."""
    script = tmp_path / "fake_look.py"
    script.write_text("import json, sys, time\nreq = json.loads(sys.stdin.read())\n" + body, encoding="utf-8")
    return [sys.executable, str(script)]


def _set_look(repo, **block) -> None:
    config = repo["config"]
    config["prior_art"]["filing_look"] = block
    (repo["dir"] / "seldon.yaml").write_text(yaml.safe_dump(config))
    _git(repo["dir"], "add", "seldon.yaml")
    _git(repo["dir"], "commit", "-qm", "configure the filing look")


@pytest.fixture
def held_family(tmp_path, monkeypatch):
    """A baseline base note and a committed addendum whose receipt is malformed: the DN-043 family as found."""
    r = make_repo(tmp_path, monkeypatch)
    d = r["dir"]
    (d / BASE).write_text("# AD-098 a baseline note\n\nWritten before the gate.\n", encoding="utf-8")
    (d / "docs/design/AD-036_baseline.txt").write_text(f"docs/design/OLD.md\n{BASE}\n", encoding="utf-8")
    _git(d, "add", "-A")
    _git(d, "commit", "-qm", "a baseline note")
    (d / ADDENDUM).write_text(MALFORMED.format(sib=r["sib_sha"]), encoding="utf-8")
    _git(d, "add", ADDENDUM)
    _git(d, "commit", "-qm", "an addendum, committed through the hook (addenda are exempt)")
    (d / TASK).write_text(f"# CC Task: SEL-T a fix under AD-098\n\n**Governing:** AD-098 ADDENDUM 03 (`{ADDENDUM}`).\n"
                          "**Model:** primary\n\nA fix that designs nothing new under AD-098.\n", encoding="utf-8")
    _git(d, "add", TASK)
    _git(d, "commit", "-qm", "a task file")
    return r


# ------------------------------------------------------------------------------------------- R44: never held

@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_a_task_citing_a_family_with_a_malformed_receipt_registers_and_says_it_is_not_held(held_family):
    d = held_family["dir"]
    out = seldon_cc_register(TASK, project_dir=str(d))
    assert out.startswith("Registered:"), out
    assert f"UNVERIFIED: {ADDENDUM}" in out and "rows must be a comma-separated list" in out, out
    assert "not held" in out and "refuses this task" not in out, out
    # The verdict was recorded once, at registration (R37), and it is a FAIL: the verifier reports as before.
    rows = D.governing_unverified(d, d / TASK)
    assert [r["note"] for r in rows] == [ADDENDUM] and "malformed" in rows[0]["why"]


def _dispatch_project(tmp_path):
    from tests.test_dispatch import _commit, _controls, _seldon_yaml, _task_file
    import subprocess
    p = tmp_path / "proj"
    p.mkdir()
    for args in (["init", "-b", "main"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        subprocess.run(["git", *args], cwd=p, check=True, capture_output=True)
    _controls(p)
    _seldon_yaml(p)
    (p / ".gitignore").write_text(".seldon/\nlogs/\n.claude/\n", encoding="utf-8")
    task = _task_file(p, "2026-12-04_SEL-T_probe")
    _commit(p, "init")
    return p, task


def test_a_task_whose_governing_family_fails_is_a_launch_candidate(tmp_path, monkeypatch):
    """The seam: `evaluate` carries no c14. The note is on the row (`governing_unverified`), outside the criteria."""
    from tests.test_dispatch import _evaluate
    p, task = _dispatch_project(tmp_path)
    clean = _evaluate(p, task)
    unverified = [{"note": ADDENDUM, "why": "prior-art verdict is fail for its family: rows must be a list"}]
    monkeypatch.setattr(D, "governing_unverified", lambda project_dir, task_file: unverified)
    row = _evaluate(p, task)
    assert "c14" not in row["criteria"]
    assert row["eligible"] == clean["eligible"] and row["failed"] == clean["failed"]
    assert row["governing_unverified"] == unverified
    assert D.first_refusal_reason(row) == D.first_refusal_reason(clean)


# ----------------------------------------------------------------------------------------- R45: listed, not filed

@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_the_note_appears_in_the_list_of_notes_without_a_passing_verdict(held_family):
    from seldon.commands import go as G
    d = held_family["dir"]
    seldon_cc_register(TASK, project_dir=str(d))
    listed = pa.unverified_notes(d, held_family["config"])
    assert [x["family"] for x in listed] == [BASE]
    assert listed[0]["recorded"] is True and "malformed" in listed[0]["why"]
    assert ADDENDUM in listed[0]["members"]
    section = G._get_prior_art_backlog_section(str(d))
    assert section is not None and BASE in section and "AD-036-R45" in section


def test_no_verdict_task_is_filed_by_the_pass(tmp_path, monkeypatch):
    """The dispatcher stops filing verdict work by itself: off by default, so the pass's stage returns before it reads
    the graph or files anything, whatever the rows say."""
    from seldon.commands import dispatch as S
    assert VW.load_settings(None)["enabled"] is False
    assert VW.load_settings({"enabled": True})["enabled"] is True        # a project may still opt in
    rows = [{"candidate": True, "task_id": "t", "source_file": TASK,
             "governing_unverified": [{"note": ADDENDUM, "why": "fail"}], "criteria": {}}]
    filed = []
    monkeypatch.setattr("seldon.core.filing.file_task", lambda *a, **k: filed.append(a))
    cfg = {VW.CONFIG_KEY: VW.load_settings(None), "notify": None}
    out = S._verdict_work(tmp_path, None, cfg, rows, driver=None, database=None, dry_run=False)
    assert out["filed"] == [] and filed == []


# ------------------------------------------------------------------------------------ R43: drafts, unchanged

@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_a_new_note_with_no_receipts_is_still_committed_only_as_a_draft(tmp_path, monkeypatch):
    from seldon.core import hooks as H
    r = make_repo(tmp_path, monkeypatch)
    d = r["dir"]
    (d / NEW_NOTE).write_text("# AD-097 a new design\n\nNo prior art section at all.\n", encoding="utf-8")
    # A plain commit of the note is refused by the hook (ruling 1, unchanged) ...
    _git(d, "add", NEW_NOTE)
    refused = _git(d, "commit", "-qm", "design: AD-097", check=False)
    assert refused.returncode != 0
    _git(d, "reset", "-q")
    # ... and registration commits it only as a declared draft.
    (d / "cc_tasks/2026-12-04_SEL-T_new.md").write_text(
        "# CC Task: new\n\n**Governing:** AD-097 (the new design).\n**Model:** primary\n\nBuild it.\n", encoding="utf-8")
    out = seldon_cc_register("cc_tasks/2026-12-04_SEL-T_new.md", project_dir=str(d), allow_untracked=True)
    assert out.startswith("Registered:"), out
    assert H.is_draft(_git(d, "log", "-1", "--format=%s").stdout)
    assert _status(r, "docs/design") == ""


# ----------------------------------------------------------------------------------- R47: the look at filing

@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_a_fix_task_on_a_subject_the_library_holds_prints_a_library_hit_and_is_listed_without_its_line(
        held_family, tmp_path):
    from seldon.commands import go as G
    d = held_family["dir"]
    hit = {"graph": "lib", "origin": "own", "release": "lib.json", "sha256": "a" * 64,
           "hits": [{"doc_id": "rfc8493", "row": "rfc8493#b170:1-9", "text": "a bag is complete when"}]}
    _set_look(held_family, command=_fake_look(tmp_path, f"print(json.dumps({hit!r}), flush=True)\n"), timeout_s=30)
    out = seldon_cc_register(TASK, project_dir=str(d))
    assert out.startswith("Registered:"), out
    assert "Library: 1 hit(s)" in out and "rfc8493#b170:1-9" in out, out
    assert "**Prior art:**" in out                                      # the line a filer adds to say why
    section = G._get_prior_art_backlog_section(str(d))
    assert section is not None and TASK in section, section


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_a_task_that_says_why_against_its_hits_is_not_listed(held_family, tmp_path):
    from seldon.commands import go as G
    d = held_family["dir"]
    hit = {"graph": "lib", "origin": "own", "release": "lib.json", "sha256": "a" * 64,
           "hits": [{"doc_id": "rfc8493", "row": "rfc8493#b170:1-9", "text": "a bag is complete when"}]}
    _set_look(held_family, command=_fake_look(tmp_path, f"print(json.dumps({hit!r}), flush=True)\n"), timeout_s=30)
    text = (d / TASK).read_text(encoding="utf-8").replace(
        "**Model:** primary\n", "**Model:** primary\n**Prior art:** RFC 8493 is about bags; this fix is not.\n")
    (d / TASK).write_text(text, encoding="utf-8")
    _git(d, "add", TASK)
    _git(d, "commit", "-qm", "the task says why")
    seldon_cc_register(TASK, project_dir=str(d))
    section = G._get_prior_art_backlog_section(str(d)) or ""
    assert TASK not in section


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_registration_is_not_refused_when_the_look_times_out_and_says_so(held_family, tmp_path):
    d = held_family["dir"]
    _set_look(held_family, command=_fake_look(tmp_path, "time.sleep(30)\n"), timeout_s=1)
    out = seldon_cc_register(TASK, project_dir=str(d))
    assert out.startswith("Registered:"), out
    assert "Library: timed out after 1 s" in out and "prior_art.filing_look.timeout_s" in out, out


def test_a_look_that_timed_out_keeps_the_graphs_that_answered_and_names_the_ones_dropped(tmp_path):
    """The bound drops whole graphs, never part of one: the worker prints a line per graph as it answers."""
    first = {"graph": "own-graph", "origin": "own", "release": "r.json", "sha256": "b" * 64,
             "hits": [{"doc_id": "x", "row": "x#b1:0-9", "text": "t"}]}
    cmd = _fake_look(tmp_path, f"print(json.dumps({first!r}), flush=True)\ntime.sleep(30)\n")
    res = FL.run(tmp_path, {"command": cmd, "timeout_s": 2, "hits_shown": 3}, "a subject",
                 graphs=["own-graph", "shared-graph"])
    assert res["timed_out"] is True
    assert [g["graph"] for g in res["answered"]] == ["own-graph"] and res["dropped"] == ["shared-graph"]
    text = FL.render(res, {"timeout_s": 2})
    assert "timed out after 2 s" in text and "shared-graph" in text and "x#b1:0-9" in text


def test_the_worker_prints_one_line_per_graph_from_the_library_arm(tmp_path, monkeypatch, capsys):
    """The default command's body, in this process, with the arm's graphs stood in for."""
    class Lib:
        def __init__(self, name):
            self.name = name

        def search(self, query, k=None):
            return {"graph": self.name, "query": query, "release": "r.json", "sha256": "c" * 64, "rows": [],
                    "hits": [{"doc_id": "doc", "rows": [{"receipt": {"row_id": "doc#b2:0-9"}, "text": "held text"}]}]}

        def close(self):
            pass

    class Libs:
        def __init__(self, s, graphs=None):
            self.libs = {"g1": Lib("g1")}
            self.origin = {"g1": "own"}

        def close(self):
            pass

    monkeypatch.setattr(pa, "Libraries", Libs)
    monkeypatch.setattr(pa, "settings", lambda project_dir, config: object())
    monkeypatch.setattr(FL, "_config", lambda project_dir: {"prior_art": {}})
    FL.worker(json.dumps({"project_dir": str(tmp_path), "query": "q", "k": 3}))
    lines = [json.loads(x) for x in capsys.readouterr().out.splitlines()]
    assert lines[0]["graph"] == "g1" and lines[0]["hits"][0]["row"] == "doc#b2:0-9"
    assert lines[-1] == {"done": True}


def test_a_project_with_no_served_graph_is_told_so_without_a_child_process(tmp_path, monkeypatch):
    r = make_repo(tmp_path, monkeypatch)
    calls = []
    monkeypatch.setattr(FL, "run", lambda *a, **k: calls.append(a))
    res, text = FL.look(r["dir"], r["config"], "# SEL-T: a fix\n")
    assert calls == [] and res["not_searched"] and text.startswith("Library: not searched (no library graph")
    assert "failed" not in text


def test_the_subject_is_the_title_without_its_task_code():
    assert FL.subject("# SEL-130: the gate acts where a note is written\n\nbody") == \
        "the gate acts where a note is written"
    assert FL.subject("# CC Task: probe\n") == "probe"
