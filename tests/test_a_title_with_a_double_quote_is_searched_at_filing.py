"""SEL-285 Part A (factory filing ba876cad): the look at filing searches a title that holds a double quote, and says so
when a graph refuses.

The search refuses a query with a double quote, because the receipt grammar quotes the query (`prior_art.terms_of`). The
look sent the title as it was written, so every graph refused in 0.3 s, the block printed `no hit`, and the
`filing_look_listed` event kept neither the refusal nor the graph: 14 of factory's 631 looks and 1 of seldon's 172 on
2026-12-23. The grammar's rule stands; the look cleans its own query.
"""
from __future__ import annotations

import json
import sys

import pytest

from seldon.core import filing_look as FL
from seldon.core import prior_art as pa

LOOK = {"timeout_s": 30, "hits_shown": 3}
QUOTED = '# FAC-1: the manager delivers "unconfirmed" is a "label"/moment\n\nBody.\n'
#: The same title with a space where each quote was.
BARE = "# FAC-1: the manager delivers  unconfirmed  is a  label /moment\n\nBody.\n"
REFUSAL = "a query may not contain a double quote"


class _Graph:
    """A graph that applies the arm's own query rule, then answers with the terms it was asked for."""

    def __init__(self, name):
        self.name = name

    def search(self, query, k=None):
        return {"release": "r.json", "sha256": "c" * 64,
                "hits": [{"doc_id": t, "rows": [{"receipt": {"row_id": f"{t}#b1:0-9"}, "text": t}]}
                         for t in pa.terms_of(query)]}


class _Graphs:
    def __init__(self, s, graphs=None):
        self.libs, self.origin = {"g1": _Graph("g1")}, {"g1": "own"}

    def close(self):
        pass


def _rows(monkeypatch, capsys, tmp_path, text) -> list:
    monkeypatch.setattr(pa, "Libraries", _Graphs)
    monkeypatch.setattr(pa, "settings", lambda project_dir, config: object())
    monkeypatch.setattr(FL, "_config", lambda project_dir: {"prior_art": {}})
    FL.worker(json.dumps({"project_dir": str(tmp_path), "query": FL.subject(text), "k": 20}))
    line = json.loads(capsys.readouterr().out.splitlines()[0])
    assert "error" not in line, line
    return [h["row"] for h in line["hits"]]


def _res(answered, **over) -> dict:
    return {"query": "a subject", "answered": answered, "dropped": [], "timed_out": False, "error": None,
            "seconds": 0.3, **over}


def _refused(name, error=REFUSAL) -> dict:
    return {"graph": name, "origin": "own", "error": error}


def _empty(name) -> dict:
    return {"graph": name, "origin": "own", "release": "r.json", "sha256": "d" * 64, "hits": []}


def _payload(res) -> dict:
    return FL.payload(res, task_id="t", source_file="cc_tasks/x.md", said_why=False)


def test_a_title_with_a_double_quote_returns_the_hits_its_words_would_without_it(monkeypatch, capsys, tmp_path):
    rows = _rows(monkeypatch, capsys, tmp_path, QUOTED)
    assert "unconfirmed#b1:0-9" in rows
    assert rows == _rows(monkeypatch, capsys, tmp_path, BARE)


def test_two_words_a_quote_stood_between_are_never_joined():
    assert FL.subject('# say"hello"now\n') == "say hello now"


def test_a_title_with_no_quote_gives_the_same_query_as_before():
    """Byte for byte: the double space and the curly quotes are left alone, and the arm takes both."""
    assert FL.subject("# SEL-9: a  “curly” title, it's here: `x`\n") == "a  “curly” title, it's here: `x`"


def test_a_title_that_is_only_quotes_has_nothing_to_search_for(tmp_path):
    assert FL.subject('# SEL-9: ""\n') == ""


@pytest.mark.parametrize("ch", [c for c in map(chr, range(32, 127)) if c != '"'])
def test_no_other_printable_character_is_refused_by_the_arms_query_rule(ch):
    assert pa.terms_of(f"a{ch}b")


def test_a_graph_that_refuses_is_named_with_its_error_in_the_events_payload():
    got = _payload(_res([_empty("own-graph"), _refused("shared-graph")]))
    assert got["graphs_refused"] == [{"graph": "shared-graph", "error": REFUSAL}]
    assert got["graphs_answered"] == ["own-graph"]
    assert _payload(_res([_empty("own-graph")]))["graphs_refused"] == []


def test_when_no_graph_searched_the_block_does_not_say_no_hit():
    text = FL.render(_res([_refused("own-graph"), _refused("shared-graph")]), LOOK)
    assert "no hit" not in text
    assert text.startswith("Graphs: not searched"), text
    assert f"own-graph: {REFUSAL}" in text and f"shared-graph: {REFUSAL}" in text


def test_a_child_that_ended_with_no_graphs_line_is_not_a_search_with_no_hit(tmp_path):
    res = FL.run(tmp_path, {**LOOK, "command": [sys.executable, "-c", "print('{\"done\": true}')"]}, "a subject",
                 graphs=["own-graph"])
    assert "no hit" not in FL.render(res, LOOK)


def test_one_graph_with_no_hit_and_another_that_refused_are_both_said():
    text = FL.render(_res([_empty("own-graph"), _refused("shared-graph")]), LOOK)
    assert 'no hit for "a subject" in own-graph' in text, text
    assert f"graphs that could not answer: shared-graph: {REFUSAL}" in text, text


def test_a_search_with_no_hit_and_no_refusal_reads_as_before():
    assert FL.render(_res([_empty("own-graph")]), LOOK) == 'Graphs: no hit for "a subject" (0.3 s).'
