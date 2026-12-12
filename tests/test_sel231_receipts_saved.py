"""SEL-231 (AD-036 ADDENDUM 30, AD-036-R62, R63): a prior-art search saves its receipts, and a graph search whose rows
were read and found off-topic has a receipt form that verify checks.

Factory's filing `2e6adc3a` met two frictions: `seldon prior-art search` printed receipts that a note's author then
copied by hand (the query log kept no receipt text), and a graph search whose every row shared only words with the
query had no receipt form that said "read, none on topic". What is pinned here, all synthetic
(tests/test_prior_art.py's `proj` and its stub library) except the last two tests, which read factory DN-026 and
DN-027 as committed (snapshots in docs/evidence/sel231/factory_notes/, with their factory commit and sha256):

- a search saves its receipts in the store beside the query log, content-addressed, and returns the one line a note
  cites (`- saved receipt: <id>`); the same search with the same receipts saves nothing new and returns the same id;
- a note citing the reference verifies, its receipts re-run exactly as the copied lines would be;
- a note citing a saved receipt whose stored text was changed, or that the store does not hold, fails, naming it;
- `- read-none receipt: saved <id> | reader <who> | rows <ids>` verifies only when its rows are the saved graph
  receipt's rows (or `rows all <n>` with the saved count), and allows a "no prior art" sentence beside it;
- every receipt in factory DN-026 and DN-027 as committed parses exactly as it did: no line is read as a new form.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
import yaml

from seldon.commands import prior_art as cmd
from seldon.core import prior_art as pa
from tests.test_prior_art import LIB_SHA, StubLibrary, _note, proj  # noqa: F401  (proj is a fixture)

ROWS = ("doc#b1:0-9", "doc#b2:10-19")
EVIDENCE = Path(__file__).resolve().parent.parent / "docs" / "evidence" / "sel231" / "factory_notes"


class _FakeGraphs:
    """Stands in for `pa.Libraries` in `run_search`: one answering graph returning ROWS."""

    def __init__(self, s, graphs=None):
        self.not_searched = []

    def search(self, query):
        return [{"graph": "seldon-biblio", "origin": "own", "query": query, "release": "lib.json",
                 "sha256": LIB_SHA, "rows": list(ROWS), "hits": [], "release_sealed": True}]

    def close(self):
        pass


@pytest.fixture
def graphs(proj, monkeypatch):
    (proj["dir"] / "seldon.yaml").write_text(yaml.safe_dump(proj["config"]))
    monkeypatch.setattr(pa, "Libraries", _FakeGraphs)
    return proj


def _s(proj):
    return pa.settings(proj["dir"], proj["config"])


def _store_rows(proj) -> list:
    p = pa.saved_store(_s(proj))
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.is_file() else []


def _body(external: list, internal: list, extra_external: str = "") -> str:
    return ("# AD-099 a note\n\n## 2. Prior art\n\n### External\n\n" + extra_external + "\n".join(external)
            + "\n\n### Internal\n\n" + "\n".join(internal) + "\n\n## 3. Decisions\n")


def _search(proj, arm, query="unit of extraction"):
    return cmd.run_search(arm, query, project_dir=proj["dir"], config=proj["config"])


# --------------------------------------------------------------------------- a search saves its receipts

def test_a_search_saves_its_receipts_and_returns_their_reference(graphs):
    out = _search(graphs, "internal")
    saved = out["saved"]
    text = "\n".join(out["receipts"]) + "\n"
    full = hashlib.sha256(text.encode("utf-8")).hexdigest()
    assert saved["sha256"] == full and saved["id"] == full[:pa.SAVED_ID_HEX]
    assert saved["line"] == f"- saved receipt: {saved['id']}"
    rows = _store_rows(graphs)
    assert len(rows) == 1 and rows[0]["receipts"] == out["receipts"] and rows[0]["id"] == saved["id"]
    assert rows[0]["arm"] == "internal" and rows[0]["query"] == "unit of extraction"
    # The query log is unchanged in shape: it still carries one search line, not the receipts.
    log = [json.loads(x) for x in _s(graphs).log.read_text().splitlines()]
    assert [r["arm"] for r in log] == ["internal"] and "receipts" not in log[0]


def test_the_graph_arm_saves_its_receipts_too(graphs):
    out = _search(graphs, "graphs")
    assert out["saved"]["line"].startswith("- saved receipt: ")
    assert _store_rows(graphs)[0]["receipts"] == out["receipts"]


def test_the_same_search_with_the_same_receipts_saves_nothing_new(graphs):
    a, b = _search(graphs, "graphs"), _search(graphs, "graphs")
    assert a["saved"]["id"] == b["saved"]["id"]
    assert len(_store_rows(graphs)) == 1


def test_the_store_is_committed_with_the_query_log(graphs):
    _search(graphs, "graphs")
    assert pa.saved_store(_s(graphs)) in pa.prior_art_paths(graphs["dir"], graphs["config"])


# --------------------------------------------------------------------------- a note cites the reference

def test_a_note_citing_saved_receipts_verifies(graphs):
    i, g = _search(graphs, "internal"), _search(graphs, "graphs")
    note = _note(graphs, "AD-099_x.md", _body([g["saved"]["line"]], [i["saved"]["line"]]))
    v = pa.verify_note(note, _s(graphs), library=StubLibrary(rows=ROWS))
    assert v.verdict == "pass", (v.problems, [(r.raw, r.status, r.detail) for r in v.receipts])
    kinds = sorted(r.kind for r in v.receipts)
    assert kinds == ["graph", "internal", "internal"]          # internal: one receipt per root (sib, loose)
    assert all(r.saved == i["saved"]["id"] for r in v.receipts if r.kind == "internal")
    assert all(r.source.endswith("AD-099_x.md") for r in v.receipts)


def test_a_saved_receipt_is_re_run_not_trusted(graphs):
    g = _search(graphs, "graphs")
    note = _note(graphs, "AD-099_x.md", _body([g["saved"]["line"]], [_search(graphs, "internal")["saved"]["line"]]))
    # The graph now returns other rows: the saved receipt's rows are not returned, as a copied line's would not be.
    v = pa.verify_note(note, _s(graphs), library=StubLibrary(rows=("other#b9:0-1",)))
    assert v.verdict == "fail"
    assert any(r.kind == "graph" and r.status == pa.ID_NOT_RETURNED for r in v.receipts)


def test_a_changed_saved_receipt_fails_naming_it(graphs):
    i, g = _search(graphs, "internal"), _search(graphs, "graphs")
    store = pa.saved_store(_s(graphs))
    store.write_text(store.read_text().replace("doc#b2:10-19", "doc#b3:20-29"))
    note = _note(graphs, "AD-099_x.md", _body([g["saved"]["line"]], [i["saved"]["line"]]))
    v = pa.verify_note(note, _s(graphs), library=StubLibrary(rows=ROWS))
    assert v.verdict == "fail"
    bad = [r for r in v.receipts if r.saved == g["saved"]["id"]]
    assert bad and bad[0].status == pa.RELEASE_UNAVAILABLE and "changed" in bad[0].detail


def test_a_missing_saved_receipt_fails_naming_it(graphs):
    i = _search(graphs, "internal")
    note = _note(graphs, "AD-099_x.md", _body(["- saved receipt: 0123456789abcdef"], [i["saved"]["line"]]))
    v = pa.verify_note(note, _s(graphs), library=StubLibrary(rows=ROWS))
    assert v.verdict == "fail"
    bad = [r for r in v.receipts if r.saved == "0123456789abcdef"]
    assert bad and bad[0].status == pa.RELEASE_UNAVAILABLE and "not in" in bad[0].detail


def test_a_malformed_saved_reference_is_malformed(graphs):
    i = _search(graphs, "internal")
    note = _note(graphs, "AD-099_x.md", _body(["- saved receipt: xyz"], [i["saved"]["line"]]))
    v = pa.verify_note(note, _s(graphs), library=StubLibrary(rows=ROWS))
    assert v.verdict == "fail" and any(r.status == pa.MALFORMED for r in v.receipts)


# --------------------------------------------------------------------------- rows read, none on topic

def _read_none(ref: str, rows: str, graph: str = "") -> str:
    g = f"graph {graph} | " if graph else ""
    return f"- read-none receipt: saved {ref} | {g}reader factory coordinator FCT-21 | rows {rows}"


@pytest.mark.parametrize("rows", [", ".join(ROWS), ", ".join(reversed(ROWS)), f"all {len(ROWS)}"],
                         ids=["listed", "any_order", "all_n"])
def test_read_none_verifies_when_its_rows_are_the_saved_searchs(graphs, rows):
    i, g = _search(graphs, "internal"), _search(graphs, "graphs")
    note = _note(graphs, "AD-099_x.md",
                 _body([_read_none(g["saved"]["id"], rows)], [i["saved"]["line"]],
                       extra_external="The rows share words with the query; no prior art states the principle.\n\n"))
    v = pa.verify_note(note, _s(graphs), library=StubLibrary(rows=ROWS))
    assert v.verdict == "pass", (v.problems, [(r.raw, r.status, r.detail) for r in v.receipts])
    rn = [r for r in v.receipts if r.reader]
    assert len(rn) == 1 and rn[0].kind == pa.GRAPH_KIND and rn[0].empty
    assert rn[0].reader == "factory coordinator FCT-21" and sorted(rn[0].rows) == sorted(ROWS)
    assert rn[0].as_dict()["reader"] == "factory coordinator FCT-21"      # the ledger names who read them


@pytest.mark.parametrize("rows", ["doc#b1:0-9", ", ".join(ROWS) + ", doc#b9:0-1", "doc#b1:0-9, doc#b9:0-1", "all 3"],
                         ids=["one_unread", "one_extra", "one_swapped", "wrong_count"])
def test_read_none_fails_when_its_rows_are_not_the_saved_searchs(graphs, rows):
    i, g = _search(graphs, "internal"), _search(graphs, "graphs")
    note = _note(graphs, "AD-099_x.md", _body([_read_none(g["saved"]["id"], rows)], [i["saved"]["line"]]))
    v = pa.verify_note(note, _s(graphs), library=StubLibrary(rows=ROWS))
    assert v.verdict == "fail"
    assert any(r.reader and r.status == pa.ID_NOT_RETURNED for r in v.receipts), v.problems


def test_read_none_names_the_graph_and_refuses_one_it_did_not_search(graphs):
    i, g = _search(graphs, "internal"), _search(graphs, "graphs")
    ok = _note(graphs, "AD-099_x.md", _body([_read_none(g["saved"]["id"], ", ".join(ROWS), "seldon-biblio")],
                                            [i["saved"]["line"]]))
    assert pa.verify_note(ok, _s(graphs), library=StubLibrary(rows=ROWS)).verdict == "pass"
    bad = _note(graphs, "AD-099_x.md", _body([_read_none(g["saved"]["id"], ", ".join(ROWS), "factory-kg")],
                                             [i["saved"]["line"]]))
    v = pa.verify_note(bad, _s(graphs), library=StubLibrary(rows=ROWS))
    assert v.verdict == "fail" and any(r.reader and r.status == pa.MALFORMED for r in v.receipts)


def test_read_none_of_an_internal_search_is_refused(graphs):
    i = _search(graphs, "internal")
    note = _note(graphs, "AD-099_x.md", _body([_read_none(i["saved"]["id"], "x#y")], [i["saved"]["line"]]))
    v = pa.verify_note(note, _s(graphs), library=StubLibrary(rows=ROWS))
    assert v.verdict == "fail" and any(r.reader and r.status == pa.MALFORMED for r in v.receipts)


def test_read_none_of_a_missing_saved_search_fails(graphs):
    i = _search(graphs, "internal")
    note = _note(graphs, "AD-099_x.md", _body([_read_none("0123456789abcdef", "x#y")], [i["saved"]["line"]]))
    v = pa.verify_note(note, _s(graphs), library=StubLibrary(rows=ROWS))
    assert v.verdict == "fail" and any(r.status == pa.RELEASE_UNAVAILABLE for r in v.receipts)


# --------------------------------------------------------------------------- the MCP tool prints the reference

def test_the_mcp_search_prints_the_saved_reference(graphs, monkeypatch):
    from seldon import mcp_server
    # The raw tool, in-process: the registered one runs in a fresh process, where the stand-in arm is not installed.
    tool = mcp_server.RAW_TOOLS["seldon_prior_art_search"]
    out = tool("unit of extraction", arm="graphs", project_dir=str(graphs["dir"]))
    sid = _store_rows(graphs)[0]["id"]
    assert f"- saved receipt: {sid}" in out
    assert "read-none receipt: saved " + sid in out


# --------------------------------------------------------------------------- factory's notes as committed

#: factory's DN-026 and DN-027 as committed (factory commits cd535818 and 65f1fbeb), and each file's sha256.
FACTORY = {
    "DN-026.md.snapshot": ("94b8ed5746e5f6c67fdcb336393f3be7794018b098770739374a03c200f13b8b", 11, 1),
    "DN-027.md.snapshot": ("4587fca269b1fd70977c6b4d8cad64c1c583dc8c284d3693b4c60ebf75ddae9b", 6, 0),
}


@pytest.mark.parametrize("name", sorted(FACTORY))
def test_factory_notes_as_committed_parse_as_they_did(name):
    sha, n_internal, n_graph = FACTORY[name]
    path = EVIDENCE / name
    assert hashlib.sha256(path.read_bytes()).hexdigest() == sha
    parsed = pa.parse_note(path)
    rs = [r for sub in parsed.subsections.values() for r in sub]
    assert not [r.raw for r in rs if r.error], "a committed receipt no longer parses"
    assert sum(r.kind == "internal" for r in rs) == n_internal
    assert sum(r.kind == pa.GRAPH_KIND for r in rs) == n_graph
    assert not any(r.saved or r.reader for r in rs)     # no hand-copied line is read as a new form


# --------------------------------------------------------------------------- the store merges as the log does

def test_the_store_is_an_append_only_journal_merged_by_union(graphs):
    from seldon.core import hooks as H
    from seldon.core import reconcile as R
    rel = "state/" + pa.SAVED_STORE_NAME
    assert pa._rel_to(graphs["dir"], pa.saved_store(_s(graphs))) == rel     # beside the log, `state/q.jsonl`
    assert rel in H.append_only_paths(graphs["dir"], graphs["config"])
    assert R.governed_paths(graphs["dir"], graphs["config"])["saved_store"] == rel
