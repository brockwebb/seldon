"""SEL-202R: this repository's seldon.yaml names the graph arm's block `prior_art.graphs`, not `library`.

AD-036-R61 (SEL-201): a block carries `graphs` or `library`, never both, and seldon.yaml is switched once every release a
dispatcher may run (current and previous) reads `graphs`. Every consumer takes seldon's block by `ref`, so the switched
block must still load through `pa.settings`.
"""
from pathlib import Path

import yaml

from seldon.core import prior_art as pa

REPO = Path(__file__).resolve().parent.parent


def _config() -> dict:
    return yaml.safe_load((REPO / "seldon.yaml").read_text())


def test_seldon_yaml_names_graphs_and_not_library():
    block = _config()["prior_art"]
    assert pa.GRAPHS_KEY in block
    assert pa.LEGACY_GRAPHS_KEY not in block


def test_the_switched_block_loads():
    s = pa.settings(REPO, _config())
    assert s.library_k == _config()["prior_art"]["graphs"]["k"]
