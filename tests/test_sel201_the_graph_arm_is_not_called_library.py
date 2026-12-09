"""SEL-201 (AD-036 ADDENDUM 29, AD-036-R59..R61): seldon's prior-art "library" arm is renamed the graph arm.

The operator ruled on 2026-12-05 that "Library" names one thing, factory's Library (filing f8637fd8). The arm searches
built graph indexes, so it is named for them. What is pinned here, all synthetic (tests/test_prior_art.py's `proj`
and its stub library):

- `seldon prior-art search --graphs` is the arm, `--graph NAME` still picks one graph, and `--library` is refused
  with one line naming `--graphs` and the addendum;
- a new search writes `graph receipt:` and logs `arm: graphs`;
- `seldon prior-art verify` passes a `library receipt:` line, a `graph receipt:` line, and both, against one release
  (history is not rewritten: an old receipt stays valid for all time);
- the config reader takes `prior_art.graphs`, still reads `prior_art.library` alone, and refuses a block naming both;
- registration's look and `seldon go` say "Graphs:" / "graph", never "Library:", for this arm.
"""
from __future__ import annotations

import json

import pytest
import yaml
from click.testing import CliRunner

from seldon.commands import prior_art as cmd
from seldon.core import filing_look as FL
from seldon.core import prior_art as pa
from tests.test_prior_art import LIB_SHA, StubLibrary, _note, proj  # noqa: F401  (proj is a fixture)


def _rename_key(proj):
    """The block with `graphs` in place of `library`, as the renamed config writes it."""
    block = proj["config"]["prior_art"]
    block["graphs"] = block.pop("library")
    return proj


class _FakeGraphs:
    """Stands in for `pa.Libraries` in `run_search`: one answering graph, recording which graphs it was asked for."""
    asked: list = []

    def __init__(self, s, graphs=None):
        _FakeGraphs.asked.append(graphs)
        self.not_searched = []

    def search(self, query):
        return [{"graph": "seldon-biblio", "origin": "own", "query": query, "release": "lib.json",
                 "sha256": LIB_SHA, "rows": ["doc#b1:0-9"], "hits": [], "release_sealed": True}]

    def close(self):
        pass


@pytest.fixture
def fake_graphs(proj, monkeypatch):
    """The stand-in arm, and the project's config written as its seldon.yaml (a search resolves its project by it)."""
    (proj["dir"] / "seldon.yaml").write_text(yaml.safe_dump(proj["config"]))
    _FakeGraphs.asked = []
    monkeypatch.setattr(pa, "Libraries", _FakeGraphs)
    return _FakeGraphs


# --------------------------------------------------------------------------- the CLI flag

def test_graphs_flag_searches_what_library_searched_and_graph_still_picks_one(proj, fake_graphs, monkeypatch):
    monkeypatch.chdir(proj["dir"])
    r = CliRunner(mix_stderr=False).invoke(cmd.search_command, ["unit of extraction", "--graphs", "--json"])
    assert r.exit_code == 0, r.output + r.stderr
    out = json.loads(r.stdout)
    assert out["arm"] == "graphs" and fake_graphs.asked == [None]
    r = CliRunner(mix_stderr=False).invoke(cmd.search_command, ["q", "--graphs", "--graph", "seldon-biblio"])
    assert r.exit_code == 0, r.output + r.stderr
    assert fake_graphs.asked[-1] == ("seldon-biblio",)


def test_graph_without_graphs_is_refused_naming_graphs(proj, monkeypatch):
    monkeypatch.chdir(proj["dir"])
    r = CliRunner(mix_stderr=False).invoke(cmd.search_command, ["q", "--internal", "--graph", "x"])
    assert r.exit_code != 0 and "--graphs" in r.stderr


def test_library_flag_is_refused_with_one_line_naming_graphs_and_the_addendum(proj, fake_graphs, monkeypatch):
    monkeypatch.chdir(proj["dir"])
    r = CliRunner(mix_stderr=False).invoke(cmd.search_command, ["q", "--library"])
    assert r.exit_code != 0
    err = [x for x in r.stderr.splitlines() if "--library" in x]
    assert len(err) == 1, r.stderr
    assert "--graphs" in err[0] and "AD-036 ADDENDUM 29" in err[0]
    assert fake_graphs.asked == []                                  # nothing was searched


def test_run_search_refuses_the_old_arm_name(proj, fake_graphs):
    with pytest.raises(pa.PriorArtError, match="--graphs"):
        cmd.run_search("library", "q", project_dir=proj["dir"], config=proj["config"])


# --------------------------------------------------------------------------- the writer and the query log

def test_a_new_search_writes_a_graph_receipt_and_logs_arm_graphs(proj, fake_graphs):
    out = cmd.run_search("graphs", "unit of extraction", project_dir=proj["dir"], config=proj["config"])
    assert out["receipts"] == [f'- graph receipt: query "unit of extraction" | graph seldon-biblio | release lib.json '
                               f"sha256:{LIB_SHA} | rows doc#b1:0-9"]
    assert not any("library receipt" in r for r in out["receipts"])
    s = pa.settings(proj["dir"], proj["config"])
    rows = [json.loads(x) for x in s.log.read_text().splitlines()]
    assert [r["arm"] for r in rows] == ["graphs"]


def test_the_receipt_writer_writes_only_the_new_form():
    line = pa.Library.receipt({"query": "q", "release": "r.json", "sha256": LIB_SHA, "rows": ["a#b"]})
    assert line.startswith("- graph receipt: ")


# --------------------------------------------------------------------------- the reader: both forms, for all time

def _body(proj, external_lines: list) -> str:
    return ("# AD-099 a note\n\n## 2. Prior art\n\n### External\n\n" + "\n".join(external_lines)
            + f'\n\n### Internal\n\n- internal receipt: query "unit of extraction" | repo sib@{proj["sha"]} '
              f"| hits docs/design/DN-001_unit.md:5\n\n## 3. Decisions\n")


def _line(form: str) -> str:
    return f'- {form} receipt: query "unit of extraction" | release lib.json sha256:{LIB_SHA} | rows lesson:x#p1:1:0-9'


@pytest.mark.parametrize("forms", [["library"], ["graph"], ["library", "graph"]],
                         ids=["old_form", "new_form", "both_forms"])
def test_verify_passes_old_new_and_both_receipt_forms_against_one_release(proj, forms):
    s = pa.settings(proj["dir"], proj["config"])
    note = _note(proj, "AD-099_x.md", _body(proj, [_line(f) for f in forms]))
    v = pa.verify_note(note, s, library=StubLibrary())
    assert v.verdict == "pass", [(r.raw, r.status, r.detail, r.error) for r in v.receipts]
    graph_receipts = [r for r in v.receipts if r.kind == pa.GRAPH_KIND]
    assert len(graph_receipts) == len(forms) and all(r.status == pa.PASS for r in graph_receipts)
    # The note is never rewritten: each receipt keeps the words it was written in.
    assert [r.raw.split(" receipt:")[0].lstrip("- ") for r in graph_receipts] == forms


def test_verify_logs_arm_graphs(proj):
    s = pa.settings(proj["dir"], proj["config"])
    pa.verify_note(_note(proj, "AD-099_x.md", _body(proj, [_line("library")])), s, library=StubLibrary())
    rows = [json.loads(x) for x in s.log.read_text().splitlines()]
    assert {r["arm"] for r in rows} == {"internal", "graphs"}


def test_an_unknown_receipt_word_names_the_graph_form():
    p = pa._parse_receipt("External", "graph", 'query "q" | nonsense', 1, "n.md", "- graph receipt: x")
    assert p.error and "release" in p.error


# --------------------------------------------------------------------------- the config key

def test_the_config_reader_takes_prior_art_graphs(proj):
    s = pa.settings(proj["dir"], _rename_key(proj)["config"])
    assert s.library_k == 20 and s.library_graph == proj["tmp"] / "nolib"


def test_the_config_reader_still_reads_library_alone(proj):
    """The promoted release requires `library` (SEL-114's pin), so seldon.yaml keeps it until a follow-up switches it
    after this release is promoted; this release reads either key."""
    assert pa.settings(proj["dir"], proj["config"]).library_k == 20


def test_a_block_naming_both_graphs_and_library_is_refused_naming_both(proj):
    block = proj["config"]["prior_art"]
    block["graphs"] = dict(block["library"])
    with pytest.raises(pa.PriorArtError) as exc:
        pa.settings(proj["dir"], proj["config"])
    assert "graphs" in str(exc.value) and "library" in str(exc.value)


def test_a_block_naming_neither_is_refused_naming_graphs(proj):
    del proj["config"]["prior_art"]["library"]
    with pytest.raises(pa.PriorArtError, match="graphs"):
        pa.settings(proj["dir"], proj["config"])


# --------------------------------------------------------------------------- printed lines

@pytest.mark.parametrize("res", [
    {"query": "q", "answered": [{"graph": "g", "hits": [{"doc_id": "d", "row": "d#1", "text": "t"}]}],
     "dropped": [], "timed_out": False, "seconds": 1.0, "error": None},
    {"query": "q", "answered": [], "dropped": [], "timed_out": False, "seconds": 1.0, "error": None},
    {"query": "q", "answered": [], "dropped": ["g"], "timed_out": True, "seconds": 1.0, "error": None},
    {"query": "q", "answered": [], "dropped": [], "timed_out": False, "seconds": 0.0, "error": "boom"},
    {"query": "q", "answered": [], "dropped": [], "timed_out": False, "seconds": 0.0, "error": None,
     "not_searched": "no graph with a served export: none declared"},
], ids=["hits", "no_hit", "timed_out", "failed", "not_searched"])
def test_registrations_look_prints_graphs_never_library(res):
    text = FL.render(res, {"timeout_s": 1})
    assert text.startswith("Graphs:") and "Library" not in text and "library" not in text, text


def test_registration_says_graphs_when_no_graph_is_served(proj, monkeypatch):
    proj["config"]["prior_art"]["filing_look"] = {"enabled": True}
    _res, text = FL.look(proj["dir"], proj["config"], "# SEL-1: a subject\n")
    assert text.startswith("Graphs: not searched (no graph with a served export") and "ibrary" not in text, text


def test_seldon_go_says_graph_hits_never_library(monkeypatch, tmp_path):
    from seldon.commands import go
    monkeypatch.setattr(go, "load_project_config", lambda d: {"prior_art": {}})
    monkeypatch.setattr(pa, "unverified_notes", lambda *a, **k: [])
    monkeypatch.setattr(FL, "unanswered", lambda d: [{"task_id": "t1234567", "source_file": "cc_tasks/x.md",
                                                     "hits": 2}])
    monkeypatch.setattr(go, "_open_task_ids", lambda d, ids: set(ids))
    text = go._get_prior_art_backlog_section(str(tmp_path))
    assert "graph hits" in text and "ibrary" not in text, text


def test_the_own_graph_notice_names_the_graph_arm(proj, monkeypatch):
    g = proj["dir"] / "graphs" / "mine"
    g.mkdir(parents=True)
    monkeypatch.setattr(pa, "_own_graph_dirs", lambda s: [("mine", g)])
    monkeypatch.setattr(pa, "served_export_reason", lambda p: "no served export")
    notice = pa.own_graph_notice(proj["dir"], proj["config"])
    assert "graph arm" in notice and "ibrary" not in notice, notice
