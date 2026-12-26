"""SEL-316: the shipped limit, waited out for real, through the test's relay. Neo4j itself is not touched; read-only.

For the driver's default (None, seldon before) and the shipped value: a read 11 s after the relay cut its connections,
a read at once after the cut, and a read 11 s after the relay went down, each with its time."""
import os
import time

import seldon.config as C
from seldon.commands.dispatch import DATABASE_UNAVAILABLE, _state_of
from tests.test_a_finish_survives_a_neo4j_restart import Relay

config = C.load_project_config()
shipped = C.NEO4J_LIVENESS_CHECK_IDLE_S
for value in (None, shipped):
    C.NEO4J_LIVENESS_CHECK_IDLE_S = value
    for event, wait in (("restart", shipped + 1), ("restart", 0), ("down", shipped + 1)):
        relay = Relay(("localhost", 7687))
        driver = C.get_neo4j_driver({"neo4j": {"uri": relay.uri}})
        _state_of(driver, config["neo4j"]["database"], "no-such-task")
        getattr(relay, event)()
        time.sleep(wait)
        t0 = time.perf_counter()
        try:
            _state_of(driver, config["neo4j"]["database"], "no-such-task")
            out = "read"
        except DATABASE_UNAVAILABLE as exc:
            out = type(exc).__name__
        print(f"limit {value!s:5} | {event:7} | idle {wait:4.0f} s | {out:18} | {time.perf_counter() - t0:.3f} s", flush=True)
        driver.close()
        relay.down()
os._exit(0)     # the relay's daemon threads hold nothing to save
