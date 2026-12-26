"""SEL-316 step 4: 200 task-state reads through one driver, without and with the liveness check. Read-only.

Run from the repository root with Neo4j's credentials in the environment. `None` is the driver's default, which is what
seldon had before; `0` tests before every read, the most the setting could cost."""
import statistics
import time

import seldon.config as C
from seldon.commands.dispatch import _state_of

READS, ROUNDS = 200, 10
CASES = {"before (None)": None, f"after ({C.NEO4J_LIVENESS_CHECK_IDLE_S} s)": C.NEO4J_LIVENESS_CHECK_IDLE_S,
         "every read tested (0)": 0}
config = C.load_project_config()
took = {name: [] for name in CASES}
for _ in range(ROUNDS):             # interleaved, so the machine's load falls on every case alike
    for name, value in CASES.items():
        C.NEO4J_LIVENESS_CHECK_IDLE_S = value
        driver = C.get_neo4j_driver(config)
        _state_of(driver, config["neo4j"]["database"], "no-such-task")      # the connection is opened untimed
        t0 = time.perf_counter()
        for _ in range(READS):
            _state_of(driver, config["neo4j"]["database"], "no-such-task")
        took[name].append(time.perf_counter() - t0)
        driver.close()
for name, xs in took.items():
    print(f"{name:24} {READS} reads: median {statistics.median(xs):.3f} s, min {min(xs):.3f}, max {max(xs):.3f}, "
          f"over {ROUNDS} rounds")
