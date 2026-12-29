"""SEL-369 (seldon:986eb735): a governed document's id is never longer than squiddy's catalog accepts.

A kit that holds SQ-305 refuses a new id over 208 bytes, and refuses the whole candidates file for one of them. The id is
made from a path, and 32 of this repository's paths made a longer one. These tests read `governed/emit.py` and the files of
this checkout; they run no kit and touch no graph.
"""
from __future__ import annotations

import collections
import hashlib
import importlib.util
from pathlib import Path

import pytest
import yaml

GOVERNED = Path(__file__).resolve().parent.parent / "governed"

#: squiddy/manifest.py MAX_ID_BYTES, written out here so a changed constant in emit.py is seen.
CATALOG_LIMIT = 208

pytestmark = pytest.mark.skipif(not (GOVERNED / "emit.py").is_file(), reason="no governed graph in this checkout")


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"{name}_sel369", GOVERNED / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def doc_id_for():
    return _load("emit").doc_id_for


def _path(id_bytes: int, end: str = "") -> str:
    """A path under cc_tasks/ whose whole id is `id_bytes` long and ends in `end`."""
    stem = "cc_tasks/"
    return stem + "a" * (id_bytes - len(stem) - len(end)) + end + ".md"


def test_a_long_path_gives_an_id_the_catalog_accepts_and_the_same_one_every_time(doc_id_for):
    made = doc_id_for(_path(256))
    assert len(made.encode("utf-8")) <= CATALOG_LIMIT
    assert made == doc_id_for(_path(256))


def test_a_shortened_id_is_the_name_squiddy_would_give_it(doc_id_for):
    """squiddy.exports.fit_name(id, 208): the start, `-`, and 8 hex of the whole id's sha256."""
    whole = "cc_tasks_" + "a" * 200
    assert doc_id_for(_path(209)) == f"{whole[:199]}-{hashlib.sha256(whole.encode()).hexdigest()[:8]}"


def test_two_long_paths_that_differ_only_at_their_end_give_two_ids(doc_id_for):
    one, two = doc_id_for(_path(256, "one")), doc_id_for(_path(256, "two"))
    assert one != two
    assert max(len(one), len(two)) <= CATALOG_LIMIT


def test_an_id_of_exactly_the_limit_is_unchanged(doc_id_for):
    assert doc_id_for(_path(CATALOG_LIMIT)) == "cc_tasks_" + "a" * (CATALOG_LIMIT - len("cc_tasks_"))


def test_every_cataloged_id_is_still_the_one_made_from_its_path(doc_id_for):
    """None differed before the change either (docs/evidence/governed_id_length/README.md)."""
    entries = yaml.safe_load((GOVERNED / "corpus" / "manifest.yaml").read_text(encoding="utf-8"))["documents"]
    assert entries
    assert [e["id"] for e in entries if doc_id_for(e["source_url"]) != e["id"]] == []


def test_every_governed_file_of_this_checkout_has_its_own_id_within_the_limit(doc_id_for):
    root = GOVERNED.parent
    directories = yaml.safe_load((GOVERNED / "config.yaml").read_text(encoding="utf-8"))["domain"]["governed_directories"]
    files = [p.relative_to(root).as_posix() for p, _kind in _load("catalog_governed").governed_files(root, directories)]
    ids = {f: doc_id_for(f) for f in files}
    assert ids
    assert [f for f, i in ids.items() if len(i.encode("utf-8")) > CATALOG_LIMIT] == []
    assert [i for i, n in collections.Counter(ids.values()).items() if n > 1] == []
