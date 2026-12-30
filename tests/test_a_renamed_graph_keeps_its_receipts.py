"""SEL-366 (AD-036 ADDENDUM 38): a receipt that names a renamed graph by its former name still verifies, and a graph with
a link beside it is one graph.

The machine is SEL-039's: scratch sibling repositories, `squiddy/graphs/library` shared through seldon's block, and a
stand-in for the library arm. The rename is squiddy DN-075's: the folder is renamed where it stands and its former name
becomes a link to it. No real graph is read.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from seldon.commands import prior_art as cmd
from seldon.core import prior_art as pa
from tests import test_sel039_own_graphs_first as base
from tests.test_sel039_own_graphs_first import REF, _config, _graph, _note, _plan, _searched, _settings, machine  # noqa: F401

OLD, NEW = "library", "ai-ml-literature"
DECLARED = {f"squiddy/{OLD}": NEW}
ROW = "doc-1#p1"


@pytest.fixture
def m(machine, monkeypatch):  # noqa: F811
    """SEL-039's machine, with the former name declared in seldon's block and squiddy taking that block by reference.
    One graph answers with the same release and rows under either name, as a renamed folder does."""
    monkeypatch.setitem(base.SHA, NEW, base.SHA[OLD])
    real = base.StubLibrary.search

    def search(self, query, k=None):
        res = real(self, query, k)
        return {**res, "release": "library_graph.json", "rows": [ROW]} if self.name.split("/")[-1] in (OLD, NEW) else res

    monkeypatch.setattr(base.StubLibrary, "search", search)
    _declare(machine, DECLARED)
    sq = machine["squiddy"]
    (sq / "seldon.yaml").write_text(yaml.safe_dump({"prior_art": dict(REF)}))
    (sq / "docs" / "design").mkdir(parents=True)
    (sq / "docs" / "design" / "AD-036_baseline.txt").write_text("\n")
    return machine


def _declare(machine, former) -> None:  # noqa: F811
    p = machine["seldon"] / "seldon.yaml"
    cfg = yaml.safe_load(p.read_text())
    cfg["prior_art"]["library"]["former_names"] = former
    p.write_text(yaml.safe_dump(cfg))


def _rename(m, link: bool = True) -> Path:
    graphs = m["squiddy"] / "graphs"
    (graphs / OLD).rename(graphs / NEW)
    if link:
        (graphs / OLD).symlink_to(NEW)
    return (graphs / NEW).resolve()


def _receipt(graph: str | None) -> str:
    g = f"graph {graph} | " if graph else ""
    return f'- library receipt: query "q" | {g}release library_graph.json sha256:{base.SHA[OLD]} | rows {ROW}\n'


def _verified(project: Path, lines: str) -> list:
    body = ("# DN-900\n\n## Prior art\n\n### External\n\n" + lines + "\n### Internal\n\n- internal receipt: query \"x\" "
            "| repo seldon@" + "0" * 40 + " | hits none\n")
    v = pa.verify_note(_note(project, body), _settings(project))
    return [(r.graph, r.status, r.detail) for r in v.receipts if r.kind == "graph"]


# ------------------------------------------------------------------------------------ after the rename

@pytest.mark.parametrize("link", [True, False], ids=["link", "link_gone"])
@pytest.mark.parametrize("project", ["hazbrief", "seldon", "squiddy"])
def test_a_receipt_written_before_the_rename_verifies_in_every_repository(m, project, link):
    _rename(m, link)
    got = _verified(m[project], _receipt(OLD) + _receipt(f"squiddy/{OLD}") + _receipt(None) + _receipt(NEW))
    assert [s for _g, s, _d in got] == [pa.PASS] * 4, got


@pytest.mark.parametrize("link", [True, False], ids=["link", "link_gone"])
@pytest.mark.parametrize("name", [OLD, f"squiddy/{OLD}", NEW, f"squiddy/{NEW}"])
@pytest.mark.parametrize("project", ["hazbrief", "squiddy"])
def test_a_call_that_names_the_graph_reaches_it_and_its_receipt_writes_the_new_name(m, project, name, link):
    path = _rename(m, link)
    out = cmd.run_search("graphs", "q", project_dir=m[project], graphs=(name,))
    assert [g["graph"] for g in out["graphs"]] == [NEW]
    assert f"| graph {NEW} |" in out["receipts"][0]
    assert base.StubLibrary.built[-1].path == path


def test_a_graph_not_listed_here_is_receipted_by_its_repository_and_its_new_name(m, monkeypatch):
    """The definer lists only its own graph, so squiddy's is another project's: `<repository>/<graph>`."""
    p = m["seldon"] / "seldon.yaml"
    cfg = yaml.safe_load(p.read_text())
    cfg["prior_art"]["library"]["graph"] = ["graphs/seldon-biblio"]
    p.write_text(yaml.safe_dump(cfg))
    monkeypatch.setitem(base.SHA, f"squiddy/{NEW}", base.SHA[OLD])
    for link in (True, False):
        if link:
            _rename(m)
        else:
            (m["squiddy"] / "graphs" / OLD).unlink()
        out = cmd.run_search("graphs", "q", project_dir=m["seldon"], graphs=(f"squiddy/{OLD}",))
        assert f"| graph squiddy/{NEW} |" in out["receipts"][0], link
        with pytest.raises(pa.PriorArtError, match="not one of this project's graphs"):
            pa.Libraries(_settings(m["seldon"])).for_graph(OLD)


def test_the_graph_is_listed_and_searched_once_under_its_folders_name(m):
    _rename(m)
    assert _searched(_plan(m["squiddy"])) == [(NEW, "own")]
    assert _searched(_plan(m["hazbrief"])) == [("hazbrief-corpus", "own"), (NEW, "shared")]
    out = cmd.run_search("graphs", "q", project_dir=m["squiddy"])
    assert len(out["receipts"]) == 1 and f"| graph {NEW} |" in out["receipts"][0]


def test_a_call_that_names_both_names_searches_the_graph_once(m):
    _rename(m)
    out = cmd.run_search("graphs", "q", project_dir=m["hazbrief"], graphs=(OLD, NEW))
    assert [g["graph"] for g in out["graphs"]] == [NEW]


def test_a_read_none_line_may_name_the_graph_of_an_older_saved_search_by_its_new_name(m):
    s = _settings(m["hazbrief"])
    saved = pa.save_search(s, pa.GRAPHS_ARM, "q", [_receipt(OLD).strip().replace("library receipt", "graph receipt")])
    _rename(m)
    got = _verified(m["hazbrief"], "".join(f"- read-none receipt: saved {saved['id']} | graph {g} | reader t | rows all 1\n"
                                           for g in (OLD, NEW)))
    assert [st for _g, st, _d in got] == [pa.PASS] * 2, got


def test_a_graph_renamed_twice_is_reached_by_both_former_names(m):
    _declare(m, {**DECLARED, f"squiddy/{NEW}": "third"})
    first = _rename(m, link=False)
    libs = pa.Libraries(_settings(m["hazbrief"]))
    assert libs.for_graph(OLD).name == NEW                      # declared before the second rename: nothing changes
    first.rename(first.with_name("third"))
    libs = pa.Libraries(_settings(m["hazbrief"]))
    assert {libs.for_graph(n).name for n in (OLD, NEW, "third")} == {"third"}


# ------------------------------------------------------------------------------------ an older release, in git's history

def test_the_commit_that_recorded_a_release_is_found_across_the_rename(tmp_path):
    """The rename commit adds the whole register at its new path, so by that path alone it records every release."""
    repo, reg = tmp_path / "squiddy", Path("exports") / pa.EXPORT_REGISTER
    shas = [c * 64 for c in "12"]
    base._repo(repo, {f"graphs/{OLD}/{reg}": f"| `{shas[0][:16]}` |\n"})
    first = base._git(repo, "rev-parse", "HEAD")
    with open(repo / "graphs" / OLD / reg, "a") as fh:
        fh.write(f"| `{shas[1][:16]}` |\n")
    base._git(repo, "commit", "-qam", "second")
    second = base._git(repo, "rev-parse", "HEAD")
    before = [pa.release_commit(repo / "graphs" / OLD / reg, s) for s in shas]
    base._git(repo, "mv", f"graphs/{OLD}", f"graphs/{NEW}")
    base._git(repo, "commit", "-qm", "the move")
    after = [pa.release_commit(repo / "graphs" / NEW / reg, s) for s in shas]
    assert before == after == [first, second]
    assert pa.release_commit(repo / "graphs" / NEW / reg, "3" * 64) is None


def test_an_older_releases_files_are_read_where_the_graph_was_at_that_commit(tmp_path, monkeypatch):
    """Two causes, one receipt: the wrong commit, and the right commit read at a path it does not have. The kit's own
    call for the rows is replaced; what it is handed is under test."""
    from squiddy.config import load_graph
    from tests.test_pa002_release_resolve import _served_fixture_release
    graph, served = _served_fixture_release(tmp_path)
    sha = served["release"]["sha256"]
    repo = tmp_path / "squiddy"                       # the fixture's graph is a whole repository: give it a folder in one
    was, now = repo / "graphs" / OLD, repo / "graphs" / NEW
    was.parent.mkdir(parents=True)
    shutil.rmtree(Path(graph.root) / ".git")
    Path(graph.root).rename(was)
    base._repo(repo, {"README.md": "x\n"})
    asked = []
    monkeypatch.setattr(pa, "checkpoint_rows",
                        lambda ix, g, cfg, wd, manifest, stage, commit: asked.append((commit, manifest)) or [])
    pa._release_rows(load_graph(str(was)), sha, "x")
    recorded = base._git(repo, "rev-parse", "HEAD")
    manifest = Path(load_graph(str(was)).manifest_path)
    manifest.write_text(manifest.read_text().replace("A work with no text", "Changed after the release"))
    base._git(repo, "commit", "-qam", "a later change")
    was.rename(now)
    base._git(repo, "add", "-A")
    base._git(repo, "commit", "-qm", "the move")
    pa._release_rows(load_graph(str(now)), sha, "x")
    assert asked[0] == asked[1] and asked[0][0] == recorded


# ------------------------------------------------------------------------------------ before it, and what is refused

@pytest.mark.parametrize("project", ["hazbrief", "seldon", "squiddy"])
def test_declaring_the_name_before_the_rename_changes_nothing(m, project):
    declared = _plan(m[project])
    assert _verified(m[project], _receipt(OLD) + _receipt(None))[0][1] == pa.PASS
    receipts = cmd.run_search("graphs", "q", project_dir=m[project])["receipts"]
    assert any(f"| graph {OLD} |" in r for r in receipts)
    with pytest.raises(pa.PriorArtError, match="not one of this project's graphs"):
        pa.Libraries(_settings(m[project])).for_graph(NEW)
    _declare(m, None)
    assert _plan(m[project]) == declared
    assert cmd.run_search("graphs", "q", project_dir=m[project])["receipts"] == receipts


def test_a_name_that_is_neither_a_graph_nor_a_former_name_is_refused_as_now(m):
    _rename(m)
    libs = pa.Libraries(_settings(m["hazbrief"]))
    with pytest.raises(pa.PriorArtError, match="release_unavailable.*'nowhere'.*not one of this project's graphs"):
        libs.for_graph("nowhere")
    with pytest.raises(pa.PriorArtError, match="release_unavailable.*holds no graph.yaml"):
        libs.for_graph("squiddy/nowhere")


def test_a_receipt_with_a_former_name_that_a_present_graph_also_has_is_refused_in_words(m):
    """The other graph has no export, so nothing searches it; the name still does not say which of the two is meant."""
    _rename(m)
    _graph(m["hazbrief"], OLD, served=False)
    [(_g, status, detail)] = _verified(m["hazbrief"], _receipt(OLD))
    assert status == pa.RELEASE_UNAVAILABLE
    assert "former name of squiddy/ai-ml-literature" in detail and str(m["hazbrief"]) in detail
    # The present name, and the former one with its repository, still say which one is meant.
    got = _verified(m["hazbrief"], _receipt(NEW) + _receipt(f"squiddy/{OLD}"))
    assert [s for _g, s, _d in got] == [pa.PASS] * 2, got


def test_a_search_that_would_write_such_a_name_is_refused(m):
    _rename(m)
    _graph(m["hazbrief"], OLD)
    with pytest.raises(pa.PriorArtError, match="former name of squiddy/ai-ml-literature"):
        cmd.run_search("graphs", "q", project_dir=m["hazbrief"])


def test_a_new_graph_in_the_old_place_makes_the_former_name_ambiguous_there_too(m):
    _rename(m, link=False)
    _graph(m["squiddy"], OLD)
    with pytest.raises(pa.PriorArtError, match="former name"):
        pa.Libraries(_settings(m["squiddy"])).for_graph(OLD)
    with pytest.raises(pa.PriorArtError, match="former name"):
        pa.Libraries(_settings(m["hazbrief"]), [f"squiddy/{OLD}"])


@pytest.mark.parametrize("bad", [[OLD], {OLD: NEW}, {"squiddy/library": "squiddy/x"}, {"squiddy/library": OLD},
                                 {"squiddy/../library": NEW}, {"squiddy/library": 3},
                                 {"squiddy/a": "b", "squiddy/b": "a"}])
def test_a_malformed_declaration_is_refused_naming_the_key(m, bad):
    _declare(m, bad)
    with pytest.raises(pa.PriorArtError, match="former_names"):
        _settings(m["seldon"])


# ------------------------------------------------------------------------------------ the declaration on this machine

def test_seldons_own_block_declares_squiddys_rename():
    root = Path(__file__).resolve().parents[1]
    block = yaml.safe_load((root / "seldon.yaml").read_text())["prior_art"]
    assert block["graphs"]["former_names"] == DECLARED
