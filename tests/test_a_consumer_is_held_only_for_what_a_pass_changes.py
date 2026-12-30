"""SEL-375 (factory filing b77fa2c8; AD-037-R17 as amended by ADDENDUM 23): a producer's pass holds a consumer only
while it can be changing what the consumer reads.

On 2026-12-27 five factory passes in a row were refused whole for seldon's pass, which had no task. Most of a pass
reads: it opens, sweeps its own ended worktrees, evaluates its queue and launches
(`docs/evidence/pass_hold_rest/reading.md`). None of these changes a file another repository's launch reads. The lease
now names those stretches, and they hold nobody.

The first tests ask station (a) about a lease body. The last runs real passes and asks station (a), at each step, what
a consumer reading the lease at that moment would be told.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch as CMD
from seldon.core import dispatch as D
from seldon.core import qc
from seldon.core import stations as S

SCFG = {"environment_ref": "kit.yaml#environment_packages"}
QUIET = (D.STRETCH_OPENING, D.STRETCH_SWEEP, D.STRETCH_QUEUE, D.STRETCH_LAUNCH)


def _consumer(tmp_path: Path, producer: str = "prod") -> Path:
    p = tmp_path / "cons"
    p.mkdir(exist_ok=True)
    (p / "kit.yaml").write_text(yaml.safe_dump({"environment_packages": [producer]}), encoding="utf-8")
    (tmp_path / producer).mkdir(exist_ok=True)
    return p


def _body(phase=D.PHASE_PASS, **kw) -> dict:
    return {"holder": "dispatcher:host:1", "pid": 1, "acquired_at": "2026-12-27T12:41:20Z", "task": None,
            "phase": phase, "phase_since": "2026-12-27T12:41:20Z", **kw}


def _asks(consumer: Path, body: dict, pinned: bool = True) -> dict:
    return S.environment_premise(consumer, {}, SCFG, lambda repo: body, pinned=lambda repo: pinned)


@pytest.mark.parametrize("pinned", [True, False])
@pytest.mark.parametrize("stretch", QUIET)
def test_a_stretch_that_changes_nothing_a_consumer_reads_holds_nobody(tmp_path, stretch, pinned):
    """Pinned or not: no such stretch moves `current`, so a consumer with no link of its own (squiddy), or one reading a
    producer that has no releases (squiddy's checkout), is let through as well."""
    env = _asks(_consumer(tmp_path), _body(stretch=stretch), pinned)
    assert env["outcome"] == "true" and env["held"] == {}
    seen = env["not_holding"]["prod"]
    assert seen["phase"] == D.PHASE_PASS and seen["stretch"] == stretch
    assert stretch in seen["why"] and "ADDENDUM 23" in seen["why"] and "pinned" not in seen["why"]


@pytest.mark.parametrize("body", [
    {"stretch": None},                                          # the reconcile, the OODA source, the cadence, a landing
    {},                                                         # a lease written by an older release
    {"stretch": "a name this release does not know"},
    {"phase": D.PHASE_MERGE, "stretch": None},
    {"phase": D.PHASE_MERGE, "stretch": D.STRETCH_LAUNCH},      # a merge holds whatever else the lease says
    {"phase": None, "stretch": D.STRETCH_LAUNCH},
])
def test_everything_else_still_holds(tmp_path, body):
    env = _asks(_consumer(tmp_path), _body(**body))
    assert env["outcome"] == "false" and list(env["held"]) == ["prod"]


@pytest.mark.parametrize("stretch", QUIET)
def test_a_task_that_writes_the_consumer_by_path_holds_it_in_any_stretch(tmp_path, stretch):
    consumer = _consumer(tmp_path)
    env = _asks(consumer, _body(stretch=stretch, writes=[str(consumer)]))
    assert env["outcome"] == "false" and "by path" in env["held"]["prod"]["why"]


#: Steps of a real pass, by the function that runs each, and whether a consumer reading the lease then is held.
HELD_STEPS = ("_auto_redrive", "_reconcile", "_ooda_fire", "_land_kept_work", "_main_red_regate")
FREE_STEPS = {"parallel_opted_in": D.STRETCH_OPENING, "_sweep_stale_kept": D.STRETCH_SWEEP,
              "evaluate_queue": D.STRETCH_QUEUE, "pass_alarms": D.STRETCH_QUEUE, "_launch_gates": D.STRETCH_LAUNCH,
              "review_launches": D.STRETCH_LAUNCH, "_claim": D.STRETCH_LAUNCH, "_push_unless_tried": D.STRETCH_LAUNCH}


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
@pytest.mark.parametrize("lanes", [1, 2])
def test_a_real_pass_lets_a_consumer_through_only_where_it_changes_nothing(tmp_path, neo4j_driver, monkeypatch, lanes):
    from seldon.domain.loader import load_domain_config
    from tests.dispatch_scaffold import (RESEARCH_YAML, add_task, make_project, register, run_cli, wait_settled,
                                         write_stub)
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)
    extra = {"max_parallel": 2, "gate_command": "true", "gate_timeout_s": 60} if lanes == 2 else {}
    p = make_project(tmp_path, dispatch_extra=extra)
    add_task(p, "t1", "**Exclusive:** no\n**Touches:** out/\n" if lanes == 2 else "")
    write_stub(p, {"t1": {"complete": True}})
    register(p, neo4j_driver, load_domain_config(RESEARCH_YAML), "t1", "2026-12-27T00:00:01Z")
    consumer = _consumer(tmp_path, p.name)
    lease = D.config_path(p, D.load_dispatch_config(p)["lease_file"])
    told: dict = {}

    def watch(name: str) -> None:
        where = qc if name == "parallel_opted_in" else CMD
        real = getattr(where, name)

        def step(*a, **k):
            body = D.read_lease(lease)
            told.setdefault(name, (body.get("phase"), body.get("stretch"), _asks(consumer, body)["outcome"]))
            return real(*a, **k)
        monkeypatch.setattr(where, name, step)
    free = {n: s for n, s in FREE_STEPS.items() if lanes == 2 or n != "parallel_opted_in"}   # one lane never asks it
    for name in (*HELD_STEPS, *free):
        watch(name)
    res = run_cli(p, CMD.dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    if lanes == 2:
        wait_settled(p, neo4j_driver, ["t1"])
    assert set(told) == {*HELD_STEPS, *free}, (sorted(told), res.output)
    assert {n: told[n] for n in HELD_STEPS} == {n: (D.PHASE_PASS, None, "false") for n in HELD_STEPS}
    want = {n: (D.PHASE_PASS, stretch, "true") for n, stretch in free.items()}
    if lanes == 1:
        # The serial pass held the lease through its session and merged: its closing push is in the merge phase.
        want["_push_unless_tried"] = (D.PHASE_MERGE, None, "false")
    assert {n: told[n] for n in free} == want
