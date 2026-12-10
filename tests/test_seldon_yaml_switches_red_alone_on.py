"""SEL-226: this repository's seldon.yaml switches `dispatch.gate.red_alone` on at 300 s (AD-034 ADDENDUM 40).

SEL-214 built the reader with the key off, and its RESULT ("Switching it on") gives the block. A running release
that does not read the key refuses it and every pass dies (SEL-174R ADDENDUM 02). So the key was added only after
the promoted release carried e95cb88b. The key is read here through the dispatcher's own loaders: first
`gate_plan.load_red_alone` alone, then the whole `dispatch.gate` block through `gate_plan.load_gate_config`, which is
the path a pass takes.
"""
from pathlib import Path

import yaml

from seldon.core import gate_plan as GP

REPO = Path(__file__).resolve().parent.parent

# SEL-214's RESULT: the replay's slowest finished run was 247 s, and a worst pair of 600 s stays inside a quarter of
# the median red gate (662 s).
TIMEOUT_S = 300


def _dispatch() -> dict:
    return yaml.safe_load((REPO / "seldon.yaml").read_text())["dispatch"]


def test_red_alone_is_declared_at_300_s_with_no_command_of_its_own():
    ra = _dispatch()["gate"]["red_alone"]
    assert ra == {"timeout_s": TIMEOUT_S}


def test_load_red_alone_accepts_it_and_defaults_to_the_gates_test_command():
    gate = _dispatch()["gate"]
    loaded = GP.load_red_alone(gate["red_alone"], gate["test_command"])
    assert loaded == {"timeout_s": float(TIMEOUT_S), "test_command": gate["test_command"]}


def test_the_whole_gate_block_loads_with_it_on():
    d = _dispatch()
    out = GP.load_gate_config(d["gate"], d.get("gate_command"))
    assert out["red_alone"] == {"timeout_s": float(TIMEOUT_S), "test_command": d["gate"]["test_command"]}
